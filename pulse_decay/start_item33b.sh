#!/bin/bash
# WORKLOG item 33, second part (2027-01-02, board C): what follows the check of start_item33.sh.
# The check's rule, written down before it: searches use matched links only if, at the best speed factor, the searched
# network agrees with the clocked model in at least 99 % of its samples AND the random one in at least 85 %. It gave
# 100.0 % and 83.9 % (factor 1.06): not met, so the 48-node search of item 29 goes on as it was.
# 1. Waits until the check has ended and released board C. If it ended with an error, a health check decides.
# 2. Three more hours of the 48-node search, started from its four best networks (it was still rising when it ended).
# 3. Only if nothing else waits for board C by then (a launcher that waits for it creates the file "next" in the
#    output folder of step 2): a second 48-node search from twelve other random networks, 5 hours like the first,
#    because one search of a kind ranks nothing.
# Started through snapshot_run.sh, so it runs from a frozen copy of this folder:
#   nohup setsid pulse_decay/snapshot_run.sh item33_search pulse_decay/start_item33b.sh > /dev/null 2>&1 &
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=.venv312/bin/python
d=runs/pulse_decay
more=$d/evo_C48_more
mkdir -p $more
marker="item 33 check ended with status"
until grep -q "$marker" $d/matched_capacity/progress.log 2> /dev/null; do sleep 10; done
if ! grep -q "$marker 0" $d/matched_capacity/progress.log; then
    tools/hardware_checks/health_check_serial.sh C 2>&1 | tee $more/health_before.log | grep -q "1/1 evaluations passed" ||
        { echo "item 33 search ended with status 1 (board C's health check before it failed)" >> $more/progress.log; exit 1; }
fi
$py pulse_decay/evolve_res.py $more --board C --nodes 48 --hours 3 --seed 2 --random 0 \
    --seed-from $d/evo_C48/genomes.json --seed-names e0744,e0688,e0771,e0727 >> $more/progress.log 2>&1
status=$?
echo "item 33 search ended with status $status" >> $more/progress.log
if [ $status = 0 ] && [ ! -e $more/next ]; then
    mkdir -p $d/evo_C48_s2
    $py pulse_decay/evolve_res.py $d/evo_C48_s2 --board C --nodes 48 --hours 5 --seed 2 > $d/evo_C48_s2/progress.log 2>&1
    echo "item 33 second 48-node search ended with status $?" >> $d/evo_C48_s2/progress.log
fi
