#!/bin/bash
# wait for the board to settle, then run the original-firmware health check
cd "$(dirname "$0")/.."   # repo root
python3 firmware/route_a.py status
for i in $(seq 1 60); do st=$(docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select device_status from device where id='C47D0549D1C3DCA2';"); [ "$st" = "available" ] && break; sleep 3; done; sleep 3
ICEFARM_SERIAL=C47D0549D1C3DCA2 REPEATS=1 timeout 300 .venv312/bin/python legacy/pulse_run.py build/fwtest/recovered.json 2>&1 | grep -E "PASS|FAIL|passed|Exception"
