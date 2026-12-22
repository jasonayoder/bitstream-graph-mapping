#!/usr/bin/env bash
# Build the bitstream of the CTRNN top for one compiled network (folder written by tools/build_net.py).
#   tools/build_bitstream.sh DIR       -> DIR/ctrnn.asc, DIR/ctrnn.bin, DIR/use.txt (resources and clock estimate)
# The DSP block is instantiated in the source, so synthesis runs without -dsp (it would rewrite the block).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dir="$(cd "$1" && pwd)"
nextpnr="${NEXTPNR:-$here/build/tools/nextpnr-ice40}"
cd "$dir"
yosys -q -l yosys.log -p "read_verilog -I$dir $here/rtl/core/ctrnn_core.v $here/rtl/core/ctrnn_top.v; synth_ice40 -top ctrnn_top -json ctrnn.json" >/dev/null
"$nextpnr" --up5k --package sg48 --json ctrnn.json --pcf "$here/rtl/probes/probes.pcf" --asc ctrnn.asc \
    --freq 48 --timing-allow-fail --seed 1 -q -l nextpnr.log
icepack ctrnn.asc ctrnn.bin
{ grep -E "ICESTORM_(LC|RAM|DSP):" nextpnr.log | sed 's/^Info: *//' | tr -s ' \t' ' ' | sort -u
  grep -E "Max frequency for clock" nextpnr.log | tail -1 | sed 's/^Info: *//'
  echo "bitstream bytes: $(stat -c %s ctrnn.bin)"; } > use.txt
cat use.txt
