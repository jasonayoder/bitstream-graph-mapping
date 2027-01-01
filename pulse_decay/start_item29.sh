#!/bin/bash
# WORKLOG item 29 (user, 2026-12-31: "Yes, do that …"): two searches over reservoir wirings on board C, one after
# the other — a 48-node network (5 hours), then a second seed of the 24-node search (3 hours). Started through
# snapshot_run.sh, so it runs from a frozen copy of this folder:
#   nohup setsid pulse_decay/snapshot_run.sh item29 pulse_decay/start_item29.sh > /dev/null 2>&1 &
# The second search starts only if the first ended with a passed health check.
py=.venv312/bin/python
a=runs/pulse_decay/evo_C48; b=runs/pulse_decay/evo_C_seed2
mkdir -p $a $b
$py pulse_decay/evolve_res.py $a --board C --hours 5 --nodes 48 --seed 1 > $a/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $b --board C --hours 3 --nodes 24 --seed 2 > $b/progress.log 2>&1
echo "item 29 chain ended with status $?" >> $b/progress.log
