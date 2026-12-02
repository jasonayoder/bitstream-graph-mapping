"""Userspace RAM check: fill a <GB>-sized uint64 array with patterns and count mismatches (0 expected)."""

import numpy as np, time, sys

n = int(sys.argv[1]) * (1 << 30) // 8
a = np.empty(n, dtype=np.uint64)
errs = 0
for p, pat in enumerate([0x5555555555555555, 0xAAAAAAAAAAAAAAAA, 0, 0xFFFFFFFFFFFFFFFF, None, None]):
    t = time.time()
    if pat is None:
        a[:] = np.arange(n, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)
        bad = int(np.count_nonzero(a != np.arange(n, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)))
    else:
        a.fill(pat)
        bad = int(np.count_nonzero(a != np.uint64(pat)))
    errs += bad
    print(f"pass {p}: mismatches {bad} ({time.time() - t:.0f} s)", flush=True)
print("TOTAL mismatches", errs)
