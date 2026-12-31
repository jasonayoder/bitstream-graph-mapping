# Streaming experiment, variant b2, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + or(node 20 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 1.77 | 97.0% | 97.1% | 49.9% | 50.1% | 50.3% | 49.9% | 50.2% | 49.7% | 50.0% | 49.9% | 49.8% | 49.9% |
| node 1: input + a(node 5 after 7 el. (0 buf.), node 4 after 7 el. (0 buf.)) | 0.86 | 82.6% | 82.8% | 50.1% | 49.9% | 50.2% | 50.6% | 50.1% | 49.9% | 50.0% | 49.9% | 49.8% | 50.1% |
| node 2: input + a(node 18 after 7 el. (0 buf.), node 14 after 3 el. (0 buf.)) | 2.00 | 100.0% | 100.0% | 50.1% | 50.1% | 49.9% | 49.9% | 50.1% | 49.7% | 50.2% | 49.9% | 49.8% | 49.9% |
| node 3: input + ~a&b(own after 3 el. (0 buf.), node 0 after 3 el. (0 buf.)) | 1.90 | 98.7% | 98.7% | 50.1% | 49.8% | 49.9% | 49.9% | 49.9% | 49.5% | 50.1% | 49.9% | 49.8% | 49.9% |
| node 4: or(node 14 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.31 | 49.9% | 58.0% | 58.0% | 59.3% | 53.0% | 54.8% | 51.5% | 50.2% | 51.5% | 49.4% | 49.8% | 50.5% |
| node 5: xor(node 4 after 7 el. (0 buf.), node 11 after 7 el. (0 buf.)) | 0.52 | 50.2% | 50.1% | 53.2% | 62.2% | 62.2% | 56.8% | 59.8% | 49.9% | 51.7% | 49.7% | 49.8% | 50.0% |
| node 6: xor(node 16 after 3 el. (0 buf.), node 1 after 7 el. (0 buf.)) | 0.06 | 49.9% | 51.2% | 51.2% | 51.2% | 50.0% | 49.9% | 54.8% | 50.1% | 50.3% | 49.7% | 50.1% | 50.2% |
| node 7: and(node 22 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 0.05 | 50.7% | 50.6% | 50.6% | 49.9% | 49.9% | 50.6% | 51.0% | 50.0% | 50.0% | 49.6% | 49.9% | 50.3% |
| node 8: xor(node 0 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 2.89 | 50.1% | 99.0% | 99.1% | 99.1% | 50.1% | 50.3% | 50.1% | 49.7% | 49.7% | 49.7% | 49.8% | 49.9% |
| node 9: b(node 7 after 3 el. (0 buf.), own after 3 el. (0 buf.)) | 0.00 | 49.9% | 50.0% | 49.9% | 49.8% | 49.9% | 49.9% | 50.0% | 50.0% | 50.0% | 49.7% | 49.8% | 50.4% |
| node 10: and(node 11 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 0.22 | 50.1% | 50.0% | 53.8% | 53.7% | 56.0% | 53.8% | 51.7% | 50.0% | 50.6% | 49.7% | 49.9% | 50.3% |
| node 11: and(node 23 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 0.22 | 54.4% | 54.3% | 56.3% | 52.7% | 53.1% | 51.8% | 51.5% | 50.7% | 50.2% | 49.6% | 49.8% | 50.4% |
| node 12: and(node 5 after 7 el. (0 buf.), node 14 after 3 el. (0 buf.)) | 0.04 | 49.8% | 50.6% | 50.6% | 50.6% | 50.2% | 51.0% | 50.3% | 50.1% | 50.2% | 49.6% | 49.8% | 50.5% |
| node 13: ~a&b(node 17 after 7 el. (0 buf.), node 21 after 7 el. (0 buf.)) | 0.67 | 50.5% | 50.3% | 50.1% | 49.9% | 50.3% | 64.4% | 56.9% | 50.0% | 50.4% | 49.7% | 49.8% | 50.1% |
| node 14: and(node 1 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 0.31 | 58.1% | 58.1% | 59.6% | 53.0% | 56.5% | 54.7% | 53.3% | 50.5% | 51.8% | 49.6% | 49.8% | 50.6% |
| node 15: or(node 6 after 3 el. (0 buf.), node 8 after 3 el. (0 buf.)) | 2.18 | 49.9% | 49.9% | 91.8% | 92.1% | 92.4% | 50.0% | 52.1% | 49.7% | 49.5% | 49.6% | 49.6% | 50.4% |
| node 16: a(node 3 after 3 el. (0 buf.), node 4 after 3 el. (0 buf.)) | 2.87 | 98.9% | 98.9% | 99.0% | 49.9% | 50.0% | 49.9% | 49.9% | 61.9% | 49.7% | 49.8% | 49.8% | 49.8% |
| node 17: ~a&b(node 3 after 7 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 0.02 | 49.9% | 50.1% | 50.1% | 50.2% | 50.1% | 49.9% | 50.2% | 50.1% | 50.2% | 49.7% | 49.8% | 50.4% |
| node 18: a&~b(node 9 after 3 el. (0 buf.), node 8 after 7 el. (0 buf.)) | 0.00 | 49.9% | 50.0% | 49.9% | 49.8% | 49.9% | 49.9% | 50.0% | 50.0% | 50.0% | 49.7% | 49.8% | 50.4% |
| node 19: a(node 3 after 7 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 2.88 | 50.1% | 98.9% | 99.0% | 99.0% | 50.1% | 50.2% | 49.9% | 62.1% | 49.6% | 49.7% | 49.7% | 49.8% |
| node 20: ~a&b(node 4 after 7 el. (0 buf.), node 18 after 3 el. (0 buf.)) | 0.00 | 49.9% | 50.0% | 49.9% | 49.8% | 49.9% | 49.9% | 50.0% | 50.0% | 50.0% | 49.7% | 49.8% | 50.4% |
| node 21: or(node 7 after 7 el. (0 buf.), node 4 after 7 el. (0 buf.)) | 0.63 | 50.0% | 49.8% | 50.4% | 63.0% | 63.1% | 55.5% | 61.4% | 50.1% | 48.9% | 49.8% | 50.0% | 50.0% |
| node 22: xor(node 18 after 3 el. (0 buf.), node 10 after 7 el. (0 buf.)) | 0.21 | 50.0% | 50.1% | 50.1% | 49.7% | 53.7% | 55.8% | 53.7% | 49.9% | 50.1% | 49.5% | 49.9% | 50.5% |
| node 23: b(node 3 after 7 el. (0 buf.), node 14 after 3 el. (0 buf.)) | 0.37 | 50.1% | 59.3% | 59.3% | 60.8% | 53.6% | 55.9% | 51.3% | 50.5% | 52.2% | 49.7% | 49.8% | 49.9% |
| all reservoirs | 5.87 | 100.0% | 100.0% | 99.3% | 99.2% | 92.4% | 69.3% | 66.9% | 51.3% | 53.8% | 50.2% | 50.0% | 50.5% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 49.6% | 50.0% | 49.6% | 50.0% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + or(node 20 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 1.35% | 1.95% | nan% |
| node 1: input + a(node 5 after 7 el. (0 buf.), node 4 after 7 el. (0 buf.)) | 5.90% | 14.21% | nan% |
| node 2: input + a(node 18 after 7 el. (0 buf.), node 14 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 3: input + ~a&b(own after 3 el. (0 buf.), node 0 after 3 el. (0 buf.)) | 0.75% | 2.30% | nan% |
| node 4: or(node 14 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 4.37% | 8.93% | nan% |
| node 5: xor(node 4 after 7 el. (0 buf.), node 11 after 7 el. (0 buf.)) | 5.27% | 12.11% | nan% |
| node 6: xor(node 16 after 3 el. (0 buf.), node 1 after 7 el. (0 buf.)) | 4.60% | 14.79% | nan% |
| node 7: and(node 22 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 0.40% | 0.16% | nan% |
| node 8: xor(node 0 after 7 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 0.59% | 2.79% | nan% |
| node 9: b(node 7 after 3 el. (0 buf.), own after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 10: and(node 11 after 3 el. (0 buf.), node 5 after 3 el. (0 buf.)) | 1.34% | 1.16% | nan% |
| node 11: and(node 23 after 3 el. (0 buf.), node 2 after 3 el. (0 buf.)) | 1.91% | 0.29% | nan% |
| node 12: and(node 5 after 7 el. (0 buf.), node 14 after 3 el. (0 buf.)) | 1.25% | 3.27% | nan% |
| node 13: ~a&b(node 17 after 7 el. (0 buf.), node 21 after 7 el. (0 buf.)) | 4.06% | 12.14% | nan% |
| node 14: and(node 1 after 3 el. (0 buf.), node 6 after 3 el. (0 buf.)) | 4.43% | 9.07% | nan% |
| node 15: or(node 6 after 3 el. (0 buf.), node 8 after 3 el. (0 buf.)) | 2.67% | 14.34% | nan% |
| node 16: a(node 3 after 3 el. (0 buf.), node 4 after 3 el. (0 buf.)) | 0.59% | 2.54% | nan% |
| node 17: ~a&b(node 3 after 7 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 0.15% | 0.00% | nan% |
| node 18: a&~b(node 9 after 3 el. (0 buf.), node 8 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 19: a(node 3 after 7 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.55% | 2.93% | nan% |
| node 20: ~a&b(node 4 after 7 el. (0 buf.), node 18 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 21: or(node 7 after 7 el. (0 buf.), node 4 after 7 el. (0 buf.)) | 3.58% | 10.04% | nan% |
| node 22: xor(node 18 after 3 el. (0 buf.), node 10 after 7 el. (0 buf.)) | 1.45% | 1.75% | nan% |
| node 23: b(node 3 after 7 el. (0 buf.), node 14 after 3 el. (0 buf.)) | 3.86% | 9.34% | nan% |
