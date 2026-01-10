#!/bin/bash
set -e

# Build the source distribution
uv build --sdist

# Build the wheels for all supported platforms
for zip in \
    "bun-darwin-aarch64.zip" \
    "bun-darwin-x64.zip" \
    "bun-linux-aarch64.zip" \
    "bun-linux-x64.zip" \
    "bun-linux-aarch64-musl.zip" \
    "bun-linux-x64-musl.zip" \
    "bun-windows-x64.zip"
do
    echo "Building wheel for $zip..."
    BUN_ARCHIVE_TARGET=$zip uv build --wheel
done

echo "Build complete! Artifacts in dist/"
