#!/bin/bash
# Board health check for any board: tools/hardware_checks/health_check_serial.sh <board letter of lab/<lab>/boards.yaml, or serial>
# Thin wrapper kept for the many scripts and docs that call it: prints the firmware status of the worker, then runs
# tools/hardware_checks/health_check.py (a 1.5 MHz ring oscillator through iCEFARM's pulsecount state; it waits for the
# board to become available). Output ends with "N/M evaluations passed their band".
cd "$(dirname "$0")/../.."   # repo root
B=${1:?usage: tools/hardware_checks/health_check_serial.sh <board letter or serial>}
# Python: $PYTHON if set, else the activated virtual environment, else the repository's .venv or .venv312, else python3
PY=${PYTHON:-python3}
if [ -z "${PYTHON:-}" ] && [ -z "${VIRTUAL_ENV:-}" ]; then
  for v in .venv .venv312; do [ -x "$v/bin/python" ] && { PY=$v/bin/python; break; }; done
fi
python3 tools/firmware_trials/route_a.py status
timeout 300 "$PY" tools/hardware_checks/health_check.py "$B" 2>&1 | grep -E "PASS|FAIL|passed|Exception|could not"
