#!/usr/bin/env python3
"""How well does the DIGITAL readout of pin 27 (edge rate, duty; available on every board) stand in for the ANALOG
readout (ADC1 variance = the VarMax fitness; needs the J3 wire)? No AI agent involved.

  offline   python tools/studies/proxy_study.py offline --out runs/proxy_x --run <varmax run dir> --ablation <dir>
            A1 across the circuits of an evolution run, A2 across knockouts of an ablation study, A3 within one circuit
  calib     python tools/studies/proxy_study.py calib <serial of the wired board> --out runs/proxy_x
            B: clocked square waves of known frequency (counter bit k at clock 48 MHz / div) measured both ways
  report    python tools/studies/proxy_study.py report --out runs/proxy_x      (report.md + figures)

Decision rule (stated in the report): the digital readout is an acceptable proxy in a regime if the rank correlation
with the analog fitness is >= 0.9 and both readouts agree on >= 90 % of the knockout effect calls.
"""

import argparse
import csv
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def rank(x):
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    for v in np.unique(x):  # average ranks of ties
        m = x == v
        r[m] = r[m].mean()
    return r


def spearman(a, b):
    ra, rb = rank(a), rank(b)
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def knn_cv_r2(X, y, k=10, folds=5, seed=0):
    """Cross-validated R^2 of a k-nearest-neighbour prediction of y from standardised X."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    X = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1)
    idx = np.random.default_rng(seed).permutation(len(y))
    pred = np.empty(len(y))
    for f in range(folds):
        te = idx[f::folds]
        tr = np.setdiff1d(idx, te)
        d = ((X[te][:, None, :] - X[tr][None, :, :]) ** 2).sum(-1)
        nn = np.argsort(d, axis=1)[:, :k]
        pred[te] = y[tr][nn].mean(1)
    ss = ((y - y.mean()) ** 2).sum()
    return float(1 - ((y - pred) ** 2).sum() / ss) if ss else float("nan"), pred


def seg_metrics(seg):
    dur = max(1, seg["dur_us"])
    return {
        "var10k": seg["var1_dec_x100"] / 100,
        "var250k": seg["var1_raw_x100"] / 100,
        "adc1_mv": seg["adc1_01mv"] / 10,
        "edges_per_ms": seg["edges"] * 1000 / dur,
        "duty": seg["high_us"] / dur,
    }


def cmd_offline(a):
    os.makedirs(a.out, exist_ok=True)
    res = {}
    # ---- A1: across circuits of an evolution run
    rows = []
    for line in open(os.path.join(a.run, "evaluations.jsonl")):
        r = json.loads(line)
        seg = r["info"]["segments"][0]
        if "var1_dec_x100" in seg:
            rows.append({"genome": r["genome"], **seg_metrics(seg)})
    v = np.array([r["var10k"] for r in rows])
    e = np.array([r["edges_per_ms"] for r in rows])
    d = np.array([r["duty"] for r in rows])
    act = e > 0
    X = np.column_stack([np.log10(e + 1), d, d * (1 - d)])
    r2, pred = knn_cv_r2(X, v)
    quiet = ~act
    res["A1"] = {
        "n": len(rows),
        "distinct_genomes": len({r["genome"] for r in rows}),
        "digitally_active": int(act.sum()),
        "digitally_silent": int(quiet.sum()),
        "silent_but_analog_active": int((quiet & (v > 5)).sum()),
        "silent_analog_max": float(v[quiet].max()) if quiet.any() else 0.0,
        "active_but_analog_flat": int((act & (v < 5)).sum()),
        "spearman_edges_all": spearman(e, v),
        "spearman_edges_active": spearman(e[act], v[act]) if act.sum() > 2 else None,
        "spearman_duty_spread_all": spearman(d * (1 - d), v),
        "knn_cv_r2_edges_duty": r2,
        "spearman_knn_pred": spearman(pred, v),
    }
    np.save(os.path.join(a.out, "a1.npy"), np.column_stack([v, e, d, pred]))
    # ---- A2: across knockouts
    if a.ablation:
        t = list(csv.DictReader(open(os.path.join(a.ablation, "summary.csv"))))
        t = [r for r in t if r["class"] != "sham"]
        an = json.load(open(os.path.join(a.ablation, "analysis.json")))
        floor = an.get("sham_floor", {})
        rv = np.array([float(r["var10k_rel"]) for r in t])
        re_ = np.array([float(r["edges_per_ms_rel"]) for r in t])
        ea = np.array([float(r["var10k_q"]) < 0.05 and abs(float(r["var10k_rel"])) > floor.get("var10k", 0) for r in t])
        ed = np.array(
            [
                float(r["edges_per_ms_q"]) < 0.05 and abs(float(r["edges_per_ms_rel"])) > floor.get("edges_per_ms", 0)
                for r in t
            ]
        )
        part = np.abs(rv) < 0.99  # exclude knockouts that stop the oscillation (both readouts trivially agree)
        res["A2"] = {
            "knockouts": len(t),
            "both": int((ea & ed).sum()),
            "analog_only": int((ea & ~ed).sum()),
            "digital_only": int((~ea & ed).sum()),
            "neither": int((~ea & ~ed).sum()),
            "agreement": float((ea == ed).mean()),
            "spearman_rel": spearman(rv, re_),
            "spearman_rel_partial": spearman(rv[part], re_[part]),
            "slope_var_per_edge_partial": float(np.polyfit(re_[part], rv[part], 1)[0]) if part.sum() > 2 else None,
            "digital_only_ids": [r["id"] for r, x, y in zip(t, ea, ed) if y and not x][:20],
            "analog_only_ids": [r["id"] for r, x, y in zip(t, ea, ed) if x and not y][:20],
        }
        np.save(os.path.join(a.out, "a2.npy"), np.column_stack([rv, re_]))
        # ---- A3: within one circuit (baseline evaluations of the original)
        m = [json.loads(x) for x in open(os.path.join(a.ablation, "measurements.jsonl"))]
        b = [r for r in m if r["block"] in ("base", "post")]
        bv, be = np.array([r["var10k"] for r in b]), np.array([r["edges_per_ms"] for r in b])
        res["A3"] = {
            "n": len(b),
            "pearson_var_edges": float(np.corrcoef(bv, be)[0, 1]),
            "spearman_var_edges": spearman(bv, be),
            "cv_var10k": float(bv.std() / bv.mean()),
            "cv_edges": float(be.std() / be.mean()),
            "pearson_var_adc": float(np.corrcoef(bv, [r["adc1_mv"] for r in b])[0, 1]),
        }
        np.save(os.path.join(a.out, "a3.npy"), np.column_stack([bv, be]))
    json.dump(res, open(os.path.join(a.out, "offline.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def calib_genome(m, k):
    """Synchronous counter clocked by the FPGA clock; bit k (frequency = f_clk / 2^(k+1)) drives the output pin."""
    z, own = m.code("0"), m.code("own")
    nodes = {(u, v): {"A": z, "B": z, "f": 0, "reg": 0} for u in range(m.W) for v in range(m.H)}
    nodes[(0, 0)] = {"A": z, "B": z, "f": 0b1111, "reg": 0}  # constant 1 = the counter's enable
    nodes[(1, 0)] = {"A": m.code("W"), "B": own, "f": 0b0110, "reg": 1}  # Q0 toggles on every clock
    for j in range(k):
        nodes[(j, j + 1)] = {"A": m.code("S"), "B": m.code("S"), "f": 0b1010, "reg": 0}  # carry c_j moved up
        nodes[(j + 1, j + 1)] = {"A": m.code("S"), "B": m.code("W"), "f": 0b1000, "reg": 0}  # c_{j+1} = Q_j AND c_j
        nodes[(j + 2, j + 1)] = {"A": m.code("W"), "B": own, "f": 0b0110, "reg": 1}  # Q_{j+1}
    target = (k + 1, k)
    gene = next(g for g in ([(c >> (7 - i)) & 1 for i in range(8)] for c in range(256)) if m.pin_node(g) == target)
    return m.encode_nodes(nodes, gene)


def cmd_calib(a):
    from bgm.backends import get_backend
    from bgm.models.step import simulate
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    os.makedirs(a.out, exist_ok=True)
    assert subprocess.run([os.path.join(ROOT, "tools", "host", "hw_guard.sh")], capture_output=True).returncode == 0
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    ks = [0, 1, 2, 3, 4]
    genomes = {k: calib_genome(m, k) for k in ks}
    for k, g in genomes.items():  # the model must give a square wave of period 2^(k+1)
        o = simulate(m.decode(g), [0] * 128).outputs["out"]
        per = 2 ** (k + 1)
        assert all(o[i] != o[i + per // 2] for i in range(8, 100)) and all(o[i] == o[i + per] for i in range(8, 90)), k
    consts = {"const0": m.constant_genome(0), "const1": m.constant_genome(1)}
    be = get_backend(
        "timed-analog-measurement", mode=m, serials=[a.serial], clocked=True, health_check=False, workers=1
    )
    rows = []
    try:
        for div in [int(x) for x in a.divs.split(",")]:
            task = get_task("varmax", div=div) if False else get_task("varmax")
            stim = task.stimulus("train", 1)
            stim.div = div
            order = [(f"k{k}", genomes[k], 48e6 / div / 2 ** (k + 1)) for k in ks] + [
                (n, g, 0.0) for n, g in consts.items()
            ]
            evs = be.evaluate([g for _, g, _ in order] * a.reps, stim)
            for i, e in enumerate(evs):
                name, _, f = order[i % len(order)]
                rows.append({"design": name, "div": div, "freq_hz": f, **seg_metrics(e.info["segments"][0])})
            print(
                f"div {div}: "
                + ", ".join(
                    f"{r['freq_hz'] / 1e3:.4g} kHz: var {r['var10k']:.0f} edges/ms {r['edges_per_ms']:.1f}"
                    for r in rows[-len(order) :][: len(ks)]
                ),
                flush=True,
            )
    finally:
        be.close()
    json.dump(rows, open(os.path.join(a.out, "calib.json"), "w"))
    hc = subprocess.run(
        [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), a.serial],
        capture_output=True,
        text=True,
    )
    print("health after:", "1/1 evaluations passed" in hc.stdout)


def cmd_cross(a):
    """C: the same varied genomes of an evolution run on one board (digital readout): edge rate and duty."""
    from bgm.backends import get_backend
    from bgm.config import load_config
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome
    from bgm.tasks import get_task

    os.makedirs(a.out, exist_ok=True)
    assert subprocess.run([os.path.join(ROOT, "tools", "host", "hw_guard.sh")], capture_output=True).returncode == 0
    sel_path = os.path.join(a.out, "genomes.json")
    if not os.path.exists(sel_path):  # the same selection for every board: spread over the edge rates seen in the run
        seen, act = set(), []
        for line in open(os.path.join(a.run, "evaluations.jsonl")):
            r = json.loads(line)
            seg = r["info"]["segments"][0]
            if r["genome"] not in seen and seg["edges"] > 0:
                seen.add(r["genome"])
                act.append((seg["edges"] * 1000 / max(1, seg["dur_us"]), r["genome"]))
        act.sort()
        pick = [act[int(i * (len(act) - 1) / (a.n - 1))] for i in range(a.n)]
        json.dump([{"genome": g, "run_edges_per_ms": e} for e, g in pick], open(sel_path, "w"))
    sel = json.load(open(sel_path))
    cfg = load_config(os.path.join(a.run, "config.yaml"))
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    stim = get_task(cfg.task.name, **cfg.task.params).stimulus("train", 1)
    be = get_backend(
        "timed-analog-measurement", mode=m, serials=[a.serial], clocked=cfg.clocked, health_check=False, workers=1
    )
    out = []
    try:
        gs = [hex_genome(x["genome"]) for x in sel]
        for rep in range(a.reps):
            for i, e in enumerate(be.evaluate(gs, stim)):
                seg = e.info["segments"][0]
                dur = max(1, seg["dur_us"])
                out.append(
                    {"i": i, "rep": rep, "edges_per_ms": seg["edges"] * 1000 / dur, "duty": seg["high_us"] / dur}
                )
    finally:
        be.close()
    json.dump(out, open(os.path.join(a.out, f"cross_{a.serial}.json"), "w"))
    print(a.serial, "done", len(out), flush=True)


def cmd_report(a):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    INK, INK2, SURF, GRID, B, O, G = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df", "#2a78d6", "#eb6834", "#1baf7a"
    off = (
        json.load(open(os.path.join(a.out, "offline.json")))
        if os.path.exists(os.path.join(a.out, "offline.json"))
        else {}
    )
    L = [
        "# Digital readout as a proxy for the analog readout",
        "",
        "Analog = ADC1 variance of pin 27 (the VarMax fitness; wired board only). Digital = edge rate and duty of pin 27 "
        "measured by the RP2350 (every board). Generated by `tools/studies/proxy_study.py`.",
        "",
    ]

    def style(ax, xl, yl, title):
        ax.set_facecolor(SURF)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(GRID)
        ax.grid(color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(colors=INK2, labelsize=7)
        ax.set_xlabel(xl, color=INK2, fontsize=8)
        ax.set_ylabel(yl, color=INK2, fontsize=8)
        ax.set_title(title, loc="left", color=INK, fontsize=9)

    if "A1" in off:
        A = off["A1"]
        L += [
            "## A1 Across the circuits of an evolution run",
            "",
            f"{A['n']} evaluations ({A['distinct_genomes']} distinct genomes): {A['digitally_active']} with digital edges, "
            f"{A['digitally_silent']} without.",
            "",
            "| Measure | Value |",
            "|---|---|",
            f"| Rank correlation, edge rate vs analog variance (all) | {A['spearman_edges_all']:.3f} |",
            f"| Rank correlation, edge rate vs analog variance (circuits with edges) | {A['spearman_edges_active']:.3f} |",
            f"| Rank correlation, duty·(1−duty) vs analog variance | {A['spearman_duty_spread_all']:.3f} |",
            f"| Analog variance predicted from edge rate + duty (k-NN, 5-fold): R² | {A['knn_cv_r2_edges_duty']:.3f} |",
            f"| … rank correlation of that prediction | {A['spearman_knn_pred']:.3f} |",
            f"| No digital edges but analog variance > 5 counts | {A['silent_but_analog_active']} (max {A['silent_analog_max']:.1f}) |",
            f"| Digital edges but analog variance < 5 counts | {A['active_but_analog_flat']} |",
            "",
        ]
        d = np.load(os.path.join(a.out, "a1.npy"))
        fig, ax = plt.subplots(1, 2, figsize=(10, 4), dpi=160, facecolor=SURF)
        ax[0].scatter(d[:, 1] + 1, d[:, 0] + 0.1, s=4, color=B, alpha=0.35, lw=0)
        ax[0].set_xscale("log")
        ax[0].set_yscale("log")
        style(ax[0], "edge rate + 1 (edges / ms)", "analog variance + 0.1 (counts)", "A1 edge rate vs analog variance")
        ax[1].scatter(d[:, 3] + 0.1, d[:, 0] + 0.1, s=4, color=G, alpha=0.35, lw=0)
        ax[1].set_xscale("log")
        ax[1].set_yscale("log")
        style(
            ax[1],
            "predicted from edge rate + duty (counts)",
            "analog variance + 0.1 (counts)",
            "A1 prediction (cross-validated)",
        )
        fig.tight_layout()
        fig.savefig(os.path.join(a.out, "a1.png"), facecolor=SURF)
        plt.close(fig)
        L += ["![A1](a1.png)", ""]
    if "A2" in off:
        A = off["A2"]
        L += [
            "## A2 Across knockouts of one circuit (ablation study)",
            "",
            f"{A['knockouts']} knockouts. Effect calls (significant and larger than every sham):",
            "",
            "| | digital: effect | digital: none |",
            "|---|---|---|",
            f"| **analog: effect** | {A['both']} | {A['analog_only']} |",
            f"| **analog: none** | {A['digital_only']} | {A['neither']} |",
            "",
            f"Agreement {100 * A['agreement']:.1f} %. Rank correlation of the relative changes {A['spearman_rel']:.3f} "
            f"(without the knockouts that stop the oscillation: {A['spearman_rel_partial']:.3f}); for those, 1 % of edge "
            f"rate corresponds to {A['slope_var_per_edge_partial']:.2f} % of analog variance.",
            f"Digital only: {', '.join(A['digital_only_ids']) or '–'}. Analog only: {', '.join(A['analog_only_ids']) or '–'}.",
            "",
        ]
    if "A3" in off:
        A = off["A3"]
        L += [
            "## A3 Within one circuit (repeated evaluations of the original)",
            "",
            f"{A['n']} evaluations: correlation of the run-to-run fluctuations of analog variance and edge rate "
            f"{A['pearson_var_edges']:+.3f} (rank {A['spearman_var_edges']:+.3f}); coefficient of variation: analog "
            f"{100 * A['cv_var10k']:.2f} %, edge rate {100 * A['cv_edges']:.2f} %.",
            "",
        ]
    cpath = os.path.join(a.out, "calib.json")
    if os.path.exists(cpath):
        rows = json.load(open(cpath))
        sq = [r for r in rows if r["freq_hz"] > 0]
        fs = sorted({r["freq_hz"] for r in sq})
        agg = []
        for f in fs:
            g = [r for r in sq if r["freq_hz"] == f]
            agg.append(
                {
                    "f": f,
                    **{
                        k: float(np.mean([r[k] for r in g]))
                        for k in ("var10k", "var250k", "adc1_mv", "edges_per_ms", "duty")
                    },
                }
            )
        ok = [x for x in agg if abs(x["edges_per_ms"] / (x["f"] / 1000) - 1) < 0.02]  # the counter counts rising edges
        fmax = max((x["f"] for x in ok), default=0)
        L += [
            "## B Calibration with square waves of known frequency (clocked counter bit, 50 % duty)",
            "",
            f"{len(fs)} frequencies from {min(fs):.4g} Hz to {max(fs) / 1e6:.4g} MHz. The edge counter (rising edges) is "
            f"within 2 % of f at {len(ok)} of {len(agg)} frequencies, up to {fmax / 1e6:.4g} MHz. Analog variance at 10 kS/s: "
            f"{sum(1 for x in agg if x['var10k'] < 5)} of {len(agg)} frequencies read < 5 counts (aliasing against the "
            "sampling rate / ADC bandwidth).",
            "",
            "| Frequency | edges/ms measured | expected f | ratio | duty | ADC1 mean (mV) | analog variance 10 kS/s | 250 kS/s |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for x in agg:
            exp = x["f"] / 1000
            L.append(
                f"| {x['f']:.5g} Hz | {x['edges_per_ms']:.2f} | {exp:.2f} | {x['edges_per_ms'] / exp:.3f} | {x['duty']:.3f} | "
                f"{x['adc1_mv']:.0f} | {x['var10k']:.1f} | {x['var250k']:.1f} |"
            )
        c = {n: [r for r in rows if r["design"] == n] for n in ("const0", "const1")}
        L += [
            "",
            "Constants: "
            + "; ".join(
                f"{n}: duty {np.mean([r['duty'] for r in v]):.3f}, ADC1 {np.mean([r['adc1_mv'] for r in v]):.0f} mV, variance "
                f"{np.mean([r['var10k'] for r in v]):.2f}"
                for n, v in c.items()
                if v
            )
            + ".",
            "",
        ]
        fig, ax = plt.subplots(1, 2, figsize=(10, 4), dpi=160, facecolor=SURF)
        f = np.array([x["f"] for x in agg])
        ax[0].plot(f, [x["edges_per_ms"] for x in agg], "o-", color=B, ms=3, lw=1.5, label="measured")
        ax[0].plot(f, f / 1000, "--", color=INK2, lw=1, label="expected f")
        ax[0].set_xscale("log")
        ax[0].set_yscale("log")
        style(ax[0], "square-wave frequency (Hz)", "edges / ms", "B digital: edge rate")
        ax[0].legend(frameon=False, fontsize=7)
        ax[1].plot(f, [x["var10k"] for x in agg], "o-", color=O, ms=3, lw=1.5, label="10 kS/s (fitness)")
        ax[1].plot(f, [x["var250k"] for x in agg], "o-", color=G, ms=3, lw=1.5, label="250 kS/s")
        ax[1].set_xscale("log")
        style(ax[1], "square-wave frequency (Hz)", "mean |Δ| of ADC1 (counts)", "B analog: variance")
        ax[1].legend(frameon=False, fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(a.out, "calib.png"), facecolor=SURF)
        plt.close(fig)
        L += ["![Calibration](calib.png)", ""]
    if "A1" in off and "A2" in off:
        r1, ag = off["A1"]["spearman_knn_pred"], off["A2"]["agreement"]
        L += [
            "## Verdict by the stated rule",
            "",
            f"Rank correlation (prediction from digital metrics vs analog fitness, across circuits): {r1:.3f} "
            f"({'meets' if r1 >= 0.9 else 'below'} 0.9). Agreement on knockout effect calls: {100 * ag:.1f} % "
            f"({'meets' if ag >= 0.9 else 'below'} 90 %).",
            "",
        ]
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("offline")
    o.add_argument("--out", required=True)
    o.add_argument("--run", required=True)
    o.add_argument("--ablation", default="")
    o.set_defaults(fn=cmd_offline)
    c = sub.add_parser("calib")
    c.add_argument("serial")
    c.add_argument("--out", required=True)
    c.add_argument("--divs", default="1,2,3,5,8,12,20,32,50,80,125,200,320,500,800,1000")
    c.add_argument("--reps", type=int, default=3)
    c.set_defaults(fn=cmd_calib)
    x = sub.add_parser("cross")
    x.add_argument("serial")
    x.add_argument("--out", required=True)
    x.add_argument("--run", required=True)
    x.add_argument("--n", type=int, default=50)
    x.add_argument("--reps", type=int, default=2)
    x.set_defaults(fn=cmd_cross)
    r = sub.add_parser("report")
    r.add_argument("--out", required=True)
    r.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
