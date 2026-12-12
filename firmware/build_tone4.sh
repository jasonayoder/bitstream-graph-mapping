#!/bin/bash
# Build the tone4 firmware (tone3 + TX_SAFE USB fix, journal 28) in a throwaway container from the existing builder
# image (no image rebuild, make -j2). Outputs: firmware/out/tone4_{t0,t1,t0d,t1d} (the fix; tone4_t1d is deployed as tone4.uf2) and the
# hang-study variants tone4_{x3,b,r}_t1d (journal 28).
#   firmware/build_tone4.sh [outdir]      (default: firmware/out)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUTD=${1:-$HERE/out}
IMG=${IMG:-bmc-pico-fw-builder}
python3 "$HERE/tone4_fw/gen_interlock_h.py" >/dev/null
TMP=$(mktemp -d)
docker run --rm -v "$HERE/tone4_fw":/src:ro -v "$TMP":/o "$IMG" bash -c '
  set -e; cp -r /src /usr/local/firmware/tone4_fw; cd /usr/local/firmware/tone4_fw; mkdir build; cd build
  cmake -DPICO_BOARD=pico2_ice .. > /o/cmake.log 2>&1
  make -j2 > /o/make.log 2>&1 || { tail -40 /o/make.log; exit 1; }
  cp tone4_*.uf2 tone4_*.elf /o/'
grep -iE "warning|error" "$TMP/make.log" | grep -i "tone4_fw" || true
mkdir -p "$OUTD"; cp "$TMP"/tone4_*.uf2 "$TMP"/tone4_*.elf "$OUTD"/
rm -rf "$TMP"
ls -l "$OUTD"/tone4_*; sha256sum "$OUTD"/tone4_*.uf2
