#!/bin/bash
# health_check.sh for any board: firmware/health_check_serial.sh <SERIAL or board letter of lab/<lab>/boards.yaml>
# wait for the board to be available, then run the original-firmware ring16 check on it
cd "$(dirname "$0")/.."   # repo root
S=${1:?serial}
[ ${#S} -le 2 ] && S=$(.venv312/bin/python -c "from bgm.config.lab import resolve_serial; print(resolve_serial('$S'))")
python3 firmware/route_a.py status
for i in $(seq 1 60); do st=$(docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select device_status from device where id='$S';"); [ "$st" = "available" ] && break; sleep 3; done; sleep 3
ICEFARM_SERIAL=$S REPEATS=1 timeout 300 .venv312/bin/python legacy/pulse_run.py build/fwtest/recovered.json 2>&1 | grep -E "PASS|FAIL|passed|Exception"
