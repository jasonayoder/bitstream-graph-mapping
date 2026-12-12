#!/bin/bash
# Health check of board A (C47D0549D1C3DCA2), the board of the early firmware trials (2026-11). Same as
# tools/hardware_checks/health_check_serial.sh A.
exec "$(dirname "$0")/health_check_serial.sh" A
