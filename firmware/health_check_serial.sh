#!/bin/bash
# health_check.sh for any board: firmware/health_check_serial.sh <SERIAL>
# wait for the board to be available, then run the original-firmware ring16 check on it
cd ~/Desktop/bitstream-mapping-claude
S=${1:?serial}
python3 firmware/route_a.py status
for i in $(seq 1 60); do st=$(docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select device_status from device where id='$S';"); [ "$st" = "available" ] && break; sleep 3; done; sleep 3
ICEFARM_SERIAL=$S REPEATS=1 timeout 300 .venv312/bin/python pulse_run.py build/fwtest/recovered.json 2>&1 | grep -E "PASS|FAIL|passed|Exception"
