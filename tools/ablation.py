#!/usr/bin/env python3
"""Ablation study of an evolved `twoin` circuit on hardware (tone2 firmware, analog-wired board).

    .venv312/bin/python tools/ablation.py run <run or results dir> <serial> --out runs/ablation_x
        [--scope cone|all] [--levels 0,1] [--what nodes,connections] [--k 10] [--baseline 100] [--only id,id] [--seed 1]
    .venv312/bin/python tools/ablation.py analyze runs/ablation_x

Protocol: baseline (original circuit, blocks of k) -> for every knockout in random order: k evaluations of the knockout,
then k of the original again. A knockout is compared with the original blocks directly before and after it (drift);
"after" vs "before" tests carry-over. Sham knockouts (the original under another name) estimate false positives.
Every bitstream passes S3 + S4 and must differ from the original only in the knocked-out node's tile.
Resumable: rerun the same command. Guard (tools/hw_guard.sh) every 10 items; health check before and after.
"""

import argparse
import csv
import json
import os
import random
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def health(serial):
    r = subprocess.run(
        [os.path.join(ROOT, "firmware", "health_check_serial.sh"), serial], capture_output=True, text=True
    )
    return "1/1 evaluations passed" in r.stdout


def guard():
    return subprocess.run([os.path.join(ROOT, "tools", "hw_guard.sh")], capture_output=True).returncode == 0


def load(run):
    from bgm.config import load_config
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome
    from bgm.tasks import get_task

    cfg = load_config(f"{run}/config.yaml")
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    g = hex_genome(json.load(open(f"{run}/best.json"))["genome"])
    return cfg, m, get_task(cfg.task.name, **cfg.task.params), g


def cmd_run(a):
    from bgm.analysis.ablation import changed_tiles, knockouts, metrics_of
    from bgm.backends import get_backend
    from bgm.chip.interlock import verify_file
    from bgm.phenotype.pack import write_bin

    cfg, m, task, g = load(a.source)
    os.makedirs(os.path.join(a.out, "bits"), exist_ok=True)
    plan_path = os.path.join(a.out, "plan.json")
    tmpl = m.template(log=lambda s: None)
    ic0, _ = m.compile(tmpl, g, clocked=cfg.clocked)
    orig = write_bin(ic0, os.path.join(a.out, "bits", "original"))
    assert verify_file(orig) == (True, "ok")
    if os.path.exists(plan_path):
        plan = json.load(open(plan_path))
    else:
        items = knockouts(
            m,
            g,
            scope=a.scope,
            levels=[int(x) for x in a.levels.split(",")],
            what=a.what.split(","),
            clocked=cfg.clocked,
        )
        if a.only:
            keep = set(a.only.split(","))
            items = [it for it in items if it["id"] in keep]
        rnd = random.Random(a.seed)
        rnd.shuffle(items)
        plan, n_sham = [], 0
        for i, it in enumerate(items):
            if i % 10 == 5:
                plan.append({"id": f"sham_{n_sham}", "kind": "sham", "node": None, "cls": "sham", "detail": "original"})
                n_sham += 1
            ic, _ = m.compile(tmpl, it["genome"], clocked=cfg.clocked)
            diff = changed_tiles(ic0, ic)
            if not diff:
                it["skipped"] = "bitstream identical to the original"
            else:
                assert diff == {m.tile(*it["node"])}, (it["id"], diff)
                p = write_bin(ic, os.path.join(a.out, "bits", it["id"]))
                ok = verify_file(p)
                assert ok == (True, "ok"), (it["id"], ok)
                it["tiles_changed"] = len(diff)
            del it["genome"]
            plan.append(it)
        json.dump(
            {
                "source": a.source,
                "serial": a.serial,
                "k": a.k,
                "baseline": a.baseline,
                "scope": a.scope,
                "levels": a.levels,
                "what": a.what,
                "items": plan,
            },
            open(plan_path, "w"),
            indent=1,
        )
        plan = json.load(open(plan_path))
    items, k = plan["items"], plan["k"]
    todo = [it for it in items if not it.get("skipped")]
    print(
        f"{len(todo)} knockouts (+{sum(1 for it in items if it.get('skipped'))} identical, skipped), k = {k}",
        flush=True,
    )
    mpath = os.path.join(a.out, "measurements.jsonl")
    rows = [json.loads(x) for x in open(mpath)] if os.path.exists(mpath) else []
    seq = len(rows)
    n_base = sum(1 for r in rows if r["block"] == "base")
    done = {}
    for r in rows:
        if r["block"] in ("ko", "post"):
            done.setdefault(r["item"], {"ko": 0, "post": 0})[r["block"]] += 1
    # an item is complete only with both blocks; an incomplete last item is measured again from its start
    complete = {i for i, d in done.items() if d["ko"] >= k and d["post"] >= k}
    if any(i not in complete for i in done):
        rows = [r for r in rows if r["block"] == "base" or r["item"] in complete]
        with open(mpath, "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        seq = len(rows)
    assert guard(), "hw_guard STOP"
    assert health(a.serial), "health check failed before the study"
    be = get_backend("tone", mode=m, serials=[a.serial], clocked=cfg.clocked, health_check=False, workers=1)
    stim = task.stimulus("train", 1)
    f = open(mpath, "a")

    def block(path, item, kind, n, bidx=0):
        nonlocal seq
        for serial, segs in be.measure_files([path] * n, stim):
            r = {
                "seq": seq,
                "t": time.time(),
                "item": item,
                "block": kind,
                "bidx": bidx,
                "serial": serial,
                **metrics_of(segs[0]),
            }
            f.write(json.dumps(r) + "\n")
            seq += 1
        f.flush()

    t0 = time.time()
    try:
        bi = n_base // k
        while n_base < plan["baseline"]:
            block(orig, "baseline", "base", k, bidx=bi)
            n_base += k
            bi += 1
        if not complete and rows and rows[-1]["block"] != "base":
            pass
        if complete:  # after a resume: a fresh original block so the next knockout has a recent "before"
            block(orig, "baseline", "base", k, bidx=bi)
        for i, it in enumerate(todo):
            if it["id"] in complete:
                continue
            if i % 10 == 0 and not guard():
                print("hw_guard STOP", flush=True)
                break
            path = orig if it["kind"] == "sham" else os.path.join(a.out, "bits", it["id"] + ".bin")
            block(path, it["id"], "ko", k)
            block(orig, it["id"], "post", k)
            n_done = len(complete) + sum(1 for x in todo[: i + 1] if x["id"] not in complete)
            print(f"{n_done}/{len(todo)} {it['id']} ({it['cls']}) | {time.time() - t0:.0f} s", flush=True)
    finally:
        f.close()
        be.close()
    print("health after:", health(a.serial), flush=True)


def cmd_analyze(a):
    from bgm.analysis.ablation import METRICS, analyze

    plan = json.load(open(os.path.join(a.out, "plan.json")))
    rows = [json.loads(x) for x in open(os.path.join(a.out, "measurements.jsonl"))]
    res = analyze(rows)
    meta = {it["id"]: it for it in plan["items"]}
    k = plan["k"]
    base = res["baseline"]
    L = [
        f"# Ablation: {os.path.basename(a.out.rstrip('/'))}",
        "",
        f"Source `{plan['source']}`, board {plan['serial']}, k = {k} per block, scope {plan['scope']}, "
        f"levels {plan['levels']}, {len(res['items'])} knockouts measured, {len(rows)} evaluations.",
        "",
        "## Baseline (original circuit)",
        "",
        "| Metric | n | mean | sd | min | max | 2nd half − 1st half | detectable Δ (k) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    mde = {}
    for mname in METRICS:
        b = base.get(mname)
        if not b:
            continue
        mde[mname] = 2.8 * b["sd"] * (1 / k + 1 / (2 * k)) ** 0.5  # 80 % power, alpha 0.05, ko k vs ref 2k
        L.append(
            f"| {mname} | {b['n']} | {b['mean']:.2f} | {b['sd']:.2f} | {b['min']:.2f} | {b['max']:.2f} | "
            f"{b['drift_first_last']:+.2f} | {mde[mname]:.2f} ({100 * mde[mname] / b['mean'] if b['mean'] else 0:.1f} %) |"
        )
    shams = [it for it in res["items"] if it["item"].startswith("sham")]
    real = [it for it in res["items"] if not it["item"].startswith("sham")]
    L += [
        "",
        f"Sham knockouts (original re-uploaded): {len(shams)}; with p < 0.05 on var10k: "
        f"{sum(1 for s in shams if s['var10k']['p'] < 0.05)}, on edges_per_ms: "
        f"{sum(1 for s in shams if s['edges_per_ms']['p'] < 0.05)} (expected ≈ 5 %).",
        "",
    ]
    table = []
    for it in real:
        md = meta[it["item"]]
        sig = [mn for mn in METRICS if it[mn].get("q", 1) < 0.05]
        carry = [mn for mn in METRICS if it[mn].get("carry_q", 1) < 0.05]
        table.append(
            {
                "id": it["item"],
                "class": md["cls"],
                "kind": md["kind"],
                "detail": md["detail"],
                **{f"{mn}_{x}": it[mn][x] for mn in METRICS for x in ("ko", "ref", "rel", "p", "q")},
                "significant": ",".join(sig),
                "carry_over": ",".join(carry),
            }
        )
    with open(os.path.join(a.out, "summary.csv"), "w", newline="") as fcsv:
        if table:
            w = csv.DictWriter(fcsv, fieldnames=list(table[0]))
            w.writeheader()
            w.writerows(table)
    for cls in ("core", "dead", "unconnected"):
        sub = [t for t in table if t["class"] == cls]
        if not sub:
            continue
        nsig = sum(1 for t in sub if t["significant"])
        L += [
            f"## Class `{cls}`: {len(sub)} knockouts, {nsig} with a significant effect (q < 0.05 on any metric)",
            "",
            "| Knockout | Change | var10k ko / ref | Δ % | q | edges/ms ko / ref | Δ % | q | ADC1 mV ko / ref | significant | carry-over |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        show = sub if cls != "unconnected" else sorted(sub, key=lambda t: min(t["var10k_q"], t["edges_per_ms_q"]))[:25]
        for t in show:
            L.append(
                f"| {t['id']} | {t['detail']} | {t['var10k_ko']:.1f} / {t['var10k_ref']:.1f} | {100 * t['var10k_rel']:+.1f} | "
                f"{t['var10k_q']:.3f} | {t['edges_per_ms_ko']:.1f} / {t['edges_per_ms_ref']:.1f} | "
                f"{100 * t['edges_per_ms_rel']:+.1f} | {t['edges_per_ms_q']:.3f} | {t['adc1_mv_ko']:.0f} / {t['adc1_mv_ref']:.0f} | "
                f"{t['significant'] or '–'} | {t['carry_over'] or '–'} |"
            )
        if cls == "unconnected" and len(sub) > 25:
            L.append(f"\n(25 of {len(sub)} shown, smallest q first; all in summary.csv)")
        L.append("")
    open(os.path.join(a.out, "summary.md"), "w").write("\n".join(L) + "\n")
    json.dump(res, open(os.path.join(a.out, "analysis.json"), "w"), indent=1)
    print("\n".join(L[: 12 + len(METRICS)]))
    for cls in ("core", "dead", "unconnected"):
        sub = [t for t in table if t["class"] == cls]
        print(
            f"{cls}: {len(sub)} knockouts, significant: {[t['id'] + ' [' + t['significant'] + ']' for t in sub if t['significant']]}"
        )


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("source")
    r.add_argument("serial")
    r.add_argument("--out", required=True)
    r.add_argument("--scope", choices=["cone", "all"], default="all")
    r.add_argument("--levels", default="0,1")
    r.add_argument("--what", default="nodes,connections")
    r.add_argument("--k", type=int, default=10)
    r.add_argument("--baseline", type=int, default=100)
    r.add_argument("--only", default="")
    r.add_argument("--seed", type=int, default=1)
    r.set_defaults(fn=cmd_run)
    an = sub.add_parser("analyze")
    an.add_argument("out")
    an.set_defaults(fn=cmd_analyze)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
