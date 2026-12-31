# Streaming experiment, variant y4, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reservoir 0 (17, 18; 4, 4) | 0.96 | 64.3% | 64.0% | 64.7% | 64.6% | 68.3% | 64.7% | 52.9% | 50.7% | 52.0% | 49.9% | 49.8% |
| reservoir 1 (17, 18; 9, 9) | 5.96 | 96.2% | 96.5% | 96.3% | 95.8% | 95.7% | 86.3% | 70.4% | 85.2% | 87.5% | 46.3% | 49.3% |
| all reservoirs | 6.07 | 96.1% | 96.6% | 96.3% | 95.8% | 95.7% | 86.5% | 71.1% | 85.5% | 87.0% | 49.6% | 49.9% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.5% | 50.1% | 50.1% | 49.2% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| 0 (17, 18; 4, 4) | 17.75% | 35.85% | nan% |
| 1 (17, 18; 9, 9) | 1.99% | 0.75% | nan% |
