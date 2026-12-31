# Streaming experiment, variant n3, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + node 9 after 4 el. (2 buf.) | 0.01 | 53.5% | 53.5% | 50.1% | 49.9% | 49.9% | 50.2% | 50.4% | 49.8% | 49.4% | 50.0% | 50.1% | 50.0% |
| node 1: input + node 0 after 5 el. (2 buf.) | 0.14 | 62.4% | 62.4% | 54.3% | 50.3% | 49.6% | 49.9% | 50.6% | 54.2% | 49.8% | 49.8% | 50.4% | 49.6% |
| node 2: input + node 0 after 9 el. (4 buf.) | 0.16 | 62.4% | 62.3% | 55.3% | 55.3% | 49.6% | 49.8% | 50.1% | 50.0% | 49.6% | 50.0% | 50.2% | 49.7% |
| node 3: input + node 1 after 8 el. (4 buf.) | 0.39 | 63.8% | 65.1% | 63.7% | 63.7% | 52.0% | 50.4% | 50.0% | 53.8% | 53.8% | 52.5% | 50.4% | 50.3% |
| node 4: node 0 after 5 el. (2 buf.), node 2 after 3 el. (1 buf.) | 0.24 | 63.0% | 62.9% | 63.0% | 50.8% | 50.8% | 49.8% | 49.6% | 49.7% | 50.1% | 49.6% | 49.9% | 50.2% |
| node 5: node 9 after 8 el. (4 buf.), node 3 after 13 el. (6 buf.), node 4 after 9 el. (4 buf.) | 0.36 | 49.7% | 50.1% | 66.5% | 66.4% | 66.4% | 52.3% | 50.2% | 49.9% | 52.6% | 49.6% | 49.7% | 50.2% |
| node 6: node 9 after 7 el. (3 buf.), node 4 after 7 el. (3 buf.), node 4 after 4 el. (2 buf.) | 0.01 | 50.1% | 52.3% | 52.7% | 52.6% | 51.9% | 50.4% | 49.9% | 53.0% | 53.2% | 50.0% | 50.0% | 50.1% |
| node 7: node 0 after 10 el. (5 buf.), node 6 after 12 el. (6 buf.), node 6 after 8 el. (4 buf.) | 0.06 | 50.1% | 50.2% | 57.1% | 57.1% | 57.1% | 50.1% | 50.4% | 49.8% | 50.0% | 50.6% | 50.2% | 50.4% |
| node 8: node 10 after 6 el. (3 buf.), node 0 after 8 el. (4 buf.), node 4 after 9 el. (4 buf.) | 0.06 | 49.5% | 55.6% | 55.4% | 55.7% | 53.7% | 52.4% | 50.5% | 49.9% | 50.9% | 49.8% | 50.0% | 50.1% |
| node 9: node 6 after 4 el. (2 buf.), node 4 after 4 el. (2 buf.) | 0.00 | 50.0% | 50.9% | 51.1% | 51.2% | 50.4% | 49.8% | 49.9% | 49.8% | 50.2% | 50.0% | 50.0% | 49.8% |
| node 10: node 5 after 10 el. (5 buf.), node 0 after 14 el. (7 buf.) | 0.05 | 50.1% | 50.0% | 51.3% | 54.9% | 54.9% | 52.1% | 50.1% | 49.7% | 52.1% | 50.2% | 49.5% | 49.7% |
| node 11: node 5 after 8 el. (4 buf.), node 3 after 13 el. (6 buf.) | 0.36 | 50.1% | 50.5% | 66.3% | 66.2% | 66.4% | 52.8% | 49.9% | 49.7% | 51.0% | 50.2% | 50.1% | 50.7% |
| all reservoirs | 1.09 | 69.3% | 71.3% | 72.1% | 70.4% | 67.2% | 54.3% | 50.5% | 54.9% | 55.7% | 52.0% | 50.0% | 49.7% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.4% | 48.9% | 50.5% | 50.2% | 49.7% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + node 9 after 4 el. (2 buf.) | 37.00% | 50.00% | nan% |
| node 1: input + node 0 after 5 el. (2 buf.) | 33.74% | 46.38% | nan% |
| node 2: input + node 0 after 9 el. (4 buf.) | 32.66% | 44.34% | nan% |
| node 3: input + node 1 after 8 el. (4 buf.) | 28.89% | 37.64% | nan% |
| node 4: node 0 after 5 el. (2 buf.), node 2 after 3 el. (1 buf.) | 34.34% | 48.24% | nan% |
| node 5: node 9 after 8 el. (4 buf.), node 3 after 13 el. (6 buf.), node 4 after 9 el. (4 buf.) | 29.78% | 39.58% | nan% |
| node 6: node 9 after 7 el. (3 buf.), node 4 after 7 el. (3 buf.), node 4 after 4 el. (2 buf.) | 34.21% | 47.56% | nan% |
| node 7: node 0 after 10 el. (5 buf.), node 6 after 12 el. (6 buf.), node 6 after 8 el. (4 buf.) | 35.37% | 48.24% | nan% |
| node 8: node 10 after 6 el. (3 buf.), node 0 after 8 el. (4 buf.), node 4 after 9 el. (4 buf.) | 32.49% | 43.58% | nan% |
| node 9: node 6 after 4 el. (2 buf.), node 4 after 4 el. (2 buf.) | 36.72% | 48.59% | nan% |
| node 10: node 5 after 10 el. (5 buf.), node 0 after 14 el. (7 buf.) | 31.41% | 41.74% | nan% |
| node 11: node 5 after 8 el. (4 buf.), node 3 after 13 el. (6 buf.) | 31.00% | 41.01% | nan% |
