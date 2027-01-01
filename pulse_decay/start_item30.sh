#!/bin/bash
# WORKLOG item 30: the next long runs on board C, one after the other (each starts only if the one before ended
# with a passed health check).
# 1. A search for a channel equaliser (announced to the user on 2026-12-31 as the next long run; roadmap step 4).
#    48-node Boolean-network reservoirs get the distorted, noisy channel output of channel.py (signal-to-noise ratio
#    24 dB, four input bits per step) and are scored by the symbol error rate of a linear readout of their present
#    state — a task as the score instead of the general processing capacity. 700 input stretches per measurement,
#    as in every search so far (15,400 test symbols: one error is an error rate of 0.00006; the announcement said
#    1,000 — that would be 250 uploads and about 30 s per measurement instead of 21 s, and the search needs
#    candidates more than it needs digits). 6 hours.
# 2. and 3. The two generations of the configurable bitstream (design6: v2, then v1) compared by a search each
#    (roadmap step 12): 2 hours, no toolchain, both from the same twelve random networks — the start networks of
#    the 12-minute check of 2027-01-01 (runs/pulse_decay/check_vrc), which fit both bitstreams.
# Started through snapshot_run.sh, so it runs from a frozen copy of this folder:
#   nohup setsid pulse_decay/snapshot_run.sh item30 pulse_decay/start_item30.sh > /dev/null 2>&1 &
py=.venv312/bin/python
d=runs/pulse_decay
start=$(printf 'e%04d,' 0 1 2 3 4 5 6 7 8 9 10 11)
mkdir -p $d/evo_C_equal $d/evo_C_vrc2 $d/evo_C_vrc1
$py pulse_decay/evolve_res.py $d/evo_C_equal --board C --task equal --snr 24 --nodes 48 --trials 700 --hours 6 \
    > $d/evo_C_equal/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $d/evo_C_vrc2 --board C --vrc v2 --hours 2 --random 0 \
        --seed-from $d/check_vrc/genomes.json --seed-names ${start%,} > $d/evo_C_vrc2/progress.log 2>&1 &&
    $py pulse_decay/evolve_res.py $d/evo_C_vrc1 --board C --vrc v1 --hours 2 --random 0 \
        --seed-from $d/check_vrc/genomes.json --seed-names ${start%,} > $d/evo_C_vrc1/progress.log 2>&1
echo "item 30 chain ended with status $?" >> $d/evo_C_vrc1/progress.log
