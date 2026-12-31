# Streaming experiment, variant y9, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (12, 13; 6, 6) | 4.11 | 91.8% | 91.6% | 88.9% | 88.5% | 86.9% | 73.1% | 63.4% | 79.6% | 77.0% | 52.2% | 50.0% |
| reservoir 1 (24, 25; 12, 12) | 7.75 | 92.3% | 93.2% | 98.5% | 97.9% | 98.8% | 94.5% | 73.5% | 84.1% | 86.6% | 50.8% | 49.9% |
| all reservoirs | 8.21 | 95.9% | 97.2% | 98.8% | 97.7% | 97.9% | 95.7% | 80.1% | 86.5% | 87.6% | 50.4% | 49.6% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.1% | 50.0% | 49.5% | 49.3% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (12, 13; 6, 6) | 4.52% | 2.40% | nan% |
| 1 (24, 25; 12, 12) | 1.71% | 0.78% | nan% |
