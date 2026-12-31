# Streaming experiment, variant n9, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input +  | 2.00 | 100.0% | 100.0% | 49.9% | 49.7% | 50.3% | 49.9% | 50.3% | 49.9% | 50.6% | 50.2% | 50.2% | 49.8% |
| node 1: node 0 after 3 el. (0 buf.) | 3.00 | 100.0% | 100.0% | 100.0% | 49.9% | 49.7% | 49.8% | 49.8% | 50.1% | 50.4% | 49.9% | 49.9% | 50.0% |
| node 2: node 1 after 3 el. (0 buf.) | 3.00 | 49.9% | 100.0% | 100.0% | 100.0% | 50.0% | 50.1% | 49.8% | 50.1% | 49.9% | 49.7% | 50.2% | 50.3% |
| node 3: node 2 after 3 el. (0 buf.) | 3.00 | 49.7% | 50.0% | 100.0% | 100.0% | 100.0% | 50.1% | 49.8% | 49.8% | 50.2% | 49.8% | 50.2% | 50.1% |
| node 4: node 3 after 3 el. (0 buf.) | 3.00 | 50.3% | 49.7% | 50.0% | 100.0% | 100.0% | 49.9% | 50.1% | 49.7% | 50.3% | 50.1% | 49.9% | 49.8% |
| node 5: node 4 after 3 el. (0 buf.) | 3.00 | 49.6% | 50.4% | 49.7% | 49.8% | 100.0% | 100.0% | 50.2% | 50.0% | 50.3% | 50.1% | 49.9% | 49.9% |
| node 6: node 5 after 3 el. (0 buf.) | 3.00 | 49.8% | 49.6% | 50.3% | 49.7% | 49.9% | 100.0% | 49.9% | 49.9% | 50.3% | 49.8% | 50.0% | 50.0% |
| node 7: node 6 after 3 el. (0 buf.) | 3.00 | 49.9% | 49.7% | 50.2% | 50.4% | 49.8% | 100.0% | 100.0% | 50.3% | 50.2% | 49.7% | 50.0% | 50.2% |
| node 8: node 7 after 3 el. (0 buf.) | 3.00 | 50.2% | 49.9% | 49.6% | 49.9% | 50.5% | 49.9% | 100.0% | 50.2% | 50.2% | 49.7% | 50.0% | 50.1% |
| node 9: node 8 after 3 el. (0 buf.) | 3.00 | 50.2% | 50.1% | 50.0% | 49.7% | 49.9% | 50.2% | 100.0% | 49.9% | 50.2% | 49.9% | 50.2% | 50.0% |
| node 10: node 9 after 3 el. (0 buf.) | 3.00 | 50.3% | 50.2% | 50.3% | 49.7% | 49.7% | 50.2% | 49.9% | 50.1% | 50.1% | 50.6% | 49.7% | 50.2% |
| node 11: node 1 directly, node 2 directly | 0.00 | 50.0% | 50.1% | 50.1% | 50.0% | 49.6% | 50.1% | 50.0% | 100.0% | 50.0% | 50.0% | 50.5% | 50.4% |
| node 12: node 1 directly, node 3 directly | 0.00 | 49.8% | 49.8% | 50.0% | 49.8% | 49.8% | 49.9% | 50.5% | 50.5% | 50.5% | 49.9% | 49.8% | 49.6% |
| node 13: node 1 directly, node 4 directly | 0.00 | 50.0% | 49.6% | 49.8% | 49.8% | 50.2% | 50.4% | 50.0% | 50.1% | 49.7% | 49.8% | 50.1% | 49.9% |
| node 14: node 1 directly, node 5 directly | 0.00 | 50.3% | 50.1% | 49.8% | 50.0% | 50.1% | 50.4% | 50.1% | 49.9% | 50.1% | 49.9% | 50.3% | 49.9% |
| node 15: node 1 directly, node 6 directly | 0.00 | 50.4% | 50.3% | 50.0% | 50.1% | 50.2% | 50.0% | 49.5% | 49.9% | 49.9% | 50.1% | 50.0% | 49.8% |
| node 16: node 1 directly, node 2 directly, node 3 directly | 0.00 | 50.2% | 49.9% | 49.7% | 49.8% | 50.2% | 49.8% | 49.7% | 50.0% | 49.9% | 100.0% | 50.5% | 50.0% |
| node 17: node 1 directly, node 2 directly, node 4 directly | 0.00 | 49.7% | 49.8% | 49.9% | 50.4% | 49.9% | 50.0% | 49.9% | 49.7% | 49.8% | 49.9% | 50.0% | 50.0% |
| node 18: node 1 directly, node 2 directly, node 5 directly | 0.00 | 50.5% | 50.4% | 50.5% | 49.9% | 50.1% | 50.3% | 50.3% | 49.9% | 49.7% | 49.7% | 50.1% | 50.0% |
| node 19: node 1 directly, node 2 directly, node 6 directly | 0.00 | 49.8% | 49.9% | 49.9% | 49.9% | 50.1% | 50.4% | 50.3% | 50.0% | 49.9% | 50.3% | 49.9% | 49.9% |
| node 20: node 1 directly, node 3 directly, node 4 directly | 0.00 | 49.9% | 49.9% | 50.6% | 50.1% | 49.9% | 50.3% | 49.8% | 50.4% | 49.8% | 49.8% | 50.0% | 49.8% |
| node 21: node 1 directly, node 3 directly, node 5 directly | 0.00 | 49.8% | 49.9% | 49.9% | 50.3% | 50.1% | 49.8% | 49.7% | 49.5% | 50.0% | 50.0% | 49.9% | 49.8% |
| node 22: node 1 directly, node 3 directly, node 6 directly | 0.00 | 49.7% | 50.4% | 50.1% | 49.7% | 49.9% | 49.7% | 49.8% | 50.0% | 50.2% | 50.0% | 49.7% | 50.1% |
| node 23: node 1 directly, node 4 directly, node 5 directly | 0.00 | 49.9% | 49.9% | 50.2% | 50.0% | 50.4% | 50.4% | 50.2% | 50.2% | 49.7% | 49.9% | 49.9% | 50.0% |
| node 24: node 1 directly, node 4 directly, node 6 directly | 0.00 | 49.8% | 49.9% | 49.9% | 49.8% | 50.0% | 50.5% | 49.9% | 50.0% | 49.9% | 50.0% | 49.9% | 50.0% |
| node 25: node 1 directly, node 5 directly, node 6 directly | 0.00 | 50.4% | 50.1% | 50.2% | 50.0% | 49.9% | 50.0% | 50.1% | 50.1% | 50.1% | 50.0% | 49.9% | 49.9% |
| node 26: node 11 directly, node 3 directly, node 4 directly | 0.00 | 50.3% | 50.1% | 50.0% | 50.0% | 49.9% | 50.1% | 50.0% | 50.4% | 50.0% | 50.6% | 100.0% | 50.2% |
| node 27: node 16 directly, node 4 directly, node 5 directly | 0.00 | 49.9% | 49.9% | 50.0% | 50.0% | 50.1% | 49.9% | 50.3% | 50.3% | 50.1% | 50.1% | 50.4% | 100.0% |
| node 28: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 3.17 | 65.5% | 77.1% | 77.0% | 82.8% | 79.7% | 79.1% | 69.1% | 50.2% | 68.1% | 50.1% | 50.1% | 50.1% |
| all reservoirs | 12.07 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 73.8% | 100.0% | 100.0% | 100.0% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.9% | 50.2% | 49.9% | 49.8% | 50.1% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input +  | 0.00% | 0.00% | nan% |
| node 1: node 0 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 2: node 1 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 3: node 2 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 4: node 3 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 5: node 4 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 6: node 5 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 7: node 6 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 8: node 7 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 9: node 8 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 10: node 9 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 11: node 1 directly, node 2 directly | 0.00% | 0.00% | nan% |
| node 12: node 1 directly, node 3 directly | 0.00% | 0.00% | nan% |
| node 13: node 1 directly, node 4 directly | 0.00% | 0.00% | nan% |
| node 14: node 1 directly, node 5 directly | 0.00% | 0.00% | nan% |
| node 15: node 1 directly, node 6 directly | 0.00% | 0.00% | nan% |
| node 16: node 1 directly, node 2 directly, node 3 directly | 0.00% | 0.00% | nan% |
| node 17: node 1 directly, node 2 directly, node 4 directly | 0.00% | 0.00% | nan% |
| node 18: node 1 directly, node 2 directly, node 5 directly | 0.00% | 0.00% | nan% |
| node 19: node 1 directly, node 2 directly, node 6 directly | 0.00% | 0.00% | nan% |
| node 20: node 1 directly, node 3 directly, node 4 directly | 0.00% | 0.00% | nan% |
| node 21: node 1 directly, node 3 directly, node 5 directly | 0.00% | 0.00% | nan% |
| node 22: node 1 directly, node 3 directly, node 6 directly | 0.00% | 0.00% | nan% |
| node 23: node 1 directly, node 4 directly, node 5 directly | 0.00% | 0.00% | nan% |
| node 24: node 1 directly, node 4 directly, node 6 directly | 0.00% | 0.00% | nan% |
| node 25: node 1 directly, node 5 directly, node 6 directly | 0.00% | 0.00% | nan% |
| node 26: node 11 directly, node 3 directly, node 4 directly | 0.00% | 0.00% | nan% |
| node 27: node 16 directly, node 4 directly, node 5 directly | 0.00% | 0.00% | nan% |
| node 28: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 4.68% | 6.33% | nan% |
