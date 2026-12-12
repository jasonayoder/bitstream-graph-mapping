#!/bin/bash
# Reproducibility check of a firmware build (rule in docs/guide/operations.md: before a board sees new firmware).
# Builds firmware/<family> twice from scratch in throwaway containers and compares every .uf2 byte for byte; with a
# second argument, also compares that variant with an already tested/deployed .uf2 (where only the embedded build date
# may differ). Catches a corrupted or non-reproducible build before it is flashed.
#   firmware/repro_check.sh timed-analog-measurement [timed_analog_measurement_t1d=path/to/tested.uf2]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
FAM=${1:?family folder, e.g. timed-analog-measurement}
W=$(mktemp -d)
"$HERE/$FAM/build.sh" "$W/a" >/dev/null && "$HERE/$FAM/build.sh" "$W/b" >/dev/null
ok=1
for f in "$W"/a/*.uf2; do
  n=$(basename "$f")
  if cmp -s "$f" "$W/b/$n"; then echo "same      $n (two clean builds)"; else echo "DIFFERENT $n"; ok=0; fi
done
if [ $# -ge 2 ]; then
  v=${2%%=*}; ref=${2#*=}
  d=$(cmp -l "$W/a/$v.uf2" "$ref" 2>/dev/null | wc -l)
  echo "$v vs $ref: $d bytes differ (build date only: a few bytes)"
fi
rm -rf "$W"
[ $ok = 1 ] && echo "REPRODUCIBLE" || { echo "NOT REPRODUCIBLE"; exit 1; }
