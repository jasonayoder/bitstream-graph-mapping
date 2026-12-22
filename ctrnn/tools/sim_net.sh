#!/usr/bin/env bash
# Simulate the CTRNN top (core + serial read-out) for one compiled network, driven like the stream firmware.
#   tools/sim_net.sh DIR CYCLES|BITS   DIR = output folder of tools/build_net.py; a number means that many cycles
#   with the input at 0, a longer 0/1 string is the input bit per cycle. Prints dout and sync, one char per cycle.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dir="$(cd "$1" && pwd)"; cycles="$2"
dat="$(yosys-config --datdir)"
cd "$dir"   # the hex files are read relative to the working directory
if [ ! -x tb ] || [ -n "$(find "$here/rtl/core" "$here/sim/stream_tb.cc" p.hex s.hex t.hex d.hex params.vh -newer tb 2>/dev/null)" ]; then
    yosys -q -p "read_verilog -I$dir $here/rtl/core/ctrnn_core.v $here/rtl/core/ctrnn_top.v; read_verilog $dat/ice40/cells_sim.v; hierarchy -top ctrnn_top; proc; flatten; write_cxxrtl model.cc" > yosys_sim.log 2>&1
    g++ -O1 -std=c++14 -w -I"$dat/include" -DTOP=p_ctrnn__top -include model.cc -o tb "$here/sim/stream_tb.cc"
fi
case "$cycles" in
    @*) ./tb "$cycles" ;;                                   # @FILE: input bits from a file (absolute path)
    *)  if [ "${#cycles}" -le 7 ]; then ./tb "$(printf '0%.0s' $(seq 1 "$cycles"))"; else ./tb "$cycles"; fi ;;
esac
