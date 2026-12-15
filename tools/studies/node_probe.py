#!/usr/bin/env python3
"""Noise at each node of an evolved analog circuit, and how much wiring the output there changes it (WORKLOG item 18).

    python tools/studies/node_probe.py build   <run> <out>                 # variants + safety checks (no hardware)
    python tools/studies/node_probe.py analog  <out> [--k 20] [--board I]  # A and B: ADC + edges on pin 27
    python tools/studies/node_probe.py digital <out> [--k 20] [--board I]  # C: edge counts on pins 27 and 18
    python tools/studies/node_probe.py report  <out>
    python tools/studies/node_probe.py figure  <png> <out1>,<out2>      # fabric maps of A and B

Why: an evolved analog circuit (input-free variance maximisation, a ring oscillator with logically "dead" nodes that
still change it, journal 23) is read at one node only, its output. What does the signal look like at the other nodes
of the output's cone, and does the wire that reads a node change the circuit? Board I has one analog channel (ADC1 on
pin 27), so every node is read one at a time:

- **A, moved output** (``move_u_v``): the pin gene points at node (u, v) instead of the evolved output node; pin 27 now
  carries that node's signal (ADC variance and mean, edge rate, duty; their spread over repeats = its noise). The
  evolved output node loses its wire to the pin.
- **B, tap** (``tap_u_v``): the evolved circuit unchanged, plus one extra wire from node (u, v) to FPGA pin 18 (an
  output only for this measurement). Pin 27 still carries the evolved output: any change is caused by the extra wire.
- **C, digital read of the tap**: the B bitstreams on the edge-counter-10ch firmware, which counts rising edges on
  pins 27 and 18 in the same 100 ms window — the tapped node's own edge rate, and the evolved output's at the same time.

Controls: the 8 nodes of the output's cone, plus the nearest and the farthest node that is not wired to the output;
sham re-uploads of the original. Measurement design and statistics are those of the ablation study
(``tools/studies/ablation.py``, ``bgm.analysis.ablation``): each variant k times, each followed by k measurements of the
original (the oscillator drifts slowly), permutation tests with false-discovery correction, effects larger than every
sham. Safety: every bitstream passes the firmware interlock rules (S3) and the full client verifier (S4) before it is
sent — taps with pin 18 as an allowed output — plus a contention check; the edge counter has no on-board interlock,
so the PC's checks are its protection (docs/guide/operations.md)."""

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import shutil
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import ablation  # noqa: E402

TAP_PIN = "18"  # FPGA pin of the tap: an RP2350 input (GPIO 27), counted by the edge counter
WINDOW_US = 100_000


def gene_for(mode, node):
    """An 8-bit pin gene that selects ``node`` (searched over all 256 values)."""
    for v in range(256):
        g = [(v >> (7 - i)) & 1 for i in range(8)]
        if mode.pin_node(g) == tuple(node):
            return g
    raise ValueError(f"no pin gene reaches {node}")


def controls(cls, out, exclude=()):
    """The unconnected nodes nearest to and farthest from the output node (Manhattan distance), never the input node
    (the pin gene cannot select it; it is clamped to the input)."""
    unc = [n for n, c in cls.items() if c == "unconnected" and tuple(n) not in exclude]
    unc.sort(key=lambda n: (abs(n[0] - out[0]) + abs(n[1] - out[1]), n))
    return [unc[0], unc[-1]]


def build(run, out):
    """Make and check every variant's bitstream; write ``variants.json`` and ``bits/``."""
    from bgm.analysis.ablation import classify
    from bgm.chip.env import pin_locations
    from bgm.chip.interlock import firmware_check, output_cells, verify_file
    from bgm.chip.template import configure_output
    from bgm.phenotype.pack import read_bin, write_bin
    from bgm.route.nets import contention
    from bgm.route.pins import route_to_pin

    cfg, m, _task, g = ablation.load(run)
    cls, outn = classify(m, g, cfg.clocked)
    cone = sorted(n for n, c in cls.items() if c != "unconnected")
    ctrl = controls(cls, outn, exclude={tuple(m.in_node)})
    tpl = m.template(log=lambda *a: None)
    os.makedirs(os.path.join(out, "bits"), exist_ok=True)
    pins = pin_locations()
    items = []

    def check(path, outputs):
        """S3 + S4 (with these allowed outputs) + no contention; raises if any fails."""
        data = open(path, "rb").read()
        ok3 = firmware_check(data)
        ok4 = verify_file(path, outputs=output_cells(outputs)) if outputs != ["27"] else verify_file(path)
        cont = contention(read_bin(path, os.path.dirname(path)))
        if not (ok3[0] and ok4 == (True, "ok") and not cont):
            raise RuntimeError(f"{path}: S3 {ok3}, S4 {ok4}, contention {cont}")

    orig = write_bin(m.compile(tpl, g, clocked=cfg.clocked)[0], os.path.join(out, "bits", "original"))
    check(orig, ["27"])
    for node in cone + ctrl:
        kind = cls[node] if node in cone else "control"
        if tuple(node) != tuple(outn):  # A: the output moved to this node
            g2 = list(g[:-8]) + gene_for(m, node)
            ic, _ = m.compile(tpl, g2, clocked=cfg.clocked)
            p = write_bin(ic, os.path.join(out, "bits", f"move_{node[0]}_{node[1]}"))
            check(p, ["27"])
            items.append({"id": f"move_{node[0]}_{node[1]}", "kind": "move", "node": list(node), "cls": kind,
                          "detail": "output moved to the node"})  # fmt: skip
        ic, _ = m.compile(tpl, g, clocked=cfg.clocked)  # B: the evolved circuit + a wire from the node to pin 18
        configure_output(ic, TAP_PIN)
        x, y = m.tile(*node)
        path = route_to_pin(ic, (x, y, m.node_lc), pins[TAP_PIN])
        p = write_bin(ic, os.path.join(out, "bits", f"tap_{node[0]}_{node[1]}"))
        check(p, ["27", TAP_PIN])
        items.append({"id": f"tap_{node[0]}_{node[1]}", "kind": "tap", "node": list(node), "cls": kind,
                      "detail": f"extra wire to pin {TAP_PIN} ({len(path)} switches)"})  # fmt: skip
    meta = {"source": run, "output_node": list(outn), "cone": [list(n) for n in cone], "controls": [list(n) for n in ctrl],
            "classes": {f"{n[0]},{n[1]}": c for n, c in cls.items() if c != "unconnected"}, "tap_pin": TAP_PIN,
            "items": items}  # fmt: skip
    json.dump(meta, open(os.path.join(out, "variants.json"), "w"), indent=1)
    print(f"{run}: output {outn}, cone {cone}, controls {ctrl}: {len(items)} variants built and checked -> {out}")


class _Study(ablation.Study):
    """The ablation study's measurement stage, with bitstreams built beforehand (``build``) instead of knockouts."""

    def add_prebuilt(self, it, src_bits):
        """Register a variant whose bitstream is already built and checked; copy it into this stage's bits/."""
        if it["kind"] != "sham":
            shutil.copy(os.path.join(src_bits, it["id"] + ".bin"), os.path.join(self.out, "bits", it["id"] + ".bin"))
        self.items[it["id"]] = it


class EdgeMeasurer:
    """Edge counts on pins 27 and 18 in one hardware-timed window (iCEFARM state edge-counter-10ch)."""

    metrics = primary = ("e27_per_ms", "e18_per_ms")

    def __init__(self, serial, window_us=WINDOW_US):
        """Remember the board and the counting window."""
        self.serial, self.window_us, self.cl = serial, window_us, None

    def open(self):
        """Reserve the board in the edge-counter state."""
        from bgm.backends.icefarm import _make_client

        self.cl = _make_client("edge-counter-10ch", "http://localhost:8080", f"node-probe-{os.getpid()}",
                               logging.getLogger("node_probe"))  # fmt: skip
        for _ in range(20):
            got = self.cl.reserve_serials([self.serial])
            if got and self.serial in got:
                return
            time.sleep(10)
        raise RuntimeError(f"could not reserve {self.serial}")

    def measure(self, path, n):
        """``n`` windows of the bitstream ``path``; edges per ms on pins 27 (GPIO 20) and 18 (GPIO 27)."""
        if self.serial not in (self.cl.extend([self.serial]) or []):
            raise RuntimeError("extend failed")
        evs = [self.cl.make_eval(self.serial, path, f"W{self.window_us}\n") for _ in range(n)]
        res = {r.evaluation.id: r.value for r in self.cl.evaluateEvaluations(evs, result_timeout=120)}
        out = []
        for e in evs:
            v = res.get(e.id)
            w = v.get("window_us") if isinstance(v, dict) else None
            if not w or "ch" not in v or abs(w - self.window_us) > self.window_us / 1000:  # the timer reports e.g. 100,001
                raise RuntimeError(f"bad edge-counter result: {v}")
            ms = w / 1000
            out.append({"e27_per_ms": v["ch"]["20"] / ms, "e18_per_ms": v["ch"]["27"] / ms})
        return out

    def close(self):
        """Release the board."""
        if self.cl:
            self.cl.stop()
            self.cl = None


def measure(out, stage, k, board, seed=18):
    """Stage ``analog`` (A + B on the timed-analog-measurement firmware) or ``digital`` (C: the taps on the edge
    counter): every variant k times followed by k measurements of the original, shams interleaved, random order."""
    from bgm.config.lab import resolve_serial

    v = json.load(open(os.path.join(out, "variants.json")))
    serial = resolve_serial(board)
    sdir = os.path.join(out, stage)
    st = _Study(v["source"], serial, sdir, k, 2 * k)
    if stage == "digital":
        st.meas = EdgeMeasurer(serial)
        ablation.use_metrics(EdgeMeasurer.primary)
    items = [it for it in v["items"] if stage == "analog" or it["kind"] == "tap"]
    if stage == "digital":  # the original once more as an item: its pin-18 count is the zero line of the taps
        items = items + [{"id": "orig_again", "kind": "sham", "node": None, "cls": "sham", "detail": "original"}]
    rnd = random.Random(seed)
    rnd.shuffle(items)
    order, n_sham = [], 0
    for i, it in enumerate(items):
        if i % 5 == 2:
            sh = {"id": f"sham_{n_sham}", "kind": "sham", "node": None, "cls": "sham", "detail": "original re-uploaded"}
            st.add_prebuilt(sh, None)
            order.append(sh["id"])
            n_sham += 1
        st.add_prebuilt(it, os.path.join(out, "bits"))
        order.append(it["id"])
    st.save_plan(stage=stage, window_us=WINDOW_US if stage == "digital" else None)
    try:
        st.open()
        for i in order:
            st.measure(i)
    finally:
        st.close()


def _stats(rows, item, block, m):
    """Mean, standard deviation and coefficient of variation of metric ``m`` over one item's block."""
    xs = [r[m] for r in rows if r["item"] == item and r["block"] == block]
    mu = statistics.mean(xs)
    sd = statistics.stdev(xs) if len(xs) > 1 else 0.0
    return mu, sd, (sd / mu if mu else 0.0)


def report(out):
    """RESULTS.md: per node, its own signal (A), what the tap does to the evolved output (B), its edge rate read
    digitally beside the output (C)."""
    from bgm.analysis.ablation import analyze

    v = json.load(open(os.path.join(out, "variants.json")))
    lines = [f"# Node probe of `{v['source']}` (WORKLOG item 18)", "",
             f"Output node {tuple(v['output_node'])}; cone {len(v['cone'])} nodes; controls {[tuple(c) for c in v['controls']]}; "
             f"tap pin {v['tap_pin']}.", ""]  # fmt: skip
    rows_a = [json.loads(x) for x in open(os.path.join(out, "analog", "measurements.jsonl"))]
    res = analyze(rows_a)
    floor = ablation.sham_floor(res)
    by = {it["item"]: it for it in res["items"]}
    base = {m: _stats(rows_a, "baseline", "base", m) for m in ("var10k", "adc1_mv", "edges_per_ms", "duty")}
    lines += ["## A — the signal at each node (output moved there; ADC1 and edges on pin 27)", "",
              "| Node | Class | ADC variance (var10k) | ADC mean (mV) | Edges per ms | Duty | Edge rate spread over repeats (CV) |",
              "|---|---|---|---|---|---|---|",
              f"| {tuple(v['output_node'])} (evolved output) | {v['classes'][','.join(map(str, v['output_node']))]} | "
              f"{base['var10k'][0]:.0f} ± {base['var10k'][1]:.0f} | {base['adc1_mv'][0]:.0f} | {base['edges_per_ms'][0]:,.0f} | "
              f"{base['duty'][0]:.3f} | {100 * base['edges_per_ms'][2]:.2f} % |"]  # fmt: skip
    for it in v["items"]:
        if it["kind"] != "move":
            continue
        s = {m: _stats(rows_a, it["id"], "ko", m) for m in ("var10k", "adc1_mv", "edges_per_ms", "duty")}
        lines.append(f"| {tuple(it['node'])} | {it['cls']} | {s['var10k'][0]:.0f} ± {s['var10k'][1]:.0f} | "
                     f"{s['adc1_mv'][0]:.0f} | {s['edges_per_ms'][0]:,.0f} | {s['duty'][0]:.3f} | "
                     f"{100 * s['edges_per_ms'][2]:.2f} % |")  # fmt: skip
    lines += ["", "## B — what an extra wire from the node to pin 18 does to the evolved output (pin 27)", "",
              f"Change against the interleaved original; an effect needs q < 0.05 and a change larger than every sham "
              f"(largest sham: var10k {100 * floor.get('var10k', 0):.2f} %, edges {100 * floor.get('edges_per_ms', 0):.2f} %).", "",
              "| Node | Class | Δ ADC variance | q | Δ edges per ms | q | Δ duty | Effect |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for it in v["items"]:
        if it["kind"] != "tap":
            continue
        r = by[it["id"]]
        eff = ablation.is_effect(r, floor, 0.05)
        lines.append(f"| {tuple(it['node'])} | {it['cls']} | {100 * r['var10k']['rel']:+.2f} % | {r['var10k']['q']:.3f} | "
                     f"{100 * r['edges_per_ms']['rel']:+.2f} % | {r['edges_per_ms']['q']:.3f} | {100 * r['duty']['rel']:+.2f} % | "
                     f"{', '.join(eff) if eff else '—'} |")  # fmt: skip
    dpath = os.path.join(out, "digital", "measurements.jsonl")
    if os.path.exists(dpath):
        rows_d = [json.loads(x) for x in open(dpath)]
        resd = analyze(rows_d)
        floord = ablation.sham_floor(resd)
        byd = {it["item"]: it for it in resd["items"]}
        b27 = _stats(rows_d, "baseline", "base", "e27_per_ms")
        lines += ["", "## C — the tap read digitally (edge counter, 100 ms windows): the node on pin 18, the output on 27",
                  "", f"Original: pin 27 {b27[0]:,.0f} edges per ms (spread {100 * b27[2]:.2f} %); pin 18 not driven.", "",
                  "| Node | Class | Node's edges per ms (pin 18) | Spread (CV) | Output's Δ edges (pin 27) | q | Effect |",
                  "|---|---|---|---|---|---|---|"]  # fmt: skip
        for it in v["items"]:
            if it["kind"] != "tap":
                continue
            s18 = _stats(rows_d, it["id"], "ko", "e18_per_ms")
            r = byd[it["id"]]
            q27 = r["e27_per_ms"].get("q", r["e27_per_ms"]["p"])  # the ablation rule: significant and beyond every sham
            eff = q27 < 0.05 and abs(r["e27_per_ms"]["rel"]) > floord.get("e27_per_ms", 0.0)
            lines.append(f"| {tuple(it['node'])} | {it['cls']} | {s18[0]:,.0f} | {100 * s18[2]:.2f} % | "
                         f"{100 * r['e27_per_ms']['rel']:+.2f} % | {r['e27_per_ms']['q']:.3f} | {'yes' if eff else '—'} |")  # fmt: skip
    lines.append("")
    open(os.path.join(out, "RESULTS.md"), "w").write("\n".join(lines))
    print("\n".join(lines))


def figure(outs, path):
    """One row per circuit, three fabric maps: (1) the edge rate at each node read by moving the output there (A);
    (2) the same node read through an extra wire to pin 18, the evolved output staying in place (C); (3) how much that
    extra wire changes the evolved output's edge rate (B, analog firmware). Panels 1 and 2 share one colour scale, so
    a node that looks different depending on how it is read stands out. The evolved output node is outlined."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    from matplotlib.patches import Rectangle

    from bgm.analysis.ablation import analyze

    ink, body, surf, grid = "#14213D", "#3D4B66", "#F3F2EE", "#D9D7D0"
    seq = LinearSegmentedColormap.from_list("seq", ["#DCE8F7", "#2A78D6", "#0B3A75"])
    div = LinearSegmentedColormap.from_list("div", ["#C2410C", "#F4F3F0", "#2A78D6"])
    fig, axes = plt.subplots(len(outs), 3, figsize=(15, 5.0 * len(outs)), dpi=150)
    axes = [axes] if len(outs) == 1 else axes
    for row_axes, out in zip(axes, outs):
        v = json.load(open(os.path.join(out, "variants.json")))
        rows = [json.loads(x) for x in open(os.path.join(out, "analog", "measurements.jsonl"))]
        res_a = analyze(rows)
        res = {it["item"]: it for it in res_a["items"]}
        floor = ablation.sham_floor(res_a)
        rows_d = [json.loads(x) for x in open(os.path.join(out, "digital", "measurements.jsonl"))]
        outn = tuple(v["output_node"])
        moved = {outn: _stats(rows, "baseline", "base", "edges_per_ms")[0]}
        tapped, effect = {}, {}
        for it in v["items"]:
            n = tuple(it["node"])
            if it["kind"] == "move":
                moved[n] = _stats(rows, it["id"], "ko", "edges_per_ms")[0]
            elif it["kind"] == "tap":
                effect[n] = 100 * res[it["id"]]["edges_per_ms"]["rel"]
                tapped[n] = _stats(rows_d, it["id"], "ko", "e18_per_ms")[0]
        vmax = max(list(moved.values()) + list(tapped.values()))
        lim = max(1.0, max(abs(x) for x in effect.values()))
        name = os.path.basename(v["source"])
        panels = (
            (moved, seq, None, f"{name}\nA: output moved to the node — edges per ms"),
            (tapped, seq, None, "C: node read through an extra wire (pin 18) — edges per ms"),
            (effect, div, TwoSlopeNorm(0, -lim, lim),
             f"B: that extra wire's effect on the output's edges (%)\nshams within ±{100 * floor['edges_per_ms']:.1f} %"),
        )  # fmt: skip
        for ax, (vals, cmap, norm, title) in zip(row_axes, panels):
            for u in range(8):
                for w in range(8):
                    ax.add_patch(Rectangle((u, w), 0.94, 0.94, fc=surf, ec=grid, lw=0.6))
            for (u, w), val in vals.items():
                f = norm(val) if norm else val / vmax
                ax.add_patch(Rectangle((u, w), 0.94, 0.94, fc=cmap(f), ec="white", lw=1.0))
                dark = f > 0.6 or (norm is not None and f < 0.2)
                txt = f"{val / 1000:.1f}k" if norm is None else f"{val:+.1f}"
                ax.text(u + 0.47, w + 0.47, txt, ha="center", va="center", fontsize=8.5,
                        color="white" if dark else ink)  # fmt: skip
            ax.add_patch(Rectangle(outn, 0.94, 0.94, fill=False, ec=ink, lw=2.4))
            ax.set_xlim(-0.1, 8)
            ax.set_ylim(-0.1, 8)
            ax.set_aspect("equal")
            ax.set_xticks([i + 0.47 for i in range(8)], range(8), color=body, fontsize=9)
            ax.set_yticks([i + 0.47 for i in range(8)], range(8), color=body, fontsize=9)
            for sp in ax.spines.values():
                sp.set_visible(False)
            ax.tick_params(length=0)
            ax.set_title(title, fontsize=10, color=ink, loc="left")
    fig.text(0.5, 0.005, "8×8 fabric, node column (x) and row (y); grey: not measured; outlined: the evolved output node",
             ha="center", fontsize=9, color=body)  # fmt: skip
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path)
    print("wrote", path)


def main() -> int:
    """Build, measure or report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("build", "analog", "digital", "report", "figure"))
    ap.add_argument("a")
    ap.add_argument("b", nargs="?")
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--board", default="I")
    x = ap.parse_args()
    if x.what == "build":
        build(x.a, x.b)
    elif x.what == "report":
        report(x.a)
    elif x.what == "figure":  # a = output png, b = comma-separated study folders
        figure(x.b.split(","), x.a)
    else:
        measure(x.a, x.what, x.k, x.board)
    return 0


if __name__ == "__main__":
    sys.exit(main())
