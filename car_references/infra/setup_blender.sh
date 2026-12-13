#!/usr/bin/env bash
# Isolated setup for this production; the Dream House setup is unchanged.
set -euo pipefail

if [[ "${GITHUB_ACTIONS:-}" != "true" ]]; then
  printf '%s\n' 'Blender setup and execution are restricted to GitHub Actions.' >&2
  exit 1
fi

CAR_BLENDER_DIR="$HOME/.cache/dreamhouse/blender-4.3.2-linux-x64"
CAR_BLENDER_SHA=4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6

if [[ -x "$CAR_BLENDER_DIR/blender" ]]; then
  printf '%s\n' 'CAR_BLENDER_SETUP using the restored pinned Blender 4.3.2 cache'
else
  CAR_BLENDER_TEMP=$(mktemp -d "${RUNNER_TEMP:-/tmp}/car-blender-4.3.2.XXXXXX")
  trap 'rm -rf -- "$CAR_BLENDER_TEMP"' EXIT
  CAR_BLENDER_ARCHIVE="$CAR_BLENDER_TEMP/blender-4.3.2-linux-x64.tar.xz"
  CAR_DOWNLOAD_OK=false
  for CAR_BLENDER_URL in \
    'https://download.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz' \
    'https://mirror.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz'; do
    printf 'CAR_BLENDER_SETUP source=%s\n' "$CAR_BLENDER_URL"
    # curl retries transient network/408/429/5xx failures. A 403 is tried
    # once, then this loop advances to the other official Blender endpoint.
    if curl --fail --location --connect-timeout 20 --max-time 240 \
      --retry 2 --retry-delay 2 --retry-connrefused \
      "$CAR_BLENDER_URL" --output "$CAR_BLENDER_ARCHIVE"; then
      if printf '%s  %s\n' "$CAR_BLENDER_SHA" "$CAR_BLENDER_ARCHIVE" | sha256sum --check --status; then
        CAR_DOWNLOAD_OK=true
        break
      fi
      printf '%s\n' 'CAR_BLENDER_SETUP rejected an archive with a different SHA256' >&2
    fi
  done
  if [[ "$CAR_DOWNLOAD_OK" != "true" ]]; then
    printf '%s\n' 'Both official Blender sources failed to supply the pinned archive; no renderer substitution.' >&2
    exit 1
  fi
  tar -xJf "$CAR_BLENDER_ARCHIVE" -C "$CAR_BLENDER_TEMP"
  test -x "$CAR_BLENDER_TEMP/blender-4.3.2-linux-x64/blender"
  mkdir -p "$(dirname "$CAR_BLENDER_DIR")"
  # A prior partial cache without an executable cannot be used. Replace only
  # this exact version directory after the fresh archive has been verified.
  if [[ -e "$CAR_BLENDER_DIR" ]]; then
    rm -rf -- "$CAR_BLENDER_DIR"
  fi
  mv "$CAR_BLENDER_TEMP/blender-4.3.2-linux-x64" "$CAR_BLENDER_DIR"
  printf 'CAR_BLENDER_SETUP verified_archive_sha256=%s\n' "$CAR_BLENDER_SHA"
fi

"$CAR_BLENDER_DIR/blender" --version
printf '%s\n' "$CAR_BLENDER_DIR" >> "${GITHUB_PATH:?GitHub PATH output is required}"
