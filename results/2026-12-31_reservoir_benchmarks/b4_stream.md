# Streaming experiment, variant b4, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + xor(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.01 | 52.6% | 52.6% | 50.3% | 49.8% | 49.9% | 49.3% | 50.1% | 50.5% | 50.7% | 49.8% | 50.0% | 50.0% |
| node 1: input + xor(node 19 after 3 el. (0 buf.), node 14 after 7 el. (0 buf.)) | 0.01 | 52.6% | 52.5% | 50.2% | 50.3% | 50.1% | 49.9% | 50.4% | 49.8% | 49.9% | 49.9% | 50.1% | 50.4% |
| node 2: input + xor(node 17 after 3 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 0.00 | 50.3% | 50.6% | 50.1% | 50.3% | 50.1% | 50.2% | 49.9% | 50.2% | 50.4% | 49.9% | 49.8% | 50.9% |
| node 3: input + xor(node 18 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 0.00 | 51.2% | 51.2% | 49.7% | 50.0% | 50.0% | 50.3% | 50.4% | 50.3% | 49.8% | 49.6% | 49.7% | 49.8% |
| node 4: xor(node 1 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 0.00 | 50.3% | 50.1% | 50.3% | 50.4% | 50.4% | 50.0% | 50.1% | 50.0% | 49.6% | 50.1% | 49.5% | 50.2% |
| node 5: xor(node 1 after 7 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 0.00 | 50.4% | 50.1% | 50.1% | 50.3% | 50.3% | 49.9% | 49.8% | 50.0% | 50.1% | 50.1% | 49.5% | 50.0% |
| node 6: xor(node 9 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.00 | 49.9% | 49.8% | 50.5% | 50.3% | 50.4% | 50.3% | 50.4% | 50.3% | 49.5% | 50.1% | 50.0% | 50.1% |
| node 7: xor(node 12 after 3 el. (0 buf.), node 10 after 3 el. (0 buf.)) | 0.00 | 50.0% | 50.3% | 50.0% | 50.1% | 50.1% | 50.1% | 50.1% | 50.0% | 50.1% | 50.0% | 49.8% | 49.7% |
| node 8: xor(node 20 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 0.00 | 51.3% | 51.2% | 51.3% | 50.3% | 50.5% | 50.2% | 50.5% | 50.3% | 50.6% | 50.2% | 50.4% | 50.1% |
| node 9: xor(node 21 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 0.00 | 50.1% | 50.1% | 49.7% | 49.9% | 50.0% | 49.9% | 50.3% | 50.3% | 50.1% | 50.0% | 49.4% | 50.2% |
| node 10: xor(node 15 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 0.00 | 49.8% | 50.0% | 50.2% | 50.3% | 50.3% | 50.4% | 50.1% | 50.4% | 50.3% | 50.1% | 49.3% | 49.8% |
| node 11: xor(node 19 after 7 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.00 | 50.2% | 49.9% | 50.1% | 50.0% | 49.9% | 50.4% | 50.4% | 50.5% | 49.8% | 50.0% | 49.9% | 49.7% |
| node 12: xor(node 18 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 0.00 | 50.3% | 50.1% | 50.2% | 49.9% | 50.3% | 50.4% | 50.0% | 50.2% | 50.0% | 50.2% | 50.6% | 50.2% |
| node 13: xor(node 18 after 3 el. (0 buf.), node 18 after 7 el. (0 buf.)) | 0.00 | 50.1% | 50.3% | 50.1% | 50.1% | 49.9% | 50.1% | 50.3% | 50.5% | 49.8% | 50.1% | 49.7% | 50.2% |
| node 14: xor(node 2 after 7 el. (0 buf.), node 0 after 3 el. (0 buf.)) | 0.00 | 50.0% | 49.8% | 49.9% | 50.0% | 50.6% | 50.5% | 50.4% | 50.2% | 50.2% | 49.8% | 49.2% | 50.4% |
| node 15: xor(node 23 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 0.00 | 49.9% | 50.0% | 49.8% | 49.8% | 49.8% | 50.3% | 50.2% | 50.6% | 50.4% | 49.9% | 49.7% | 50.2% |
| node 16: xor(node 6 after 3 el. (0 buf.), node 7 after 7 el. (0 buf.)) | 0.00 | 49.9% | 50.0% | 50.2% | 50.2% | 50.3% | 49.9% | 49.9% | 50.4% | 49.7% | 50.3% | 49.8% | 49.8% |
| node 17: xor(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 0.00 | 50.1% | 50.1% | 50.4% | 49.8% | 50.1% | 50.3% | 50.2% | 50.2% | 50.1% | 50.0% | 49.6% | 50.1% |
| node 18: xor(node 20 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 0.00 | 50.0% | 49.9% | 50.0% | 50.0% | 49.9% | 50.5% | 50.3% | 50.2% | 50.2% | 49.3% | 49.7% | 50.3% |
| node 19: xor(node 13 after 3 el. (0 buf.), node 11 after 7 el. (0 buf.)) | 0.00 | 49.8% | 49.8% | 49.9% | 50.3% | 50.0% | 50.3% | 49.9% | 50.5% | 50.3% | 50.1% | 49.9% | 50.0% |
| node 20: xor(node 3 after 7 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 0.00 | 50.1% | 50.3% | 50.2% | 49.7% | 49.8% | 50.3% | 50.2% | 50.3% | 50.6% | 49.7% | 49.7% | 49.7% |
| node 21: xor(node 5 after 3 el. (0 buf.), node 18 after 3 el. (0 buf.)) | 0.00 | 50.1% | 50.2% | 50.0% | 49.9% | 49.8% | 50.2% | 50.2% | 50.5% | 50.0% | 49.9% | 49.6% | 50.2% |
| node 22: xor(node 23 after 7 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 0.00 | 50.2% | 50.1% | 50.1% | 50.0% | 50.3% | 49.6% | 49.8% | 50.5% | 50.3% | 49.9% | 49.4% | 50.1% |
| node 23: xor(node 21 after 7 el. (0 buf.), node 19 after 7 el. (0 buf.)) | 0.00 | 50.0% | 49.7% | 49.8% | 50.1% | 49.9% | 50.3% | 50.1% | 50.2% | 49.9% | 50.2% | 49.4% | 49.8% |
| all reservoirs | 0.01 | 53.1% | 53.1% | 50.4% | 49.9% | 49.5% | 50.3% | 50.2% | 50.2% | 49.7% | 49.9% | 50.1% | 50.0% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 48.7% | 49.1% | 50.5% | 49.6% | 49.9% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + xor(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 35.99% | 43.68% | nan% |
| node 1: input + xor(node 19 after 3 el. (0 buf.), node 14 after 7 el. (0 buf.)) | 36.29% | 49.09% | nan% |
| node 2: input + xor(node 17 after 3 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 35.81% | 47.41% | nan% |
| node 3: input + xor(node 18 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 37.09% | 50.14% | nan% |
| node 4: xor(node 1 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 38.72% | 48.82% | nan% |
| node 5: xor(node 1 after 7 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 37.08% | 49.25% | nan% |
| node 6: xor(node 9 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 37.38% | 50.61% | nan% |
| node 7: xor(node 12 after 3 el. (0 buf.), node 10 after 3 el. (0 buf.)) | 37.73% | 50.00% | nan% |
| node 8: xor(node 20 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 37.58% | 50.34% | nan% |
| node 9: xor(node 21 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 37.12% | 49.98% | nan% |
| node 10: xor(node 15 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 36.99% | 48.54% | nan% |
| node 11: xor(node 19 after 7 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 36.12% | 48.61% | nan% |
| node 12: xor(node 18 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 32.87% | 45.05% | nan% |
| node 13: xor(node 18 after 3 el. (0 buf.), node 18 after 7 el. (0 buf.)) | 34.68% | 48.75% | nan% |
| node 14: xor(node 2 after 7 el. (0 buf.), node 0 after 3 el. (0 buf.)) | 37.87% | 50.75% | nan% |
| node 15: xor(node 23 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 35.53% | 48.50% | nan% |
| node 16: xor(node 6 after 3 el. (0 buf.), node 7 after 7 el. (0 buf.)) | 37.55% | 50.27% | nan% |
| node 17: xor(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 36.92% | 48.45% | nan% |
| node 18: xor(node 20 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 36.07% | 48.80% | nan% |
| node 19: xor(node 13 after 3 el. (0 buf.), node 11 after 7 el. (0 buf.)) | 34.95% | 47.80% | nan% |
| node 20: xor(node 3 after 7 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 36.97% | 50.36% | nan% |
| node 21: xor(node 5 after 3 el. (0 buf.), node 18 after 3 el. (0 buf.)) | 36.17% | 49.16% | nan% |
| node 22: xor(node 23 after 7 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 36.21% | 48.98% | nan% |
| node 23: xor(node 21 after 7 el. (0 buf.), node 19 after 7 el. (0 buf.)) | 36.00% | 48.57% | nan% |
