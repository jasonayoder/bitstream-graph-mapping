#!/usr/bin/env python3
"""
Dithering test circuits (docs/12): out = tone XOR (tone delayed through a chain of L buffer LUTs).
Clockless and combinational: at every tone edge the output pulses for (roughly) the chain's propagation
delay, which grows with L. At 10 kHz there are 20,000 pulses/s, so pulse width (ns) = high_us / 20 per
second of measurement. The zero-delay model predicts out == 0 (a pure logic check); the real width is a
physical delay that only the hardware shows. Writes build/tone/ep_L<L>.bin + build/tone/edge_pulse.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import designs as D          # noqa: E402
import graph_asc as G        # noqa: E402
import interlock as IL       # noqa: E402

lut = D.lut
LENGTHS = [1, 2, 3, 4, 6, 8, 10, 12, 16]


def edge_pulse_graph(L):
    g = {"tin": {"ext": "tone", "dff": False, "lut": lut(lambda a: a, 1)}}
    prev = "tin"
    for i in range(L):
        g[f"d{i}"] = {"dff": False, "inputs": [prev], "lut": lut(lambda a: a, 1)}
        prev = f"d{i}"
    g["x"] = {"dff": False, "inputs": ["tin", prev], "lut": lut(lambda a, b: a ^ b, 2)}
    return g, "x"


if __name__ == "__main__":
    tmpl = D.tone_template(D.learn_input_io_bits())
    region = [(x, y) for x in range(14, 19) for y in range(26, 31)]
    cfg = json.load(open(IL.JSON))
    man = []
    for L in LENGTHS:
        g, o = edge_pulse_graph(L)
        cg = {n: ({"dff": v["dff"], "inputs": [], "lut": 0} if v.get("ext") else v) for n, v in g.items()}
        rec = None
        for seed in range(20):
            pos = G.place(cg, region=region, seed=seed, iters=100000, fixed={"tin": (18, 30, 0)})
            if pos is None:
                continue
            try:
                rec = D.build(f"ep_L{L}", g, pos, o, tmpl)
                break
            except (G.RouteError, RuntimeError) as ex:
                print(f"  L={L} seed {seed}: {ex}")
        assert rec, f"L={L}: no placement"
        rec["L"] = L
        man.append(rec)
    json.dump(man, open(os.path.join(D.OUT, "edge_pulse.json"), "w"), indent=1)
    print("all pass:", all(r["pass"] for r in man))
