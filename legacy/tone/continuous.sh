#!/bin/bash
# Continuous evolution on one board: tone/continuous.sh RUN SERIAL MODE   (MODE = clocked | clockless)
# 3-hour chunks (calibrated fitness, raw logged), health check after every chunk; stops on anomaly,
# failed health check, or when build/evolve/RUN/STOP exists (touch it to stop gracefully).
cd "$(dirname "$0")/../.."   # repo root
RUN=$1; S=$2; MODE=$3
D=build/evolve/$RUN; LOG=$D/continuous.log; mkdir -p $D
export ICEFARM_SERIAL=$S
while true; do
  [ -e $D/STOP ] && { echo "=== $(date '+%F %T') STOP file found, exiting" >> $LOG; exit 0; }
  UNTIL=$(date -d '+3 hours' +%H:%M)
  ARGS=""; [ -e $D/checkpoint.pkl ] && ARGS="--resume"
  echo "=== $(date '+%F %T') chunk until $UNTIL ($MODE on $S) $ARGS" >> $LOG
  timeout 4h .venv312/bin/python -u legacy/tone/evolve.py --run $RUN --until $UNTIL --modes $MODE --calibrated --workers 2 $ARGS >> $LOG 2>&1
  rc=$?
  echo "=== $(date '+%F %T') evolve exit $rc" >> $LOG
  if [ $rc != 0 ] || tail -4 $D/run.log | grep -q ANOMALY; then
    echo "=== STOP: evolve failed or anomaly" >> $LOG; firmware/health_check_serial.sh $S >> $LOG 2>&1; exit 1
  fi
  hc=$(timeout 400 firmware/health_check_serial.sh $S 2>&1 | tail -3); echo "$hc" >> $LOG
  echo "$hc" | grep -q "1/1 evaluations passed" || { echo "=== STOP: health check failed" >> $LOG; exit 2; }
done
