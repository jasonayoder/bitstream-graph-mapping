#!/usr/bin/env bash
# Build the reference runner from Beer's unchanged CTRNN class: exact sigmoid and his table-based FAST_SIGMOID.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
src="$here/refs/beer/EvolutionaryAgents"
out="$here/build/ref"
[ -f "$src/CTRNN.cpp" ] || "$here/tools/fetch_refs.sh"
mkdir -p "$out"
flags="-O2 -std=c++11 -ffp-contract=off -w -I$src"
g++ $flags -o "$out/beer_run" "$here/ref/beer_run.cpp" "$src/CTRNN.cpp" "$src/random.cpp"
g++ $flags -DFAST_SIGMOID -o "$out/beer_run_fast" "$here/ref/beer_run.cpp" "$src/CTRNN.cpp" "$src/random.cpp"
echo "built $out/beer_run and $out/beer_run_fast"
