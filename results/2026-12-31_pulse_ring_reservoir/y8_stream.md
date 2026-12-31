# Streaming experiment, variant y8, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (8, 11; 4, 5) | 0.63 | 67.3% | 67.1% | 66.9% | 61.4% | 59.4% | 52.3% | 51.9% | 69.4% | 52.9% | 50.4% | 50.2% |
| reservoir 1 (20, 19; 10, 10) | 4.57 | 82.8% | 87.1% | 87.0% | 87.3% | 87.9% | 83.9% | 63.7% | 50.0% | 75.4% | 50.2% | 50.2% |
| all reservoirs | 4.70 | 85.6% | 88.1% | 88.2% | 87.9% | 87.3% | 83.9% | 64.3% | 71.0% | 76.1% | 50.3% | 50.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 50.0% | 49.8% | 50.4% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (8, 11; 4, 5) | 19.63% | 20.12% | nan% |
| 1 (20, 19; 10, 10) | 2.82% | 2.83% | nan% |
