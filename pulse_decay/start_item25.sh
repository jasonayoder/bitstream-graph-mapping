#!/bin/bash
# Start WORKLOG item 25's run on one board as soon as its item 24 run (runs/pulse_decay/warm_<board>) has ended with
# "health PASS" (pulse_decay/PLAN_MECHANISMS.md; approved by the user on 2026-12-29). A board whose health check
# failed, or whose earlier run stopped with an error, is NOT started.
#   pulse_decay/start_item25.sh <board> <dose hours 0-24> <dose hours 24-48>
cd "$(dirname "$0")/.." || exit 1
b=$1; prev=runs/pulse_decay/warm_$b/progress.log; d=runs/pulse_decay/mech_$b
mkdir -p "$d"
until grep -q "health\|Traceback" "$prev"; do sleep 30; done
if ! grep -q "board $b: health PASS" "$prev" || ! grep -q "drift done" "$prev"; then
    echo "NOT started: the item 24 run of board $b did not end cleanly" > "$d/progress.log"; exit 1
fi
m=$(cut -d' ' -f1 runs/pulse_decay/warm_$b/arm.txt)
echo "$m $2 then $3 (switch at 24 h)" > "$d/arm.txt"
exec .venv312/bin/python pulse_decay/trial2.py drift "$d" --board "$b" --mixes "$m" --repeats 20 --hz 125000 \
    --wait 2000 --minutes 2880 --every 600 --temps --dose "$2" --dose2 "$3" --switch-h 24 > "$d/progress.log" 2>&1
