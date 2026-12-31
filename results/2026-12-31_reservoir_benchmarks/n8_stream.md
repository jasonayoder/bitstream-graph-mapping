# Streaming experiment, variant n8, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input +  | 2.00 | 100.0% | 100.0% | 50.0% | 49.6% | 49.9% | 50.0% | 50.2% | 49.6% | 50.2% | 49.6% | 50.0% | 49.8% |
| node 1: node 0 after 40 el. (0 buf.) | 12.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.2% | 49.9% | 49.7% | 49.7% | 49.4% |
| node 2: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.) | 0.00 | 50.2% | 49.6% | 50.0% | 50.0% | 50.0% | 50.3% | 50.2% | 100.0% | 100.0% | 50.1% | 62.2% | 50.0% |
| node 3: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.) | 0.00 | 50.4% | 49.8% | 50.3% | 49.8% | 50.2% | 50.4% | 50.1% | 49.8% | 49.9% | 49.4% | 49.8% | 50.1% |
| node 4: node 0 after 4 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.00 | 50.2% | 50.3% | 49.9% | 49.9% | 50.2% | 49.8% | 49.9% | 49.5% | 49.6% | 50.4% | 49.6% | 49.9% |
| node 5: node 0 after 4 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.00 | 50.2% | 50.4% | 50.4% | 50.3% | 50.0% | 50.5% | 50.2% | 49.4% | 50.0% | 50.1% | 49.8% | 50.0% |
| node 6: node 0 after 4 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.47 | 70.1% | 69.9% | 69.6% | 51.0% | 49.8% | 50.4% | 50.6% | 50.2% | 50.4% | 51.3% | 49.6% | 49.7% |
| node 7: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 12 el. (0 buf.) | 0.14 | 56.3% | 55.6% | 59.0% | 57.4% | 52.8% | 50.2% | 50.2% | 56.7% | 68.4% | 68.6% | 68.9% | 50.7% |
| node 8: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.00 | 50.4% | 50.0% | 50.0% | 49.8% | 50.0% | 49.7% | 50.4% | 73.9% | 49.8% | 50.6% | 51.0% | 50.2% |
| node 9: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.00 | 49.8% | 50.2% | 50.3% | 50.5% | 51.5% | 51.4% | 49.8% | 50.3% | 51.4% | 51.0% | 50.1% | 51.2% |
| node 10: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.00 | 50.0% | 49.9% | 50.0% | 50.1% | 49.6% | 49.8% | 50.3% | 74.5% | 50.1% | 49.7% | 50.1% | 50.0% |
| node 11: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.00 | 46.6% | 50.1% | 49.8% | 49.8% | 49.8% | 50.1% | 50.1% | 50.5% | 50.3% | 49.7% | 56.1% | 50.0% |
| node 12: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.02 | 50.9% | 51.8% | 52.3% | 54.0% | 53.6% | 51.4% | 50.4% | 52.4% | 52.7% | 52.0% | 52.2% | 52.1% |
| node 13: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.00 | 50.4% | 49.8% | 50.1% | 50.1% | 50.1% | 50.1% | 50.1% | 49.6% | 49.6% | 49.9% | 50.3% | 50.2% |
| node 14: node 0 after 4 el. (0 buf.), node 0 after 16 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.05 | 55.8% | 55.7% | 55.6% | 51.5% | 51.5% | 51.3% | 50.4% | 50.7% | 50.3% | 51.0% | 50.9% | 53.0% |
| node 15: node 0 after 4 el. (0 buf.), node 0 after 16 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.00 | 50.1% | 50.9% | 50.8% | 50.1% | 50.4% | 50.3% | 50.1% | 50.3% | 49.7% | 49.9% | 50.1% | 49.8% |
| node 16: node 0 after 4 el. (0 buf.), node 0 after 20 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.01 | 53.4% | 53.2% | 53.1% | 49.5% | 50.8% | 50.8% | 49.9% | 50.0% | 50.1% | 50.7% | 49.8% | 49.8% |
| node 17: node 2 after 1 el. (0 buf.), node 2 after 9 el. (0 buf.) | 0.00 | 50.3% | 50.0% | 49.9% | 49.7% | 49.7% | 50.2% | 50.2% | 49.7% | 50.0% | 49.8% | 100.0% | 50.0% |
| node 18: node 7 after 1 el. (0 buf.), node 2 after 13 el. (0 buf.) | 0.00 | 50.1% | 50.2% | 50.0% | 50.4% | 50.1% | 49.9% | 50.1% | 50.1% | 50.3% | 49.8% | 50.1% | 50.1% |
| node 19: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 2.26 | 71.1% | 74.6% | 73.6% | 73.6% | 72.7% | 70.5% | 65.7% | 50.1% | 50.2% | 49.8% | 49.8% | 49.9% |
| all reservoirs | 12.07 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 72.1% | 100.0% | 52.2% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.9% | 50.0% | 50.0% | 49.7% | 49.3% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input +  | 0.00% | 0.00% | nan% |
| node 1: node 0 after 40 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 2: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 3: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.) | 0.00% | 0.02% | nan% |
| node 4: node 0 after 4 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 5: node 0 after 4 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 6: node 0 after 4 el. (0 buf.), node 0 after 24 el. (0 buf.) | 2.41% | 1.11% | nan% |
| node 7: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 12 el. (0 buf.) | 1.65% | 0.54% | nan% |
| node 8: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 16 el. (0 buf.) | 1.01% | 0.11% | nan% |
| node 9: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 20 el. (0 buf.) | 0.91% | 0.87% | nan% |
| node 10: node 0 after 4 el. (0 buf.), node 0 after 8 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.48% | 0.07% | nan% |
| node 11: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 16 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 12: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 20 el. (0 buf.) | 3.28% | 1.23% | nan% |
| node 13: node 0 after 4 el. (0 buf.), node 0 after 12 el. (0 buf.), node 0 after 24 el. (0 buf.) | 0.60% | 0.07% | nan% |
| node 14: node 0 after 4 el. (0 buf.), node 0 after 16 el. (0 buf.), node 0 after 20 el. (0 buf.) | 5.34% | 3.95% | nan% |
| node 15: node 0 after 4 el. (0 buf.), node 0 after 16 el. (0 buf.), node 0 after 24 el. (0 buf.) | 2.12% | 1.38% | nan% |
| node 16: node 0 after 4 el. (0 buf.), node 0 after 20 el. (0 buf.), node 0 after 24 el. (0 buf.) | 4.42% | 2.54% | nan% |
| node 17: node 2 after 1 el. (0 buf.), node 2 after 9 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 18: node 7 after 1 el. (0 buf.), node 2 after 13 el. (0 buf.) | 0.00% | 0.00% | nan% |
| node 19: input + own after 24 el. (12 buf.), own after 25 el. (12 buf.) | 3.83% | 6.59% | nan% |
