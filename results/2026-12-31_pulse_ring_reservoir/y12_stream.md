# Streaming experiment, variant y12, board C: 4,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 2,400 sequences, tested on the other 1,600 (81,600 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (17, 18; 9, 9) | 4.73 | 91.1% | 91.6% | 89.3% | 86.3% | 86.9% | 78.4% | 68.6% | 79.1% | 75.3% | 50.2% | 50.0% |
| reservoir 1 (48, 49; 24, 24) | 8.90 | 95.3% | 97.5% | 97.5% | 97.6% | 87.4% | 88.4% | 91.6% | 50.1% | 82.5% | 49.9% | 50.0% |
| all reservoirs | 9.38 | 95.3% | 97.5% | 97.5% | 97.6% | 94.3% | 90.1% | 91.4% | 78.6% | 87.8% | 50.2% | 49.9% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.2% | 50.3% | 50.2% | 50.3% |

(Recall and task columns: share of test points correct.)

## Repeatability

200 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (17, 18; 9, 9) | 4.24% | 3.41% | nan% |
| 1 (48, 49; 24, 24) | 0.89% | 1.46% | nan% |
