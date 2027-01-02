#!/usr/bin/env python3
"""Does the chip do what a network's wiring says? Compares measured networks with the clocked model (no board needed).

    .venv312/bin/python pulse_decay/model_res.py <measurement folder> [--names a,b] [--out <file.md>]
        [--scan <label> [--need e0000=0.85,e0985=0.99]]

Why (WORKLOG item 33): the Boolean networks of ``design5.py`` run without a clock: each link is a delay line that is
meant to take one or two input bits. If every link took exactly that time, a network would compute what a plain
program computes, step by step: node value = its table applied to its input bit and to its sources one or two samples
earlier. This is the **clocked model** (``clocked`` below). Where the chip's samples differ from it, links are not
taking the time they are meant to take. The comparison is made on the very input sequences the chip got, sample by
sample; the score (processing capacity, or symbol error rate of the equaliser) is computed from the model's samples
with the same analysis as from the chip's.

Works on the raw trials of ``evolve_res.py`` and ``measure_res.py`` (``<folder>/genomes.json`` and
``<folder>/board_<letter>/<network>/<time>/trials.jsonl``; the oldest searches have no ``board_…`` level). Prints one
table row per network, means over its repeats, and writes the table to ``--out``.

``--scan <label>``: the folder holds the same networks with matched links for chips of several speeds, named
``<label>_<network>_m<100 × factor>`` (``collect_nets.py``). Prints, per factor, the share of samples equal to the
model and picks the factor with the highest mean over the networks: the speed of this chip. ``--need`` says which
agreement each network must reach at that factor; the exit status is 0 only if all do."""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design5  # noqa: E402

LAG = 2  # input step k shows on a node's sample k + 2 (shell timing, the same in all designs)


def clocked(nodes: list[dict], u: np.ndarray, samples: int) -> np.ndarray:
    """The network with every link exactly one or two samples long: trials × nodes × samples (0/1).

    ``u``: input bits, trials × steps × channels. All nodes are 0 until the input arrives, as on the chip, where the
    shell holds the input at 0 for long enough before each sequence."""
    trials, steps = u.shape[0], u.shape[1]
    x = np.zeros((samples + 2, len(nodes), trials), dtype=np.uint8)  # two samples of history in front
    tables = np.array([[design5.node_table(q) >> i & 1 for i in range(8)] for q in nodes], dtype=np.uint8)
    for s in range(samples):
        for i, q in enumerate(nodes):
            at = np.zeros(trials, dtype=np.uint8)  # the table row each trial looks up
            slot = 0
            if q["in"] is not None:
                if 0 <= s - LAG < steps:
                    at |= u[:, s - LAG, q["in"]]
                slot = 1
            for src, delay, *_ in q["links"]:
                at |= x[s + 2 - (1 if delay == 3 else 2), src] << slot
                slot += 1
            x[s + 2, i] = tables[i][at]
    return x[2:].transpose(2, 1, 0)


def trial_files(folder: str, name: str) -> list[str]:
    """The raw-trials files of a network, one per measurement, oldest first."""
    found = [f for sub in ("board_*", "") for f in glob.glob(os.path.join(folder, sub, name, "*", "trials.jsonl"))]
    return sorted(found, key=lambda f: os.path.basename(os.path.dirname(f)))


def read(path: str, net: dict) -> tuple[list[dict], np.ndarray, np.ndarray]:
    """(records, input bits: trials × steps × channels, the chip's samples: trials × nodes × samples)."""
    recs = [json.loads(line) for line in open(path)]
    as_bits = lambda text: np.frombuffer(text.encode(), dtype=np.uint8) - 48  # noqa: E731
    u = np.array([as_bits(r["word"]) for r in recs]).reshape(len(recs), net["L"], net["B"])
    x = np.array([as_bits("".join(r["x"])) for r in recs]).reshape(len(recs), len(net["nodes"]), net["S"])
    return recs, u, x


def score(path: str) -> float:
    """The search's own score of a raw-trials folder: symbol error rate (equaliser) or strict capacity."""
    if '"equal"' in open(os.path.join(path, "trials.jsonl")).readline():
        import analyze_xeq

        return next(v for k, v in analyze_xeq.analyse(path)[3].items() if "RESERVOIR" in k)
    import analyze_xwalsh

    return float(sum(b[1] for b in analyze_xwalsh.capacity(path, 1)[1].values()))


def compare(path: str, net: dict) -> dict:
    """One measurement against the clocked model on the same inputs: ``same`` (share of equal samples), ``nodes``
    (share per node), ``chip`` and ``model`` (the score of each)."""
    recs, u, x = read(path, net)
    y = clocked(net["nodes"], u, net["S"])
    same = (x == y)[:, :, LAG:]  # before sample 2 nothing has arrived: always equal
    with tempfile.TemporaryDirectory() as tmp:  # the same analysis, fed with the model's samples
        with open(os.path.join(tmp, "trials.jsonl"), "w") as f:
            for r, rows in zip(recs, y):
                f.write(json.dumps(dict(r, x=["".join(map(str, row)) for row in rows.tolist()])) + "\n")
        model = score(tmp)
    return {"same": float(same.mean()), "nodes": same.mean(axis=(0, 2)), "chip": score(os.path.dirname(path)),
            "model": model, "equal": "d" in recs[0]}  # fmt: skip


def summary(folder: str, names: list[str]) -> dict:
    """{network: means over its measurements}: ``same``, ``nodes``, and the lists ``chip`` and ``model`` of scores."""
    genomes = json.load(open(os.path.join(folder, "genomes.json")))
    design5.VARIANTS.update(genomes)  # the analyses look a network's shape up there
    out = {}
    for n in names or list(genomes):
        rows = [compare(f, genomes[n]) for f in trial_files(folder, n)]
        if rows:
            out[n] = {"same": float(np.mean([r["same"] for r in rows])), "equal": rows[0]["equal"],
                      "nodes": np.mean([r["nodes"] for r in rows], axis=0), "n": len(rows),
                      "chip": [r["chip"] for r in rows], "model": [r["model"] for r in rows]}  # fmt: skip
    return out


def table(res: dict) -> list[str]:
    """The Markdown table of ``summary``."""
    L = ["| Network | Measurements | Chip | Clocked model, same inputs | Samples as in the model | "
         "Nodes with at least 99 % | Lowest node |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    for n, r in res.items():
        show = (lambda v: f"{100 * np.mean(v):.2f} %") if r["equal"] else (lambda v: f"{np.mean(v):.2f}")
        L.append(f"| {n} | {r['n']} | {show(r['chip'])} | {show(r['model'])} | {100 * r['same']:.1f} % | "
                 f"{(r['nodes'] >= 0.99).sum()} of {len(r['nodes'])} | {100 * r['nodes'].min():.0f} % |")  # fmt: skip
    return L


def best_factor(res: dict, label: str) -> tuple[float, dict]:
    """(the factor at which the scanned networks follow the model best, {factor: {network: agreement}}).

    Best = the highest mean over the networks; only factors at which every scanned network was measured count."""
    scan: dict = {}
    for n, r in res.items():
        m = re.fullmatch(re.escape(label) + r"_(.+)_m(\d+)", n)
        if m:
            scan.setdefault(int(m[2]) / 100, {})[m[1]] = r["same"]
    nets = {net for row in scan.values() for net in row}
    full = {f: row for f, row in sorted(scan.items()) if set(row) == nets}
    if not full:
        raise SystemExit(f"no complete factor scan named {label}_… in this folder")
    return max(full, key=lambda f: np.mean(list(full[f].values()))), full


def main() -> int:
    """Compare, print and write the table; with ``--scan`` pick the chip's factor and check the needed agreement."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--names", default="", help="networks of the folder's genomes file, comma-separated (default: all)")
    ap.add_argument("--out", default="", help="write the table to this Markdown file as well")
    ap.add_argument("--scan", default="", help="label of a factor scan: pick the factor")
    ap.add_argument("--need", default="", help="agreement each scanned network must reach, e.g. e0000=0.85,e0985=0.99")
    a = ap.parse_args()
    res = summary(a.folder, [n for n in a.names.split(",") if n])
    lines, met = table(res), True
    if a.scan:
        best, scan = best_factor(res, a.scan)
        nets = sorted(next(iter(scan.values())))
        lines += ["", "Share of samples equal to the clocked model, by the factor the links were matched for:", "",
                  "| Factor | " + " | ".join(nets) + " | Mean |", "|---|" + "---|" * (len(nets) + 1)]  # fmt: skip
        for f, row in scan.items():
            lines.append(f"| {f:.2f} | " + " | ".join(f"{100 * row[n]:.1f} %" for n in nets)
                         + f" | {100 * np.mean(list(row.values())):.1f} % |")  # fmt: skip
        need = {k: float(v) for k, v in (x.split("=") for x in a.need.split(",") if x)}
        met = all(scan[best][k] >= v for k, v in need.items())
        said = ", ".join(f"{k} {100 * scan[best][k]:.1f} % (needed {100 * v:.0f} %)" for k, v in need.items())
        lines += ["", f"Best factor: {best:.2f}." + (f" {said}: {'met' if met else 'NOT met'}." if need else "")]
    print("\n".join(lines))
    if a.out:
        open(a.out, "w").write("\n".join(lines) + "\n")
    return 0 if met else 1


if __name__ == "__main__":
    sys.exit(main())
