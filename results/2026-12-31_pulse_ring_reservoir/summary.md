# Reservoir probe: summary (board C, variant r1)

## One pulse, then silence: how long is it remembered?

Memory = steps (1 step = 1 µs) from the pulse to the last step with an event; observed for 601 steps; three repeats. d = died, f = filled the ring (steps until full), r = still running at the end.

| Mix | High pulse | Low pulse |
|---|---|---|
| 0 | 1d / 1d / 1d | 0f / 0f / 0f |
| 1 | 1d / 1d / 1d | 0f / 0f / 0f |
| 2 | 1d / 1d / 1d | 0f / 0f / 0f |
| 3 | 1d / 1d / 1d | 0f / 0f / 0f |
| 4 | 1d / 1d / 1d | 0f / 0f / 0f |
| 5 | 1d / 1d / 1d | 0f / 0f / 0f |
| 6 | 1d / 1d / 1d | 0f / 0f / 0f |
| 7 | 1d / 1d / 1d | 1f / 1f / 1f |
| 8 | 1d / 1d / 1d | 0f / 0f / 0f |
| 9 | 1d / 1d / 1d | 0f / 0f / 0f |
| 10 | 1d / 1d / 1d | 0f / 0f / 0f |
| 11 | 1d / 1d / 1d | 0f / 0f / 0f |
| 12 | 1d / 1d / 1d | 0f / 0f / 0f |
| 13 | 1d / 1d / 1d | 0f / 0f / 0f |
| 14 | 1d / 1d / 1d | 0f / 0f / 0f |
| 15 | 601r / 601r / 601r | 601r / 601r / 601r |
| 16 | 1d / 1d / 1d | 0f / 0f / 0f |
| 17 | 1d / 1d / 1d | 0f / 0f / 0f |
| 18 | 1d / 1d / 1d | 0f / 0f / 0f |
| 19 | 1d / 1d / 1d | 0f / 0f / 0f |
| 20 | 1d / 1d / 1d | 0f / 0f / 0f |
| 21 | 1d / 1d / 1d | 1f / 1f / 1f |
| 22 | 1d / 1d / 1d | 0f / 0f / 0f |
| 23 | 0f / 2f / 2f | 1d / 1d / 1d |
| 24 | 1d / 1d / 1d | 0f / 0f / 0f |
| 25 | 1d / 1d / 1d | 0f / 0f / 0f |
| 26 | 1d / 1d / 1d | 0f / 0f / 0f |
| 27 | 1d / 1d / 1d | 0f / 0f / 0f |
| 28 | 1d / 1d / 1d | 1f / 1f / 1f |
| 29 | 601r / 601r / 601r | 601r / 601r / 601r |
| 30 | 601r / 601r / 601r | 601r / -1f / 601r |
| 31 | 1f / 1f / 1f | 1d / 1d / 1d |
| 32 | 1d / 1d / 1d | 0f / 0f / 0f |
| 33 | 0f / 0f / 0f | 1d / 1d / 1d |
| 34 | 1f / 1f / 1f | 1d / 1d / 1d |
| 35 | 0f / 0f / 0f | 1d / 1d / 1d |
| 36 | 0f / 0f / 0f | 1d / 1d / 1d |
| 37 | 0f / 0f / 0f | 1d / 1d / 1d |
| 38 | 0f / 0f / 0f | 1d / 1d / 1d |
| 39 | 0f / 0f / 0f | 1d / 1d / 1d |
| 40 | 601r / 601r / 601r | 601r / 601r / 601r |
| 41 | 0f / 0f / 0f | 1d / 1d / 1d |
| 42 | 1f / 1f / 1f | 1d / 1d / 1d |
| 43 | 0f / 0f / 0f | 1d / 1d / 1d |
| 44 | 0f / 0f / 0f | 1d / 1d / 1d |
| 45 | 0f / 0f / 0f | 1d / 1d / 1d |
| 46 | 0f / 0f / 0f | 1d / 1d / 1d |
| 47 | 0f / 0f / 0f | 1d / 1d / 1d |
| 48 | 1f / 1f / 1f | 1d / 1d / 1d |
| 49 | 0f / 0f / 0f | 1d / 1d / 1d |
| 50 | 1f / 1f / 1f | 1d / 1d / 1d |
| 51 | 0f / 0f / 0f | 1d / 1d / 1d |
| 52 | 0f / 0f / 0f | 1d / 1d / 1d |
| 53 | 0f / 0f / 0f | 1d / 1d / 1d |
| 54 | 0f / 0f / 0f | 1d / 1d / 1d |
| 55 | 0f / 0f / 0f | 1d / 1d / 1d |
| 56 | 0f / 0f / 0f | 1d / 1d / 1d |
| 57 | 0f / 0f / 0f | 1d / 1d / 1d |
| 58 | 0f / 0f / 0f | 1d / 1d / 1d |
| 59 | 0f / 0f / 0f | 1d / 1d / 1d |
| 60 | 0f / 0f / 0f | 1d / 1d / 1d |
| 61 | 0f / 0f / 0f | 1d / 1d / 1d |
| 62 | 0f / 0f / 0f | 1d / 1d / 1d |
| 63 | 0f / 0f / 0f | 1d / 1d / 1d |

## Input density 0.2 (2000 common steps, 1 states × 10 features = 10, of which 4 change at all)

### Repeatability: share of steps in which two repeats of the same input disagree

| State (mix:polarity) | Events in | w0 | w1 | w2 | w3 | w4 | w5 | w6 | w7 | alive | level |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0:0 | 21% of steps | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |

### Echo state property

Two inputs with different first 300 steps, then identical: share of changing features that differ, averaged over 10-step windows: 0.0% in the first window, 0.0% in the last; repeat-to-repeat level 0.0%. Down to that level from step 0.

### Linear readout (trained on one repeat, tested on another and on later steps)

| Task | Reservoir: r² | correct | Perfect linear memory of the inputs: r² | correct |
|---|---|---|---|---|
| recall 0 | 1.00 | 100.0% | 1.00 | 100.0% |
| recall 1 | 0.00 | 79.4% | 1.00 | 100.0% |
| recall 2 | 0.00 | 79.4% | 1.00 | 100.0% |
| recall 3 | 0.00 | 79.3% | 1.00 | 100.0% |
| recall 4 | 0.00 | 79.1% | 1.00 | 100.0% |
| recall 5 | 0.00 | 79.1% | 1.00 | 100.0% |
| recall 6 | 0.00 | 79.1% | 1.00 | 100.0% |
| recall 7 | 0.00 | 79.1% | 1.00 | 100.0% |
| recall 8 | 0.00 | 79.0% | 1.00 | 100.0% |
| xor | 0.00 | 68.6% | 0.46 | 95.1% |
| parity3 | 0.00 | 62.2% | 0.22 | 87.6% |

Memory capacity (sum of r² over recall 0–16): reservoir 1.02, perfect linear memory of 9 inputs 9.01. Chance level for 'correct': 79.4% (recall), about 50–65 % (XOR, parity).

## Input density 0.5 (2000 common steps, 1 states × 10 features = 10, of which 4 change at all)

### Repeatability: share of steps in which two repeats of the same input disagree

| State (mix:polarity) | Events in | w0 | w1 | w2 | w3 | w4 | w5 | w6 | w7 | alive | level |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0:0 | 52% of steps | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |

### Echo state property

Two inputs with different first 300 steps, then identical: share of changing features that differ, averaged over 10-step windows: 0.0% in the first window, 0.0% in the last; repeat-to-repeat level 0.0%. Down to that level from step 0.

### Linear readout (trained on one repeat, tested on another and on later steps)

| Task | Reservoir: r² | correct | Perfect linear memory of the inputs: r² | correct |
|---|---|---|---|---|
| recall 0 | 1.00 | 100.0% | 1.00 | 100.0% |
| recall 1 | 0.00 | 50.3% | 1.00 | 100.0% |
| recall 2 | 0.01 | 54.0% | 1.00 | 100.0% |
| recall 3 | 0.00 | 51.9% | 1.00 | 100.0% |
| recall 4 | 0.00 | 45.6% | 1.00 | 100.0% |
| recall 5 | 0.00 | 47.4% | 1.00 | 100.0% |
| recall 6 | 0.00 | 48.3% | 1.00 | 100.0% |
| recall 7 | 0.00 | 52.6% | 1.00 | 100.0% |
| recall 8 | 0.00 | 51.9% | 1.00 | 100.0% |
| xor | 0.00 | 50.4% | 0.01 | 46.8% |
| parity3 | 0.00 | 47.8% | 0.00 | 47.7% |

Memory capacity (sum of r² over recall 0–16): reservoir 1.04, perfect linear memory of 9 inputs 9.01. Chance level for 'correct': 51.7% (recall), about 50–65 % (XOR, parity).
