# Streaming experiment, variant y11, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (24, 25; 8, 8) | 2.63 | 70.4% | 74.2% | 77.4% | 79.4% | 79.8% | 71.4% | 63.7% | 49.9% | 70.9% | 50.1% | 49.7% |
| reservoir 1 (24, 25; 24, 25) | 6.89 | 97.3% | 97.1% | 93.6% | 92.1% | 90.8% | 88.5% | 80.2% | 52.4% | 79.6% | 50.8% | 49.5% |
| all reservoirs | 7.35 | 97.3% | 97.1% | 94.4% | 94.3% | 93.2% | 88.7% | 81.9% | 50.7% | 84.3% | 50.6% | 49.5% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.1% | 50.0% | 50.4% | 50.0% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (24, 25; 8, 8) | 7.06% | 13.08% | nan% |
| 1 (24, 25; 24, 25) | 0.92% | 0.78% | nan% |
