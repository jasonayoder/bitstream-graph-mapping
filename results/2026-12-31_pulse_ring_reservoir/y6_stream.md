# Streaming experiment, variant y6, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (17, 18; 13, 13) | 5.83 | 91.4% | 94.9% | 94.4% | 92.3% | 87.6% | 84.8% | 69.1% | 55.7% | 79.0% | 49.6% | 51.1% |
| reservoir 1 (17, 18; 17, 18) | 5.41 | 93.6% | 93.5% | 92.4% | 92.2% | 88.1% | 81.7% | 69.2% | 69.3% | 77.4% | 52.9% | 51.0% |
| all reservoirs | 6.62 | 95.4% | 96.7% | 95.9% | 94.8% | 91.0% | 87.4% | 73.1% | 74.1% | 80.2% | 53.8% | 50.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.8% | 49.4% | 49.7% | 50.0% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (17, 18; 13, 13) | 2.15% | 0.71% | nan% |
| 1 (17, 18; 17, 18) | 1.71% | 0.29% | nan% |
