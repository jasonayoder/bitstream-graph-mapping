#!/usr/bin/env bash
# Build the BRAM loader (bram_loader.v) for the pico2-ice, or its stream simulation (WORKLOG item 15, M3).
#   timing/bram/loader/build.sh bitstream   -> build/loader/bram_loader.bin (yosys -> nextpnr -> icepack) + reports
#   timing/bram/loader/build.sh sim BITS    -> dout per cycle from the CXXRTL twin of the stream firmware
# Timing target 12 MHz: the stream clocks the loader at <= 1 MHz (it reaches about 43 MHz). Place and route only with nextpnr (arachne-pnr bitstreams fail the firmware's header check; ctrnn note 04); the
# nextpnr binary is the rebuilt one of the ctrnn work (ctrnn/build/tools/nextpnr-ice40) unless NEXTPNR is set.
# Outputs go to build/loader/ (not in git). The bitstream must still pass bgm's safety checks before it may reach a
# board (timing/bram/loader/loader_trial.py does that).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
out="$root/build/loader"
mkdir -p "$out"
case "${1:-}" in
  bitstream)
    nextpnr="${NEXTPNR:-$root/ctrnn/build/tools/nextpnr-ice40}"
    yosys -q -l "$out/yosys.log" -p "read_verilog $here/bram_loader.v; synth_ice40 -top bram_loader -json $out/bram_loader.json; stat" >/dev/null
    "$nextpnr" --up5k --package sg48 --json "$out/bram_loader.json" --pcf "$here/loader.pcf" --asc "$out/bram_loader.asc" \
        --freq 12 --seed 1 --report "$out/nextpnr_report.json" -q -l "$out/nextpnr.log"
    icepack "$out/bram_loader.asc" "$out/bram_loader.bin"
    icetime -d up5k -P sg48 -p "$here/loader.pcf" -t "$out/bram_loader.asc" > "$out/icetime.txt" 2>&1 || true
    grep -E "SB_RAM40_4K|SB_LUT4|SB_DFF" "$out/yosys.log" | tail -6
    grep -E "Total path delay" "$out/icetime.txt" | tail -1
    echo "$out/bram_loader.bin $(stat -c %s "$out/bram_loader.bin") bytes"
    ;;
  sim)
    dat="$(yosys-config --datdir)"
    if [ ! -x "$out/tb" ] || [ "$here/bram_loader.v" -nt "$out/tb" ] || [ "$here/stream_tb.cc" -nt "$out/tb" ]; then
      # a 4-block instance keeps the simulation model small (the protocol does not depend on the number of blocks)
      printf 'module loader_sim(input clk, input din, output dout); bram_loader #(.NB(4)) u(.clk(clk), .din(din), .dout(dout)); endmodule\n' > "$out/loader_sim.v"
      yosys -q -p "read_verilog $here/bram_loader.v $out/loader_sim.v; read_verilog $dat/ice40/cells_sim.v; hierarchy -top loader_sim; proc; flatten; write_cxxrtl $out/model.cc" > "$out/sim_yosys.log" 2>&1
      g++ -O1 -std=c++14 -w -I"$dat/include" -DTOP=p_loader__sim -include "$out/model.cc" -o "$out/tb" "$here/stream_tb.cc"
    fi
    "$out/tb" "$2"
    ;;
  *) echo "usage: $0 bitstream | sim BITS" >&2; exit 2 ;;
esac
