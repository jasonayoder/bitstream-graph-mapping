#!/bin/bash
# Build named pulse_count_v2 variants (e.g. s3f = s3e + TX_SAFE USB fix, journal 28) in a throwaway container from the
# existing builder image (no image rebuild; unlike build.sh). Copies main.cpp + CMakeLists.txt over the image's
# pulse_count_v2 tree, as repro_variant.sh does.
#   firmware/build_pulse_count_v2.sh <outdir> <variant>...
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUTD=${1:?outdir}; shift
IMG=${IMG:-bmc-pico-fw-builder}
mkdir -p "$OUTD"
for V in "$@"; do
  docker run --rm -e V=$V -v "$HERE/pulse_count_v2":/src:ro -v "$OUTD":/o "$IMG" bash -c '
    set -e; cd /usr/local/firmware/pulse_count_v2 && cp /src/main.cpp /src/CMakeLists.txt . && rm -rf build && mkdir build && cd build &&
    cmake -DPICO_BOARD=pico2_ice .. > /o/cmake_$V.log 2>&1 &&
    make -j2 pulse_count_v2_$V > /o/make_$V.log 2>&1 || { tail -30 /o/make_$V.log; exit 1; }
    cp pulse_count_v2_$V.uf2 pulse_count_v2_$V.elf /o/'
  grep -iE "warning|error" "$OUTD/make_$V.log" | grep -i "pulse_count_v2/main" || true
  sha256sum "$OUTD/pulse_count_v2_$V.uf2"
done
