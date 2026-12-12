#!/bin/bash
# Build the stream3 firmware (stream2 + TX_SAFE USB fix, journal 28) (t0 disarmed, t1 armed) in a throwaway container from the existing builder
# image (no image rebuild, make -j2). Outputs: firmware/out/stream3_t0.{uf2,elf}, stream3_t1.{uf2,elf}.
#   firmware/build_stream3.sh [outdir]      (default: firmware/out)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUTD=${1:-$HERE/out}
IMG=${IMG:-bmc-pico-fw-builder}
python3 "$HERE/stream3_fw/gen_interlock_h.py" >/dev/null
TMP=$(mktemp -d)
docker run --rm -v "$HERE/stream3_fw":/src:ro -v "$TMP":/o "$IMG" bash -c '
  set -e; cp -r /src /usr/local/firmware/stream3_fw; cd /usr/local/firmware/stream3_fw; mkdir build; cd build
  cmake -DPICO_BOARD=pico2_ice .. > /o/cmake.log 2>&1
  make -j2 > /o/make.log 2>&1 || { tail -40 /o/make.log; exit 1; }
  cp stream3_t0.uf2 stream3_t0.elf stream3_t1.uf2 stream3_t1.elf stream3_t0d.uf2 stream3_t0d.elf stream3_t1d.uf2 stream3_t1d.elf /o/'
grep -iE "warning|error" "$TMP/make.log" | grep -i "stream3_fw" || true
mkdir -p "$OUTD"; cp "$TMP"/stream3_t*.uf2 "$TMP"/stream3_t*.elf "$OUTD"/
rm -rf "$TMP"
ls -l "$OUTD"/stream3_t*; sha256sum "$OUTD"/stream3_t*.uf2
