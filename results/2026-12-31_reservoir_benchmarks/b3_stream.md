# Streaming experiment, variant b3, board C: 2,000 random sequences of 64 bits at 48 Mbit/s

Linear readout of the last 3 samples of the captured signals, fitted on 1,200 sequences, tested on the other 800 (40,800 test points). Chance: 50 % correct.

| Readout input | Memory capacity | recall 0 | recall 1 | recall 2 | recall 3 | recall 4 | recall 6 | recall 8 | xor 1,2 | xor 3,4 | parity 1-3 | parity 1-4 | parity 1-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| node 0: input + a(node 16 after 7 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 2.00 | 100.0% | 100.0% | 49.9% | 49.8% | 50.0% | 49.7% | 49.7% | 49.9% | 49.9% | 49.8% | 49.3% | 49.9% |
| node 1: input + and(node 8 after 7 el. (0 buf.), node 21 after 7 el. (0 buf.)) | 2.00 | 100.0% | 100.0% | 49.9% | 49.8% | 50.0% | 49.7% | 49.7% | 49.9% | 49.9% | 49.8% | 49.3% | 49.9% |
| node 2: input + a(node 12 after 3 el. (0 buf.), node 6 after 7 el. (0 buf.)) | 1.93 | 99.3% | 99.0% | 49.9% | 49.8% | 49.7% | 50.0% | 49.7% | 49.9% | 49.9% | 49.8% | 49.3% | 50.0% |
| node 3: input + a&~b(node 7 after 3 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 2.00 | 100.0% | 100.0% | 49.9% | 49.8% | 50.0% | 49.7% | 49.7% | 49.9% | 49.9% | 49.8% | 49.3% | 49.9% |
| node 4: and(own after 7 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 5: a&~b(node 23 after 7 el. (0 buf.), node 4 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 6: and(node 9 after 7 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 7: a&~b(node 20 after 7 el. (0 buf.), node 9 after 3 el. (0 buf.)) | 3.00 | 49.8% | 49.8% | 100.0% | 100.0% | 100.0% | 49.9% | 49.8% | 49.9% | 49.9% | 49.4% | 50.0% | 50.1% |
| node 8: a(node 11 after 3 el. (0 buf.), own after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 9: and(node 8 after 3 el. (0 buf.), node 6 after 7 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 10: a(node 3 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 3.00 | 100.0% | 100.0% | 100.0% | 49.8% | 50.1% | 49.7% | 49.7% | 49.9% | 49.6% | 49.5% | 50.1% | 50.4% |
| node 11: b(node 16 after 3 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 12: b(node 18 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.01 | 49.6% | 49.6% | 49.9% | 50.0% | 50.2% | 49.9% | 50.0% | 49.8% | 49.8% | 49.9% | 49.2% | 49.9% |
| node 13: or(node 11 after 3 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 3.00 | 49.5% | 100.0% | 100.0% | 100.0% | 49.6% | 49.7% | 50.1% | 49.9% | 49.6% | 37.2% | 49.6% | 50.0% |
| node 14: or(node 7 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.01 | 49.7% | 49.6% | 49.7% | 50.4% | 50.4% | 49.8% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.9% |
| node 15: a&~b(node 17 after 3 el. (0 buf.), node 16 after 3 el. (0 buf.)) | 0.01 | 49.7% | 49.6% | 49.8% | 49.8% | 50.0% | 49.8% | 49.8% | 49.8% | 49.9% | 49.9% | 49.3% | 49.8% |
| node 16: ~a&b(node 2 after 3 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 17: or(node 12 after 7 el. (0 buf.), node 2 after 7 el. (0 buf.)) | 0.01 | 49.7% | 49.8% | 49.9% | 49.9% | 49.7% | 49.8% | 49.8% | 49.8% | 49.8% | 49.9% | 49.2% | 49.9% |
| node 18: or(node 20 after 7 el. (0 buf.), node 13 after 7 el. (0 buf.)) | 1.92 | 50.2% | 50.1% | 75.1% | 75.1% | 87.5% | 75.1% | 50.1% | 50.4% | 43.5% | 50.0% | 49.8% | 49.8% |
| node 19: or(node 17 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 50.3% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 20: or(node 3 after 3 el. (0 buf.), node 9 after 7 el. (0 buf.)) | 3.00 | 100.0% | 100.0% | 100.0% | 49.8% | 50.1% | 49.7% | 49.7% | 49.9% | 49.6% | 49.5% | 50.1% | 50.4% |
| node 21: a&~b(node 23 after 3 el. (0 buf.), node 10 after 7 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| node 22: xor(node 2 after 3 el. (0 buf.), node 16 after 7 el. (0 buf.)) | 2.86 | 99.1% | 98.9% | 98.6% | 49.8% | 50.3% | 49.7% | 50.0% | 49.9% | 49.7% | 49.5% | 50.1% | 49.9% |
| node 23: xor(node 9 after 3 el. (0 buf.), node 4 after 3 el. (0 buf.)) | 0.00 | 49.7% | 49.7% | 49.7% | 50.3% | 50.3% | 49.7% | 49.8% | 49.8% | 49.9% | 49.9% | 49.2% | 49.8% |
| all reservoirs | 6.01 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 75.0% | 50.3% | 50.2% | 55.6% | 49.7% | 48.9% | 49.6% |
| true inputs (linear memory) | 13.00 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 50.7% | 50.2% | 49.7% | 49.6% | 49.9% |

(Recall and task columns: share of test points correct.)

## Repeatability

100 sequences were run five times. Share of samples in which a repeat differs from the first run:

| Reservoir | while the input runs | first 0.3 µs after it | later |
|---|---|---|---|
| node 0: input + a(node 16 after 7 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 1: input + and(node 8 after 7 el. (0 buf.), node 21 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 2: input + a(node 12 after 3 el. (0 buf.), node 6 after 7 el. (0 buf.)) | 0.04% | 0.00% | nan% |
| node 3: input + a&~b(node 7 after 3 el. (0 buf.), node 7 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 4: and(own after 7 el. (0 buf.), node 12 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 5: a&~b(node 23 after 7 el. (0 buf.), node 4 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 6: and(node 9 after 7 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 7: a&~b(node 20 after 7 el. (0 buf.), node 9 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 8: a(node 11 after 3 el. (0 buf.), own after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 9: and(node 8 after 3 el. (0 buf.), node 6 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 10: a(node 3 after 3 el. (0 buf.), node 22 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 11: b(node 16 after 3 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 12: b(node 18 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.05% | 0.00% | nan% |
| node 13: or(node 11 after 3 el. (0 buf.), node 20 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 14: or(node 7 after 3 el. (0 buf.), node 17 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 15: a&~b(node 17 after 3 el. (0 buf.), node 16 after 3 el. (0 buf.)) | 0.11% | 0.00% | nan% |
| node 16: ~a&b(node 2 after 3 el. (0 buf.), node 23 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 17: or(node 12 after 7 el. (0 buf.), node 2 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 18: or(node 20 after 7 el. (0 buf.), node 13 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 19: or(node 17 after 3 el. (0 buf.), node 15 after 3 el. (0 buf.)) | 0.19% | 0.00% | nan% |
| node 20: or(node 3 after 3 el. (0 buf.), node 9 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 21: a&~b(node 23 after 3 el. (0 buf.), node 10 after 7 el. (0 buf.)) | 0.00% | 0.00% | nan% |
| node 22: xor(node 2 after 3 el. (0 buf.), node 16 after 7 el. (0 buf.)) | 0.03% | 0.00% | nan% |
| node 23: xor(node 9 after 3 el. (0 buf.), node 4 after 3 el. (0 buf.)) | 0.00% | 0.00% | nan% |
