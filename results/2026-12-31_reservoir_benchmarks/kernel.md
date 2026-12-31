# Kernel quality and generalisation (after Haynes et al. 2015)

State = all captured signals at the last 3 samples of a 64-bit input, majority of three runs. K: M sequences that differ in their last 32 bits; G: M sequences that differ only in their first 32 bits. Rank / M, mean over the draws (range); effective = singular values above 0.1 of the largest.

| Variant | Signals × samples | M | K plain | G plain | Δ plain | K effective | G effective | Δ effective |
|---|---|---|---|---|---|---|---|---|
| n1 | 26 × 3 | 48 | 1.00 (1.00–1.00) | 0.82 (0.58–1.00) | +0.18 | 0.92 (0.90–0.94) | 0.61 (0.46–0.81) | +0.31 |
| n4 | 37 × 3 | 48 | 1.00 (1.00–1.00) | 1.00 (1.00–1.00) | +0.00 | 1.00 (1.00–1.00) | 0.86 (0.75–0.92) | +0.14 |
| n9 | 35 × 3 | 48 | 1.00 (1.00–1.00) | 0.33 (0.25–0.40) | +0.67 | 0.97 (0.94–1.00) | 0.32 (0.25–0.38) | +0.65 |
