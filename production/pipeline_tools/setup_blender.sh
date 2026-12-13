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
packages=(xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1 ffmpeg fonts-dejavu-core)
missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null | grep -qx installed; then missing+=("$package"); fi
done
if ((${#missing[@]})); then
  sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 update -qq
  sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 install -y --no-install-recommends "${missing[@]}"
fi
runtime_cache="$HOME/.cache/planck-blender/$archive_hash"
mkdir -p "$runtime_cache"
archive="$runtime_cache/archive.tar.xz"
check_archive(){ [[ -s "$1" ]] && printf '%s  %s\n' "$archive_hash" "$1" | sha256sum -c --status; }
if ! check_archive "$archive"; then
  temporary_archive=$(mktemp "$runtime_cache/.archive.XXXXXX")
  trap 'rm -f "$temporary_archive"' EXIT
  timeout 240 curl -fsSL --connect-timeout 15 --max-time 210 --retry 1 "$archive_url" -o "$temporary_archive"
  check_archive "$temporary_archive"
  mv "$temporary_archive" "$archive"
  trap - EXIT
fi
runtime_dir="${RUNNER_TEMP:-/tmp}/planck-blender-$version-$archive_hash"
mkdir -p "$runtime_dir"
if [[ ! -x "$runtime_dir/blender" ]]; then tar -xJf "$archive" --strip-components=1 -C "$runtime_dir"; fi
"$runtime_dir/blender" --version | head -n 1 | grep -E '^Blender 4\.3\.2([[:space:]]|$)'
if [[ -n "${GITHUB_PATH:-}" ]]; then echo "$runtime_dir" >> "$GITHUB_PATH"; fi
mkdir -p pipeline-evidence
"$runtime_dir/blender" --version > pipeline-evidence/blender-version.txt
printf '%s\n' "$archive_hash" > pipeline-evidence/runtime-sha256.txt
dpkg-query -W libgl1-mesa-dri libegl1 > pipeline-evidence/mesa-version.txt
