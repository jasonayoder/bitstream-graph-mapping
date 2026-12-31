# Streaming experiment, variant b5, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + or(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 1.13 | 87.1% | 87.0% | 53.4% | 53.4% | 53.4% | 50.6% | 49.6% | 62.8% | 52.8% | 50.4% | 50.3% | 49.9% |
| node 1: input + a&~b(node 19 after 3 el. (0 buf.), node 14 after 7 el. (0 buf.)) | 1.98 | 99.8% | 99.8% | 49.9% | 49.5% | 50.1% | 49.9% | 49.7% | 50.1% | 50.0% | 50.1% | 50.3% | 50.0% |
| node 2: input + and(node 17 after 3 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 1.81 | 97.5% | 97.5% | 50.2% | 50.5% | 50.0% | 50.3% | 49.7% | 50.1% | 50.1% | 50.2% | 50.1% | 50.1% |
| node 3: input + ~a&b(node 18 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 1.43 | 92.2% | 92.4% | 50.2% | 50.6% | 50.6% | 50.2% | 49.7% | 49.8% | 50.6% | 50.1% | 50.1% | 50.1% |
| node 4: or(node 1 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 1.22 | 66.6% | 66.7% | 78.1% | 66.8% | 66.8% | 52.0% | 50.3% | 50.0% | 50.1% | 50.1% | 50.2% | 50.3% |
| node 5: or(node 1 after 7 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 1.63 | 49.7% | 83.0% | 83.0% | 83.1% | 55.3% | 55.1% | 49.9% | 53.2% | 50.8% | 47.0% | 49.0% | 50.0% |
| node 6: and(node 9 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.48 | 49.6% | 61.5% | 61.5% | 61.5% | 49.9% | 53.0% | 54.3% | 48.9% | 50.1% | 50.2% | 50.0% | 50.2% |
| node 7: ~a&b(node 12 after 3 el. (0 buf.), node 10 after 3 el. (0 buf.)) | 0.34 | 49.8% | 49.9% | 49.7% | 58.9% | 59.1% | 57.3% | 58.6% | 50.2% | 51.0% | 50.2% | 49.9% | 50.5% |
| node 8: ~a&b(node 20 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 1.01 | 65.7% | 65.8% | 65.8% | 64.5% | 64.6% | 50.3% | 52.8% | 48.2% | 50.2% | 48.8% | 48.3% | 50.2% |
| node 9: ~a&b(node 21 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 2.04 | 89.6% | 89.6% | 89.6% | 50.2% | 53.8% | 57.9% | 57.9% | 41.0% | 49.9% | 50.4% | 50.0% | 50.2% |
| node 10: ~a&b(node 15 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 0.75 | 49.7% | 49.8% | 71.1% | 71.0% | 70.9% | 57.4% | 59.2% | 50.2% | 49.9% | 50.0% | 50.1% | 49.6% |
| node 11: or(node 19 after 7 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.45 | 49.5% | 49.7% | 49.5% | 50.1% | 49.9% | 50.2% | 59.8% | 50.1% | 50.3% | 50.6% | 49.7% | 50.3% |
| node 12: or(node 18 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 0.60 | 50.1% | 50.1% | 49.9% | 50.2% | 63.9% | 63.6% | 50.3% | 50.1% | 50.1% | 50.2% | 50.1% | 50.1% |
| node 13: and(node 18 after 3 el. (0 buf.), node 18 after 7 el. (0 buf.)) | 0.05 | 50.3% | 49.8% | 49.9% | 49.9% | 50.3% | 51.5% | 50.7% | 50.1% | 50.1% | 50.2% | 50.1% | 50.3% |
| node 14: a&~b(node 2 after 7 el. (0 buf.), node 0 after 3 el. (0 buf.)) | 1.70 | 74.7% | 86.4% | 86.4% | 73.6% | 50.3% | 49.9% | 49.9% | 73.6% | 49.9% | 50.2% | 50.1% | 49.9% |
| node 15: ~a&b(node 23 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 0.52 | 49.9% | 49.6% | 49.4% | 50.3% | 50.2% | 61.0% | 62.2% | 50.1% | 50.1% | 50.2% | 50.0% | 50.1% |
| node 16: a&~b(node 6 after 3 el. (0 buf.), node 7 after 7 el. (0 buf.)) | 0.47 | 49.7% | 49.7% | 61.1% | 61.2% | 61.1% | 53.1% | 53.2% | 49.9% | 49.9% | 49.6% | 50.0% | 50.1% |
| node 17: and(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 0.34 | 49.9% | 59.1% | 59.1% | 59.3% | 51.9% | 55.7% | 56.1% | 50.0% | 49.6% | 50.2% | 50.1% | 50.4% |
| node 18: ~a&b(node 20 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 0.89 | 49.6% | 49.8% | 57.4% | 70.5% | 72.2% | 50.2% | 52.0% | 50.0% | 57.6% | 50.3% | 50.4% | 50.1% |
| node 19: and(node 13 after 3 el. (0 buf.), node 11 after 7 el. (0 buf.)) | 0.02 | 49.7% | 49.8% | 50.1% | 49.9% | 50.0% | 50.1% | 50.5% | 50.2% | 50.1% | 50.2% | 50.0% | 50.3% |
| node 20: or(node 3 after 7 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 1.22 | 50.1% | 78.0% | 78.2% | 78.4% | 50.1% | 52.1% | 55.5% | 45.4% | 50.3% | 50.4% | 50.4% | 49.9% |
| node 21: and(node 5 after 3 el. (0 buf.), node 18 after 3 el. (0 buf.)) | 0.78 | 50.2% | 50.4% | 50.5% | 57.8% | 62.8% | 67.1% | 52.5% | 50.0% | 52.3% | 50.2% | 50.3% | 50.4% |
| node 22: or(node 23 after 7 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 0.67 | 49.8% | 49.9% | 51.4% | 57.9% | 57.1% | 50.5% | 61.4% | 50.2% | 50.8% | 50.0% | 50.2% | 50.5% |
| node 23: or(node 21 after 7 el. (0 buf.), node 19 after 7 el. (0 buf.)) | 1.00 | 49.8% | 50.2% | 49.9% | 49.7% | 50.0% | 62.2% | 73.0% | 49.9% | 49.8% | 49.9% | 49.9% | 50.2% |
| all reservoirs | 7.14 | 99.8% | 99.8% | 99.4% | 97.6% | 90.2% | 74.9% | 77.3% | 98.2% | 62.0% | 50.1% | 50.5% | 50.7% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.3% | 50.4% | 48.7% | 50.3% | 51.0% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + or(node 5 after 3 el. (0 buf.), node 1 after 3 el. (0 buf.)) | 1.57% | 7.11% | nan% |
| node 1: input + a&~b(node 19 after 3 el. (0 buf.), node 14 after 7 el. (0 buf.)) | 0.17% | 0.59% | nan% |
| node 2: input + and(node 17 after 3 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 1.08% | 0.55% | nan% |
| node 3: input + ~a&b(node 18 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 2.31% | 1.61% | nan% |
| node 4: or(node 1 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 1.13% | 9.52% | nan% |
| node 5: or(node 1 after 7 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 2.09% | 7.16% | nan% |
| node 6: and(node 9 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 2.61% | 0.96% | nan% |
| node 7: ~a&b(node 12 after 3 el. (0 buf.), node 10 after 3 el. (0 buf.)) | 3.74% | 7.98% | nan% |
| node 8: ~a&b(node 20 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 1.59% | 0.62% | nan% |
| node 9: ~a&b(node 21 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 1.99% | 1.36% | nan% |
| node 10: ~a&b(node 15 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 4.32% | 8.30% | nan% |
| node 11: or(node 19 after 7 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 4.31% | 10.75% | nan% |
| node 12: or(node 18 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 4.67% | 11.21% | nan% |
| node 13: and(node 18 after 3 el. (0 buf.), node 18 after 7 el. (0 buf.)) | 0.58% | 2.05% | nan% |
| node 14: a&~b(node 2 after 7 el. (0 buf.), node 0 after 3 el. (0 buf.)) | 0.66% | 0.32% | nan% |
| node 15: ~a&b(node 23 after 3 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 4.28% | 11.02% | nan% |
| node 16: a&~b(node 6 after 3 el. (0 buf.), node 7 after 7 el. (0 buf.)) | 2.14% | 1.05% | nan% |
| node 17: and(node 7 after 3 el. (0 buf.), node 3 after 7 el. (0 buf.)) | 3.09% | 2.05% | nan% |
| node 18: ~a&b(node 20 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 2.36% | 10.18% | nan% |
| node 19: and(node 13 after 3 el. (0 buf.), node 11 after 7 el. (0 buf.)) | 0.29% | 0.23% | nan% |
| node 20: or(node 3 after 7 el. (0 buf.), node 15 after 7 el. (0 buf.)) | 3.00% | 12.09% | nan% |
| node 21: and(node 5 after 3 el. (0 buf.), node 18 after 3 el. (0 buf.)) | 2.43% | 5.52% | nan% |
| node 22: or(node 23 after 7 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 4.36% | 9.66% | nan% |
| node 23: or(node 21 after 7 el. (0 buf.), node 19 after 7 el. (0 buf.)) | 2.47% | 5.98% | nan% |
