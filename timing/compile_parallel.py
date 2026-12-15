#!/usr/bin/env python3
"""How fast bgm builds hardware bitstreams with 1, 2, 3 and 4 worker processes (WORKLOG item 15, parallel compiling).

    .venv312/bin/python timing/compile_parallel.py timing/data/<date>_parallel_compile/result.json

Why: with patch uploads nine boards can take a circuit every ~7 ms, while compiling, writing and checking one circuit
takes ~37 ms in one process, so the PC became the limit. The backend now compiles in its worker processes. This script
builds 3 batches of 32 random circuits of the standard fabric (twoin 8x8, pin gene, clocked) through the backend's own
``_build`` (compile, write, S3, safety mask; the full S4 only on the warm-up sample) and records the best batch per
number of processes. No hardware."""

from __future__ import annotations

import json
import random
import sys
import tempfile
import time

import bgm.chip.env  # noqa: F401
from bgm.backends.icefarm import ClockedDigitalStreamBackend
from bgm.modes.base import get_mode


def main() -> int:
    """Time ``_build`` of 32 circuits with 1-4 worker processes; print and store seconds per batch."""
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    out = {}
    for w in (1, 2, 3, 4):
        be = ClockedDigitalStreamBackend(m, serials=["X"], workers=w, health_check=False,
                                         client_factory=lambda *a: None, safety_sample=10**9)  # fmt: skip
        rnd = random.Random(1)
        with tempfile.TemporaryDirectory() as td:  # warm-up: pool start, template, mask, the first (full) S4 sample
            be._build([m.random_genome(rnd) for _ in range(4)], td)
        ts = []
        for _rep in range(3):
            gs = [m.random_genome(rnd) for _ in range(32)]
            with tempfile.TemporaryDirectory() as td:
                t = time.perf_counter()
                be._build(gs, td)
                ts.append(time.perf_counter() - t)
        out[w] = min(ts)
        print(f"workers={w}: 32 circuits in {min(ts):.2f} s = {1000 * min(ts) / 32:.1f} ms per circuit", flush=True)
        if be._pool:
            be._pool.shutdown()
    with open(sys.argv[1], "w") as f:
        json.dump(out, f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
