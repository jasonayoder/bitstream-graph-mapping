# Streaming experiment, variant y1, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (20, 7; 5, 2) | 0.06 | 56.7% | 57.0% | 54.8% | 50.0% | 50.2% | 50.5% | 50.1% | 50.2% | 50.6% | 49.7% | 50.0% |
| reservoir 1 (17, 18; 4, 4) | 1.65 | 85.9% | 86.2% | 81.7% | 50.3% | 53.0% | 59.4% | 50.2% | 50.2% | 51.2% | 50.0% | 49.9% |
| reservoir 2 (13, 9; 3, 2) | 0.09 | 57.6% | 57.6% | 56.5% | 50.3% | 50.1% | 49.8% | 50.2% | 50.4% | 50.6% | 50.0% | 49.6% |
| reservoir 3 (17, 18; 0, 0) | 0.03 | 53.8% | 54.4% | 55.0% | 50.0% | 50.1% | 50.1% | 50.2% | 50.3% | 50.1% | 50.2% | 49.5% |
| all reservoirs | 1.68 | 86.1% | 86.3% | 82.2% | 50.3% | 51.8% | 57.2% | 50.4% | 50.2% | 51.0% | 50.2% | 49.6% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.9% | 49.6% | 49.1% | 49.6% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (20, 7; 5, 2) | 25.00% | 40.52% | 21.41% |
| 1 (17, 18; 4, 4) | 9.40% | 12.31% | 2.11% |
| 2 (13, 9; 3, 2) | 27.45% | 43.19% | 19.59% |
| 3 (17, 18; 0, 0) | 27.28% | 48.37% | 49.30% |
