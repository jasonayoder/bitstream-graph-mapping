# Streaming experiment, variant y5, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (17, 18; 6, 6) | 5.74 | 90.0% | 88.7% | 95.3% | 94.1% | 93.3% | 87.1% | 66.1% | 69.4% | 83.5% | 50.4% | 50.3% |
| reservoir 1 (20, 7; 10, 4) | 1.02 | 67.8% | 67.8% | 67.8% | 65.0% | 64.6% | 59.7% | 54.4% | 61.7% | 52.8% | 52.8% | 51.1% |
| all reservoirs | 5.87 | 90.7% | 90.6% | 95.8% | 94.5% | 93.7% | 87.7% | 66.6% | 63.3% | 83.3% | 53.2% | 51.4% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.2% | 50.1% | 49.9% | 50.4% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (17, 18; 6, 6) | 4.74% | 3.18% | nan% |
| 1 (20, 7; 10, 4) | 11.74% | 18.89% | nan% |
