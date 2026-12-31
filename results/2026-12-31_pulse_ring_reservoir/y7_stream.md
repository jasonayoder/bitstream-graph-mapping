# Streaming experiment, variant y7, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (13, 9; 6, 4) | 0.74 | 68.1% | 69.1% | 67.2% | 64.1% | 62.0% | 54.1% | 52.0% | 52.2% | 52.6% | 50.6% | 50.2% |
| reservoir 1 (13, 9; 13, 9) | 1.95 | 79.3% | 79.3% | 79.4% | 76.4% | 71.6% | 60.5% | 55.7% | 76.1% | 68.2% | 48.9% | 50.4% |
| all reservoirs | 2.19 | 80.6% | 80.9% | 80.2% | 77.4% | 73.1% | 61.1% | 55.9% | 76.1% | 68.8% | 51.1% | 50.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.6% | 50.0% | 49.9% | 50.3% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (13, 9; 6, 4) | 17.78% | 22.08% | nan% |
| 1 (13, 9; 13, 9) | 5.43% | 3.01% | nan% |
