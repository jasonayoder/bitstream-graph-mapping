"""Ablation of evolved circuits: knock out one part at a time and measure whether the behaviour changes.

Evolved hardware circuits often rely on parts that look irrelevant (Thompson's tone discriminator needed cells that
were not even connected to its output). Ablation tests which parts matter on the real chip: each *knockout* is a
modified genome that disables one component; the original and the knockout are measured in interleaved blocks on the
same board, and a permutation test with a correction for many tests (Benjamini-Hochberg) says which changes are real.
"Sham" knockouts (changes that should do nothing) control for measurement drift.

Components (``twoin``): nodes (output forced to a constant, both inputs disconnected) and connections (one input of a
node rewired to the constant 0, function kept); ``thompson`` cells and their function units. Classes of a node, from
the genome alone: ``core`` (the output logically depends on it), ``dead`` (wired into the output's cone but without
logical effect) and ``unconnected`` (no wired path to the output).

Measurers turn one hardware evaluation into metrics for each kind of task (variance, tone, digital stream). The die
temperature is never among them (the reading is contaminated by FPGA activity: journal 25, VarMax replicate). The
studies that use this module are in tools/studies/."""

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


def _core_nodes(ph) -> set:
    """Phenotype nodes the output logically depends on (truth tables evaluated with constant inputs fixed; inputs wired
    to the same source are one variable)."""
    out = ph.outputs["out"]
    core, todo = set(), [out[1]] if out[0] == "node" else []
    while todo:
        k = todo.pop()
        if k in core:
            continue
        core.add(k)
        n = ph.nodes[k]
        srcs = [s for s in dict.fromkeys(n.inputs) if s[0] != "const"]
        for var in srcs:
            others = [s for s in srcs if s != var]
            dep = False
            for mask in range(1 << len(others)):
                val = {o: (mask >> q) & 1 for q, o in enumerate(others)}
                res = []
                for x in (0, 1):
                    val[var] = x
                    idx = sum((s[1] if s[0] == "const" else val[s]) << b for b, s in enumerate(n.inputs))
                    res.append((n.func >> idx) & 1)
                if res[0] != res[1]:
                    dep = True
                    break
            if dep and var[0] == "node":
                todo.append(var[1])
    return core


def unit_of(key):
    """Phenotype node key -> ablation unit (grid position): (u, v) for twoin, (role, u, v) -> (u, v) for thompson."""
    return tuple(key[-2:])


def classify(mode, genome, clocked: bool = False) -> dict:
    """({unit: 'core' | 'dead' | 'unconnected'}, output unit). A unit (node / Thompson cell) takes the strongest class
    of its phenotype nodes."""
    ph = mode.decode(genome, clocked=clocked)
    cone, core = ph.reachable_from_outputs(), _core_nodes(ph)
    rank = {"unconnected": 0, "dead": 1, "core": 2}
    cls = {}
    for k in ph.nodes:
        c = "core" if k in core else "dead" if k in cone else "unconnected"
        u = unit_of(k)
        if rank[c] >= rank.get(cls.get(u), -1):
            cls[u] = c
    return cls, unit_of(ph.outputs["out"][1])


def knockouts(mode, genome, scope: str = "all", levels=(0, 1), what=("nodes", "connections"), clocked: bool = False):
    """[{id, kind, node, cls, detail, genome}] single-component knockouts (genomes differing from the original)."""
    nodes, _ = mode.decode_nodes(genome)
    cls, _out = classify(mode, genome, clocked)
    gene = list(genome[-8:]) if mode.output == "pin_gene" else None
    zero = mode.code("0") if "0" in mode.codes else None  # plain N/E/S/W inputs: no constant to rewire to
    items = []
    for k in sorted(nodes, key=lambda p: (p[1], p[0])):
        if scope == "cone" and cls[k] == "unconnected":
            continue
        faces = mode.face_sources(*k)
        if "nodes" in what:
            for c in levels:
                nn = {q: dict(v) for q, v in nodes.items()}
                keep = zero is None  # no constant-0 code: the node keeps its input wiring
                nn[k] = {
                    "A": nodes[k]["A"] if keep else zero,
                    "B": nodes[k]["B"] if keep else zero,
                    "f": 0b1111 if c else 0,
                    "reg": nodes[k]["reg"],
                }
                items.append(
                    {
                        "id": f"node_{k[0]}_{k[1]}_c{c}",
                        "kind": "node",
                        "node": list(k),
                        "cls": cls[k],
                        "detail": f"const {c}" + (" (inputs stay wired)" if zero is None else ""),
                        "genome": mode.encode_nodes(nn, gene),
                    }
                )
        if "connections" in what and zero is not None:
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
    """The tiles whose configuration differs between two configurations (to confirm a knockout changes only what it
    should)."""
    out = set()
    for name in ("logic_tiles", "io_tiles", "ramb_tiles", "ramt_tiles"):
        a, b = getattr(ic_a, name), getattr(ic_b, name)
        out |= {t for t in set(a) | set(b) if a.get(t) != b.get(t)}
    return out


def metrics_of(seg: dict) -> dict:
    """The metrics of one measured segment of the timed-analog-measurement firmware: ADC variance at 10 kS/s and 250
    kS/s, mean ADC voltage, edge rate, duty cycle."""
    dur = max(1, seg["dur_us"])
    # No die temperature here on purpose: the RP2350 sensor reading is contaminated by FPGA activity (journal 25,
    # section CORRECTION).
    mt = {
        "var10k": seg["var1_dec_x100"] / 100.0,
        "var250k": seg["var1_raw_x100"] / 100.0,
        "adc1_mv": seg["adc1_01mv"] / 10.0,
        "edges_per_ms": seg["edges"] * 1000.0 / dur,
        "duty": seg["high_us"] / dur,
    }
    return mt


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


META_KEYS = {"seq", "t", "item", "block", "bidx", "serial"}


def analyze(records: list[dict], metrics=None) -> dict:
    """records: measurement rows in sequence order with keys item, block ('base' | 'ko' | 'post'), metrics.
    Each knockout block is compared with the original blocks directly before and after it."""
    blocks = []  # (item, block, rows)
    for r in records:
        key = (r["item"], r["block"], r.get("bidx", 0))
        if not blocks or blocks[-1][0] != key:
            blocks.append((key, []))
        blocks[-1][1].append(r)
    base = [r for key, rows in blocks if key[1] == "base" for r in rows]
    if metrics is None:
        metrics = tuple(k for k in records[0] if k not in META_KEYS) if records else ()
    METRICS = tuple(metrics)  # noqa: N806  (shadows the module default on purpose)
    res = {"baseline": {}, "items": [], "metrics": list(METRICS)}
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
                # relative change; the absolute difference when the reference is 0 (e.g. output mismatches)
                "rel": float((ko.mean() - ref.mean()) / abs(ref.mean())) if ref.mean() else float(ko.mean()),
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
    zero = mode.code("0") if "0" in mode.codes else None
    nn = {q: dict(v) for q, v in nodes.items()}
    for k in nodes_out:
        k = tuple(k)
        keep = zero is None
        nn[k] = {
            "A": nodes[k]["A"] if keep else zero,
            "B": nodes[k]["B"] if keep else zero,
            "f": 0b1111 if level else 0,
            "reg": nodes[k]["reg"],
        }
    return mode.encode_nodes(nn, list(genome[-8:]) if mode.output == "pin_gene" else None)


def nodes_of_class(mode, genome, cls_name: str, clocked: bool = False) -> list:
    """The nodes of one class (``core``, ``dead``, ``unconnected``), in row-major order."""
    cls, _ = classify(mode, genome, clocked)
    return sorted((k for k, c in cls.items() if c == cls_name), key=lambda p: (p[1], p[0]))


# ---------------------------------------------------------------------------------------------- Thompson cells
def thompson_knockouts(mode, genome, scope="all", levels=(0, 1), what=("nodes", "functions"), clocked: bool = False):
    """Cell knockouts (`node`: function unit constant and all four outputs = that constant) and function knockouts
    (`function`: function unit constant, the output multiplexers keep routing)."""
    cells = mode.decode_cells(genome)
    cls, _ = classify(mode, genome, clocked)
    items = []
    for k in sorted(cells, key=lambda p: (p[1], p[0])):
        if scope == "cone" and cls[k] == "unconnected":
            continue
        for c in levels:
            y = 3 if c else 2
            if "nodes" in what:
                cc = {q: {**v, "o": dict(v["o"])} for q, v in cells.items()}
                cc[k] = {**cc[k], "y2": y, "y3": y, "o": {d: 0 for d in "NSEW"}}
                items.append(
                    {
                        "id": f"node_{k[0]}_{k[1]}_c{c}",
                        "kind": "node",
                        "node": list(k),
                        "cls": cls[k],
                        "detail": f"cell: F = {c}, all outputs = F",
                        "genome": mode.encode_cells(cc),
                    }
                )
            if "functions" in what:
                cc = {q: {**v, "o": dict(v["o"])} for q, v in cells.items()}
                cc[k] = {**cc[k], "y2": y, "y3": y}
                items.append(
                    {
                        "id": f"func_{k[0]}_{k[1]}_c{c}",
                        "kind": "function",
                        "node": list(k),
                        "cls": cls[k],
                        "detail": f"F = {c}, routing kept",
                        "genome": mode.encode_cells(cc),
                    }
                )
    return [it for it in items if it["genome"] != list(genome)]


def thompson_group(mode, genome, units, level: int) -> list[int]:
    """Genome with every cell in ``units`` knocked out at once (function unit = ``level``, all outputs = F)."""
    cells = mode.decode_cells(genome)
    cc = {q: {**v, "o": dict(v["o"])} for q, v in cells.items()}
    y = 3 if level else 2
    for k in units:
        k = tuple(k)
        cc[k] = {**cc[k], "y2": y, "y3": y, "o": {d: 0 for d in "NSEW"}}
    return mode.encode_cells(cc)


class Adapter:
    """What a fabric mode must provide for ablation: single knockouts, group knockouts, classes."""

    def __init__(self, mode, clocked):
        """Choose the knockout functions for the mode (``twoin`` or ``thompson``; others are not supported yet)."""
        self.mode, self.clocked = mode, clocked
        if mode.name not in ("twoin", "thompson"):
            raise NotImplementedError(f"ablation: no knockout definition for mode {mode.name!r} yet (twoin, thompson)")

    def individual(self, genome, scope, levels, what):
        """Single knockouts of the genome (scope, levels and kinds as in ``knockouts`` / ``thompson_knockouts``)."""
        fn = knockouts if self.mode.name == "twoin" else thompson_knockouts
        return fn(self.mode, genome, scope=scope, levels=levels, what=what, clocked=self.clocked)

    def group(self, genome, units, level):
        """One genome with all ``units`` knocked out at ``level``."""
        fn = group_knockout if self.mode.name == "twoin" else thompson_group
        return fn(self.mode, genome, units, level)

    def units(self, genome, cls_name):
        """The units (nodes or cells) of one class."""
        return nodes_of_class(self.mode, genome, cls_name, self.clocked)

    def tile(self, unit):
        """The chip tile of a unit."""
        return self.mode.tile(*unit)


# ---------------------------------------------------------------------------------------------- measurers
class Measurer:
    """Turns one hardware evaluation of a bitstream file into a dict of metrics. `primary`: the metrics used for
    decisions. The stimulus is identical for every evaluation of a study."""

    metrics: tuple = ()
    primary: tuple = ()

    def __init__(self, cfg, mode, task, serial, out):
        """Remember the study's config, mode, task, board and output folder (the backend is opened by ``open``)."""
        self.cfg, self.mode, self.task, self.serial, self.out = cfg, mode, task, serial, out
        self.be = None

    def close(self):
        """Release the board (close the backend)."""
        if self.be:
            self.be.close()
            self.be = None


class VarmaxMeasurer(Measurer):
    """Free-running circuits (varmax task, tone2 firmware): ADC1 variance + digital edge rate of pin 27."""

    metrics, primary = METRICS, ("var10k", "edges_per_ms")

    def open(self):
        """Open the timed-analog-measurement backend on the study's board (no automatic health check: the study runs
        its own) and fix the stimulus."""
        from bgm.backends import get_backend

        self.be = get_backend(
            "timed-analog-measurement",
            mode=self.mode,
            serials=[self.serial],
            clocked=self.cfg.clocked,
            health_check=False,
            workers=1,
        )
        self.stim = self.task.stimulus("train", 1)

    def measure(self, path, n):
        """Measure the bitstream file ``path`` ``n`` times; one metrics dict per measurement."""
        return [metrics_of(segs[0]) for _, segs in self.be.measure_files([path] * n, self.stim)]


class ToneMeasurer(Measurer):
    """Analog tone task (timed-analog-measurement backend): the same held-out sequence every time; signed level
    difference A - B, Thompson fitness, noise-aware fitness, overall duty and edge rate."""

    metrics, primary = ("diff", "thompson_raw", "noise_aware", "duty", "edges_per_ms"), ("diff", "edges_per_ms")

    def open(self):
        """Open the timed-analog-measurement backend and fix the held-out tone sequence (the same for every
        measurement)."""
        from bgm.backends import get_backend

        self.be = get_backend(
            "timed-analog-measurement",
            mode=self.mode,
            serials=[self.serial],
            clocked=self.cfg.clocked,
            health_check=False,
            workers=1,
        )
        self.stim = self.task.stimulus("heldout", self.cfg.seed)

    def measure(self, path, n):
        """Measure ``path`` ``n`` times: tone-task metrics plus overall duty and edge rate."""
        out = []
        for _, segs in self.be.measure_files([path] * n, self.stim):
            sc = self.task.score_segments(segs).metrics
            dur = max(1, sum(s["dur_us"] for s in segs))
            out.append(
                {
                    "diff": sc["diff"],
                    "thompson_raw": sc["thompson_raw"],
                    "noise_aware": sc["noise_aware"],
                    "duty": sum(s["high_us"] for s in segs) / dur,
                    "edges_per_ms": sum(s["edges"] for s in segs) * 1000.0 / dur,
                }
            )
        return out


class StreamMeasurer(Measurer):
    """Digital tasks (clocked-digital-stream backend): task score on the fixed training stream, fraction of output bits
    that differ from the original circuit's first recorded output (`mismatch`), duty and toggle rate."""

    metrics, primary = ("score", "mismatch", "duty", "toggle"), ("score", "mismatch")

    def open(self):
        """Open the clocked-digital-stream backend, fix the training stream, and load the original circuit's output
        if the study recorded it already."""
        import json
        import os

        from bgm.backends import get_backend

        hz = {k: v for k, v in self.cfg.backend.params.items() if k == "hz"}
        self.be = get_backend(
            "clocked-digital-stream",
            mode=self.mode,
            serials=[self.serial],
            clocked=self.cfg.clocked,
            health_check=False,
            workers=1,
            **hz,
        )
        self.stim = self.task.stimulus("train", self.cfg.seed)
        self.ref_path = os.path.join(self.out, "reference_output.json")
        self.ref = json.load(open(self.ref_path)) if os.path.exists(self.ref_path) else None

    def measure(self, path, n):
        """Measure ``path`` ``n`` times: task score, fraction of output bits that differ from the original circuit,
        duty and toggle rate."""
        import json

        out = []
        for _, outs in self.be.measure_files([path] * n, self.stim):
            if self.ref is None:  # the first evaluation of a study is the original circuit (baseline)
                self.ref = list(outs)
                json.dump(self.ref, open(self.ref_path, "w"))
            L = max(1, len(outs))
            out.append(
                {
                    "score": self.task.score(self.stim, outs).fitness,
                    "mismatch": sum(a != b for a, b in zip(outs, self.ref)) / L,
                    "duty": sum(outs) / L,
                    "toggle": sum(a != b for a, b in zip(outs, outs[1:])) / max(1, L - 1),
                }
            )
        return out


class VarmaxDigitalMeasurer(VarmaxMeasurer):
    """Free-running circuits on boards WITHOUT the analog wire: only the digital readout of pin 27 (the ADC pin floats
    there, so analog values are not recorded)."""

    metrics, primary = ("edges_per_ms", "duty"), ("edges_per_ms", "duty")

    def measure(self, path, n):
        """As ``VarmaxMeasurer.measure``, keeping only the digital metrics."""
        return [{k: v for k, v in mt.items() if k in self.metrics} for mt in super().measure(path, n)]


def get_measurer(cfg, mode, task, serial, out, digital_only: bool = False) -> Measurer:
    """The measurer for the task's kind (variance — digital-only on boards without the analog wire —, analog tone, or
    digital)."""
    kind = getattr(task, "kind", "digital")
    cls = {
        "varmax": VarmaxDigitalMeasurer if digital_only else VarmaxMeasurer,
        "analog": ToneMeasurer,
        "digital": StreamMeasurer,
    }[kind]
    return cls(cfg, mode, task, serial, out)
