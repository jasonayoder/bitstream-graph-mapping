#!/bin/bash
# Build the stream2 firmware (bgm M7: multi-output + temperature) (t0 disarmed, t1 armed) in a throwaway container from the existing builder
# image (no image rebuild, make -j2). Outputs: firmware/out/stream2_t0.{uf2,elf}, stream2_t1.{uf2,elf}.
#   firmware/build_stream2.sh [outdir]      (default: firmware/out)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUTD=${1:-$HERE/out}
IMG=${IMG:-bmc-pico-fw-builder}
python3 "$HERE/stream2_fw/gen_interlock_h.py" >/dev/null
TMP=$(mktemp -d)
docker run --rm -v "$HERE/stream2_fw":/src:ro -v "$TMP":/o "$IMG" bash -c '
  set -e; cp -r /src /usr/local/firmware/stream2_fw; cd /usr/local/firmware/stream2_fw; mkdir build; cd build
  cmake -DPICO_BOARD=pico2_ice .. > /o/cmake.log 2>&1
  make -j2 > /o/make.log 2>&1 || { tail -40 /o/make.log; exit 1; }
  cp stream2_t0.uf2 stream2_t0.elf stream2_t1.uf2 stream2_t1.elf stream2_t0d.uf2 stream2_t0d.elf stream2_t1d.uf2 stream2_t1d.elf /o/'
grep -iE "warning|error" "$TMP/make.log" | grep -i "stream2_fw" || true
mkdir -p "$OUTD"; cp "$TMP"/stream2_t*.uf2 "$TMP"/stream2_t*.elf "$OUTD"/
rm -rf "$TMP"
ls -l "$OUTD"/stream2_t*
