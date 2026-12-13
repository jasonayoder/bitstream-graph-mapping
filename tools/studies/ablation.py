#!/usr/bin/env python3
"""Ablation study of an evolved `twoin` circuit on hardware (tone2 firmware, analog-wired board). No LLM involved:
every decision below is a fixed rule with its threshold on the command line.

  auto     the whole study, unattended:
           python tools/studies/ablation.py auto <run or results dir> <serial> --out runs/ablation_x
             1 baseline (original circuit)
             2 individual knockouts of every node and connection in the output's cone (k per block)
             3 GROUP knockout of all nodes not connected to the output (per level); if a group changes the output
               (p < --alpha-group on a decision metric and larger than every sham) it is split in halves and tested again (bisection)
               down to single nodes; a group without effect clears all its members at once
             4 confirmation (--k-confirm per block) of everything flagged (q < --alpha) outside the core, plus
               negative controls; verdict CONFIRMED = significant again with the same sign
             5 report.md, figure.png, summary files
  run      individual screen only (as before):  ... run <source> <serial> --out DIR [--scope cone|all] [--only ids]
  analyze  recompute tables/report from the measurement files (no hardware):  ... analyze DIR

Protocol per knockout: k evaluations of the knockout, then k of the original again; the knockout is compared with the
original blocks directly before and after it (cancels drift); "after" vs "before" tests carry-over (note: confounded by
slow drift). Sham knockouts (the original under another name) estimate false positives. Every bitstream passes the safety checks (firmware interlock S3 + client verifier S4)
and must differ from the original only in the knocked-out nodes' tiles. Resumable: rerun the same command.
tools/host/hw_guard.sh every 10 items; board health check before and after each stage.
"""

import argparse
import csv
import json
import os
import random
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRIMARY = ("var10k", "edges_per_ms")  # decision metrics of the current study (set by use_metrics)
M1, M2 = PRIMARY[0], PRIMARY[-1]


def use_metrics(primary):
    """Select the study's decision metrics (from the measurer or from plan.json)."""
    global PRIMARY, M1, M2
    PRIMARY = tuple(primary)
    M1, M2 = PRIMARY[0], PRIMARY[-1]


def health(serial):
    cmd = [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), serial]
    return "1/1 evaluations passed" in subprocess.run(cmd, capture_output=True, text=True).stdout


def guard():
    return subprocess.run([os.path.join(ROOT, "tools", "host", "hw_guard.sh")], capture_output=True).returncode == 0


def load(run):
    from bgm.config import load_config
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome
    from bgm.tasks import get_task

    cfg = load_config(f"{run}/config.yaml")
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    g = hex_genome(json.load(open(f"{run}/best.json"))["genome"])
    return cfg, m, get_task(cfg.task.name, **cfg.task.params), g


def sham_floor(res) -> dict:
    """Largest |relative change| of a sham knockout per metric: the empirical null of this stage (slow drift of the
    oscillator makes the permutation test alone over-confident for tiny differences). 0 with fewer than 3 shams."""
    sh = [it for it in res["items"] if it["item"].startswith("sham")]
    return {m: (max(abs(it[m]["rel"]) for it in sh) if len(sh) >= 3 else 0.0) for m in res["metrics"]}


def is_effect(r, floor, alpha, key="q"):
    """Rule: significant (q or p < alpha) AND larger than every sham, on var10k or edges_per_ms."""
    return [m for m in PRIMARY if r[m].get(key, r[m]["p"]) < alpha and abs(r[m]["rel"]) > floor.get(m, 0.0)]


class Study:
    """One measurement stage in its own directory (bits/, plan.json, measurements.jsonl)."""

    def __init__(self, source, serial, out, k, baseline, digital_only=False):
        from bgm.chip.interlock import verify_file
        from bgm.phenotype.pack import write_bin

        self.source, self.serial, self.out, self.k, self.n_baseline = source, serial, out, k, baseline
        from bgm.analysis.ablation import Adapter, get_measurer

        self.cfg, self.m, self.task, self.g = load(source)
        self.ad = Adapter(self.m, self.cfg.clocked)
        self.meas = get_measurer(self.cfg, self.m, self.task, serial, out, digital_only)
        use_metrics(self.meas.primary)
        os.makedirs(os.path.join(out, "bits"), exist_ok=True)
        self.tmpl = self.m.template(log=lambda s: None)
        self.ic0, _ = self.m.compile(self.tmpl, self.g, clocked=self.cfg.clocked)
        self.orig = write_bin(self.ic0, os.path.join(out, "bits", "original"))
        assert verify_file(self.orig) == (True, "ok")
        self.mpath = os.path.join(out, "measurements.jsonl")
        self.rows = [json.loads(x) for x in open(self.mpath)] if os.path.exists(self.mpath) else []
        self.items = {}  # id -> plan entry (without genome)
        ppath = os.path.join(out, "plan.json")
        if os.path.exists(ppath):
            self.items = {it["id"]: it for it in json.load(open(ppath))["items"]}
        self.f = None
        self.opened = False
        self.since_guard = 0
        self.t0 = time.time()

    # ------------------------------------------------------------ plan / bitstreams
    def save_plan(self, **params):
        self.params = {**getattr(self, "params", {}), **params}
        json.dump(
            {
                "source": self.source,
                "serial": self.serial,
                "k": self.k,
                "baseline": self.n_baseline,
                "metrics": list(self.meas.metrics),
                "primary": list(self.meas.primary),
                **self.params,
                "items": list(self.items.values()),
            },
            open(os.path.join(self.out, "plan.json"), "w"),
            indent=1,
        )

    def add(self, item, genome=None):
        """Register an item and build + verify its bitstream. item: {id, kind, node | nodes, cls, detail}."""
        from bgm.analysis.ablation import changed_tiles
        from bgm.chip.interlock import verify_file
        from bgm.phenotype.pack import write_bin

        it = {k: v for k, v in item.items() if k != "genome"}
        if it["kind"] != "sham":
            ic, _ = self.m.compile(self.tmpl, genome, clocked=self.cfg.clocked)
            diff = changed_tiles(self.ic0, ic)
            allowed = {self.ad.tile(n) for n in (it.get("nodes") or [it["node"]])}
            if not diff:
                it["skipped"] = "bitstream identical to the original"
            else:
                assert diff <= allowed, (it["id"], diff - allowed)
                p = write_bin(ic, os.path.join(self.out, "bits", it["id"]))
                ok = verify_file(p)
                assert ok == (True, "ok"), (it["id"], ok)
                it["tiles_changed"] = len(diff)
        self.items[it["id"]] = it
        return it

    # ------------------------------------------------------------ hardware
    def open(self):
        assert guard(), "hw_guard STOP"
        assert health(self.serial), "health check failed before the stage"
        self.meas.open()
        self.opened = True
        # drop an incomplete last item (it is measured again from its start)
        cnt = {}
        for r in self.rows:
            if r["block"] in ("ko", "post"):
                cnt.setdefault(r["item"], {"ko": 0, "post": 0})[r["block"]] += 1
        self.complete = {i for i, d in cnt.items() if d["ko"] >= self._k(i) and d["post"] >= self._k(i)}
        if any(i not in self.complete for i in cnt):
            self.rows = [r for r in self.rows if r["block"] == "base" or r["item"] in self.complete]
            with open(self.mpath, "w") as f:
                f.writelines(json.dumps(r) + "\n" for r in self.rows)
        self.f = open(self.mpath, "a")
        n_base = sum(1 for r in self.rows if r["block"] == "base")
        resumed = bool(self.complete)
        while n_base < self.n_baseline:
            self._block(self.orig, "baseline", "base", self.k, bidx=n_base // self.k)
            n_base += self.k
        if resumed:  # a fresh original block, so the next knockout has a recent "before"
            self._block(self.orig, "baseline", "base", self.k, bidx=n_base // self.k)

    def _k(self, item_id):
        return self.items.get(item_id, {}).get("k", self.k)

    def _block(self, path, item, kind, n, bidx=0):
        for mt in self.meas.measure(path, n):
            r = {
                "seq": len(self.rows),
                "t": time.time(),
                "item": item,
                "block": kind,
                "bidx": bidx,
                "serial": self.serial,
                **mt,
            }
            self.rows.append(r)
            self.f.write(json.dumps(r) + "\n")
        self.f.flush()

    def measure(self, item_id):
        """Knockout block + original block for one item (no-op if already complete)."""
        it = self.items[item_id]
        if it.get("skipped") or item_id in self.complete:
            return
        self.since_guard += 1
        if self.since_guard % 10 == 0 and not guard():
            raise RuntimeError("hw_guard STOP")
        path = self.orig if it["kind"] == "sham" else os.path.join(self.out, "bits", item_id + ".bin")
        k = self._k(item_id)
        self._block(path, item_id, "ko", k)
        self._block(self.orig, item_id, "post", k)
        self.complete.add(item_id)
        print(f"  {item_id} ({it['cls']}; {it['detail']}) | {time.time() - self.t0:.0f} s", flush=True)

    def result(self, item_id):
        from bgm.analysis.ablation import analyze

        res = analyze(self.rows)
        for it in res["items"]:
            if it["item"] == item_id:
                return it, sham_floor(res)
        return None, sham_floor(res)

    def close(self):
        if self.f:
            self.f.close()
        if self.opened:
            self.meas.close()
            self.opened = False
            print("  health after:", health(self.serial), flush=True)


# ---------------------------------------------------------------------------------------------- stages
def individual_items(st, scope, levels, what, only=None):
    items = st.ad.individual(st.g, scope, levels, what)
    if only:
        items = [it for it in items if it["id"] in only]
    return items


def run_individuals(st, items, seed, sham_every=10):
    """Random order, a sham after every `sham_every` items; builds, then measures."""
    rnd = random.Random(seed)
    order = list(items)
    rnd.shuffle(order)
    ids, n_sham = [], sum(1 for i in st.items if i.startswith("sham"))
    for i, it in enumerate(order):
        if i % sham_every == sham_every // 2:
            sid = f"sham_{n_sham}"
            n_sham += 1
            if sid not in st.items:
                st.add({"id": sid, "kind": "sham", "node": None, "cls": "sham", "detail": "original re-uploaded"})
            ids.append(sid)
        if it["id"] not in st.items:
            st.add(it, it["genome"])
        ids.append(it["id"])
    st.save_plan()
    for i in ids:
        st.measure(i)


def run_groups(st, levels, k_group, alpha):
    """Group knockout of all unconnected nodes with bisection. Returns the decision tree entries."""
    unc = st.ad.units(st.g, "unconnected")
    for c in levels:
        queue = [(f"group_unconnected_c{c}", unc)]
        while queue:
            gid, nodes = queue.pop(0)
            single = len(nodes) == 1
            iid = f"node_{nodes[0][0]}_{nodes[0][1]}_c{c}" if single else gid
            if iid not in st.items:
                st.add(
                    {
                        "id": iid,
                        "kind": "node" if single else "group",
                        "node": list(nodes[0]) if single else None,
                        "nodes": [list(n) for n in nodes],
                        "cls": "unconnected",
                        "k": k_group,
                        "detail": f"const {c}" if single else f"{len(nodes)} unconnected nodes -> const {c}",
                    },
                    st.ad.group(st.g, nodes, c),
                )
                st.save_plan()
            it = st.items[iid]
            if it.get("skipped"):
                it["decision"] = "identical"
                continue
            st.measure(iid)
            r, floor = st.result(iid)
            sig = bool(is_effect(r, floor, alpha, key="p"))
            it["decision"] = "effect" if sig else "cleared"
            it["p"] = {m: r[m]["p"] for m in PRIMARY}
            it["rel"] = {m: r[m]["rel"] for m in PRIMARY}
            print(
                f"  -> {iid}: {'EFFECT' if sig else 'no effect'}: "
                + "; ".join(f"{m} {100 * r[m]['rel']:+.2f} % p={r[m]['p']:.4f}" for m in PRIMARY),
                flush=True,
            )
            if sig and not single:
                h = len(nodes) // 2
                halves = [(gid + "L", nodes[:h]), (gid + "R", nodes[h:])]
                it["children"] = [f"node_{ns[0][0]}_{ns[0][1]}_c{c}" if len(ns) == 1 else hid for hid, ns in halves]
                queue += halves
            st.save_plan()


def cmd_run(a):
    st = Study(a.source, a.serial, a.out, a.k, a.baseline, a.digital_only)
    items = individual_items(
        st,
        a.scope,
        [int(x) for x in a.levels.split(",")],
        a.what.split(","),
        set(a.only.split(",")) if a.only else None,
    )
    st.save_plan(scope=a.scope, levels=a.levels, what=a.what)
    st.open()
    try:
        run_individuals(st, items, a.seed)
    finally:
        st.close()
    cmd_analyze(a)


def cmd_auto(a):
    from bgm.analysis.ablation import analyze

    levels = [int(x) for x in a.levels.split(",")]
    sdir, cdir = os.path.join(a.out, "screen"), os.path.join(a.out, "confirm")
    # ---- stage 1-3: screen (cone individuals + groups)
    print("== screen: cone knockouts + group knockouts of the unconnected nodes", flush=True)
    st = Study(a.source, a.serial, sdir, a.k, a.baseline, a.digital_only)
    cone = individual_items(st, "cone", levels, ["nodes", "connections", "functions"])
    genomes = {it["id"]: it["genome"] for it in cone}
    st.save_plan(scope="auto", levels=a.levels, k_group=a.k_group, alpha=a.alpha, alpha_group=a.alpha_group)
    st.open()
    try:
        run_individuals(st, cone, a.seed, sham_every=4)
        run_groups(st, levels, a.k_group, a.alpha_group)
    finally:
        st.close()
    res = analyze(st.rows)
    floor = sham_floor(res)
    by = {it["item"]: it for it in res["items"]}
    # ---- stage 4: what to confirm (rules)
    flagged, negatives = [], []
    for iid, it in st.items.items():
        if it["kind"] == "sham" or it.get("skipped") or iid not in by:
            continue
        r = by[iid]
        if it["kind"] == "group":
            kids_sig = any(st.items.get(c, {}).get("decision") == "effect" for c in it.get("children", []))
            if it.get("decision") == "effect" and not kids_sig:
                flagged.append(iid)  # an effect of the group that no half reproduces (distributed effect)
            elif it.get("decision") == "cleared" and iid.count("L") + iid.count("R") == 0:
                negatives.append(iid)  # top-level group without effect: confirm the null with more power
            continue
        sig = bool(is_effect(r, floor, a.alpha)) if it.get("decision") is None else it["decision"] == "effect"
        if sig and (it["cls"] != "core" or a.confirm_core):
            flagged.append(iid)
        elif not sig and it["cls"] != "core":
            negatives.append(iid)
    rnd = random.Random(a.seed + 1)
    groups_neg = [i for i in negatives if st.items[i]["kind"] == "group"]
    indiv_neg = [i for i in negatives if st.items[i]["kind"] != "group"]
    rnd.shuffle(indiv_neg)
    negatives = groups_neg + indiv_neg[: a.negatives]
    json.dump(
        {"flagged": flagged, "negative_controls": negatives},
        open(os.path.join(a.out, "confirm_selection.json"), "w"),
        indent=1,
    )
    print(f"== confirm: {len(flagged)} flagged + {len(negatives)} negative controls, k = {a.k_confirm}", flush=True)
    if flagged or negatives:
        ct = Study(a.source, a.serial, cdir, a.k_confirm, a.baseline, a.digital_only)
        todo = []
        for iid in flagged + negatives:
            src = st.items[iid]
            g = genomes.get(iid) or st.ad.group(st.g, src["nodes"], int(iid.split("_c")[1][0]))
            todo.append(
                {
                    **{k: v for k, v in src.items() if k not in ("k", "decision", "p", "rel", "tiles_changed")},
                    "role": "flagged" if iid in flagged else "negative control",
                    "genome": g,
                }
            )
        ct.save_plan(scope="confirm", levels=a.levels)
        ct.open()
        try:
            run_individuals(ct, todo, a.seed + 2, sham_every=3)  # many shams: the effect floor matters most here
        finally:
            ct.close()
    write_report(a.out)


# ---------------------------------------------------------------------------------------------- analysis / report
def stage_tables(sdir):
    from bgm.analysis.ablation import analyze

    plan = json.load(open(os.path.join(sdir, "plan.json")))
    use_metrics(plan.get("primary", ("var10k", "edges_per_ms")))
    rows = [json.loads(x) for x in open(os.path.join(sdir, "measurements.jsonl"))]
    res = analyze(rows)
    METRICS = res["metrics"]  # noqa: N806
    floor = sham_floor(res)
    res["sham_floor"] = floor
    meta = {it["id"]: it for it in plan["items"]}
    table = []
    for it in res["items"]:
        md = meta.get(it["item"], {"cls": "?", "kind": "?", "detail": ""})
        table.append(
            {
                "id": it["item"],
                "class": md["cls"],
                "kind": md["kind"],
                "detail": md["detail"],
                "role": md.get("role", ""),
                "decision": md.get("decision", ""),
                "n_ko": it["n_ko"],
                **{f"{mn}_{x}": it[mn].get(x, float("nan")) for mn in METRICS for x in ("ko", "ref", "rel", "p", "q")},
                "significant": ",".join(mn for mn in METRICS if it[mn].get("q", 1) < 0.05),
                "effect": ",".join(is_effect(it, floor, 0.05)) if not it["item"].startswith("sham") else "",
                "carry_over": ",".join(mn for mn in METRICS if it[mn].get("carry_q", 1) < 0.05),
            }
        )
    with open(os.path.join(sdir, "summary.csv"), "w", newline="") as f:
        if table:
            w = csv.DictWriter(f, fieldnames=list(table[0]))
            w.writeheader()
            w.writerows(table)
    json.dump(res, open(os.path.join(sdir, "analysis.json"), "w"), indent=1)
    return plan, rows, res, table


def baseline_lines(res, k):
    METRICS = res["metrics"]  # noqa: N806
    L = [
        "| Metric | n | mean | sd | min | max | 2nd half − 1st half | detectable Δ at this k |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for mn in METRICS:
        b = res["baseline"].get(mn)
        if b:
            mde = 2.8 * b["sd"] * (1 / k + 1 / (2 * k)) ** 0.5  # 80 % power, alpha 0.05, knockout k vs reference 2k
            L.append(
                f"| {mn} | {b['n']} | {b['mean']:.2f} | {b['sd']:.2f} | {b['min']:.2f} | {b['max']:.2f} | "
                f"{b['drift_first_last']:+.2f} | {mde:.2f} ({100 * mde / b['mean'] if b['mean'] else 0:.2f} %) |"
            )
    return L


def row_line(t):
    cells = " | ".join(
        f"{t[m + '_ko']:.4g} / {t[m + '_ref']:.4g} | {100 * t[m + '_rel']:+.2f} | {t[m + '_p']:.4f}" for m in PRIMARY
    )
    return f"| {t['id']} | {t['detail']} | {t['n_ko']} | {cells} | {t['effect'] or '–'} | {t['significant'] or '–'} |"


def head():
    cols = " | ".join(f"{m} ko / ref | Δ % | p" for m in PRIMARY)
    return [
        f"| Knockout | Change | n | {cols} | EFFECT (q < 0.05 and > shams) | q < 0.05 only |",
        "|" + "---|" * (5 + 3 * len(PRIMARY)),
        "",
        "(Δ % is the relative change; for a metric whose reference is 0, e.g. `mismatch`, it is the absolute value × 100.)",
    ][:2]


def sham_line(table):
    sh = [t for t in table if t["class"] == "sham"]
    mx = "; ".join(f"{m} {max((abs(100 * t[m + '_rel']) for t in sh), default=0.0):.2f} %" for m in PRIMARY)
    fp = "; ".join(f"{m}: {sum(1 for t in sh if t[m + '_p'] < 0.05)}" for m in PRIMARY)
    return (
        f"Sham knockouts (original re-uploaded): {len(sh)}. Largest sham change (the effect floor): {mx}. "
        f"Shams with p < 0.05: {fp} (about 5 % expected by chance; more means drift)."
    )


def class_sections(table, limit_unconnected=25):
    L = []
    for cls in ("core", "dead", "unconnected"):
        sub = [t for t in table if t["class"] == cls and t["kind"] != "group"]
        if not sub:
            continue
        L += [
            f"### Class `{cls}`: {len(sub)} knockouts, {sum(1 for t in sub if t['effect'])} with an effect "
            f"(q < 0.05 and larger than every sham, on {' or '.join(PRIMARY)})",
            "",
        ] + head()
        show = (
            sub
            if cls != "unconnected"
            else sorted(sub, key=lambda t: min(t[m + "_p"] for m in PRIMARY))[:limit_unconnected]
        )
        L += [row_line(t) for t in show]
        if len(show) < len(sub):
            L.append(f"\n({len(show)} of {len(sub)} shown, smallest p first; all in summary.csv)")
        L.append("")
    return L


def cmd_analyze(a):
    if os.path.isdir(os.path.join(a.out, "screen")):
        return write_report(a.out)
    plan, rows, res, table = stage_tables(a.out)
    L = [
        f"# Ablation: {os.path.basename(a.out.rstrip('/'))}",
        "",
        f"Source `{plan['source']}`, board {plan['serial']}, k = {plan['k']} per block, {len(res['items'])} knockouts "
        f"measured, {len(rows)} evaluations.",
        "",
        "## Baseline (original circuit)",
        "",
    ]
    L += baseline_lines(res, plan["k"]) + ["", sham_line(table), ""] + class_sections(table)
    open(os.path.join(a.out, "summary.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:14]))
    for cls in ("core", "dead", "unconnected"):
        sub = [t for t in table if t["class"] == cls]
        print(f"{cls}: {len(sub)} knockouts; effect: {[t['id'] for t in sub if t['effect']]}")


def write_report(out):
    plan, rows, res, table = stage_tables(os.path.join(out, "screen"))
    name = os.path.basename(out.rstrip("/"))
    L = (
        [
            f"# Ablation study: {name}",
            "",
            f"Source `{plan['source']}`, board {plan['serial']}. "
            "Generated by `tools/studies/ablation.py` (rule-based; thresholds: "
            f"q < {plan.get('alpha', 0.05)} for individual knockouts, p < {plan.get('alpha_group', 0.01)} for groups).",
            "",
            "## 1 Baseline (screen stage)",
            "",
        ]
        + baseline_lines(res, plan["k"])
        + ["", sham_line(table), "", f"## 2 Individual knockouts in the output's cone (k = {plan['k']} per block)", ""]
        + class_sections([t for t in table if t["decision"] == ""])
    )
    groups = [t for t in table if t["kind"] == "group" or t["decision"]]
    if groups:
        L += [
            f"## 3 Group knockouts of the unconnected nodes (k = {plan.get('k_group')} per block, bisection on effect)",
            "",
            "| Group / node | Members | " + " | ".join(f"{m} Δ % | p" for m in PRIMARY) + " | Decision |",
            "|" + "---|" * (3 + 2 * len(PRIMARY)),
        ]
        for t in groups:
            L.append(
                f"| {t['id']} | {t['detail']} | "
                + " | ".join(f"{100 * t[m + '_rel']:+.2f} | {t[m + '_p']:.4f}" for m in PRIMARY)
                + f" | {t['decision']} |"
            )
        meta = {it["id"]: it for it in plan["items"]}
        cleared = sorted(
            {tuple(n) for it in meta.values() if it.get("decision") == "cleared" for n in it.get("nodes", [])}
        )
        L += [
            "",
            f"Nodes cleared by a group without effect (at least one level): {len(cleared)}.",
            "Caveat: a group without effect does not strictly exclude opposite effects of single members cancelling.",
            "",
        ]
    cdir = os.path.join(out, "confirm")
    conf = {}
    if os.path.exists(os.path.join(cdir, "measurements.jsonl")):
        cplan, crows, cres, ctable = stage_tables(cdir)
        screen = {t["id"]: t for t in table}
        L += (
            [f"## 4 Confirmation (k = {cplan['k']} per block)", ""]
            + baseline_lines(cres, cplan["k"])
            + [
                "",
                sham_line(ctable),
                "",
                f"| Knockout | Class | Role | Change | screen {M2} Δ % | "
                + " | ".join(f"confirm {m} Δ % | p" for m in PRIMARY)
                + " | Verdict |",
                "|" + "---|" * (6 + 2 * len(PRIMARY)),
            ]
        )
        for t in ctable:
            if t["class"] == "sham":
                continue
            s = screen.get(t["id"])
            sig = t["effect"].split(",") if t["effect"] else []
            same = s is not None and any((t[f"{mn}_rel"] > 0) == (s[f"{mn}_rel"] > 0) for mn in sig)
            if t["role"] == "flagged":
                verdict = "CONFIRMED" if sig and same else "not confirmed"
            else:
                verdict = "no effect (as expected)" if not sig else "EFFECT FOUND (missed by the screen)"
            conf[t["id"]] = verdict
            L.append(
                f"| {t['id']} | {t['class']} | {t['role']} | {t['detail']} | "
                f"{100 * s[M2 + '_rel'] if s else float('nan'):+.2f} | "
                + " | ".join(f"{100 * t[m + '_rel']:+.3f} | {t[m + '_p']:.4f}" for m in PRIMARY)
                + f" | {verdict} |"
            )
        n_conf = sum(1 for v in conf.values() if v == "CONFIRMED")
        L += ["", f"**{n_conf} knockouts outside the functional core have a confirmed effect on the output.**", ""]
    L += [
        "## Notes",
        "",
        "- Classes come from the genome: `core` = the output logically depends on the node; `dead` = wired into the "
        "output's cone but without logical effect; `unconnected` = no wired path to the output.",
        "- EFFECT = significant after false-discovery correction AND larger than the largest change produced by any sham "
        "knockout of the same stage (the oscillator's slow drift makes significance alone over-confident).",
        "- Carry-over flags compare the original after a knockout with the original before it; a slow drift of the "
        "oscillator frequency also triggers them.",
        "- Files: `screen/` and `confirm/` hold plan.json, measurements.jsonl (every evaluation), summary.csv, analysis.json.",
        "",
    ]
    confirmed = [i for i, v in conf.items() if v == "CONFIRMED"]
    missed = [i for i, v in conf.items() if v.startswith("EFFECT FOUND")]
    L += [
        "## Optional: prompt for a follow-up by an AI agent",
        "",
        "This study ran without any AI agent. If you want one to interpret the results, give it this prompt:",
        "",
        "```text",
        f"Read {os.path.join(out, 'report.md')} and the summary.csv / measurements.jsonl files in its screen/ and confirm/",
        "folders (an ablation study of an evolved FPGA circuit made by tools/studies/ablation.py; "
        "read that script's docstring",
        "for the protocol). Source run: " + plan["source"] + ".",
        f"Confirmed effects outside the functional core: {', '.join(confirmed) or 'none'}.",
        f"Effects found only in confirmation: {', '.join(missed) or 'none'}.",
        "1. For each confirmed component, explain how it is wired relative to the core nodes (use",
        "   tools/analysis/plot_twoin_circuit.py and bgm.analysis.ablation.classify) and propose physical mechanisms",
        "   (loading of a core node's output, input-dependent LUT delay, activity of neighbours, supply/crosstalk).",
        "2. Check the measurements for drift and carry-over before trusting small effects.",
        "3. Propose and, if hardware access is approved, run follow-ups: replicate on a second board with the digital",
        "   metrics, knock out pairs of confirmed components, and test the constant level (0 vs 1).",
        "4. Write the findings to docs/history with the numbers, and say clearly what is established and what is a",
        "   hypothesis.",
        "```",
        "",
    ]
    open(os.path.join(out, "report.md"), "w").write("\n".join(L) + "\n")
    try:
        figure(out, plan, table, conf)
    except Exception as e:  # the report does not depend on the figure
        print("figure failed:", repr(e))
    print("\n".join(x for x in L if x.startswith(("#", "**", "Sham", "Nodes cleared"))))
    print(f"report: {os.path.join(out, 'report.md')}")


def figure(out, plan, table, conf):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import FancyBboxPatch

    from bgm.analysis.ablation import classify

    _cfg, m, _task, g = load(plan["source"])
    cls, outn = classify(m, g, _cfg.clocked)
    meta = {it["id"]: it for it in plan["items"]}
    levels = [int(x) for x in str(plan.get("levels", "0,1")).split(",")]
    cmap = LinearSegmentedColormap.from_list("seq", ["#eef4fc", "#9ec5f4", "#2a78d6", "#0d366b"])
    INK, INK2, SURF, DEAD = "#0b0b0b", "#52514e", "#fcfcfb", "#eb6834"
    fig, axes = plt.subplots(1, len(levels), figsize=(6.2 * len(levels), 6.6), dpi=170, facecolor=SURF, squeeze=False)
    for ax, c in zip(axes[0], levels):
        ax.set_facecolor(SURF)
        cleared = {
            tuple(n)
            for it in meta.values()
            if it.get("decision") == "cleared" and f"_c{c}" in it["id"]
            for n in it.get("nodes", [])
        }
        vals = {
            tuple(meta[t["id"]]["node"]): t
            for t in table
            if t["kind"] == "node" and t["id"].endswith(f"_c{c}") and meta[t["id"]].get("node")
        }
        for u in range(m.W):
            for v in range(m.H):
                k = (u, v)
                t = vals.get(k)
                if t is not None:
                    rel = abs(100 * t[M2 + "_rel"])
                    fc = cmap(min(1.0, (rel / 12.0) ** 0.5)) if rel < 99 else "#0b0b0b"
                    label = "stops" if rel >= 99 else f"{100 * t[M2 + '_rel']:+.1f}%"
                    sig = t[M2 + "_p"] < 0.01
                elif k in cleared:
                    fc, label, sig = "#f1f0ec", "·", False
                else:
                    fc, label, sig = "#ffffff", "", False
                ec, lw = (DEAD, 1.6) if cls[k] != "unconnected" else ("#d8d7d2", 0.6)
                ax.add_patch(
                    FancyBboxPatch(
                        (u - 0.42, v - 0.42), 0.84, 0.84, boxstyle="round,pad=0,rounding_size=0.1", fc=fc, ec=ec, lw=lw
                    )
                )
                dark = t is not None and (abs(100 * t[M2 + "_rel"]) > 5)
                ax.text(
                    u,
                    v,
                    label,
                    ha="center",
                    va="center",
                    fontsize=6.3,
                    color="#ffffff" if dark else INK2,
                    fontweight="bold" if sig else "normal",
                )
                if cls[k] == "core":
                    ax.text(u, v + 0.29, "core", ha="center", va="center", fontsize=5, color="#ffffff" if dark else INK)
        ax.set_xlim(-0.6, m.W - 0.4)
        ax.set_ylim(-0.6, m.H - 0.4)
        ax.set_aspect("equal")
        ax.set_xticks(range(m.W))
        ax.set_yticks(range(m.H))
        ax.tick_params(colors=INK2, labelsize=7, length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(f"Unit forced to constant {c}: change of {M2}", loc="left", fontsize=9, color=INK)
    fig.text(
        0.01,
        0.015,
        "Orange outline: node in the output's cone (core or logically dead). Bold: p < 0.01. "
        "Grey '·': unconnected node cleared by a group knockout without effect. White: not tested individually.",
        fontsize=7,
        color=INK2,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(os.path.join(out, "figure.png"), facecolor=SURF)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("run", cmd_run), ("auto", cmd_auto)):
        r = sub.add_parser(name)
        r.add_argument("source")
        r.add_argument("serial")
        r.add_argument("--out", required=True)
        r.add_argument("--levels", default="0,1", help="constants for node knockouts, e.g. 0 or 0,1")
        r.add_argument("--k", type=int, default=10, help="evaluations per block (individual knockouts)")
        r.add_argument("--baseline", type=int, default=100)
        r.add_argument("--seed", type=int, default=1)
        r.add_argument(
            "--digital-only", action="store_true", help="boards without the analog wire: edge rate + duty only"
        )
        if name == "run":
            r.add_argument("--scope", choices=["cone", "all"], default="all")
            r.add_argument(
                "--what",
                default="nodes,connections,functions",
                help="twoin: nodes,connections; thompson: nodes,functions",
            )
            r.add_argument("--only", default="")
        else:
            r.add_argument("--k-group", type=int, default=30, help="evaluations per block for group knockouts")
            r.add_argument("--k-confirm", type=int, default=100)
            r.add_argument("--alpha", type=float, default=0.05, help="FDR threshold for individual knockouts")
            r.add_argument("--alpha-group", type=float, default=0.01, help="p threshold for a group effect")
            r.add_argument("--negatives", type=int, default=3, help="non-significant individual knockouts to confirm")
            r.add_argument("--confirm-core", action="store_true", help="also confirm core knockouts")
        r.set_defaults(fn=fn)
    an = sub.add_parser("analyze")
    an.add_argument("out")
    an.set_defaults(fn=cmd_analyze)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
