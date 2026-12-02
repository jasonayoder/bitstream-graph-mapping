#!/usr/bin/env python3
"""Population diversity of an evolution run, from its gens.jsonl (no hardware, safe while a run is live).

    python3 tone/diversity.py r2c [r2n ...]     -> build/evolve/<run>/diversity.md, diversity.png
Genotypic: unique genomes, mean pairwise Hamming distance (fraction of bits), mean distance to the
generation's best, mean per-locus entropy (bits), fraction of loci fixed (all individuals equal).
Phenotypic (from the measured segments): counts of constant-low / constant-high / copy-like (input-rate
edges, duty ~0.5) / fast oscillator (> 100x input edges) / other outputs, and fitness spread (std, IQR).
"""
import json
import math
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def genotype_stats(hexes):
    n = len(hexes)
    ints = [int(h, 16) for h in hexes]
    nbits = len(hexes[0]) * 4
    uniq = len(set(hexes))
    tot, pairs = 0, 0
    for i in range(n):
        for j in range(i + 1, n):
            tot += bin(ints[i] ^ ints[j]).count("1")
            pairs += 1
    mean_pair = tot / pairs / nbits if pairs else 0.0
    ones = [0] * nbits
    for x in ints:
        b = bin(x)[2:].zfill(nbits)
        for k, c in enumerate(b):
            if c == "1":
                ones[k] += 1
    ent, fixed = 0.0, 0
    for c in ones:
        p = c / n
        if p in (0.0, 1.0):
            fixed += 1
        else:
            ent += -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
    return uniq, mean_pair, ent / nbits, fixed / nbits, ints


def classify(segs):
    """segs: [[tone, dur_us, high_us, edges, high_ns], ...]"""
    dur = sum(s[1] for s in segs)
    high = sum(s[2] for s in segs) / dur
    edges = sum(s[3] for s in segs)
    in_edges = sum(500 if s[0] == "A" else 5000 for s in segs) * (sum(s[1] for s in segs) / (len(segs) * 500000))
    if edges == 0:
        return "const_high" if high > 0.5 else "const_low"
    if edges > 100 * in_edges:
        return "oscillator"
    if abs(edges - in_edges) / in_edges < 0.05 and 0.4 < high < 0.6:
        return "copy_like"
    return "other"


def analyse(run):
    d = os.path.join(ROOT, "build", "evolve", run)
    rows = [json.loads(l) for l in open(os.path.join(d, "gens.jsonl"))]
    out = []
    for r in rows:
        uniq, mpair, ent, fixed, ints = genotype_stats(r["genomes"])
        b = ints[r["best"]]
        nbits = len(r["genomes"][0]) * 4
        dbest = st.mean(bin(x ^ b).count("1") for x in ints) / nbits
        cls = {}
        for segs in r["segments"]:
            c = classify(segs)
            cls[c] = cls.get(c, 0) + 1
        f = sorted(r["fitness"])
        q1, q3 = f[len(f) // 4], f[3 * len(f) // 4]
        out.append({"gen": r["gen"], "uniq": uniq, "pair": mpair, "dbest": dbest, "ent": ent, "fixed": fixed,
                    "cls": cls, "fstd": st.pstdev(f), "fiqr": q3 - q1, "best": f[-1], "median": f[len(f) // 2]})
    return out


def report(run, out):
    d = os.path.join(ROOT, "build", "evolve", run)
    kinds = ["const_low", "const_high", "copy_like", "oscillator", "other"]
    md = [f"# Diversity of run {run} ({len(out)} generations)", "",
          "| gen | unique | pairwise Hamming | dist. to best | locus entropy | loci fixed | "
          + " | ".join(kinds) + " | fitness std | IQR | best | median |",
          "|" + "---|" * (10 + len(kinds))]
    for o in out:
        if o["gen"] % 10 == 0 or o is out[-1]:
            md.append(f"| {o['gen']} | {o['uniq']} | {o['pair']:.4f} | {o['dbest']:.4f} | {o['ent']:.4f} | "
                      f"{o['fixed']:.3f} | " + " | ".join(str(o['cls'].get(k, 0)) for k in kinds)
                      + f" | {o['fstd']:.2e} | {o['fiqr']:.2e} | {o['best']:.2e} | {o['median']:.2e} |")
    open(os.path.join(d, "diversity.md"), "w").write("\n".join(md) + "\n")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
        g = [o["gen"] for o in out]
        ax[0].plot(g, [o["pair"] for o in out], label="mean pairwise Hamming")
        ax[0].plot(g, [o["dbest"] for o in out], label="mean distance to best")
        ax[0].plot(g, [o["ent"] for o in out], label="mean locus entropy (bits)")
        ax[0].plot(g, [o["fixed"] for o in out], label="fraction of loci fixed")
        ax[0].set_xlabel("generation"); ax[0].legend(); ax[0].grid(alpha=.3); ax[0].set_title(f"{run}: genotype")
        bottom = [0] * len(out)
        for k in kinds:
            v = [o["cls"].get(k, 0) for o in out]
            ax[1].bar(g, v, bottom=bottom, label=k, width=1.0)
            bottom = [a + b for a, b in zip(bottom, v)]
        ax[1].set_xlabel("generation"); ax[1].legend(fontsize=8); ax[1].set_title(f"{run}: output behaviour classes")
        fig.savefig(os.path.join(d, "diversity.png"), dpi=120, bbox_inches="tight")
    except ImportError:
        pass
    return md


if __name__ == "__main__":
    for run in sys.argv[1:]:
        out = analyse(run)
        md = report(run, out)
        print("\n".join(md[:2] + md[2:4] + md[-4:]))
