#!/usr/bin/env python3
"""Look again at a finished search with other yardsticks, and at whether a trained readout stays valid (no board
needed: every measurement of a search keeps its raw trials).

    .venv312/bin/python pulse_decay/rescore_res.py scores <search folder> <results folder> [name]
    .venv312/bin/python pulse_decay/rescore_res.py drift  <out.md> <trials folder> <trials folder> [...]

Why (WORKLOG item 29, roadmap steps 5 and 6):

- ``scores``: the search optimised one number (``evolve_res.py --score``). Which of its networks is best at
  something else — the parity of three bits (a function the first search's winner cannot do), the XOR of two bits,
  the nonlinear part alone? For every measurement in ``log.jsonl`` the strict readout's r² of a few named parities
  and the capacity by order are recomputed from the raw trials; per network the means; the best ten per yardstick
  go into ``<name>.md``, everything into ``<name>.jsonl``.
- ``drift``: the first folder's trials train a readout (all of its sequences); it is then judged on each of the other
  folders — later measurements of the same network — beside a readout trained on that folder itself. If the fixed
  readout keeps up, the reservoir has not changed."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_xwalsh  # noqa: E402

NAMED = {"xor 1,2": (1, 2), "xor 3,4": (3, 4), "parity 1-3": (1, 2, 3), "parity 1-4": (1, 2, 3, 4),
         "parity 2-4": (2, 3, 4), "xor 1,3": (1, 3)}  # fmt: skip


def folders(rec: dict, src: str) -> list[str]:
    """The raw-trials folders of one log record (the first search logged one folder, later ones one per board)."""
    if "per_board" in rec:
        return [os.path.join(src, f"board_{b}", m["folder"]) for b, m in rec["per_board"].items()]
    return [os.path.join(src, rec["folder"])]


def scores(src: str, out: str, name: str) -> int:
    """Recompute the yardsticks for every measurement of a search."""
    os.makedirs(out, exist_ok=True)
    per = {}
    with open(os.path.join(out, name + ".jsonl"), "w") as log:
        for line in open(os.path.join(src, "log.jsonl")):
            rec = json.loads(line)
            for f in folders(rec, src):
                _, by, r2 = analyze_xwalsh.capacity(f, 1)
                named = {k: r2[c] for k, c in NAMED.items()}
                row = {"name": rec["name"], "by_order": [by[k][1] for k in by], **named}
                log.write(json.dumps(row) + "\n")
                per.setdefault(rec["name"], []).append(row)
    mean = lambda n, key: float(np.mean([r[key] for r in per[n]]))  # noqa: E731
    order = lambda n, k: float(np.mean([r["by_order"][k] for r in per[n]]))  # noqa: E731
    yard = {**{k: (lambda n, k=k: mean(n, k)) for k in NAMED},
            "capacity of order 3": lambda n: order(n, 2), "capacity of order 4": lambda n: order(n, 3),
            "capacity of orders 2–4": lambda n: sum(order(n, k) for k in (1, 2, 3)),
            "total capacity": lambda n: sum(order(n, k) for k in range(4))}  # fmt: skip
    T = [f"# {os.path.basename(src.rstrip('/'))}: the search's networks under other yardsticks", "",
         f"{sum(map(len, per.values()))} measurements of {len(per)} networks, strict readout (the present sample). Per "
         "yardstick the ten best networks (mean over a network's measurements): r² for the named functions (bits "
         "counted back from the present one), capacities otherwise; in brackets the network's total capacity.",
         ""]  # fmt: skip
    for k, fn in yard.items():
        best = sorted(per, key=fn, reverse=True)[:10]
        T.append(f"- **{k}:** " + ", ".join(f"{n} {fn(n):.2f} ({yard['total capacity'](n):.1f})" for n in best))
    open(os.path.join(out, name + ".md"), "w").write("\n".join(T) + "\n")
    print("\n".join(T))
    return 0


def drift(out: str, train: str, tests: list[str]) -> int:
    """A readout trained on ``train``, judged on every folder of ``tests``."""
    stamp = lambda f: json.loads(open(os.path.join(f, "trials.jsonl")).readline())["time"]  # noqa: E731
    t0 = stamp(train)
    T = ["# Does a trained readout stay valid?", "",
         f"Readout trained on all sequences of `{train}`; strict processing capacity of each later measurement with "
         "that readout and with a readout trained on the later measurement itself (60 % of its sequences).", "",
         "| Measurement | Minutes after the first | Fixed readout | Own readout |", "|---|---|---|---|"]  # fmt: skip
    for f in tests:
        fixed = sum(b[1] for b in analyze_xwalsh.capacity_fixed(train, f)[0].values())
        own = sum(b[1] for b in analyze_xwalsh.capacity(f, 1)[1].values())
        T.append(f"| `{f}` | {(stamp(f) - t0) / 60:.0f} | {fixed:.2f} | {own:.2f} |")
    open(out, "w").write("\n".join(T) + "\n")
    print("\n".join(T))
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "scores":
        sys.exit(scores(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "rescored"))
    sys.exit(drift(sys.argv[2], sys.argv[3], sys.argv[4:]))
