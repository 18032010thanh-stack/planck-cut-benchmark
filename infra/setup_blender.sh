#!/usr/bin/env bash
set -euo pipefail
BLENDER_DIR="$HOME/.cache/dreamhouse/blender-4.3.2-linux-x64"
BLENDER_SHA=4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6
if [[ ! -x "$BLENDER_DIR/blender" ]]; then
  mkdir -p "$(dirname "$BLENDER_DIR")"
  curl --fail --location --retry 3 'https://download.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz' --output /tmp/blender-4.3.2-linux-x64.tar.xz
  printf '%s  %s\n' "$BLENDER_SHA" /tmp/blender-4.3.2-linux-x64.tar.xz | sha256sum --check
  tar -xJf /tmp/blender-4.3.2-linux-x64.tar.xz -C "$(dirname "$BLENDER_DIR")"
fi
"$BLENDER_DIR/blender" --version
printf '%s\n' "$BLENDER_DIR" >> "$GITHUB_PATH"
