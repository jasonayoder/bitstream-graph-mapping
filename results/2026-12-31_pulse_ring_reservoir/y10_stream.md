# Streaming experiment, variant y10, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (36, 37; 18, 18) | 7.73 | 95.6% | 95.6% | 88.8% | 88.6% | 89.7% | 89.2% | 88.5% | 49.6% | 50.0% | 50.4% | 50.3% |
| reservoir 1 (48, 49; 24, 24) | 8.98 | 96.3% | 98.0% | 98.1% | 98.2% | 91.3% | 85.6% | 89.0% | 50.5% | 87.1% | 49.6% | 49.8% |
| all reservoirs | 10.14 | 97.6% | 98.2% | 98.1% | 98.2% | 96.2% | 95.0% | 95.2% | 50.5% | 90.1% | 50.0% | 50.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.6% | 49.6% | 50.2% | 49.8% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (36, 37; 18, 18) | 1.54% | 1.83% | nan% |
| 1 (48, 49; 24, 24) | 1.08% | 0.79% | nan% |
