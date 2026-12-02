#!/bin/bash
# Stress/reproducibility test: the full heavy build (original firmware incl. the pioasm/picotool host
# tools, then all v2 variants) at make -j8, N times, each in a throwaway container. Reports compiler
# crashes ("internal compiler error") and compares every .uf2 with firmware/out/.
# Nothing is written to firmware/out/ or to the builder image. Needs network (cmake fetches picotool).
# usage: firmware/stress_build.sh [runs=4] [image=bmc-pico-fw-builder]
# (2026-11-27: 4/4 runs clean, 31/31 identical; written after two gcc segfaults, see FIRMWARE_TEST_PLAN.md)
set -u
RUNS=${1:-4}; IMG=${2:-bmc-pico-fw-builder}; WORK=${WORK:-/tmp/repro}
SRC=$(cd "$(dirname "$0")" && pwd)
OUT=$SRC/out
for i in $(seq 1 $RUNS); do
  D=$WORK/s2_$i; mkdir -p $D; t0=$SECONDS
  docker run --rm -v $SRC/pulse_count_v2:/src:ro -v $D:/o $IMG bash -c '
    cd /usr/local/firmware/pulse_count_orig && rm -rf build && mkdir build && cd build &&
    { cmake -DPICO_BOARD=pico2_ice .. && make -j8; } > /o/orig.log 2>&1; echo "orig exit $?" > /o/status
    cp /usr/local/firmware/pulse_count_orig/build/bitstream_over_usb.uf2 /o/ 2>/dev/null
    cd /usr/local/firmware/pulse_count_v2 && cp /src/main.cpp /src/CMakeLists.txt . && rm -rf build && mkdir build && cd build &&
    { cmake -DPICO_BOARD=pico2_ice .. && make -j8; } > /o/v2.log 2>&1; echo "v2 exit $?" >> /o/status
    cp /usr/local/firmware/pulse_count_v2/build/*.uf2 /o/ 2>/dev/null'
  ice=$(cat $D/orig.log $D/v2.log | grep -c "internal compiler error")
  same=0; diff=0; missing=0
  for f in $OUT/*.uf2; do n=$(basename $f); [ $n = deployed_pulse_count.uf2 ] && continue
    if [ -f $D/$n ]; then cmp -s $f $D/$n && same=$((same+1)) || { diff=$((diff+1)); echo "  DIFF $n"; }; else missing=$((missing+1)); echo "  MISSING $n"; fi; done
  echo "run $i ($((SECONDS-t0)) s): $(tr '\n' ' ' < $D/status) ICEs=$ice identical=$same differ=$diff missing=$missing"
  grep -h -B1 "internal compiler error" $D/orig.log $D/v2.log | cut -c1-160 | sed 's/^/  /'
done
