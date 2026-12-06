"""Ablation of evolved `twoin` circuits: single-component knockouts and the statistics to judge them.

Components: nodes (output forced to a constant, both inputs disconnected) and connections (one input of a node rewired
to the constant 0, function kept). Classes of a node, from the genome alone: ``core`` (the output logically depends on
it), ``dead`` (wired into the output's cone but without logical effect), ``unconnected`` (no wired path to the output).
"""

from __future__ import annotations

import numpy as np

METRICS = ("var10k", "var250k", "adc1_mv", "edges_per_ms", "duty")


def _depends(f: int, vals, i: int) -> bool:
    """Does f (index a + 2b) depend on input i when constant inputs are fixed (vals[j] = bit or None = free)?"""
    rng = [[0, 1] if v is None else [v] for v in vals]
    for a in rng[0]:
        for b in rng[1]:
            x, y = [a, b], [a, b]
            x[i], y[i] = 0, 1
            if ((f >> (x[0] + 2 * x[1])) & 1) != ((f >> (y[0] + 2 * y[1])) & 1):
                return True
    return False


def classify(mode, genome, clocked: bool = False) -> dict:
    """{node: 'core' | 'dead' | 'unconnected'} and the output node."""
    ph = mode.decode(genome, clocked=clocked)
    out = ph.outputs["out"][1]
    cone = ph.reachable_from_outputs()
    core, todo = set(), [out]
    while todo:
        k = todo.pop()
        if k in core:
            continue
        core.add(k)
        n = ph.nodes[k]
        vals = [s[1] if s[0] == "const" else None for s in n.inputs]
        for i in (0, 1):
            s = n.inputs[i]
            if s[0] == "node" and _depends(n.func, vals, i):
                todo.append(s[1])
    return {k: "core" if k in core else "dead" if k in cone else "unconnected" for k in ph.nodes}, out


def knockouts(mode, genome, scope: str = "all", levels=(0, 1), what=("nodes", "connections"), clocked: bool = False):
    """[{id, kind, node, cls, detail, genome}] single-component knockouts (genomes differing from the original)."""
    nodes, _ = mode.decode_nodes(genome)
    cls, _out = classify(mode, genome, clocked)
    gene = list(genome[-8:]) if mode.output == "pin_gene" else None
    zero = mode.code("0")
    items = []
    for k in sorted(nodes, key=lambda p: (p[1], p[0])):
        if scope == "cone" and cls[k] == "unconnected":
            continue
        faces = mode.face_sources(*k)
        if "nodes" in what:
            for c in levels:
                nn = {q: dict(v) for q, v in nodes.items()}
                nn[k] = {"A": zero, "B": zero, "f": 0b1111 if c else 0, "reg": nodes[k]["reg"]}
                items.append(
                    {
                        "id": f"node_{k[0]}_{k[1]}_c{c}",
                        "kind": "node",
                        "node": list(k),
                        "cls": cls[k],
                        "detail": f"const {c}",
                        "genome": mode.encode_nodes(nn, gene),
                    }
                )
        if "connections" in what:
            for inp in ("A", "B"):
                src = mode.codes[nodes[k][inp]]
                if src == "0" or (src in faces and faces[src] is None):
                    continue  # already a constant (code 0 or a dead-end edge)
                nn = {q: dict(v) for q, v in nodes.items()}
                nn[k][inp] = zero
                items.append(
                    {
                        "id": f"conn_{k[0]}_{k[1]}_{inp}",
                        "kind": "connection",
                        "node": list(k),
                        "cls": cls[k],
                        "detail": f"{inp} <- {src} cut",
                        "genome": mode.encode_nodes(nn, gene),
                    }
                )
    return [it for it in items if it["genome"] != list(genome)]


def changed_tiles(ic_a, ic_b) -> set:
    out = set()
    for name in ("logic_tiles", "io_tiles", "ramb_tiles", "ramt_tiles"):
        a, b = getattr(ic_a, name), getattr(ic_b, name)
        out |= {t for t in set(a) | set(b) if a.get(t) != b.get(t)}
    return out


def metrics_of(seg: dict) -> dict:
    dur = max(1, seg["dur_us"])
    return {
        "var10k": seg["var1_dec_x100"] / 100.0,
        "var250k": seg["var1_raw_x100"] / 100.0,
        "adc1_mv": seg["adc1_01mv"] / 10.0,
        "edges_per_ms": seg["edges"] * 1000.0 / dur,
        "duty": seg["high_us"] / dur,
    }


def perm_test(a, b, n: int = 10000, seed: int = 0) -> float:
    """Two-sided permutation p-value for the difference of means."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    obs = abs(a.mean() - b.mean())
    if obs == 0:
        return 1.0
    pool = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    idx = np.argsort(rng.random((n, len(pool))), axis=1)
    pa = pool[idx[:, : len(a)]].mean(axis=1)
    pb = pool[idx[:, len(a) :]].mean(axis=1)
    return float((1 + np.sum(np.abs(pa - pb) >= obs - 1e-12)) / (n + 1))


def bh(pvals) -> list[float]:
    """Benjamini-Hochberg q-values."""
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    q = np.empty(len(p))
    prev = 1.0
    for rank, i in enumerate(order[::-1]):
        m = len(p) - rank
        prev = min(prev, p[i] * len(p) / m)
        q[i] = prev
    return q.tolist()


def analyze(records: list[dict], k_base_block: int = 10) -> dict:
    """records: measurement rows in sequence order with keys item, block ('base' | 'ko' | 'post'), metrics.
    Each knockout block is compared with the original blocks directly before and after it."""
    blocks = []  # (item, block, rows)
    for r in records:
        key = (r["item"], r["block"], r.get("bidx", 0))
        if not blocks or blocks[-1][0] != key:
            blocks.append((key, []))
        blocks[-1][1].append(r)
    base = [r for key, rows in blocks if key[1] == "base" for r in rows]
    res = {"baseline": {}, "items": []}
    for m in METRICS:
        x = np.array([r[m] for r in base])
        if len(x):
            res["baseline"][m] = {
                "n": len(x),
                "mean": float(x.mean()),
                "sd": float(x.std(ddof=1)) if len(x) > 1 else 0.0,
                "min": float(x.min()),
                "max": float(x.max()),
                "drift_first_last": float(x[len(x) // 2 :].mean() - x[: len(x) // 2].mean()),
            }
    for i, (key, rows) in enumerate(blocks):
        if key[1] != "ko":
            continue
        before = blocks[i - 1][1] if i > 0 and blocks[i - 1][0][1] in ("base", "post") else []
        after = blocks[i + 1][1] if i + 1 < len(blocks) and blocks[i + 1][0][1] == "post" else []
        if not before or not after:
            continue
        it = {"item": key[0], "n_ko": len(rows), "n_ref": len(before) + len(after)}
        for m in METRICS:
            ko = np.array([r[m] for r in rows])
            b, a = np.array([r[m] for r in before]), np.array([r[m] for r in after])
            ref = np.concatenate([b, a])
            it[m] = {
                "ko": float(ko.mean()),
                "ref": float(ref.mean()),
                "diff": float(ko.mean() - ref.mean()),
                "rel": float((ko.mean() - ref.mean()) / ref.mean()) if ref.mean() else 0.0,
                "p": perm_test(ko, ref, seed=i),
                "carry_diff": float(a.mean() - b.mean()),
                "carry_p": perm_test(a, b, seed=i + 7919),
            }
        res["items"].append(it)
    real = [it for it in res["items"] if not it["item"].startswith("sham")]
    for m in METRICS:
        for it, q in zip(real, bh([it[m]["p"] for it in real]) if real else []):
            it[m]["q"] = q
        for it, q in zip(real, bh([it[m]["carry_p"] for it in real]) if real else []):
            it[m]["carry_q"] = q
    return res


def group_knockout(mode, genome, nodes_out, level: int) -> list[int]:
    """Genome with every node of ``nodes_out`` forced to the constant ``level`` and its inputs disconnected."""
    nodes, _ = mode.decode_nodes(genome)
    zero = mode.code("0")
    nn = {q: dict(v) for q, v in nodes.items()}
    for k in nodes_out:
        k = tuple(k)
        nn[k] = {"A": zero, "B": zero, "f": 0b1111 if level else 0, "reg": nodes[k]["reg"]}
    return mode.encode_nodes(nn, list(genome[-8:]) if mode.output == "pin_gene" else None)


def nodes_of_class(mode, genome, cls_name: str, clocked: bool = False) -> list:
    cls, _ = classify(mode, genome, clocked)
    return sorted((k for k, c in cls.items() if c == cls_name), key=lambda p: (p[1], p[0]))
