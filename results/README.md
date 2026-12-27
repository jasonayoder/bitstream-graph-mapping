# Results (kept summaries)

Full run data lives in [`runs/`](../runs/) (not in git: every evaluation, checkpoints). What is worth keeping is copied here: the
resolved config, summaries, small logs, figures. One folder per result, named `<date>_<what>`, each with a [`README.md`](README.md) (question, setup, embedded figures, key
numbers, conclusion, files) that follows [`TEMPLATE.md`](TEMPLATE.md) — rule 6 of
[the development rules](../docs/guide/contributing.md). The journal entry linked in each row has the full story.
For a `bgm run`, `bgm results runs/<run> results/<date>_<what>` writes the folder and its README from the data; the
conclusion is written by a person — [`AGENT_PROMPT.md`](AGENT_PROMPT.md) is a shared prompt for asking an agent for a
first draft and follow-on experiments.

| Folder | What | Journal |
|---|---|---|
| [`2026-12-02_seq1101_fabric8_core_sim`](2026-12-02_seq1101_fabric8_core_sim/README.md) | first bgm result: sequence detector 1101 evolved in simulation, solved (held-out 0.974; 0.974 on hardware too) | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| [`2026-12-03_hw_seq10_fabric8_core`](2026-12-03_hw_seq10_fabric8_core/README.md) | falling-edge detector evolved on hardware, seed 1 (0.837); hardware = model wherever the model settles | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| [`2026-12-03_hw_seq10_fabric8_core_s2`](2026-12-03_hw_seq10_fabric8_core_s2/README.md) | the same, seed 2 (stays at chance) | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| [`2026-12-03_hw_seq10_fabric8_core_s3`](2026-12-03_hw_seq10_fabric8_core_s3/README.md) | the same, seed 3 (0.942, as in simulation) | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| [`2026-12-04_hw_suite`](2026-12-04_hw_suite/README.md) | the digital task suite on hardware: 11 settings, none solved in 2.5 h each; the plateau breaks in simulation with population 128 and 40,000 evaluations | [21](../docs/history/21_SUITE_ON_HARDWARE.md) |
| [`2026-12-05_hw_varmax_noinput_clockless`](2026-12-05_hw_varmax_noinput_clockless/README.md) | input-free, clockless variance maximisation, run 1: a 2-node ring oscillator (fitness 0.19) | [22](../docs/history/22_VARMAX_INPUT_FREE.md) |
| [`2026-12-06_ablation_varmax_auto`](2026-12-06_ablation_varmax_auto/README.md) | ablation of that oscillator (automatic pipeline): logically dead nodes wired to the core change it by 8–12 % | [23](../docs/history/23_ABLATION_VARMAX.md) |
| [`2026-12-06_ablation_varmax_cone`](2026-12-06_ablation_varmax_cone/README.md) | the first manual screen of the oscillator's cone | [23](../docs/history/23_ABLATION_VARMAX.md) |
| [`2026-12-06_ablation_varmax_all`](2026-12-06_ablation_varmax_all/README.md) | every component knocked out individually (199 knockouts) | [23](../docs/history/23_ABLATION_VARMAX.md) |
| [`2026-12-06_ablation_seq1101_auto`](2026-12-06_ablation_seq1101_auto/README.md) | the digital control: in a clocked circuit only the logical core matters | [23](../docs/history/23_ABLATION_VARMAX.md) |
| [`2026-12-06_proxy_varmax`](2026-12-06_proxy_varmax/README.md) | the digital readout (edge rate) vs the analog one (ADC variance): digital is exact and 6× less noisy | [24](../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| [`2026-12-07_cross_board`](2026-12-07_cross_board/README.md) | the oscillator and its knockouts on all nine boards: effects replicate everywhere; board C is 4× slower | [24](../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| [`2026-12-08_hw_varmax_rep2`](2026-12-08_hw_varmax_rep2/README.md) | variance maximisation, replicate run: a better, less stable 8-node oscillator (0.47); its ablation | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| [`2026-12-09_rep2_ablation_maps`](2026-12-09_rep2_ablation_maps/README.md) | the replicate's knockouts on nine boards and the interleaved test on board I: two unconnected nodes matter | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| [`2026-12-09_interleaved`](2026-12-09_interleaved/README.md) | interleaved (drift-proof) replications on boards I, G, C | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| [`2026-12-15_node_probe_varmax`](2026-12-15_node_probe_varmax/README.md) | the signal at each node of the two VarMax circuits (output moved there, or an extra wire to pin 18) and how much that wire changes them: ≈ 1 % for the ring oscillator, up to a third for the replicate | [32](../docs/history/32_NODE_PROBE_VARMAX.md) |
| [`2026-12-16_slow_osc_random_baseline`](2026-12-16_slow_osc_random_baseline/README.md) | pure random sampling of the slow-oscillator map, all nine boards, 1 h: 4.5–11.8 % of 448 cells; slow circuits all erratic | [33](../docs/history/33_SLOW_OSCILLATOR_SEARCH.md) |
| [`2026-12-16_ring_oscillators`](2026-12-16_ring_oscillators/README.md) | hand-built rings of 1–64 nodes on all nine boards: f = 280 MHz / length, very steady, but 4.3 MHz at 64 nodes — the 8×8 fabric's steady floor | [33](../docs/history/33_SLOW_OSCILLATOR_SEARCH.md) |
| [`2026-12-16_divider_chain`](2026-12-16_divider_chain/README.md) | hand-built frequency dividers (2 toggle stages of 2-input nodes) behind an 8-node ring, all nine boards: ÷2.00 per stage, as steady as the ring (0.013–0.027 %) | [33](../docs/history/33_SLOW_OSCILLATOR_SEARCH.md) |
| [`2026-12-17_seed_pool_study`](2026-12-17_seed_pool_study/README.md) | seven seed pools against pure random sampling, 1 h each on all nine boards: up to 2.7× the map coverage (elites 20.6 %, coupled 17.0 % vs 7.6 %); slow steady candidates down to 10 kHz (unconfirmed) | [34](../docs/history/34_SEED_POOL_STUDY.md) |
| [`2026-12-17_slow_candidates_remeasured`](2026-12-17_slow_candidates_remeasured/README.md) | the seed-pool study's 93 slow steady-looking circuits re-measured 10× on their boards: 0 confirmed (median spread 12.8 %); selection on luck | [34](../docs/history/34_SEED_POOL_STUDY.md) |
| [`2026-12-18_seed_generators`](2026-12-18_seed_generators/README.md) | ten seed generators vs pure random, no search, 1.2 h each on all nine boards: loops with varied logic (gate_loops 17.8 %, loop_readout 16.7 %) cover 2× random (8.2 %); clean loops stall at 5 % | [35](../docs/history/35_SEED_GENERATORS.md) |
| [`2026-12-21_qd4_days1-2`](2026-12-21_qd4_days1-2/README.md) | 4-day QD study, days 1–2 (interim): MAP-Elites with re-measurement from a gate_loops start fills 60 % (5 h) / 64 % (10 h) of the map, random start 31 %; about half of re-measured elites move cells | [36](../docs/history/36_QD4_STUDY.md) |
| [`2026-12-22_pulse_decay`](2026-12-22_pulse_decay/README.md) | pulse-decay test on board I: in compact rings high pulses lose ≈ 0.3 ns per stage and die in 1–5 laps (low pulses grow); in a spread-out ring the reverse, 0.17 ns per stage; nothing persists | [37](../docs/history/37_PULSE_DECAY.md) |
| [`2026-12-22_qd4_day3`](2026-12-22_qd4_day3/README.md) | 4-day QD study, day 3 (interim): search settings on the gate_loops start — 3 flips with crossover 57.7 %, 8 flips 54.2 %, 1 flip 50.1 %, no crossover 48.3 % of the map after 5 h | [36](../docs/history/36_QD4_STUDY.md) |
| [`2026-12-23_qd4_final`](2026-12-23_qd4_final/README.md) | 4-day QD study, final: the recipe (gate_loops start, 3 flips, crossover: 67.8 % of the map after 12 h) and what a map is worth — 30 % of 2,013 elites confirmed on their own board (96 % above 4 MHz, 0 % below 100 kHz), 12 % on another board | [36](../docs/history/36_QD4_STUDY.md) |
| [`2026-12-23_fullfab_divider_proof`](2026-12-23_fullfab_divider_proof/README.md) | existence proof on the full 22 × 30 fabric: a hand-built ring + 12 divider stages gives steady 68 kHz (stage 9) and 8.5 kHz (stage 12) on all 7 boards, ÷8.00 per three stages | [38](../docs/history/38_FULLFAB_SUB100K.md) |
| [`2026-12-26_fullfab_evolution`](2026-12-26_fullfab_evolution/README.md) | three 10-hour arms on the full fabric with a confirmed map: no steady oscillator below 100 kHz evolved; seeded dividers kept (≈ 560 kHz), not extended; 99–100 % of elites confirmed on their own board, 54–65 % on another | [38](../docs/history/38_FULLFAB_SUB100K.md) |
| [`2026-12-27_fullfab_arm_d`](2026-12-27_fullfab_arm_d/README.md) | arm D (20 % gate with consistency scoring, stage duplication, seeds with room to grow): 32 steady sub-100 kHz oscillators evolved on six boards (slowest 47 kHz), all confirmed on their own and on another board | [38](../docs/history/38_FULLFAB_SUB100K.md) |
| [`2026-12-10_rep2_pair_maps`](2026-12-10_rep2_pair_maps/README.md) | both unconnected nodes knocked out together, three boards: real everywhere, sign board-specific | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| [`2026-12-10_pulsecount`](2026-12-10_pulsecount/README.md) | target-frequency runs: 10 MHz solved from an evolved seed; 1 and 5 MHz not | [26](../docs/history/26_PULSECOUNT_TASK.md) |
| [`2026-12-10_qd_oscillation_boardI`](2026-12-10_qd_oscillation_boardI/README.md) | oscillation MAP-Elites: 591 of 736 cells; validated above ~3 MHz, erratic below | [26](../docs/history/26_PULSECOUNT_TASK.md) |
| [`2026-12-11_hang_repro`](2026-12-11_hang_repro/README.md) | the firmware hang reproduced: it follows particular circuits, on the next upload | [27](../docs/history/27_FIRMWARE_HANG_PLAN.md) |
| [`2026-12-11_hang_rootcause`](2026-12-11_hang_rootcause/README.md) | its cause: result lines of 628/756/884 bytes and a missing USB zero-length packet; the fix | [28](../docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md) |
| [`2026-12-12_usb_fix_all_firmwares`](2026-12-12_usb_fix_all_firmwares/README.md) | the fix verified in all bgm firmwares (timed-analog-measurement, clocked-digital-stream, edge-counter-10ch) | [29](../docs/history/29_USB_FIX_ALL_FIRMWARES.md) |
| [`hw_references.jsonl`](hw_references.jsonl) | all 11 hand-built reference circuits on hardware: every one scores 1.0, bit for bit equal to the model | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |

Notes: "temperature" values in results before 2026-12-10 come from a die sensor that is contaminated by FPGA activity —
do not interpret them ([operations](../docs/guide/operations.md)). Board serials ↔ letters: [`lab/yatima/boards.yaml`](../lab/yatima/boards.yaml).
