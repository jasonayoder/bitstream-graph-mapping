#!/usr/bin/env python3
"""Compile one network for the hardware core: memory images, parameters, and the values the core must produce.

    build_net.py NET.ns DT Y0_1 ... Y0_N --out DIR [--steps K]

Writes DIR/{p,s,t,d}.hex (block RAM contents, one 16-bit word per line), DIR/params.vh (N and the rate scale for
the Verilog) and DIR/expected.json (state and output of every neuron for K steps, from the fixed-point model).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ctrnn_fp.beer import load_ns  # noqa: E402
from ctrnn_fp.fixed import FixedCTRNN, Formats  # noqa: E402
from ctrnn_fp.image import expected, images  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("net")
    ap.add_argument("dt", type=float)
    ap.add_argument("y0", type=float, nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=200)
    ap.add_argument("--tab-bits", type=int, default=8, help="sigmoid table size: 8, 9 or 10 (256, 512, 1,024 entries)")
    ap.add_argument("--dec", type=int, default=0, help="read-out interval exponent: every 2^dec-th step is sent")
    a = ap.parse_args()
    m = FixedCTRNN(load_ns(a.net), a.dt, a.y0, Formats(tab_bits=a.tab_bits))
    os.makedirs(a.out, exist_ok=True)
    for name, words in images(m).items():
        with open(os.path.join(a.out, name + ".hex"), "w") as fh:
            fh.write("\n".join(f"{w:04x}" for w in words) + "\n")
    with open(os.path.join(a.out, "params.vh"), "w") as fh:
        defs = {"N": m.n, "KS": m.q.ks, "TB": a.tab_bits, "DEC": a.dec}
        fh.write("".join(f"`define CTRNN_{k} {v}\n" for k, v in defs.items()))
    with open(os.path.join(a.out, "expected.json"), "w") as fh:
        json.dump({"n": m.n, "ks": m.q.ks, "dt": a.dt, "y0": a.y0, "values": expected(m, a.steps, a.dec)}, fh)
    print(f"N={m.n} KS={m.q.ks} images and {a.steps} expected steps in {a.out}")


if __name__ == "__main__":
    main()
