# Streaming experiment, variant n6, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input +  | 2.00 | 100.0% | 100.0% | 49.7% | 49.7% | 49.9% | 50.0% | 49.8% | 49.8% | 50.4% | 50.1% | 50.2% | 50.2% |
| node 1: node 0 after 40 el. (0 buf.) | 11.98 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 97.7% | 96.8% | 54.6% | 92.3% | 52.7% | 52.1% | 50.7% |
| node 2: node 0 after 17 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 7 el. (0 buf.) | 0.00 | 49.7% | 50.1% | 50.6% | 50.2% | 50.4% | 49.9% | 50.0% | 50.1% | 50.7% | 50.1% | 49.9% | 49.9% |
| node 3: node 0 after 23 el. (0 buf.), node 0 after 15 el. (0 buf.), node 0 after 5 el. (0 buf.) | 0.00 | 49.8% | 50.1% | 50.0% | 50.4% | 49.9% | 50.1% | 49.9% | 50.2% | 49.7% | 49.6% | 50.1% | 50.2% |
| node 4: node 0 after 17 el. (0 buf.), node 0 after 13 el. (0 buf.), node 0 after 7 el. (0 buf.) | 0.00 | 50.0% | 50.0% | 49.6% | 49.8% | 49.8% | 56.2% | 50.1% | 50.1% | 75.0% | 49.6% | 75.1% | 49.9% |
| node 5: node 0 after 21 el. (0 buf.), node 0 after 7 el. (0 buf.) | 0.74 | 50.1% | 50.1% | 50.1% | 50.2% | 50.2% | 74.8% | 50.0% | 50.1% | 50.0% | 49.8% | 50.1% | 50.0% |
| node 6: node 0 after 12 el. (0 buf.), node 0 after 24 el. (0 buf.), node 0 after 4 el. (0 buf.) | 0.00 | 50.1% | 50.0% | 50.0% | 49.9% | 50.0% | 50.1% | 49.9% | 49.7% | 50.1% | 50.0% | 49.8% | 50.1% |
| node 7: node 0 after 19 el. (0 buf.), node 0 after 23 el. (0 buf.), node 0 after 12 el. (0 buf.) | 0.00 | 50.0% | 50.1% | 50.0% | 50.2% | 49.5% | 49.6% | 50.4% | 50.0% | 74.9% | 50.2% | 50.0% | 50.3% |
| node 8: node 0 after 3 el. (0 buf.), node 0 after 25 el. (0 buf.) | 0.00 | 50.0% | 49.8% | 50.5% | 50.4% | 50.5% | 50.1% | 49.9% | 50.1% | 50.2% | 50.2% | 50.4% | 50.4% |
| node 9: node 0 after 8 el. (0 buf.), node 0 after 12 el. (0 buf.) | 1.82 | 50.0% | 49.9% | 75.1% | 81.4% | 81.2% | 49.8% | 49.7% | 49.9% | 81.2% | 50.1% | 49.9% | 50.1% |
| node 10: node 0 after 11 el. (0 buf.), node 0 after 9 el. (0 buf.) | 0.00 | 49.9% | 49.9% | 49.9% | 49.9% | 49.8% | 49.8% | 49.9% | 49.9% | 49.8% | 50.0% | 50.1% | 49.9% |
| node 11: node 0 after 5 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.00 | 50.4% | 50.1% | 50.1% | 49.9% | 49.9% | 50.5% | 50.5% | 49.8% | 50.2% | 50.1% | 50.1% | 50.0% |
| node 12: node 6 after 5 el. (0 buf.), node 11 after 3 el. (0 buf.) | 0.00 | 49.9% | 50.1% | 50.2% | 50.0% | 49.8% | 50.1% | 50.2% | 50.0% | 49.8% | 50.4% | 49.8% | 49.6% |
| node 13: node 11 after 5 el. (0 buf.), node 8 after 5 el. (0 buf.) | 0.73 | 50.3% | 50.1% | 50.1% | 50.3% | 50.3% | 74.7% | 74.8% | 49.8% | 50.1% | 49.7% | 50.6% | 50.2% |
| node 14: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 6.96 | 99.2% | 99.6% | 99.3% | 99.3% | 96.6% | 83.0% | 77.2% | 52.6% | 82.5% | 51.0% | 51.0% | 50.4% |
| all reservoirs | 12.38 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 99.9% | 98.9% | 57.4% | 100.0% | 54.0% | 80.9% | 52.2% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 49.5% | 49.4% | 50.0% | 50.6% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input +  | 0.00% | 0.00% | nan% |
| node 1: node 0 after 40 el. (0 buf.) | 1.96% | 1.46% | nan% |
| node 2: node 0 after 17 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 7 el. (0 buf.) | 0.32% | 0.11% | nan% |
| node 3: node 0 after 23 el. (0 buf.), node 0 after 15 el. (0 buf.), node 0 after 5 el. (0 buf.) | 0.52% | 0.61% | nan% |
| node 4: node 0 after 17 el. (0 buf.), node 0 after 13 el. (0 buf.), node 0 after 7 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 5: node 0 after 21 el. (0 buf.), node 0 after 7 el. (0 buf.) | 0.43% | 0.00% | nan% |
| node 6: node 0 after 12 el. (0 buf.), node 0 after 24 el. (0 buf.), node 0 after 4 el. (0 buf.) | 0.02% | 0.00% | nan% |
| node 7: node 0 after 19 el. (0 buf.), node 0 after 23 el. (0 buf.), node 0 after 12 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 8: node 0 after 3 el. (0 buf.), node 0 after 25 el. (0 buf.) | 0.30% | 0.00% | nan% |
| node 9: node 0 after 8 el. (0 buf.), node 0 after 12 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 10: node 0 after 11 el. (0 buf.), node 0 after 9 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 11: node 0 after 5 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 12: node 6 after 5 el. (0 buf.), node 11 after 3 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 13: node 11 after 5 el. (0 buf.), node 8 after 5 el. (0 buf.) | 0.11% | 0.14% | nan% |
| node 14: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 1.76% | 1.63% | nan% |
