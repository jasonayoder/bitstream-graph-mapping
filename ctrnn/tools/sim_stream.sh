#!/usr/bin/env bash
# Build and run the CXXRTL stream simulation of one probe design with the yosys iCE40 cell models.
#   tools/sim_stream.sh probe_mac16 BITS      (BITS: one input bit per cycle)
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
name="$1"; bits="$2"
out="$here/build/sim/$name"
dat="$(yosys-config --datdir)"
mkdir -p "$out" "$here/build/probes"
[ -f "$here/build/probes/ebr_init.vh" ] || "$here/tools/probe_flow.sh" probe_ebr_rom >/dev/null
if [ ! -x "$out/tb" ] || [ "$here/rtl/probes/$name.v" -nt "$out/tb" ] || [ "$here/sim/stream_tb.cc" -nt "$out/tb" ]; then
    yosys -q -p "read_verilog -I$here/build/probes $here/rtl/probes/$name.v; read_verilog $dat/ice40/cells_sim.v; hierarchy -top $name; proc; flatten; write_cxxrtl $out/model.cc" > "$out/yosys.log" 2>&1
    cls="p_$(echo "$name" | sed 's/_/__/g')"
    g++ -O1 -std=c++14 -w -I"$dat/include" -DTOP="$cls" -include "$out/model.cc" -o "$out/tb" "$here/sim/stream_tb.cc"
fi
"$out/tb" "$bits"
