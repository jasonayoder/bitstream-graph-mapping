# Streaming experiment, variant n5, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + node 7 after 4 el. (2 buf.) | 0.01 | 53.2% | 53.2% | 50.4% | 50.4% | 49.9% | 49.6% | 50.2% | 50.1% | 49.9% | 49.4% | 49.7% | 50.1% |
| node 1: input + node 10 after 4 el. (2 buf.) | 0.00 | 50.6% | 50.6% | 50.2% | 50.2% | 50.2% | 49.9% | 49.9% | 50.3% | 50.3% | 50.0% | 49.8% | 50.1% |
| node 2: input + node 5 after 2 el. (1 buf.) | 0.00 | 51.6% | 51.4% | 50.2% | 50.3% | 49.9% | 50.4% | 50.1% | 50.1% | 50.3% | 50.0% | 50.2% | 50.1% |
| node 3: input + node 4 after 4 el. (2 buf.) | 0.30 | 69.5% | 69.4% | 50.0% | 49.9% | 50.5% | 50.2% | 50.0% | 50.1% | 50.0% | 50.3% | 49.8% | 49.9% |
| node 4: node 5 after 3 el. (1 buf.), node 1 after 14 el. (7 buf.) | 0.01 | 50.3% | 50.6% | 51.6% | 51.6% | 51.7% | 50.1% | 50.1% | 49.9% | 52.6% | 49.8% | 50.1% | 50.1% |
| node 5: node 1 after 5 el. (2 buf.), node 2 after 8 el. (4 buf.), node 4 after 9 el. (4 buf.) | 0.01 | 50.9% | 52.4% | 52.4% | 52.1% | 50.1% | 50.2% | 49.5% | 51.4% | 50.6% | 50.0% | 50.4% | 50.1% |
| node 6: node 0 after 12 el. (6 buf.), node 10 after 10 el. (5 buf.), node 7 after 9 el. (4 buf.) | 0.00 | 49.8% | 50.3% | 50.4% | 51.4% | 50.9% | 50.0% | 50.0% | 50.0% | 50.6% | 50.1% | 49.5% | 50.1% |
| node 7: node 8 after 2 el. (1 buf.), node 1 after 10 el. (5 buf.) | 0.00 | 50.1% | 50.0% | 51.4% | 51.7% | 51.8% | 50.4% | 50.1% | 50.1% | 50.2% | 50.1% | 50.0% | 50.2% |
| node 8: node 5 after 13 el. (6 buf.), node 4 after 8 el. (4 buf.), node 0 after 11 el. (5 buf.) | 0.01 | 49.9% | 49.9% | 52.2% | 52.3% | 52.3% | 49.9% | 50.0% | 49.8% | 50.2% | 50.0% | 49.9% | 50.2% |
| node 9: node 7 after 14 el. (7 buf.), node 0 after 9 el. (4 buf.), node 2 after 14 el. (7 buf.) | 0.06 | 49.9% | 56.2% | 56.2% | 56.5% | 52.6% | 49.6% | 49.4% | 53.1% | 53.1% | 49.7% | 49.5% | 50.4% |
| node 10: node 1 after 10 el. (5 buf.), node 4 after 7 el. (3 buf.), node 6 after 11 el. (5 buf.) | 0.01 | 50.2% | 50.3% | 51.8% | 51.9% | 51.9% | 50.6% | 50.0% | 50.1% | 49.9% | 49.9% | 50.0% | 50.3% |
| node 11: node 10 after 9 el. (4 buf.), node 5 after 11 el. (5 buf.), node 10 after 7 el. (3 buf.) | 0.00 | 49.8% | 50.2% | 50.3% | 50.5% | 50.6% | 50.3% | 50.3% | 50.2% | 50.6% | 49.9% | 50.0% | 49.9% |
| all reservoirs | 0.39 | 69.5% | 69.4% | 56.9% | 56.9% | 53.9% | 50.9% | 49.9% | 53.0% | 54.5% | 50.0% | 50.0% | 50.2% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 50.0% | 50.2% | 49.9% | 49.4% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + node 7 after 4 el. (2 buf.) | 34.72% | 50.57% | nan% |
| node 1: input + node 10 after 4 el. (2 buf.) | 35.16% | 49.88% | nan% |
| node 2: input + node 5 after 2 el. (1 buf.) | 35.54% | 49.76% | nan% |
| node 3: input + node 4 after 4 el. (2 buf.) | 30.99% | 43.05% | nan% |
| node 4: node 5 after 3 el. (1 buf.), node 1 after 14 el. (7 buf.) | 31.04% | 44.45% | nan% |
| node 5: node 1 after 5 el. (2 buf.), node 2 after 8 el. (4 buf.), node 4 after 9 el. (4 buf.) | 32.73% | 45.75% | nan% |
| node 6: node 0 after 12 el. (6 buf.), node 10 after 10 el. (5 buf.), node 7 after 9 el. (4 buf.) | 29.14% | 42.65% | nan% |
| node 7: node 8 after 2 el. (1 buf.), node 1 after 10 el. (5 buf.) | 34.03% | 48.16% | nan% |
| node 8: node 5 after 13 el. (6 buf.), node 4 after 8 el. (4 buf.), node 0 after 11 el. (5 buf.) | 32.10% | 47.20% | nan% |
| node 9: node 7 after 14 el. (7 buf.), node 0 after 9 el. (4 buf.), node 2 after 14 el. (7 buf.) | 28.54% | 40.75% | nan% |
| node 10: node 1 after 10 el. (5 buf.), node 4 after 7 el. (3 buf.), node 6 after 11 el. (5 buf.) | 32.84% | 47.37% | nan% |
| node 11: node 10 after 9 el. (4 buf.), node 5 after 11 el. (5 buf.), node 10 after 7 el. (3 buf.) | 32.36% | 46.46% | nan% |
