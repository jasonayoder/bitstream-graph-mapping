# Streaming experiment, variant e0643, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + b(node 9 after 7 el. (0 buf.), node 9 after 3 el. (0 buf.)) | 0.06 | 58.3% | 58.6% | 49.7% | 49.6% | 51.2% | 51.1% | 50.5% | 51.1% | 50.4% | 50.8% | 50.3% | 50.2% |
| node 1: input + and(node 5 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.12 | 62.1% | 62.0% | 49.8% | 50.5% | 50.1% | 50.1% | 50.2% | 87.3% | 49.7% | 50.5% | 50.1% | 50.0% |
| node 2: input + and(node 15 after 3 el. (0 buf.), node 8 after 3 el. (0 buf.)) | 0.96 | 84.6% | 84.6% | 50.9% | 49.7% | 50.2% | 50.9% | 50.1% | 49.9% | 50.5% | 50.4% | 50.6% | 50.3% |
| node 3: input + a&~b(node 21 after 7 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 1.55 | 94.1% | 94.1% | 49.8% | 49.7% | 49.6% | 50.1% | 49.6% | 49.7% | 49.6% | 49.7% | 50.1% | 50.2% |
| node 4: a&~b(node 20 after 7 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 1.50 | 68.7% | 68.7% | 82.9% | 74.9% | 75.0% | 50.0% | 49.6% | 55.9% | 49.6% | 47.6% | 50.1% | 50.1% |
| node 5: input + a&~b(node 14 after 3 el. (0 buf.), node 17 after 7 el. (0 buf.)) | 1.99 | 99.8% | 99.8% | 49.7% | 49.8% | 49.8% | 49.8% | 49.6% | 49.6% | 49.5% | 49.8% | 50.0% | 50.0% |
| node 6: a&~b(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 1.24 | 62.3% | 72.1% | 72.1% | 62.4% | 62.3% | 62.3% | 49.3% | 62.8% | 49.4% | 47.7% | 51.6% | 51.2% |
| node 7: input + b(node 6 after 7 el. (0 buf.), node 13 after 7 el. (0 buf.)) | 0.02 | 54.2% | 54.3% | 49.8% | 51.4% | 51.3% | 50.8% | 51.0% | 49.5% | 50.3% | 49.9% | 50.1% | 49.6% |
| node 8: a(node 13 after 7 el. (0 buf.), node 3 after 3 el. (0 buf.)) | 1.75 | 50.0% | 86.9% | 86.8% | 86.8% | 49.6% | 56.7% | 56.0% | 49.9% | 56.4% | 49.8% | 50.3% | 50.0% |
| node 9: a(node 22 after 3 el. (0 buf.), node 19 after 3 el. (0 buf.)) | 2.99 | 50.4% | 49.8% | 49.8% | 49.7% | 99.9% | 100.0% | 49.6% | 50.0% | 49.6% | 49.7% | 49.7% | 49.7% |
| node 10: or(node 1 after 3 el. (0 buf.), node 22 after 7 el. (0 buf.)) | 1.97 | 49.6% | 75.0% | 74.9% | 74.9% | 49.5% | 75.0% | 49.6% | 49.9% | 50.1% | 49.8% | 49.9% | 50.3% |
| node 11: xor(node 13 after 3 el. (0 buf.), node 19 after 7 el. (0 buf.)) | 0.00 | 51.1% | 51.1% | 51.1% | 50.1% | 50.6% | 50.0% | 50.3% | 68.3% | 50.3% | 56.9% | 56.9% | 56.7% |
| node 12: ~a&b(node 21 after 7 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.81 | 73.6% | 73.6% | 73.6% | 55.2% | 55.3% | 56.5% | 50.6% | 69.3% | 56.9% | 55.6% | 55.4% | 52.4% |
| node 13: input + and(node 4 after 3 el. (0 buf.), node 20 after 7 el. (0 buf.)) | 1.11 | 87.2% | 87.2% | 50.1% | 50.3% | 50.1% | 49.6% | 49.9% | 50.0% | 49.8% | 50.0% | 50.3% | 50.2% |
| node 14: and(node 21 after 7 el. (0 buf.), node 21 after 3 el. (0 buf.)) | 0.15 | 49.4% | 50.5% | 51.0% | 51.7% | 52.3% | 52.7% | 50.5% | 51.5% | 53.1% | 51.2% | 51.3% | 50.9% |
| node 15: a(node 16 after 3 el. (0 buf.), node 3 after 3 el. (0 buf.)) | 2.14 | 49.7% | 49.9% | 61.8% | 62.1% | 87.7% | 87.8% | 49.3% | 50.1% | 62.6% | 49.9% | 49.8% | 49.7% |
| node 16: ~a&b(node 17 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 1.89 | 49.9% | 74.6% | 74.1% | 74.1% | 75.4% | 49.1% | 49.3% | 50.0% | 43.3% | 50.1% | 50.1% | 49.8% |
| node 17: a(node 5 after 7 el. (0 buf.), node 6 after 7 el. (0 buf.)) | 2.98 | 49.7% | 99.8% | 99.8% | 99.8% | 49.7% | 49.7% | 49.6% | 49.9% | 49.8% | 25.3% | 49.7% | 50.2% |
| node 18: xor(node 8 after 3 el. (0 buf.), node 22 after 7 el. (0 buf.)) | 0.12 | 50.0% | 49.9% | 59.8% | 59.8% | 59.8% | 50.4% | 50.4% | 49.6% | 49.3% | 49.9% | 50.2% | 50.2% |
| node 19: input + and(node 1 after 7 el. (0 buf.), node 20 after 7 el. (0 buf.)) | 0.38 | 67.6% | 67.4% | 57.1% | 57.0% | 57.7% | 51.8% | 51.1% | 51.0% | 57.0% | 51.1% | 51.2% | 50.7% |
| node 20: b(node 10 after 7 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 2.98 | 99.8% | 99.8% | 99.8% | 49.7% | 49.7% | 50.5% | 49.6% | 49.9% | 49.5% | 49.7% | 49.7% | 49.8% |
| node 21: a&~b(node 4 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.70 | 51.4% | 60.1% | 60.1% | 69.8% | 62.0% | 50.3% | 50.6% | 51.0% | 51.7% | 50.0% | 48.7% | 49.5% |
| node 22: and(node 10 after 3 el. (0 buf.), node 20 after 7 el. (0 buf.)) | 2.84 | 49.9% | 49.8% | 98.6% | 98.5% | 98.5% | 51.3% | 51.5% | 49.6% | 50.8% | 49.6% | 49.6% | 49.8% |
| node 23: b(node 10 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 1.71 | 87.5% | 87.5% | 87.5% | 51.0% | 50.9% | 52.3% | 52.6% | 55.2% | 50.3% | 50.8% | 50.0% | 50.2% |
| all reservoirs | 7.78 | 99.8% | 99.8% | 99.8% | 99.8% | 99.9% | 100.0% | 63.7% | 98.9% | 90.6% | 62.2% | 62.0% | 58.7% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49.9% | 49.9% | 47.9% | 49.8% | 49.8% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + b(node 9 after 7 el. (0 buf.), node 9 after 3 el. (0 buf.)) | 3.31% | 0.91% | nan% |
| node 1: input + and(node 5 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.62% | 0.00% | nan% |
| node 2: input + and(node 15 after 3 el. (0 buf.), node 8 after 3 el. (0 buf.)) | 0.74% | 0.00% | nan% |
| node 3: input + a&~b(node 21 after 7 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.07% | 0.36% | nan% |
| node 4: a&~b(node 20 after 7 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 0.07% | 0.00% | nan% |
| node 5: input + a&~b(node 14 after 3 el. (0 buf.), node 17 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 6: a&~b(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 7: input + b(node 6 after 7 el. (0 buf.), node 13 after 7 el. (0 buf.)) | 0.78% | 0.12% | nan% |
| node 8: a(node 13 after 7 el. (0 buf.), node 3 after 3 el. (0 buf.)) | 0.04% | 0.02% | nan% |
| node 9: a(node 22 after 3 el. (0 buf.), node 19 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 10: or(node 1 after 3 el. (0 buf.), node 22 after 7 el. (0 buf.)) | 0.01% | 0.00% | nan% |
| node 11: xor(node 13 after 3 el. (0 buf.), node 19 after 7 el. (0 buf.)) | 0.89% | 0.27% | nan% |
| node 12: ~a&b(node 21 after 7 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.09% | 0.00% | nan% |
| node 13: input + and(node 4 after 3 el. (0 buf.), node 20 after 7 el. (0 buf.)) | 0.17% | 0.14% | nan% |
| node 14: and(node 21 after 7 el. (0 buf.), node 21 after 3 el. (0 buf.)) | 0.03% | 0.00% | nan% |
| node 15: a(node 16 after 3 el. (0 buf.), node 3 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 16: ~a&b(node 17 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 17: a(node 5 after 7 el. (0 buf.), node 6 after 7 el. (0 buf.)) | 0.00% | 0.04% | nan% |
| node 18: xor(node 8 after 3 el. (0 buf.), node 22 after 7 el. (0 buf.)) | 0.25% | 0.36% | nan% |
| node 19: input + and(node 1 after 7 el. (0 buf.), node 20 after 7 el. (0 buf.)) | 2.04% | 0.96% | nan% |
| node 20: b(node 10 after 7 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 21: a&~b(node 4 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 0.23% | 0.11% | nan% |
| node 22: and(node 10 after 3 el. (0 buf.), node 20 after 7 el. (0 buf.)) | 0.21% | 0.14% | nan% |
| node 23: b(node 10 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 0.94% | 0.54% | nan% |
