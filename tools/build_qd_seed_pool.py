#!/usr/bin/env python3
"""Warm-start pool for the oscillation MAP-Elites run, from HISTORICAL hardware evaluations (no hardware, no AI agent).
  .venv312/bin/python tools/build_qd_seed_pool.py <out.json> <evaluations.jsonl> [more.jsonl ...]
Reads evaluations of pulsecount / oscillation runs (metrics f_mean_hz, spread, n_dead), keeps live circuits, computes the same
behaviour descriptors as the run (log10 frequency, structural cone size) and the consistency objective, and writes ONE genome
per occupied cell (the most consistent one). The run re-measures every pool genome on hardware, so historical numbers (board,
noise, winner's curse) never enter the archive directly."""
import json
import math
import sys

import numpy as np


def main():
    out, srcs = sys.argv[1], sys.argv[2:]
    from bgm.analysis.ablation import classify  # noqa: F401 (kept for symmetry with the descriptor study)
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome

    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    best, n_alive = {}, 0
    seen = set()
    for src in srcs:
        for line in open(src):
            r = json.loads(line)
            mt = r["metrics"]
            if mt.get("n_dead", 1) > 0 or mt.get("f_min_hz", 0) <= 0 or r["genome"] in seen:
                continue
            seen.add(r["genome"])
            n_alive += 1
            f, s = mt["f_mean_hz"], mt["spread"]
            cons = 1.0 / (1.0 + s / 0.01)
            cone = len(m.decode(hex_genome(r["genome"]), clocked=False).reachable_from_outputs())
            cell = (min(45, max(0, int((math.log10(f) - 3.0) / 0.1))), min(15, max(0, cone - 1)))
            if cell not in best or cons > best[cell][0]:
                best[cell] = (cons, r["genome"], f, s, cone)
    rows = sorted(best.values(), key=lambda x: -x[0])
    json.dump({"genomes": [x[1] for x in rows], "cells": len(rows), "source_alive": n_alive,
               "info": [{"consistency": x[0], "f_hz": x[2], "spread": x[3], "cone": x[4]} for x in rows]}, open(out, "w"))
    print(f"{n_alive} unique live circuits -> {len(rows)} cells (one genome per cell) -> {out}")


if __name__ == "__main__":
    main()
