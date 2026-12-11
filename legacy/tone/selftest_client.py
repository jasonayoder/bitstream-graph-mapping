#!/usr/bin/env python3
"""Stage 0e self-test: sequence policies + fitness on synthetic 'circuits' (no hardware).

Synthetic circuits produce per-segment {tone, dur_us, high_us, edges}:
  const1, const0     output stuck high / low
  passthrough        output = the tone itself (50 % duty for both tones)
  perfect, inverted  high on A / high on B
  toggle             toggles at every tone change (starting state random). Tracks the tone under ANY
                     two-tone sequence: A = 1, C = 0 or 1 by first tone (see the FINDING below)
  lagged             perfect but needs `lag_us` after each switch before it is right
Expected: constants/passthrough at chance; perfect at max; toggle as documented.
"""
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitness as F      # noqa: E402
import sequence as S     # noqa: E402

FA, FB = 1000, 10000


def run_circuit(name, seq, rnd, lag_us=20_000):
    out, state, prev = [], rnd.randint(0, 1), None
    for tone, d in seq:
        f = FA if tone == "A" else FB
        edges_tone = d * f // 1_000_000
        if name == "const1":
            h, e = d, 0
        elif name == "const0":
            h, e = 0, 0
        elif name == "passthrough":
            h, e = d // 2, edges_tone
        elif name == "perfect":
            h, e = (d if tone == "A" else 0), 0
        elif name == "inverted":
            h, e = (0 if tone == "A" else d), 0
        elif name == "toggle":
            if prev is not None and tone != prev:
                state ^= 1
            h, e = d * state, 0
        elif name == "lagged":
            right = d - min(lag_us, d)
            want = tone == "A"
            h = (right if want else 0) + ((d - right) if not want else 0)
            e = 0
        out.append({"tone": tone, "dur_us": d, "high_us": h, "edges": e})
        prev = tone
    return out


def check(cond, msg, fails):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


if __name__ == "__main__":
    fails = []
    print("== sequences")
    seq = S.policy_b(5_000_000, 10, 6, 50_000, seed=1, fa=FA, fb=FB)
    ta = sum(d for t, d in seq if t == "A"); tb = sum(d for t, d in seq if t == "B")
    check(sum(d for _, d in seq) == 5_000_000, f"policy B total = 5 s ({seq[:3]}...)", fails)
    check(ta == tb == 2_500_000, f"equal time per tone (A {ta}, B {tb})", fails)
    check(S.switches(seq) >= 6, f"switches {S.switches(seq)} >= 6", fails)
    check(min(d for _, d in seq) >= 50_000, "every segment >= min length", fails)
    check(S.policy_b(5_000_000, 10, 6, 50_000, seed=1) == seq, "same seed -> same sequence", fails)
    check(S.policy_b(5_000_000, 10, 6, 50_000, seed=2) != seq, "other seed -> other sequence", fails)
    g0 = S.seed_for(7, 3, 0); g1 = S.seed_for(7, 3, 1)
    e0 = S.seed_for(7, 3, 0, "per_evaluation"); e1 = S.seed_for(7, 3, 1, "per_evaluation")
    check(g0 == g1 and e0 != e1, "per_generation shares, per_evaluation differs", fails)
    c = S.policy_c(seed=5, fa=FA, fb=FB)
    check(len(c) == 10 and all(d == 500_000 for _, d in c) and sum(t == "A" for t, _ in c) == 5,
          "policy C = 5 + 5 x 500 ms", fails)
    try:
        S.validate([("A", 5_000)], FA, FB); check(False, "5 ms of 1 kHz (5 periods) rejected", fails)
    except AssertionError:
        check(True, "5 ms of 1 kHz (5 periods) rejected", fails)
    h = S.header(c, FA, FB)
    check(h.startswith("T clk=1 div=1 fa=1000 fb=10000") and "tonesrc=gpout" in h and h.endswith("\n") and len(h) < 220,
          f"header line ({len(h)} chars), dithered tone by default", fails)
    check("tonesrc=pwm" in S.header(c, FA, FB, tonesrc="pwm"), "tonesrc=pwm still available", fails)
    big = S.policy_b(20_000_000, 256, 128, 50_000, seed=3, fa=FA, fb=FB)
    print(f"  info 256-segment header length: {len(S.header(big, FA, FB))} chars")

    print("== fitness on synthetic circuits (policy B, 200 sequences)")
    rnd = random.Random(0)
    res = {}
    for name in ["const1", "const0", "passthrough", "perfect", "inverted", "toggle", "lagged"]:
        a, cc = [], []
        for s in range(200):
            sq = S.policy_b(5_000_000, 10, 6, 50_000, seed=1000 + s)
            segs = run_circuit(name, sq, rnd)
            a.append(F.fitness_a(segs)); cc.append(F.fitness_c(segs))
        res[name] = (statistics.mean(a), statistics.mean(cc), max(a))
        print(f"  {name:12s} A mean {res[name][0]:.3f} (max {res[name][2]:.3f})   C mean {res[name][1]:.3f}")
    check(res["const1"][0] == 0 and res["const0"][0] == 0, "constants: A = 0", fails)
    check(abs(res["const1"][1] - 0.5) < 1e-9 and abs(res["const0"][1] - 0.5) < 1e-9, "constants: C = 0.5", fails)
    check(res["passthrough"][0] < 1e-6 and abs(res["passthrough"][1] - 0.5) < 1e-6, "passthrough: A = 0, C = 0.5 (to integer rounding)", fails)
    check(res["perfect"][0] == 1 and res["perfect"][1] == 1, "perfect: A = 1, C = 1", fails)
    check(res["inverted"][0] == 1 and res["inverted"][1] == 0, "inverted: A = 1 (polarity-free), C = 0", fails)
    # FINDING (2026-11-27): toggle-on-change tracks the tone under ANY two-tone sequence (consecutive runs
    # always alternate), so polarity-free fitness A gives it 1.0; fixed-polarity C gives 0 or 1
    # depending on the first tone (mean 0.5, bimodal). Mitigation option: C over two sequences per
    # individual, one starting with each tone -> exactly 0.5.
    check(res["toggle"][0] == 1.0, "toggle-on-change: A = 1 under policy B (known property, not chance)", fails)
    check(abs(res["toggle"][1] - 0.5) < 0.1, "toggle-on-change: C mean ~0.5 (but each evaluation 0 or 1)", fails)
    pair = []
    for s_ in range(50):
        class Fixed:                       # FPGA flip-flops start at 0 after configuration
            def randint(self, a, b): return 0
        sqa = S.policy_b(5_000_000, 10, 6, 50_000, seed=3000 + s_)
        while sqa[0][0] != "A":
            sqa = sqa[1:] + sqa[:1]       # rotate so the first tone is A (keeps balance/lengths)
        sqb = [("B" if t == "A" else "A", d) for t, d in sqa]
        pair.append((F.fitness_c(run_circuit("toggle", sqa, Fixed())) + F.fitness_c(run_circuit("toggle", sqb, Fixed()))) / 2)
    check(all(abs(x - 0.5) < 1e-9 for x in pair), "mitigation: C averaged over an A-first and a B-first sequence gives toggle exactly 0.5", fails)
    check(res["lagged"][1] < 1 and res["lagged"][1] > 0.9, "lagged: slightly below perfect", fails)
    tg = [F.fitness_a(run_circuit("toggle", S.policy_alt(5_000_000, 10, 50_000, seed=s), rnd)) for s in range(200)]
    print(f"  info toggle under STRICT alternation: A mean {statistics.mean(tg):.3f} (values {sorted(set(round(x, 3) for x in tg))})")
    check(min(tg) == 1.0, "strict alternation also gives toggle-on-change A = 1 (policy choice does not change this)", fails)
    segs = run_circuit("perfect", c, rnd)
    check(F.fitness_d(segs) == 2.0 and F.fitness_d(run_circuit("const1", c, rnd)) == 0.0, "D staged: perfect 2.0, constant 0.0", fails)
    check(len(F.oscillating(run_circuit("passthrough", c, rnd))) == 10, "passthrough flagged as oscillating", fails)
    print("== Thompson fitness (adopted): policy C, 5 + 5 x 500 ms")
    seqc = S.policy_c(seed=11, fa=FA, fb=FB)
    tp = {n: F.fitness_thompson(run_circuit(n, seqc, rnd)) for n in ["const1", "const0", "passthrough", "perfect", "inverted", "toggle"]}
    print("  " + ", ".join(f"{k} {v:.3f}" for k, v in tp.items()))
    check(tp["perfect"] == 1 and tp["inverted"] == 1 and tp["toggle"] == 1, "Thompson: perfect = inverted = toggle = 1 (polarity-free, as in the paper)", fails)
    check(tp["const1"] == 0 and tp["const0"] == 0 and tp["passthrough"] < 1e-6, "Thompson: constants and passthrough = 0", fails)
    skew = [dict(s_, high_us=int(s_["dur_us"] * (0.52 if s_["tone"] == "A" else 0.49))) for s_ in run_circuit("passthrough", seqc, rnd)]
    k1, k2 = F.calibrate(skew)
    check(F.fitness_thompson(skew) > 0.02 and F.fitness_thompson(skew, k1, k2) < 1e-9,
          f"calibration removes a skewed passthrough (k1 {k1:.4f}, k2 {k2:.4f}), as Thompson's k1/k2 did", fails)
    print("\nSELF-TEST", "PASS" if not fails else f"FAIL ({len(fails)})")
    sys.exit(1 if fails else 0)
