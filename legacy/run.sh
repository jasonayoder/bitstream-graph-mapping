#!/usr/bin/env bash
# Runs the iCE40UP5K tile-replication experiment end to end.
# Needs: yosys, arachne-pnr, icepack/iceunpack, icebox_* tools (Project IceStorm)
# with icebox.py in /usr/local/bin (edit ICEBOX_DIR in experiment.py otherwise).
set -euo pipefail
cd "$(dirname "$0")"
for t in yosys arachne-pnr icepack iceunpack icebox_explain icebox_vlog icebox_colbuf; do
  command -v "$t" >/dev/null || { echo "missing tool: $t" >&2; exit 1; }
done
mkdir -p build
python3 experiment.py
echo "Report: $(pwd)/REPORT.md"
