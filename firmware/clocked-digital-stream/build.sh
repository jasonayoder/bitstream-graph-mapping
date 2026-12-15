#!/bin/bash
# Build this firmware in a throwaway container from the builder image (bmc-pico-fw-builder, made by firmware/build.sh
# from firmware/Dockerfile: the same compiler and SDK as iCEFARM's own firmware). Nothing is written into the image.
#   firmware/<family>/build.sh [outdir]        (default: firmware/out/<family>/; prints the sha256 of every .uf2)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=$(basename "$HERE")
PATTERN='clocked_digital_stream_*'        # the CMake targets to collect (see CMakeLists.txt)
OUTD=${1:-$HERE/../out/$NAME}
IMG=${IMG:-bmc-pico-fw-builder}
if [ -f "$HERE/gen_interlock_h.py" ]; then python3 "$HERE/gen_interlock_h.py" >/dev/null; fi   # interlock.h from src/bgm/data
if [ -f "$HERE/gen_bram_layout_h.py" ]; then python3 "$HERE/gen_bram_layout_h.py" >/dev/null; fi   # bram_layout.h from src/bgm/data
TMP=$(mktemp -d)
docker run --rm -e NAME="$NAME" -e PATTERN="$PATTERN" -v "$HERE":/src:ro -v "$TMP":/o "$IMG" bash -c '
  set -e; rm -rf /usr/local/firmware/$NAME; cp -r /src /usr/local/firmware/$NAME; cd /usr/local/firmware/$NAME
  rm -rf build; mkdir build; cd build
  cmake -DPICO_BOARD=pico2_ice .. > /o/cmake.log 2>&1
  make -j2 > /o/make.log 2>&1 || { tail -40 /o/make.log; exit 1; }
  cp $PATTERN.uf2 $PATTERN.elf /o/'
grep -iE "warning|error" "$TMP/make.log" | grep -i "/$NAME/" || true
mkdir -p "$OUTD"; cp "$TMP"/*.uf2 "$TMP"/*.elf "$OUTD"/
rm -rf "$TMP"
sha256sum "$OUTD"/*.uf2
