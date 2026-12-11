#!/bin/bash
# Stage 7 overnight run r1: three time-boxed chunks, health check after each, stop on anomaly/failure.
cd "$(dirname "$0")/../.."   # repo root
export ICEFARM_SERIAL=C47D0549D1C3DCA2
RUN=r1; LOG=build/evolve/$RUN/overnight.log
mkdir -p build/evolve/$RUN
first=0
for UNTIL in 01:45 03:55 06:00; do
  echo "=== $(date +%T) chunk until $UNTIL" >> $LOG
  if [ $first = 1 ]; then ARGS=""; first=0; else ARGS="--resume"; fi
  timeout 3h .venv312/bin/python -u legacy/tone/evolve.py --run $RUN --until $UNTIL $ARGS >> $LOG 2>&1
  rc=$?
  echo "=== $(date +%T) evolve exit $rc" >> $LOG
  if [ $rc != 0 ] || tail -5 build/evolve/$RUN/run.log | grep -q ANOMALY; then
    echo "=== STOP: evolve failed or anomaly" >> $LOG; firmware/health_check.sh >> $LOG 2>&1; exit 1
  fi
  hc=$(timeout 400 firmware/health_check.sh 2>&1 | tail -3)
  echo "$hc" >> $LOG
  if ! echo "$hc" | grep -q "1/1 evaluations passed"; then echo "=== STOP: health check failed" >> $LOG; exit 2; fi
done
echo "=== $(date +%T) overnight run complete" >> $LOG
