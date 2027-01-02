#!/bin/bash
# WORKLOG item 33, first part (2027-01-02, board C, about 40 minutes): do networks on the chip do what their wiring
# says once every link takes the one or two input bits it is meant to take (matched links, design5.py)?
# 1. Equaliser networks: two networks of item 30's search with today's links and with links matched for chips of seven
#    speeds (which speed is this chip's?), its random network e0001 and its winner e0925 with both kinds of links, and
#    four networks found in software on the idealised model.
# 2. Capacity networks: the winners of item 29 (48 and 24 nodes), a random one, four 48-node networks found in software.
# The rules for what follows and the predictions were written into WORKLOG.md before this was started.
# Started through snapshot_run.sh, so it runs from a frozen copy of this folder:
#   nohup setsid pulse_decay/snapshot_run.sh item33_check pulse_decay/start_item33.sh > /dev/null 2>&1 &
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=.venv312/bin/python
d=runs/pulse_decay
soft=results/2027-01-02_matched_links/software_winners.json
mkdir -p $d/matched_equal $d/matched_capacity
equal=$($py pulse_decay/collect_nets.py $d/matched_equal/genomes.json \
    scan=$d/evo_C_equal/genomes.json:e0000,e0985:0,0.96,0.98,1,1.02,1.04,1.06,1.08 \
    it30=$d/evo_C_equal/genomes.json:e0001,e0925:0,1 soft=$soft:equal1,equal2,equal3,equal4:0,1)
capacity=$($py pulse_decay/collect_nets.py $d/matched_capacity/genomes.json \
    c48=$d/evo_C48/genomes.json:e0000,e0744:0,1 c24=$d/evo_C_seed2/genomes.json:e0561:0,1 \
    soft=$soft:cap481,cap482,cap483,cap484:0,1)
$py pulse_decay/measure_res.py $d/matched_equal/genomes.json $d/matched_equal --names "$equal" --boards C --task equal \
    --repeats 2 > $d/matched_equal/progress.log 2>&1 &&
    $py pulse_decay/measure_res.py $d/matched_capacity/genomes.json $d/matched_capacity --names "$capacity" --boards C \
        --repeats 2 > $d/matched_capacity/progress.log 2>&1
echo "item 33 check ended with status $?" >> $d/matched_capacity/progress.log
