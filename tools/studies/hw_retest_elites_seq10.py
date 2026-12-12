"""Re-test of the first hardware evolution run (seq-detect 10, 2026-12-03; journal 20): picks recorded genomes of
different kinds (e.g. circuits with oscillating loops) from its evaluations.jsonl and measures them again 3x on board C
(where they evolved) and once on board E, to see whether the recorded fitness reproduces. Writes
results/2026-12-03_hw_seq10_fabric8_core/oscillating_retest.json. One-off script (hard-coded run directory and
boards; uses iCEFARM); run from the repository root:  python tools/studies/hw_retest_elites_seq10.py"""
import json, random, sys
from bgm.recorder import hex_genome
from bgm.modes import get_mode
from bgm.models.fast import simulate_fast
from bgm.tasks import get_task
from bgm.tasks.base import concat_inputs
from bgm.backends import get_backend
def main():
    ev = [json.loads(l) for l in open("runs/2026-12-03_hw-seq10-fabric8-core/evaluations.jsonl")]
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    t = get_task("seq-detect", pattern="10"); st = t.stimulus("train", 20261203); bits = concat_inputs(st)
    seen, osc, settle = set(), [], []
    for e in sorted(ev, key=lambda e: -e["fitness"]):
        if e["genome"] in seen: continue
        seen.add(e["genome"])
        o, c = simulate_fast(m.decode(hex_genome(e["genome"])), bits, 50)
        (settle if c else osc).append(e)
        if len(osc) >= 8 and len(settle) >= 4: break
    pick = osc[:8] + settle[:4]
    gs = [hex_genome(e["genome"]) for e in pick]
    res = {}
    for serial, reps in (("0DD72323B12CBB01", 3), ("34F650D6EEA51406", 1)):
        be = get_backend("clocked-digital-stream", mode=m, serials=[serial], health_check=False, workers=2)
        try:
            for r in range(reps):
                evs = be.evaluate(gs, st)
                res.setdefault(serial, []).append([round(t.score(st, x.outs).fitness, 4) for x in evs])
        finally:
            be.close()
    print("kind  recorded | board C x3 | board E")
    for i, e in enumerate(pick):
        kind = "osc " if i < 8 else "set "
        print(kind, round(e["fitness"], 4), "|", [res["0DD72323B12CBB01"][r][i] for r in range(3)], "|", res["34F650D6EEA51406"][0][i])
    json.dump({"picked": [e["genome"] for e in pick], "recorded": [e["fitness"] for e in pick], "results": res},
              open("results/2026-12-03_hw_seq10_fabric8_core/oscillating_retest.json", "w"))


if __name__ == "__main__":
    main()
