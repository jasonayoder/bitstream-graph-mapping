#!/bin/bash
# Pre/post check for every hardware step while the host RAM fault is unresolved (docs/history/19).
# Exit 0 = OK to continue; 1 = STOP (new segfault since the reference time, or too little free memory).
#   tools/hw_guard.sh [since="2026-12-02 01:30"] [min_available_mb=16000]
SINCE=${1:-2026-12-02 01:30}
MIN=${2:-16000}
n=$(journalctl -k --since "$SINCE" 2>/dev/null | grep -c segfault)
avail=$(free -m | awk '/^Mem:/{print $7}')
used=$(free -m | awk '/^Mem:/{print $3}')
echo "hw_guard: segfaults since '$SINCE': $n; memory used ${used} MB, available ${avail} MB (min $MIN)"
[ "$n" -eq 0 ] || { echo "hw_guard: STOP (new segfaults)"; exit 1; }
[ "$avail" -ge "$MIN" ] || { echo "hw_guard: STOP (low memory)"; exit 1; }
echo "hw_guard: OK"
