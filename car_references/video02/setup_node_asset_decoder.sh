#!/usr/bin/env bash
# Reproduce the already verified PNG/GLB containers without changing an asset.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "$(uname -m)" = x86_64
test -n "${RUNNER_TEMP:-}"
test -n "${GITHUB_PATH:-}"
car_node_root="$RUNNER_TEMP/car-refs-node-24.24.0"
mkdir -p "$car_node_root/bin"
car_node_archive="$car_node_root/node-v24.24.0-linux-x64.tar.xz"
car_node_archive_hash=e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17
car_node_binary_hash=33a44002e9325102d5c6b62ded489d780fa5de598991538bc3c83187718ce48f
if ! test -f "$car_node_root/bin/node" || ! printf '%s  %s\n' "$car_node_binary_hash" "$car_node_root/bin/node" | sha256sum --check --status; then
  curl --fail --location --retry 3 --connect-timeout 15 \
    https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz \
    --output "$car_node_archive"
  printf '%s  %s\n' "$car_node_archive_hash" "$car_node_archive" | sha256sum --check
  tar -xJf "$car_node_archive" --strip-components=2 --directory "$car_node_root/bin" node-v24.24.0-linux-x64/bin/node
  printf '%s  %s\n' "$car_node_binary_hash" "$car_node_root/bin/node" | sha256sum --check
fi
test "$("$car_node_root/bin/node" -p 'process.versions.node')" = 24.24.0
test "$("$car_node_root/bin/node" -p 'process.versions.zlib')" = 1.4-02826db
printf '%s\n' "$car_node_root/bin" >> "$GITHUB_PATH"
"$car_node_root/bin/node" -p 'JSON.stringify({node:process.versions.node,zlib:process.versions.zlib})'
