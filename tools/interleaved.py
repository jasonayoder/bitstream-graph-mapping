#!/usr/bin/env python3
"""Interleaved (round-robin, randomized) knockout replication on ONE board. No AI agent involved.

  .venv312/bin/python tools/interleaved.py run <run dir> <serial> --bits <dir with *.bin knockouts> \
        --items node_4_4_c0,node_4_4_c1,... --rounds 150 --out runs/interleaved_x [--digital-only]
  .venv312/bin/python tools/interleaved.py analyze <out>

Design: every round measures every condition exactly once, in a fresh random order: the original twice (orig_a and
orig_b, the null: identical bitstream) and each knockout once. Slow drift (temperature, supply, oscillator mode)
therefore hits all conditions alike; each knockout is compared with the mean of the two originals of the SAME round
(paired, on log scale). The null is orig_a vs orig_b. Every bitstream passes S4 (verify_file); hw_guard every 10
rounds; board health check before and after. Resumable (rerun the same command).
"""

import argparse
import glob
import json
import os
import random
import subprocess
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def health(serial):
    r = subprocess.run([os.path.join(ROOT, "firmware", "health_check_serial.sh"), serial], capture_output=True, text=True)
    return "1/1 evaluations passed" in r.stdout


def guard():
    return subprocess.run([os.path.join(ROOT, "tools", "hw_guard.sh")], capture_output=True).returncode == 0


def cmd_run(a):
    from ablation import load

    from bgm.analysis.ablation import get_measurer
    from bgm.chip.interlock import verify_file

    cfg, m, task, g = load(a.source)
    os.makedirs(a.out, exist_ok=True)
    conds = {"orig_a": os.path.join(a.bits, "original.bin"), "orig_b": os.path.join(a.bits, "original.bin")}
    for it in a.items.split(","):
        conds[it] = os.path.join(a.bits, it + ".bin")
    for c, p in conds.items():
        assert os.path.exists(p), p
        assert verify_file(p) == (True, "ok"), (c, verify_file(p))
    mpath = os.path.join(a.out, "measurements.jsonl")
    rows = [json.loads(x) for x in open(mpath)] if os.path.exists(mpath) else []
    done = {r["round"] for r in rows}
    json.dump({"source": a.source, "serial": a.serial, "conditions": list(conds), "rounds": a.rounds, "seed": a.seed,
               "digital_only": a.digital_only}, open(os.path.join(a.out, "plan.json"), "w"), indent=1)
    assert guard(), "hw_guard STOP"
    assert health(a.serial), "health check failed before the run"
    meas = get_measurer(cfg, m, task, a.serial, a.out, a.digital_only)
    meas.open()
    t0 = time.time()
    try:
        with open(mpath, "a") as f:
            for rd in range(a.rounds):
                if rd in done:
                    continue
                if rd % 10 == 9 and not guard():
                    raise RuntimeError("hw_guard STOP")
                order = list(conds)
                random.Random(a.seed * 100003 + rd).shuffle(order)
                for pos, c in enumerate(order):
                    (mt,) = meas.measure(conds[c], 1)
                    f.write(json.dumps({"round": rd, "pos": pos, "cond": c, "t": time.time(), "serial": a.serial, **mt}) + "\n")
                f.flush()
                if rd % 10 == 0:
                    print(f"round {rd + 1}/{a.rounds} | {time.time() - t0:.0f} s", flush=True)
    finally:
        meas.close()
        print("health after:", health(a.serial), flush=True)


def paired(rows, metric, conds):
    """-> {cond: array of per-round log ratios vs the mean of orig_a/orig_b of the same round} and the null."""
    by = {}
    for r in rows:
        by.setdefault(r["round"], {})[r["cond"]] = r
    rounds = sorted(rd for rd, d in by.items() if all(c in d for c in conds))
    out = {c: [] for c in conds if c not in ("orig_a", "orig_b")}
    null, temp = [], []
    for rd in rounds:
        d = by[rd]
        a, b = d["orig_a"][metric], d["orig_b"][metric]
        if a <= 0 or b <= 0:
            continue
        ref = np.sqrt(a * b)
        null.append(np.log(a / b))
        temp.append(np.mean([d[c].get("temp_c", np.nan) for c in conds]))
        for c in out:
            v = d[c][metric]
            out[c].append(np.log(v / ref) if v > 0 else np.nan)
    return {c: np.array(v) for c, v in out.items()}, np.array(null), np.array(temp)


def sign_perm_p(x, n=20000, seed=0):
    """Paired sign-flip permutation test of mean(x) = 0 (x = per-round log ratios; NaN rounds dropped)."""
    x = x[np.isfinite(x)]
    if len(x) < 5:
        return float("nan")
    rng = np.random.default_rng(seed)
    obs = abs(x.mean())
    s = rng.choice([-1, 1], size=(n, len(x)))
    return float((np.abs((s * x).mean(1)) >= obs).mean())


def boot_ci(x, n=5000, seed=0):
    x = x[np.isfinite(x)]
    if len(x) < 5:
        return (float("nan"),) * 2
    rng = np.random.default_rng(seed)
    m = rng.choice(x, size=(n, len(x))).mean(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def cmd_analyze(a):
    rows = [json.loads(x) for x in open(os.path.join(a.out, "measurements.jsonl"))]
    plan = json.load(open(os.path.join(a.out, "plan.json")))
    conds = plan["conditions"]
    metrics = [m for m in ("var10k", "edges_per_ms", "duty") if m in rows[0]]
    res = {"serial": plan["serial"], "rounds": len({r["round"] for r in rows}), "metrics": {}}
    lines = [f"# Interleaved replication: {os.path.basename(a.out.rstrip('/'))}", "",
             f"Board {plan['serial']}, {res['rounds']} complete rounds, {len(conds)} conditions per round "
             "(original twice = null). Effect = geometric-mean ratio of the knockout to the mean of the two originals of the "
             "same round; p = paired sign-flip permutation test; null = orig_a vs orig_b (95 % CI of its mean).", ""]
    for metric in metrics:
        eff, null, temp = paired(rows, metric, conds)
        nsd = float(np.nanstd(null, ddof=1))
        nlo, nhi = boot_ci(null)
        npv = sign_perm_p(null)
        band = max(abs(nlo), abs(nhi))  # half-width of the null's 95 % CI for a MEAN over the rounds (not per evaluation)
        res["metrics"][metric] = {"null_sd_log": nsd, "null_band95_log": band, "null_mean_ci": [float(np.exp(nlo) - 1), float(np.exp(nhi) - 1)],
                                  "null_p": npv, "items": {}}
        lines += [f"## {metric}", "", f"Null (orig_a vs orig_b, same bitstream): mean {100 * (np.exp(np.nanmean(null)) - 1):+.2f} % "
                  f"(95 % CI {100 * (np.exp(nlo) - 1):+.1f} … {100 * (np.exp(nhi) - 1):+.1f} %, p = {npv:.3f}); single-evaluation sd {100 * nsd:.0f} % (log).", "",
                  "| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |", "|---|---|---|---|---|"]
        for c, x in eff.items():
            lo, hi = boot_ci(x)
            mean = float(np.nanmean(x))
            p = sign_perm_p(x)
            beyond = (lo > nhi) or (hi < nlo)
            res["metrics"][metric]["items"][c] = {"effect": float(np.exp(mean) - 1), "ci": [float(np.exp(lo) - 1), float(np.exp(hi) - 1)],
                                                 "p": p, "beyond_null_band": bool(beyond), "n": int(np.isfinite(x).sum())}
            lines.append(f"| {c} | {100 * (np.exp(mean) - 1):+.1f} | {100 * (np.exp(lo) - 1):+.1f} … {100 * (np.exp(hi) - 1):+.1f} | {p:.4f} | {'YES' if beyond and p < 0.01 else 'no'} |")
        lines.append("")
    tmp = [r for r in rows if "temp_c" in r and r["cond"] in ("orig_a", "orig_b")]
    if tmp:
        t = np.array([r["temp_c"] for r in tmp])
        for metric in metrics:
            x = np.array([r[metric] for r in tmp])
            lines.append(f"Temperature vs {metric} over {len(tmp)} original evaluations: r = {np.corrcoef(t, x)[0, 1]:+.2f}")
        lines.append("")
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(lines))
    json.dump(res, open(os.path.join(a.out, "analysis.json"), "w"), indent=1)
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("source")
    r.add_argument("serial")
    r.add_argument("--bits", required=True)
    r.add_argument("--items", required=True)
    r.add_argument("--rounds", type=int, default=150)
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--out", required=True)
    r.add_argument("--digital-only", action="store_true")
    r.set_defaults(fn=cmd_run)
    an = sub.add_parser("analyze")
    an.add_argument("out")
    an.set_defaults(fn=cmd_analyze)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
