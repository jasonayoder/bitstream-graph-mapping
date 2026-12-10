#!/usr/bin/env bash
# Tool probe flow (plan T0.2): yosys -> nextpnr-ice40 and arachne-pnr -> icepack -> icetime, for one probe design.
#   tools/probe_flow.sh probe_mac16
# Outputs go to ctrnn/build/probes/<name>/ (not in git).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
name="$1"
out="$here/build/probes/$name"
nextpnr="${NEXTPNR:-$here/build/tools/nextpnr-ice40}"
mkdir -p "$out"
python3 - "$here/build/probes/ebr_init.vh" <<'PY'
import sys
words = [((a * 0x9E37) ^ 0x5A5A) & 0xFFFF for a in range(256)]
with open(sys.argv[1], "w") as f:
    for r in range(16):
        row = "".join("%04x" % words[r * 16 + i] for i in reversed(range(16)))
        f.write("        .INIT_%X(256'h%s)%s\n" % (r, row, "," if r < 15 else ""))
PY
yosys -q -l "$out/yosys.log" -p "read_verilog -I$here/build/probes $here/rtl/probes/$name.v; synth_ice40 -top $name -dsp -json $out/$name.json -blif $out/$name.blif; stat" >/dev/null
awk '/Number of cells:/{on=1} on && /^ +(SB_|Number of cells)/{gsub(/^ +/,""); print}' "$out/yosys.log" > "$out/cells.txt"
"$nextpnr" --up5k --package sg48 --json "$out/$name.json" --pcf "$here/rtl/probes/probes.pcf" --asc "$out/nextpnr.asc" \
    --freq 48 --seed 1 --report "$out/nextpnr_report.json" -q -l "$out/nextpnr.log" || echo "nextpnr FAILED" >&2
arachne-pnr -q -d 5k -P sg48 -p "$here/rtl/probes/probes.pcf" -o "$out/arachne.asc" "$out/$name.blif" 2> "$out/arachne.log" \
    || echo "arachne-pnr FAILED" >&2
for pnr in nextpnr arachne; do
    [ -s "$out/$pnr.asc" ] || continue
    icepack "$out/$pnr.asc" "$out/$pnr.bin"
    icetime -d up5k -P sg48 -p "$here/rtl/probes/probes.pcf" -t "$out/$pnr.asc" > "$out/$pnr.icetime.txt" 2>&1 || true
    printf "%s %s: %s bytes; icetime: %s\n" "$name" "$pnr" "$(stat -c %s "$out/$pnr.bin")" \
        "$(grep -E "Total path delay" "$out/$pnr.icetime.txt" | tail -1 | sed 's/^ *//')"
done
