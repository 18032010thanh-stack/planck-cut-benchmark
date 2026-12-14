#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
manifest="${1:-production/pipeline.json}"
mapfile -t spec < <(python3 - "$manifest" <<'PY'
import json, re, sys
r=json.load(open(sys.argv[1]))['runtime']
assert r['version']=='4.3.2'
assert re.fullmatch('[0-9a-f]{64}',r['sha256'])
assert r['url']=='https://download.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz'
print(r['version']); print(r['sha256']); print(r['url'])
PY
)
[[ ${#spec[@]} == 3 ]]
version="${spec[0]}"
archive_hash="${spec[1]}"
archive_url="${spec[2]}"
mkdir -p pipeline-evidence
packages=(xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1 ffmpeg fonts-dejavu-core mesa-utils)
missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null | grep -qx installed; then missing+=("$package"); fi
done
if ((${#missing[@]})); then
  # These packages are all Ubuntu packages. Do not let unrelated preinstalled
  # Microsoft/third-party repositories abort the signed Ubuntu dependency setup.
  # The workflow pins ubuntu-24.04, whose official Deb822 source is ubuntu.sources.
  ubuntu_sources=/etc/apt/sources.list.d/ubuntu.sources
  if [[ ! -s "$ubuntu_sources" ]]; then
    printf '::error::Expected Ubuntu 24.04 official source file is missing: %s\n' "$ubuntu_sources" >&2
    exit 1
  fi
  apt_opts=(
    -o "Dir::Etc::sourcelist=$ubuntu_sources"
    -o Dir::Etc::sourceparts=-
    -o APT::Get::List-Cleanup=0
    -o Acquire::Retries=3
    -o Acquire::http::Timeout=30
    -o Acquire::https::Timeout=30
  )
  # Keep signature checks enabled; treat a failed Ubuntu index as an actual failure.
  sudo apt-get "${apt_opts[@]}" -o APT::Update::Error-Mode=any update -qq
  sudo apt-get "${apt_opts[@]}" install -y --no-install-recommends "${missing[@]}"
fi
runtime_cache="$HOME/.cache/planck-blender/$archive_hash"
mkdir -p "$runtime_cache"
archive="$runtime_cache/archive.tar.xz"
check_archive(){ [[ -s "$1" ]] && printf '%s  %s\n' "$archive_hash" "$1" | sha256sum -c --status; }
if ! check_archive "$archive"; then
  temporary_archive=$(mktemp "$runtime_cache/.archive.XXXXXX")
  trap 'rm -f "$temporary_archive"' EXIT
  verified_download=false
  # Mirror membership is verified against Blender's infrastructure mirror wiki.
  # All sources must match the same pinned official archive SHA256.
  for source_url in \
      "https://ftp.halifax.rwth-aachen.de/blender/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz" \
      "https://mirrors.dotsrc.org/blender/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz" \
      "$archive_url"; do
    if timeout 240 curl -fsSL --connect-timeout 15 --max-time 210 --retry 1 "$source_url" -o "$temporary_archive"; then
      if check_archive "$temporary_archive"; then
        verified_download=true
        printf '%s\n' "$source_url" > pipeline-evidence/runtime-download-source.txt
        break
      fi
      printf '::warning::Runtime archive checksum failed; retaining exact required SHA256\n'
    else
      printf '::warning::Runtime source unavailable; trying the next official distribution mirror\n'
    fi
  done
  [[ "$verified_download" == true ]]
  mv "$temporary_archive" "$archive"
  trap - EXIT
fi
runtime_dir="${RUNNER_TEMP:-/tmp}/planck-blender-$version-$archive_hash"
mkdir -p "$runtime_dir"
if [[ ! -x "$runtime_dir/blender" ]]; then tar -xJf "$archive" --strip-components=1 -C "$runtime_dir"; fi
"$runtime_dir/blender" --version | head -n 1 | grep -E '^Blender 4\.3\.2([[:space:]]|$)'
if [[ -n "${GITHUB_PATH:-}" ]]; then echo "$runtime_dir" >> "$GITHUB_PATH"; fi
"$runtime_dir/blender" --version > pipeline-evidence/blender-version.txt
printf '%s\n' "$archive_hash" > pipeline-evidence/runtime-sha256.txt
dpkg-query -W libgl1-mesa-dri libegl1 > pipeline-evidence/mesa-version.txt
ffmpeg -version > pipeline-evidence/ffmpeg-version.txt
lscpu > pipeline-evidence/cpu-info.txt
cat /sys/fs/cgroup/cpu.max > pipeline-evidence/cpu-quota.txt 2>/dev/null || true
if ! LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe xvfb-run -a glxinfo -B > pipeline-evidence/opengl-info.txt 2>&1; then
  printf '::warning::OpenGL diagnostic unavailable; the actual Blender render remains the decisive check\n'
fi
