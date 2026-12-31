# Streaming experiment, variant n2, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + node 6 after 12 el. (6 buf.) | 0.04 | 57.1% | 57.0% | 49.9% | 50.6% | 50.8% | 50.7% | 50.1% | 49.3% | 51.8% | 50.1% | 49.9% | 50.1% |
| node 1: input + node 0 after 4 el. (2 buf.) | 0.13 | 60.6% | 59.6% | 57.8% | 49.5% | 49.8% | 50.4% | 50.3% | 59.6% | 49.8% | 49.9% | 49.9% | 50.0% |
| node 2: input + node 1 after 3 el. (1 buf.) | 0.07 | 57.3% | 57.2% | 57.2% | 49.9% | 49.9% | 49.9% | 49.9% | 57.8% | 50.0% | 59.3% | 49.5% | 49.8% |
| node 3: input + node 4 after 9 el. (4 buf.) | 0.35 | 70.5% | 70.6% | 51.9% | 52.4% | 52.5% | 51.3% | 50.0% | 49.8% | 52.0% | 50.1% | 49.6% | 50.4% |
| node 4: node 10 after 12 el. (6 buf.), node 2 after 3 el. (1 buf.) | 0.02 | 53.5% | 53.5% | 53.5% | 50.7% | 50.8% | 50.4% | 50.4% | 57.5% | 50.8% | 58.2% | 49.9% | 50.0% |
| node 5: node 1 after 7 el. (3 buf.), node 4 after 8 el. (4 buf.), node 1 after 14 el. (7 buf.) | 0.15 | 50.2% | 58.4% | 58.4% | 58.3% | 57.7% | 51.9% | 50.3% | 59.1% | 59.4% | 50.3% | 49.8% | 50.3% |
| node 6: node 4 after 11 el. (5 buf.), node 2 after 2 el. (1 buf.) | 0.02 | 54.2% | 54.1% | 54.2% | 51.4% | 51.1% | 49.9% | 49.8% | 58.1% | 53.2% | 58.5% | 50.0% | 50.9% |
| node 7: node 4 after 3 el. (1 buf.), node 2 after 10 el. (5 buf.), node 0 after 8 el. (4 buf.) | 0.11 | 49.7% | 51.3% | 58.6% | 58.5% | 58.5% | 50.3% | 49.5% | 52.8% | 58.1% | 53.6% | 49.7% | 50.3% |
| node 8: node 3 after 13 el. (6 buf.), node 6 after 8 el. (4 buf.), node 6 after 10 el. (5 buf.) | 0.19 | 50.1% | 49.9% | 58.4% | 61.7% | 61.5% | 50.4% | 50.3% | 49.9% | 60.7% | 49.8% | 50.1% | 49.9% |
| node 9: node 2 after 4 el. (2 buf.), node 0 after 12 el. (6 buf.), node 2 after 13 el. (6 buf.) | 0.29 | 53.9% | 54.0% | 59.7% | 62.0% | 62.6% | 55.9% | 50.6% | 62.7% | 55.7% | 59.6% | 51.7% | 49.6% |
| node 10: node 2 after 3 el. (1 buf.), node 9 after 5 el. (2 buf.), node 0 after 14 el. (7 buf.) | 0.13 | 53.5% | 53.5% | 53.6% | 59.1% | 59.0% | 50.3% | 50.6% | 57.5% | 61.3% | 58.2% | 49.7% | 49.8% |
| node 11: node 9 after 2 el. (1 buf.), node 1 after 2 el. (1 buf.) | 0.07 | 57.6% | 57.5% | 57.5% | 51.2% | 51.2% | 50.8% | 50.6% | 72.3% | 72.2% | 52.5% | 55.3% | 54.7% |
| all reservoirs | 1.12 | 71.0% | 71.0% | 66.2% | 69.0% | 69.2% | 56.2% | 50.7% | 74.1% | 75.0% | 60.8% | 54.9% | 54.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.4% | 49.7% | 49.1% | 49.8% | 49.7% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + node 6 after 12 el. (6 buf.) | 25.71% | 47.03% | nan% |
| node 1: input + node 0 after 4 el. (2 buf.) | 24.02% | 43.19% | nan% |
| node 2: input + node 1 after 3 el. (1 buf.) | 23.23% | 42.04% | nan% |
| node 3: input + node 4 after 9 el. (4 buf.) | 22.12% | 40.18% | nan% |
| node 4: node 10 after 12 el. (6 buf.), node 2 after 3 el. (1 buf.) | 25.44% | 44.70% | nan% |
| node 5: node 1 after 7 el. (3 buf.), node 4 after 8 el. (4 buf.), node 1 after 14 el. (7 buf.) | 24.36% | 40.54% | nan% |
| node 6: node 4 after 11 el. (5 buf.), node 2 after 2 el. (1 buf.) | 25.77% | 45.71% | nan% |
| node 7: node 4 after 3 el. (1 buf.), node 2 after 10 el. (5 buf.), node 0 after 8 el. (4 buf.) | 26.12% | 46.19% | nan% |
| node 8: node 3 after 13 el. (6 buf.), node 6 after 8 el. (4 buf.), node 6 after 10 el. (5 buf.) | 24.65% | 41.10% | nan% |
| node 9: node 2 after 4 el. (2 buf.), node 0 after 12 el. (6 buf.), node 2 after 13 el. (6 buf.) | 20.47% | 35.30% | nan% |
| node 10: node 2 after 3 el. (1 buf.), node 9 after 5 el. (2 buf.), node 0 after 14 el. (7 buf.) | 23.77% | 41.49% | nan% |
| node 11: node 9 after 2 el. (1 buf.), node 1 after 2 el. (1 buf.) | 23.31% | 41.76% | nan% |
