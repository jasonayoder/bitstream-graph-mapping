#!/bin/bash
# WORKLOG item 31 (started 2027-01-01 evening on the standing instruction to continue on board C; the user can
# redirect at any time): the night's runs on board C, one after the other (each starts only if the one before ended
# with a passed health check).
# 1. A map instead of a winner (roadmap step 7, MAP-Elites as in the project's oscillator studies): 24-node
#    networks built one by one, sorted into cells by what kind of reservoir they are — memory (capacity of order 1)
#    against nonlinear processing (capacity of orders 2 to 4) — each cell keeps its best network. 8 hours. The
#    result is the frontier between memory and nonlinearity that this substrate reaches, not one network.
# 2. and 3. A second pair of searches on the two configurable bitstreams (roadmap step 12): the first pair
#    (item 30) ended at 18.4 (v1) and 16.7 (v2), one run each — too little to rank them. Now v1 first (2 hours,
#    twelve fresh random networks, seed 2), then v2 from the same twelve networks (2 hours).
# Started through snapshot_run.sh, so it runs from a frozen copy of this folder:
#   nohup setsid pulse_decay/snapshot_run.sh item31 pulse_decay/start_item31.sh > /dev/null 2>&1 &
py=.venv312/bin/python
d=runs/pulse_decay
start=$(printf 'e%04d,' 0 1 2 3 4 5 6 7 8 9 10 11)
mkdir -p $d/evo_C_qd $d/evo_C_vrc1_s2 $d/evo_C_vrc2_s2
$py pulse_decay/evolve_res.py $d/evo_C_qd --board C --qd --hours 8 > $d/evo_C_qd/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $d/evo_C_vrc1_s2 --board C --vrc v1 --seed 2 --hours 2 \
        > $d/evo_C_vrc1_s2/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $d/evo_C_vrc2_s2 --board C --vrc v2 --hours 2 --random 0 \
        --seed-from $d/evo_C_vrc1_s2/genomes.json --seed-names ${start%,} > $d/evo_C_vrc2_s2/progress.log 2>&1
echo "item 31 chain ended with status $?" >> $d/evo_C_vrc2_s2/progress.log
