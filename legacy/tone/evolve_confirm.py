#!/usr/bin/env python3
"""Re-test candidate genomes from a run with repeats and fresh sequences (is a tone difference real?).

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/evolve_confirm.py r1 [n_candidates] [repeats]
Candidates: the top clocked and clockless genomes by noise-aware score (raw - 2*SE) over the whole run,
plus the wire control. Each is measured `repeats` times, each time with a new policy-C sequence.
A real discriminator shows the same sign and similar size of (H_1k - H_10k) in every repeat.
Results -> build/evolve/<run>/confirm.jsonl and printed table.
"""
import atexit
import json
import logging
import os
import pickle
import signal
import statistics as st
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import thompson as T                     # noqa: E402
import fitness as F                      # noqa: E402
import sequence as SQ                    # noqa: E402
from tone_client import ToneClient       # noqa: E402

run = sys.argv[1]
ncand = int(sys.argv[2]) if len(sys.argv) > 2 else 3
reps = int(sys.argv[3]) if len(sys.argv) > 3 else 4
SERIAL = os.environ["ICEFARM_SERIAL"]
FA, FB = 1000, 10000
rd = os.path.join(ROOT, "build", "evolve", run)
cfg = T.Config()
tmpl = pickle.load(open(os.path.join(T.OUT_DIR, "template.pkl"), "rb"))["tmpl"]
nbits = cfg.W * cfg.H * T.BITS_PER_CELL


def from_hex(h):
    return [int(b) for b in bin(int(h, 16))[2:].zfill(nbits)][-nbits:]


def score(segs):
    hA = [s[2] / s[1] for s in segs if s[0] == "A"]
    hB = [s[2] / s[1] for s in segs if s[0] == "B"]
    se = (st.pvariance(hA) / len(hA) + st.pvariance(hB) / len(hB)) ** .5
    return abs(st.mean(hA) - st.mean(hB)) - 2 * se


rows = [json.loads(l) for l in open(os.path.join(rd, "gens.jsonl"))]
cands = []
FIXED = [c for c in os.environ.get("CASES", "").split(",") if c]     # e.g. CASES=clocked_g130_i3,... (exact genomes)
if FIXED:
    byname = {}
    for r in rows:
        for i, h in enumerate(r["genomes"]):
            byname[f"{r['mode']}_g{r['gen']}_i{i}"] = (h, 1 if r["mode"] == "clocked" else 0, score(r["segments"][i]))
    for c in FIXED:
        h, clk, sc = byname[c]
        cands.append((c, h, clk, sc))
for mode in (() if FIXED else ("clocked", "clockless")):
    scored = sorted(((score(segs), r["gen"], i, r["genomes"][i]) for r in rows if r["mode"] == mode
                     for i, segs in enumerate(r["segments"])), reverse=True)
    seen = set()
    for sc, g, i, h in scored:
        if h in seen:
            continue
        seen.add(h)
        cands.append((f"{mode}_g{g}_i{i}", h, 1 if mode == "clocked" else 0, sc))
        if len([c for c in cands if c[0].startswith(mode)]) >= ncand:
            break
cases = []
for name, h, clk, sc in cands:
    ic, _ = T.apply_genome(tmpl, cfg, from_hex(h), clocked=bool(clk))
    cases.append((name, T.write_bin(ic, os.path.join(rd, f"confirm_{name}")), clk, sc))
ic, _ = T.apply_genome(tmpl, cfg, T.wire_genome(cfg), clocked=True)
cases.append(("wire_control", T.write_bin(ic, os.path.join(rd, "confirm_wire")), 1, 0.0))

signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("confirm cap")))
signal.alarm(1200)
logger = logging.getLogger("conf"); logger.setLevel(logging.WARNING); logger.addHandler(logging.StreamHandler(sys.stdout))
client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-confirm-{os.getpid()}", logger)
atexit.register(client.stop)
signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
got = None
for _ in range(20):
    got = client.reserveSpecific([SERIAL])
    if got and list(got) == [SERIAL]:
        break
    time.sleep(10)
assert got and list(got) == [SERIAL], got
items, meta = [], []
for rep in range(reps):
    seq = SQ.policy_c(seed=900000 + rep, fa=FA, fb=FB)
    hdr = SQ.header(seq, FA, FB, clk=1, report="high")
    for name, p, clk, sc in cases:
        items.append((p, SQ.header(seq, FA, FB, clk=clk, report="high")))
        meta.append((name, rep))
res = {}
for r in client.evaluate(items, result_timeout=120):
    k = next(j for j, (p, h) in enumerate(items) if p == r.evaluation.filepath and h == r.evaluation.header)
    res[k] = r.value
out = open(os.path.join(rd, "confirm.jsonl"), "a")
table = {}
for k, (name, rep) in enumerate(meta):
    v = res.get(k)
    out.write(json.dumps({"time": time.time(), "case": name, "rep": rep, "value": v}) + "\n")
    if not isinstance(v, dict) or v.get("status") != "ok":
        table.setdefault(name, []).append(None)
        continue
    segs = v["segments"]
    hA = sum(s["high_us"] for s in segs if s["tone"] == "A") / sum(s["dur_us"] for s in segs if s["tone"] == "A")
    hB = sum(s["high_us"] for s in segs if s["tone"] == "B") / sum(s["dur_us"] for s in segs if s["tone"] == "B")
    table.setdefault(name, []).append(hA - hB)
print(f"\n{'candidate':28s} {'run score':>10s}  H_1k - H_10k per repeat")
for name, p, clk, sc in cases:
    vals = table.get(name, [])
    ok = [x for x in vals if x is not None]
    same = ok and (all(x > 0 for x in ok) or all(x < 0 for x in ok))
    print(f"{name:28s} {sc:10.6f}  " + "  ".join("   n/a   " if x is None else f"{x:+.6f}" for x in vals)
          + (f"   mean {st.mean(ok):+.6f} sd {st.pstdev(ok):.6f} {'consistent sign' if same else 'sign varies'}" if ok else ""))
