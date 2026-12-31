# Streaming experiment, variant b1, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + a&~b(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.47 | 74.0% | 74.0% | 50.4% | 50.6% | 50.9% | 50.6% | 50.2% | 50.5% | 50.2% | 50.0% | 50.0% | 50.2% |
| node 1: input + xor(node 19 after 3 el. (0 buf.), node 14 after 7 el. (0 buf.)) | 0.03 | 55.5% | 55.8% | 50.2% | 50.4% | 50.4% | 50.4% | 50.0% | 50.8% | 50.8% | 49.9% | 50.1% | 50.4% |
| node 2: input + and(node 21 after 3 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 0.29 | 68.9% | 69.2% | 50.4% | 50.6% | 50.8% | 50.7% | 50.3% | 50.2% | 49.9% | 50.0% | 49.8% | 50.0% |
| node 3: input + ~a&b(node 18 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 0.34 | 70.7% | 70.6% | 50.6% | 50.1% | 49.9% | 49.9% | 50.0% | 50.2% | 49.8% | 50.0% | 50.0% | 49.8% |
| node 4: a&~b(node 1 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 0.02 | 52.1% | 52.2% | 52.6% | 52.8% | 52.7% | 50.9% | 50.3% | 50.2% | 50.0% | 50.2% | 50.2% | 49.9% |
| node 5: a&~b(node 1 after 7 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 0.03 | 49.8% | 54.3% | 54.5% | 54.4% | 51.9% | 51.5% | 50.7% | 49.9% | 50.4% | 49.8% | 49.6% | 49.8% |
| node 6: xor(node 9 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.09 | 49.8% | 52.5% | 52.4% | 52.3% | 54.8% | 56.8% | 54.0% | 50.5% | 50.6% | 50.0% | 50.4% | 49.8% |
| node 7: a&~b(node 2 after 3 el. (0 buf.), own after 3 el. (0 buf.)) | 0.23 | 61.8% | 61.8% | 62.0% | 56.0% | 53.6% | 50.7% | 50.1% | 52.7% | 51.6% | 50.8% | 50.8% | 50.1% |
| node 8: and(node 22 after 3 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 0.03 | 50.5% | 50.9% | 51.2% | 51.7% | 50.7% | 50.5% | 50.7% | 50.6% | 51.0% | 50.0% | 50.2% | 50.4% |
| node 9: b(node 8 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 0.31 | 50.7% | 50.3% | 50.4% | 63.9% | 64.1% | 58.2% | 51.7% | 49.9% | 51.5% | 50.0% | 50.2% | 49.6% |
| node 10: a&~b(node 2 after 3 el. (0 buf.), node 13 after 3 el. (0 buf.)) | 0.28 | 55.5% | 55.7% | 55.7% | 59.1% | 59.3% | 50.4% | 51.9% | 50.9% | 50.2% | 49.7% | 50.0% | 50.2% |
| node 11: b(node 5 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.40 | 50.5% | 64.4% | 64.6% | 64.7% | 49.7% | 53.9% | 54.0% | 51.4% | 51.5% | 50.1% | 50.0% | 49.8% |
| node 12: b(node 15 after 3 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 0.26 | 50.3% | 50.0% | 62.4% | 62.6% | 62.8% | 54.1% | 52.4% | 50.2% | 51.8% | 50.2% | 50.0% | 49.6% |
| node 13: b(node 14 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.42 | 50.2% | 65.5% | 65.6% | 65.7% | 50.0% | 54.4% | 54.8% | 51.4% | 51.5% | 50.0% | 50.0% | 50.4% |
| node 14: and(node 9 after 7 el. (0 buf.), node 8 after 3 el. (0 buf.)) | 0.02 | 50.4% | 50.5% | 50.5% | 50.3% | 50.8% | 50.3% | 50.5% | 50.0% | 50.9% | 50.0% | 50.0% | 50.3% |
| node 15: or(node 0 after 3 el. (0 buf.), node 16 after 3 el. (0 buf.)) | 0.39 | 64.6% | 64.7% | 64.9% | 49.8% | 54.6% | 55.0% | 51.7% | 51.6% | 50.1% | 49.7% | 49.6% | 50.4% |
| node 16: ~a&b(node 23 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 0.20 | 50.4% | 49.9% | 50.3% | 58.6% | 59.7% | 58.9% | 53.8% | 50.0% | 52.5% | 49.9% | 50.2% | 49.6% |
| node 17: a(node 6 after 3 el. (0 buf.), node 7 after 7 el. (0 buf.)) | 0.09 | 50.0% | 50.1% | 52.0% | 52.0% | 52.0% | 55.8% | 55.9% | 49.9% | 50.5% | 50.4% | 50.2% | 50.1% |
| node 18: xor(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 0.06 | 50.1% | 54.9% | 54.9% | 54.9% | 51.6% | 53.7% | 52.4% | 52.2% | 52.3% | 50.7% | 50.3% | 50.0% |
| node 19: xor(node 0 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.00 | 51.6% | 51.6% | 51.5% | 50.5% | 50.5% | 50.4% | 50.1% | 50.1% | 50.2% | 50.1% | 50.0% | 50.1% |
| node 20: ~a&b(node 0 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.37 | 64.7% | 64.7% | 64.8% | 49.9% | 50.6% | 52.3% | 52.7% | 50.9% | 49.4% | 49.9% | 50.1% | 49.8% |
| node 21: and(node 13 after 3 el. (0 buf.), node 2 after 7 el. (0 buf.)) | 0.26 | 50.0% | 55.8% | 55.9% | 62.3% | 61.4% | 52.0% | 52.2% | 58.0% | 58.4% | 51.8% | 50.0% | 49.8% |
| node 22: a&~b(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 0.05 | 50.4% | 51.4% | 53.3% | 54.9% | 54.7% | 51.8% | 51.8% | 50.0% | 49.7% | 50.3% | 49.9% | 50.4% |
| node 23: b(node 18 after 3 el. (0 buf.), node 10 after 7 el. (0 buf.)) | 0.30 | 50.4% | 50.5% | 50.4% | 56.5% | 56.5% | 59.9% | 50.6% | 49.9% | 50.3% | 50.0% | 50.0% | 50.4% |
| all reservoirs | 2.45 | 82.0% | 82.5% | 75.4% | 75.7% | 70.3% | 65.2% | 60.4% | 58.2% | 58.9% | 52.1% | 50.6% | 49.5% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.8% | 50.2% | 49.6% | 49.9% | 49.7% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + a&~b(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 18.93% | 36.68% | nan% |
| node 1: input + xor(node 19 after 3 el. (0 buf.), node 14 after 7 el. (0 buf.)) | 26.91% | 46.36% | nan% |
| node 2: input + and(node 21 after 3 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 17.72% | 29.77% | nan% |
| node 3: input + ~a&b(node 18 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 19.81% | 43.12% | nan% |
| node 4: a&~b(node 1 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 21.79% | 40.84% | nan% |
| node 5: a&~b(node 1 after 7 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 24.10% | 49.64% | nan% |
| node 6: xor(node 9 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 21.07% | 47.52% | nan% |
| node 7: a&~b(node 2 after 3 el. (0 buf.), own after 3 el. (0 buf.)) | 16.79% | 28.95% | nan% |
| node 8: and(node 22 after 3 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 2.84% | 9.38% | nan% |
| node 9: b(node 8 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 16.58% | 39.62% | nan% |
| node 10: a&~b(node 2 after 3 el. (0 buf.), node 13 after 3 el. (0 buf.)) | 10.19% | 17.95% | nan% |
| node 11: b(node 5 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 13.78% | 42.64% | nan% |
| node 12: b(node 15 after 3 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 17.59% | 37.46% | nan% |
| node 13: b(node 14 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 15.51% | 43.73% | nan% |
| node 14: and(node 9 after 7 el. (0 buf.), node 8 after 3 el. (0 buf.)) | 1.38% | 4.70% | nan% |
| node 15: or(node 0 after 3 el. (0 buf.), node 16 after 3 el. (0 buf.)) | 15.75% | 44.20% | nan% |
| node 16: ~a&b(node 23 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 17.48% | 38.05% | nan% |
| node 17: a(node 6 after 3 el. (0 buf.), node 7 after 7 el. (0 buf.)) | 20.22% | 46.96% | nan% |
| node 18: xor(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 23.79% | 48.48% | nan% |
| node 19: xor(node 0 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 26.07% | 47.59% | nan% |
| node 20: ~a&b(node 0 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 15.11% | 45.41% | nan% |
| node 21: and(node 13 after 3 el. (0 buf.), node 2 after 7 el. (0 buf.)) | 18.56% | 31.21% | nan% |
| node 22: a&~b(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 14.02% | 24.46% | nan% |
| node 23: b(node 18 after 3 el. (0 buf.), node 10 after 7 el. (0 buf.)) | 10.57% | 24.71% | nan% |
