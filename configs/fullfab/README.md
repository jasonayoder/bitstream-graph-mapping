# configs/fullfab — evolving steady sub-100 kHz oscillators on the full fabric (WORKLOG item 22)

The 8 × 8 fabric has no steady oscillation below ~1 MHz (4-day QD study, journal 36). These runs use the **full
fabric** (22 × 30 = 660 nodes, no `preset`) and a map that only **confirmed** circuits can enter (`confirm: 2`: a
newcomer is measured twice more and enters only if all three measurements agree within 3 %; a re-measured elite that
died or drifted is removed). Map: 56 frequency bins × 11 loop-size rows. Boards A–F and I, one archive each, 10 hours
per arm, one after another (`order.txt`; launcher `runs/fullfab/run_all.sh`, not in git). The starting pools are not
in git: `python tools/studies/divider_fabric.py pools runs/fullfab/pools` (seed 1) rebuilds them; the hand-built
existence proof is `divider_fabric.py chain | measure | report`.

| File | What |
|---|---|
| `a.yaml` | arm A: 1,000 gate_loops circuits, bit-flips + crossover — does the fabric's size alone help? |
| `b.yaml` | arm B: starts with building blocks (ring + 1–3 divider tiles, half gate_loops), bit-flips + crossover |
| `c.yaml` | arm C: as B plus the block-copy (duplication) mutation in 20 % of the offspring — can evolution extend the chains? |
| `d.yaml` | arm D (boards A–F): a 20 % entry gate with consistency-based scoring, a stage-duplication mutation, and seeds with a flat ring and room for five stages (`pool_wide.json`) |
| `order.txt` | the arms in the order they run |
