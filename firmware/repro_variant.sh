#!/bin/bash
# Rebuild ONE firmware variant from scratch N times in throwaway containers and compare each result
# with the tested file in firmware/out/. Catches a corrupted (non-reproducible) build before flashing.
# Nothing is written to firmware/out/ or to the builder image. Outputs go to $WORK (default /tmp/repro).
# usage: firmware/repro_variant.sh <variant, e.g. s3e> [runs=3] [image=bmc-pico-fw-builder]
# (2026-11-27: s3e 3/3 byte-identical; see FIRMWARE_TEST_PLAN.md)
set -u
V=${1:?variant}; RUNS=${2:-3}; IMG=${3:-bmc-pico-fw-builder}; WORK=${WORK:-/tmp/repro}
SRC=$(cd "$(dirname "$0")" && pwd)/pulse_count_v2
OUT=$(cd "$(dirname "$0")" && pwd)/out
for i in $(seq 1 $RUNS); do
  mkdir -p $WORK/s1_$i
  docker run --rm -e V=$V -v $SRC:/src:ro -v $WORK/s1_$i:/o $IMG bash -c '
    cd /usr/local/firmware/pulse_count_v2 && cp /src/main.cpp /src/CMakeLists.txt . && cd build &&
    cmake -DPICO_BOARD=pico2_ice .. >/dev/null &&
    n=$(find CMakeFiles/pulse_count_v2_$V.dir -name "*.o" | wc -l); find CMakeFiles/pulse_count_v2_$V.dir -name "*.o" -delete; rm -f pulse_count_v2_$V.*; echo "deleted $n object files" &&
    make -j2 pulse_count_v2_$V > /o/make.log 2>&1; echo "make exit $?" ;
    cp pulse_count_v2_$V.uf2 pulse_count_v2_$V.elf /o/ 2>/dev/null'
  f=$WORK/s1_$i/pulse_count_v2_$V.uf2; if [ -f $f ]; then echo "build $i: $(cmp -l $f $OUT/pulse_count_v2_$V.uf2 | wc -l) bytes differ from tested $V; ICEs: $(grep -c "internal compiler error" $WORK/s1_$i/make.log)"; else echo "build $i: NO OUTPUT; ICEs: $(grep -c "internal compiler error" $WORK/s1_$i/make.log)"; fi
done
