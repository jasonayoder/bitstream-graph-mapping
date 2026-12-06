#!/bin/bash
# Build the tone2 firmware (tonesrc=none + ADC1 variance) (t0 disarmed, t1 armed) in a throwaway container from the existing builder
# image (no image rebuild, make -j2). Outputs: firmware/out/tone2_t0.{uf2,elf}, tone2_t1.{uf2,elf}.
#   firmware/build_tone2.sh [outdir]      (default: firmware/out)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUTD=${1:-$HERE/out}
IMG=${IMG:-bmc-pico-fw-builder}
python3 "$HERE/tone2_fw/gen_interlock_h.py" >/dev/null
TMP=$(mktemp -d)
docker run --rm -v "$HERE/tone2_fw":/src:ro -v "$TMP":/o "$IMG" bash -c '
  set -e; cp -r /src /usr/local/firmware/tone2_fw; cd /usr/local/firmware/tone2_fw; mkdir build; cd build
  cmake -DPICO_BOARD=pico2_ice .. > /o/cmake.log 2>&1
  make -j2 > /o/make.log 2>&1 || { tail -40 /o/make.log; exit 1; }
  cp tone2_t0.uf2 tone2_t0.elf tone2_t1.uf2 tone2_t1.elf tone2_t0d.uf2 tone2_t0d.elf tone2_t1d.uf2 tone2_t1d.elf /o/'
grep -iE "warning|error" "$TMP/make.log" | grep -i "tone2_fw" || true
mkdir -p "$OUTD"; cp "$TMP"/tone2_t*.uf2 "$TMP"/tone2_t*.elf "$OUTD"/
rm -rf "$TMP"
ls -l "$OUTD"/tone2_t*
