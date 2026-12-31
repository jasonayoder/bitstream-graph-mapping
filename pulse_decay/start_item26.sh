#!/bin/bash
# Run WORKLOG item 26's reservoir probe on board C as soon as C's item 24 run (runs/pulse_decay/warm_C) has ended
# with "health PASS" (pulse_decay/PLAN_RESERVOIR.md, option A; user's go-ahead 2026-12-30), then hand C on to item
# 25's recovery arm (start_item25.sh). Every stage ends with the board health check; a failed stage stops the chain
# (C then stays idle).
cd "$(dirname "$0")/.." || exit 1
prev=runs/pulse_decay/warm_C/progress.log; d=runs/pulse_decay/reservoir_C
mkdir -p "$d"
until grep -q "health\|Traceback" "$prev"; do sleep 30; done
if ! grep -q "board C: health PASS" "$prev" || ! grep -q "drift done" "$prev"; then
    echo "NOT started: the item 24 run of board C did not end cleanly" > "$d/progress.log"; exit 1
fi
py=.venv312/bin/python
{ $py pulse_decay/reservoir.py impulse "$d" --board C &&
  $py pulse_decay/reservoir.py drive "$d" --board C --density 0.5 &&
  $py pulse_decay/reservoir.py drive "$d" --board C --density 0.2 &&
  echo "reservoir probe done"; } > "$d/progress.log" 2>&1 || exit 1
exec pulse_decay/start_item25.sh C light light
