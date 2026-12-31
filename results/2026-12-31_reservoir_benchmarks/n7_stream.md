# Streaming experiment, variant n7, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input +  | 2.00 | 100.0% | 100.0% | 50.3% | 50.0% | 50.1% | 50.1% | 50.1% | 49.8% | 50.2% | 50.0% | 49.9% | 50.2% |
| node 1: node 0 after 40 el. (0 buf.) | 12.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 53.6% | 51.7% | 45.1% | 50.0% | 50.1% |
| node 2: node 0 after 9 el. (0 buf.), node 0 after 4 el. (0 buf.), node 0 after 13 el. (0 buf.) | 0.03 | 53.7% | 53.7% | 53.6% | 52.9% | 52.5% | 50.5% | 50.2% | 53.8% | 52.6% | 53.7% | 68.2% | 50.2% |
| node 3: node 0 after 21 el. (0 buf.), node 0 after 15 el. (0 buf.) | 0.00 | 49.9% | 50.0% | 50.1% | 50.0% | 50.0% | 49.9% | 49.9% | 50.0% | 50.0% | 49.5% | 49.8% | 50.0% |
| node 4: node 0 after 8 el. (0 buf.), node 0 after 11 el. (0 buf.) | 0.00 | 50.1% | 50.0% | 50.1% | 50.1% | 50.1% | 49.7% | 49.7% | 100.0% | 100.0% | 50.1% | 50.0% | 50.1% |
| node 5: node 0 after 25 el. (0 buf.), node 0 after 4 el. (0 buf.), node 0 after 17 el. (0 buf.) | 0.00 | 50.1% | 50.0% | 49.9% | 50.1% | 50.0% | 50.0% | 50.2% | 50.0% | 50.2% | 49.9% | 49.8% | 50.4% |
| node 6: node 0 after 20 el. (0 buf.), node 0 after 15 el. (0 buf.) | 0.57 | 50.2% | 50.2% | 52.2% | 55.8% | 69.0% | 68.6% | 50.8% | 51.3% | 55.8% | 50.9% | 51.8% | 50.3% |
| node 7: node 0 after 20 el. (0 buf.), node 0 after 7 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.03 | 50.3% | 54.7% | 54.8% | 54.7% | 50.5% | 50.2% | 50.0% | 49.5% | 50.6% | 50.4% | 50.3% | 53.0% |
| node 8: node 0 after 9 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.00 | 50.0% | 50.1% | 50.1% | 50.0% | 50.2% | 50.0% | 50.2% | 49.9% | 50.0% | 49.8% | 49.6% | 49.8% |
| node 9: node 0 after 21 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 23 el. (0 buf.) | 0.00 | 50.4% | 50.4% | 50.6% | 50.4% | 50.4% | 50.5% | 50.5% | 50.3% | 50.4% | 50.4% | 50.0% | 50.0% |
| node 10: node 0 after 21 el. (0 buf.), node 0 after 8 el. (0 buf.) | 0.00 | 50.5% | 50.5% | 50.1% | 50.1% | 49.9% | 50.5% | 50.6% | 50.6% | 50.6% | 50.1% | 49.8% | 49.3% |
| node 11: node 0 after 4 el. (0 buf.), node 0 after 21 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.00 | 49.9% | 50.0% | 50.2% | 50.2% | 50.6% | 50.1% | 50.0% | 50.2% | 50.1% | 50.0% | 50.0% | 49.9% |
| node 12: node 11 after 4 el. (0 buf.), node 10 after 3 el. (0 buf.) | 0.00 | 50.2% | 50.2% | 49.4% | 49.2% | 48.9% | 51.4% | 51.2% | 50.0% | 50.5% | 50.2% | 50.5% | 50.6% |
| node 13: node 8 after 3 el. (0 buf.), node 5 after 4 el. (0 buf.) | 0.01 | 49.9% | 50.2% | 50.3% | 51.0% | 51.1% | 50.3% | 51.9% | 50.0% | 51.3% | 50.0% | 50.0% | 49.7% |
| node 14: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 2.14 | 73.4% | 72.8% | 70.8% | 71.0% | 71.4% | 70.3% | 66.5% | 51.2% | 61.7% | 50.2% | 50.4% | 49.9% |
| all reservoirs | 12.05 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 54.8% | 68.2% | 51.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 52.9% | 51.7% | 45.0% | 50.0% | 49.5% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input +  | 0.00% | 0.00% | nan% |
| node 1: node 0 after 40 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 2: node 0 after 9 el. (0 buf.), node 0 after 4 el. (0 buf.), node 0 after 13 el. (0 buf.) | 3.04% | 0.61% | nan% |
| node 3: node 0 after 21 el. (0 buf.), node 0 after 15 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 4: node 0 after 8 el. (0 buf.), node 0 after 11 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 5: node 0 after 25 el. (0 buf.), node 0 after 4 el. (0 buf.), node 0 after 17 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 6: node 0 after 20 el. (0 buf.), node 0 after 15 el. (0 buf.) | 3.41% | 1.11% | nan% |
| node 7: node 0 after 20 el. (0 buf.), node 0 after 7 el. (0 buf.), node 0 after 16 el. (0 buf.) | 3.09% | 0.80% | nan% |
| node 8: node 0 after 9 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.29% | 0.00% | nan% |
| node 9: node 0 after 21 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 23 el. (0 buf.) | 0.78% | 0.00% | nan% |
| node 10: node 0 after 21 el. (0 buf.), node 0 after 8 el. (0 buf.) | 0.28% | 0.00% | nan% |
| node 11: node 0 after 4 el. (0 buf.), node 0 after 21 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 12: node 11 after 4 el. (0 buf.), node 10 after 3 el. (0 buf.) | 0.71% | 0.00% | nan% |
| node 13: node 8 after 3 el. (0 buf.), node 5 after 4 el. (0 buf.) | 2.92% | 0.96% | nan% |
| node 14: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 5.23% | 8.45% | nan% |
