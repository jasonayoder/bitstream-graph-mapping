#!/bin/bash
# WORKLOG item 29, morning of 2027-01-01: three 12-minute searches on board C that run on a chip, for the first
# time, the options of evolve_res.py that had only been run in simulation — configurations of one bitstream
# (--vrc v1: no toolchain in the search), a map of networks instead of four parents (--qd), and a task as the score
# (--task equal: channel equalisation). They are tests of the tools, not experiments: 12 minutes is about 50
# measurements. Started through snapshot_run.sh, so they run from a frozen copy of this folder:
#   nohup setsid pulse_decay/snapshot_run.sh item29_checks pulse_decay/start_item29_checks.sh > /dev/null 2>&1 &
# One after the other; each starts only if the one before ended with a passed health check.
py=.venv312/bin/python
d=runs/pulse_decay
mkdir -p $d/check_vrc $d/check_qd $d/check_equal
$py pulse_decay/evolve_res.py $d/check_vrc --board C --vrc v1 --hours 0.2 > $d/check_vrc/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $d/check_qd --board C --qd --hours 0.2 > $d/check_qd/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $d/check_equal --board C --task equal --nodes 24 --hours 0.2 \
        > $d/check_equal/progress.log 2>&1
echo "item 29 checks ended with status $?" >> $d/check_equal/progress.log
