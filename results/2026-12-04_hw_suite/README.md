# The digital task suite on hardware (2026-12-04)

**Question.** Every task of the digital suite has a hand-built reference circuit that scores 1.0 on real boards, so
the fabric can represent a solution. Can evolution find solutions on hardware — and can a larger population or
quality diversity break the 0.94 plateau that the falling-edge detector kept reaching?

**Setup.** Boards C, E, F, G, H in parallel (one setting per board at a time), clocked-digital-stream firmware at
1 MHz (then the `stream` state with the stream2 firmware). Mode `twoin`, 8×8 fabric, own/0 inputs and output-pin
gene (the "core arm"); microbial GA with **population 128**; seed 20261204 (training and held-out stimuli as in the
suite); 2.5 hours of evaluation time per setting, stop when solved; pulse counters scored at the output pin only
(hardware has no internal-node traces). Every bitstream passed the safety checks; every run ended with a health check
(all passed). Started by [`tools/studies/hw_suite.py`](../../tools/studies/hw_suite.py); one subfolder per setting with its config.

## Result
![Held-out balanced accuracy of the best genome of each of the 11 settings, best first: falling edge 0.942 down to the delay line at 0.488; none reaches the solved threshold of 0.95](suite_heldout.png)

| Task | Board | Evaluations | Held-out | Curve |
|---|---|---|---|---|
| seq-detect 10 (falling edge) | C | 1,910 | 0.942 | [fitness](seq10/fitness.png) |
| debounce m = 2 | H | 1,910 | 0.900 | [fitness](deb2/fitness.png) |
| seq-detect 101 | E | 2,429 | 0.881 | [fitness](seq101/fitness.png) |
| seq-detect 1101 | F | 1,910 | 0.857 | [fitness](seq1101/fitness.png) |
| seq-detect 11010 | G | 1,910 | 0.753 | [fitness](seq11010/fitness.png) |
| debounce m = 3 | C | 4,551 | 0.713 | [fitness](deb3/fitness.png) |
| tone discrimination T = 8 | E | 4,551 | 0.525 | [fitness](tone8/fitness.png) |
| pulse counter k = 3 (pin scoring) | G | 2,429 | 0.506 | [fitness](count3/fitness.png) |
| pulse counter k = 1 (pin scoring) | C | 2,429 | 0.501 | [fitness](count1/fitness.png) |
| pulse counter k = 2 (pin scoring) | F | 2,429 | 0.492 | [fitness](count2/fitness.png) |
| delay line d = 8 | E | 1,910 | 0.488 | [fitness](delay8/fitness.png) |

**None solved within these budgets.** The sequence detectors and debouncers make clear progress; the delay line,
the three pin-scored counters and tone discrimination stay at chance. Five runs in parallel share the host's CPU
(compiling and safety-checking every bitstream), so each reached only ~1,900–4,600 evaluations in 2.5 h — the
suite's own budget of 128,000 evaluations would take ~2.4 days per setting on one board.

**The plateau, in simulation** (falling edge, same configuration): at the hardware budget (5,879 evaluations,
5 seeds) population 128 only made results more consistent (0.826–0.942, none solved); quality diversity
(MAP-Elites, CMA-MAE) with structural descriptors stayed at chance. With **40,000 evaluations, population 128 solved
it in 1 of 3 seeds** (held-out 1.000) — the first evidence that the plateau can be passed.

**Conclusion.** The tasks are solvable on this fabric (the reference circuits prove it); the limit is the search
budget and algorithm, not the hardware. The pin-scored counters need the joint scoring of internal stages, which
only the simulator can provide. Next steps recorded then: one long hardware run of the falling edge with population
128 (~40,000 evaluations), and at most two parallel runs (the CPU is the bottleneck). Full story:
[journal 21 — the task suite on hardware](../../docs/history/21_SUITE_ON_HARDWARE.md).

## Files
| File | What |
|---|---|
| [`suite_heldout.png`](suite_heldout.png), [`make_figure.py`](make_figure.py) | the figure above and the script that draws it from the subfolders |
| `<setting>/config.yaml` | the resolved configuration of that run (backend written with its former name `stream`) |
| `<setting>/summary.json` | final numbers, best genome, health result |
| `<setting>/best.json` | the best genome with its training and held-out scores |
| `<setting>/fitness.png` | training and held-out fitness per generation (linked in the table) |
