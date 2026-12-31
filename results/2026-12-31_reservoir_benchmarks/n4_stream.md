# Streaming experiment, variant n4, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + node 3 after 2 el. (1 buf.) | 0.01 | 52.8% | 50.0% | 52.6% | 49.1% | 49.9% | 49.7% | 49.7% | 54.0% | 50.2% | 62.0% | 73.2% | 50.1% |
| node 1: input + node 0 after 8 el. (4 buf.) | 0.19 | 65.3% | 65.2% | 51.0% | 51.0% | 52.3% | 52.1% | 50.6% | 52.4% | 52.3% | 54.4% | 71.4% | 49.7% |
| node 2: input + node 1 after 5 el. (2 buf.) | 0.33 | 66.1% | 66.2% | 66.2% | 50.7% | 50.3% | 49.8% | 49.8% | 51.3% | 50.4% | 52.8% | 50.0% | 49.6% |
| node 3: input + node 2 after 3 el. (1 buf.) | 0.09 | 57.7% | 58.5% | 57.0% | 50.9% | 50.4% | 50.3% | 50.1% | 73.2% | 51.9% | 63.6% | 56.3% | 50.2% |
| node 4: node 2 after 10 el. (5 buf.), node 1 after 2 el. (1 buf.), node 11 after 12 el. (6 buf.) | 0.45 | 68.7% | 68.8% | 68.8% | 54.4% | 54.5% | 50.3% | 50.1% | 50.1% | 66.7% | 49.9% | 50.1% | 50.3% |
| node 5: node 0 after 13 el. (6 buf.), node 1 after 14 el. (7 buf.), node 3 after 11 el. (5 buf.) | 0.27 | 50.4% | 50.4% | 53.3% | 63.5% | 61.1% | 54.1% | 51.4% | 50.0% | 55.4% | 50.2% | 49.7% | 50.0% |
| node 6: node 10 after 7 el. (3 buf.), node 5 after 2 el. (1 buf.) | 0.02 | 50.3% | 50.1% | 50.2% | 51.3% | 51.8% | 52.7% | 51.9% | 49.7% | 50.8% | 50.2% | 49.4% | 50.2% |
| node 7: node 1 after 7 el. (3 buf.), node 3 after 10 el. (5 buf.) | 0.91 | 49.7% | 77.1% | 77.1% | 77.1% | 54.5% | 51.8% | 50.1% | 54.4% | 56.9% | 50.0% | 52.4% | 51.0% |
| node 8: node 2 after 8 el. (4 buf.), node 9 after 12 el. (6 buf.), node 4 after 5 el. (2 buf.) | 0.04 | 49.7% | 54.4% | 54.4% | 54.5% | 50.6% | 50.5% | 51.4% | 58.0% | 61.9% | 49.8% | 50.1% | 50.4% |
| node 9: node 4 after 8 el. (4 buf.), node 7 after 5 el. (2 buf.), node 0 after 6 el. (3 buf.) | 0.03 | 50.1% | 50.4% | 54.4% | 54.5% | 54.6% | 50.8% | 51.1% | 51.6% | 54.0% | 50.4% | 50.4% | 50.0% |
| node 10: node 9 after 3 el. (1 buf.), node 3 after 4 el. (2 buf.), node 3 after 9 el. (4 buf.) | 0.09 | 53.9% | 53.9% | 57.5% | 56.9% | 56.0% | 51.1% | 50.6% | 56.5% | 55.5% | 52.4% | 51.5% | 49.7% |
| node 11: node 3 after 3 el. (1 buf.), node 8 after 8 el. (4 buf.) | 0.02 | 53.1% | 53.2% | 53.1% | 50.3% | 50.4% | 50.6% | 50.8% | 56.8% | 51.1% | 72.4% | 50.1% | 50.9% |
| all reservoirs | 1.65 | 72.7% | 78.0% | 78.7% | 77.2% | 66.3% | 55.3% | 52.5% | 73.8% | 73.1% | 72.6% | 73.5% | 50.7% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 50.1% | 49.5% | 50.5% | 49.8% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + node 3 after 2 el. (1 buf.) | 4.03% | 4.95% | nan% |
| node 1: input + node 0 after 8 el. (4 buf.) | 4.10% | 4.83% | nan% |
| node 2: input + node 1 after 5 el. (2 buf.) | 4.11% | 6.46% | nan% |
| node 3: input + node 2 after 3 el. (1 buf.) | 4.56% | 6.86% | nan% |
| node 4: node 2 after 10 el. (5 buf.), node 1 after 2 el. (1 buf.), node 11 after 12 el. (6 buf.) | 12.04% | 19.73% | nan% |
| node 5: node 0 after 13 el. (6 buf.), node 1 after 14 el. (7 buf.), node 3 after 11 el. (5 buf.) | 5.58% | 8.30% | nan% |
| node 6: node 10 after 7 el. (3 buf.), node 5 after 2 el. (1 buf.) | 18.74% | 30.02% | nan% |
| node 7: node 1 after 7 el. (3 buf.), node 3 after 10 el. (5 buf.) | 6.00% | 9.01% | nan% |
| node 8: node 2 after 8 el. (4 buf.), node 9 after 12 el. (6 buf.), node 4 after 5 el. (2 buf.) | 15.75% | 26.02% | nan% |
| node 9: node 4 after 8 el. (4 buf.), node 7 after 5 el. (2 buf.), node 0 after 6 el. (3 buf.) | 12.90% | 20.75% | nan% |
| node 10: node 9 after 3 el. (1 buf.), node 3 after 4 el. (2 buf.), node 3 after 9 el. (4 buf.) | 13.77% | 21.16% | nan% |
| node 11: node 3 after 3 el. (1 buf.), node 8 after 8 el. (4 buf.) | 16.74% | 27.79% | nan% |
