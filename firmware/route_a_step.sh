#!/bin/bash
# Saved from the 2026-11-26 session. One route-A step: refuse unless the worker has the original file,
# wait for ReadyState, run the variant, re-check the file, wait, then run the original-firmware health check.
# usage: step.sh <variant> <manifest> <repeats>
cd "$(dirname "$0")/.."   # repo root
S=C47D0549D1C3DCA2
wait_ready() {
  # authoritative: the board's row in the iCEFARM database must say "available" (and stay so for 3 s)
  for i in $(seq 1 60); do
    st=$(docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select device_status from device where id='$S';")
    if [ "$st" = "available" ]; then sleep 3
      st=$(docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select device_status from device where id='$S';")
      [ "$st" = "available" ] && return 0
    fi
    sleep 3
  done
  echo "BOARD NOT READY: $st"; return 1
}
python3 firmware/route_a.py status | grep -q "ORIGINAL" || { echo "ABORT: container file not original"; exit 1; }
wait_ready || exit 1
echo "== $1 on $2"
ICEFARM_SERIAL=$S REPEATS=$3 python3 firmware/route_a.py run $1 -- $2 2>&1 | grep -E "PASS|FAIL|passed|restored|installing|Error|Exception|stopped"
python3 firmware/route_a.py status | grep -q "ORIGINAL" || { echo "ALERT: container file not original after run"; exit 1; }
wait_ready || exit 1
echo "== health check"
ICEFARM_SERIAL=$S REPEATS=1 .venv312/bin/python legacy/pulse_run.py build/fwtest/recovered.json 2>&1 | grep -E "PASS|FAIL|passed|Exception"
