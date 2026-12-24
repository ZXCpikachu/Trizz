#!/usr/bin/env bash
# Build portable x86-64 folders from a Linux host. Run in a clean checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
base="$PWD/build/portable"
mkdir -p "$base" dist
export UV_CACHE_DIR="$PWD/build/uv-cache"
export ZIG_GLOBAL_CACHE_DIR="$PWD/build/zig-global" ZIG_LOCAL_CACHE_DIR="$PWD/build/zig-local"
uv python install 3.12.13 --no-bin --install-dir "$base/python"
curl -fLsS https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip -o "$base/python-win.zip"
curl -fLsS https://archive.ubuntu.com/ubuntu/pool/universe/x/xcb-util-cursor/libxcb-cursor0_0.1.6-1_amd64.deb -o "$base/cursor.deb"
(cd "$base" && sha256sum -c ../../packaging/downloads.sha256)
dpkg-deb -x "$base/cursor.deb" "$base/cursor-files"
uv pip install --target "$base/compiler" ziglang==0.13.0
deps=(--python-version 3.12 --only-binary :all: openpyxl==3.1.5 defusedxml==0.7.1
      sqlalchemy==2.0.59 alembic==1.20.1 pymorphy3==2.0.6 rapidfuzz==3.14.7
      pydantic==2.14.4 certifi==2026.11.20)
uv pip install --target "$base/site-win" --python-platform windows PySide6-Essentials==6.8.3 "${deps[@]}"
uv pip install --target "$base/site-linux" PySide6-Essentials==6.12.1 "${deps[@]}"
gcc -O2 -s packaging/launcher.c -o "$base/TRIZ-DSS"
"$base/compiler/ziglang/zig" cc -target x86_64-windows-gnu -municode -Wl,--subsystem,windows \
    -Os -s packaging/launcher.c -o "$base/TRIZ-DSS.exe"
python3 packaging/build.py
cd dist
tar --owner=0 --group=0 -cf - TRIZ-DSS-Linux-x64 | gzip -2 >TRIZ-DSS-Linux-x64.tar.gz
zip -q -3 -r TRIZ-DSS-Windows-x64.zip TRIZ-DSS-Windows-x64
gzip -t TRIZ-DSS-Linux-x64.tar.gz
unzip -tq TRIZ-DSS-Windows-x64.zip
sha256sum TRIZ-DSS-Windows-x64.zip TRIZ-DSS-Linux-x64.tar.gz >SHA256SUMS
