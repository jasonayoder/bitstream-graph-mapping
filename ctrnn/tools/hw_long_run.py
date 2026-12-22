#!/usr/bin/env python3
"""A long CTRNN run on the board with the existing stream firmware, by chaining streams, checked bit for bit.

Why chaining: one stream is at most 16,384 clock cycles and every stream reloads the bitstream, which is far less
than one oscillation at a fine time step. But the core's whole state is its memory, and the loader can write it. So
each stream starts by loading the network with the state where the previous stream ended, runs as far as it gets,
and its last complete read-out step becomes the hand-over state. The fixed-point model runs alongside: every value
read from the board must equal it, so the hand-over itself is verified, stream after stream.

    hw_long_run.py NET.ns DT Y0... --bitstream DIR --streams K [--dec D] [--hz 1000000] [--out FILE.json]

DIR holds any checked CTRNN bitstream (tools/build_bitstream.sh); the network that runs is NET.ns, loaded at run
time. Writes the trace (step number, states, outputs as integers) with the model's formats, for tools/plot_run.py.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))

import hw_run  # noqa: E402
from ctrnn_fp.beer import load_ns  # noqa: E402
from ctrnn_fp.fixed import FixedCTRNN, Formats  # noqa: E402
from ctrnn_fp.image import expected, load_stream  # noqa: E402


def long_run(board, bin_path, m: FixedCTRNN, streams: int, dec: int, log=print) -> list[dict]:
    """Run model `m`'s network on the board for `streams` chained streams; returns the verified trace.
    `m` is advanced to the last hand-over state. Raises on the first value that differs from the model."""
    n, every, step, trace = m.n, 1 << dec, 0, []
    for k in range(streams):
        bits = load_stream(m, dec)
        start = len(bits)
        bits += "0" * (hw_run.MAX_N - len(bits))
        dout, sync = board.stream(bin_path, bits)
        got = hw_run.values(dout[start:], sync[start:])
        groups = len(got) // n  # complete read-out steps
        if groups < 1:
            raise RuntimeError(f"stream {k}: no complete step read")
        want = expected(copy.deepcopy(m), (groups - 1) * every + 1, dec)
        if got[: groups * n] != want:
            bad = next(i for i in range(groups * n) if got[i] != want[i])
            raise RuntimeError(f"stream {k}: value {bad} differs: board {got[bad]}, model {want[bad]}")
        for g in range(groups):
            vals = got[g * n : (g + 1) * n]
            trace.append({"step": step + 1 + g * every, "y": [v[0] for v in vals], "o": [v[1] for v in vals]})
        advance = (groups - 1) * every + 1
        for _ in range(advance):
            m.step()
        step += advance
        log(f"stream {k + 1}/{streams}: {groups} read-out steps equal to the model; at step {step}")
    return trace


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("net")
    ap.add_argument("dt", type=float)
    ap.add_argument("y0", type=float, nargs="+")
    ap.add_argument("--bitstream", required=True)
    ap.add_argument("--streams", type=int, default=4)
    ap.add_argument("--dec", type=int, default=3)
    ap.add_argument("--hz", type=int, default=1000000)
    ap.add_argument("--tab-bits", type=int, default=8)
    ap.add_argument("--out")
    a = ap.parse_args()
    net = load_ns(a.net)
    m = FixedCTRNN(net, a.dt, a.y0, Formats(tab_bits=a.tab_bits))
    t0 = time.time()
    with hw_run.Board("G", a.hz) as board:
        trace = long_run(board, os.path.join(a.bitstream, "ctrnn.bin"), m, a.streams, a.dec)
    print(f"PASS: {len(trace)} read-out steps, {trace[-1]['step']} network steps, all equal to the model "
          f"({time.time() - t0:.1f} s)")  # fmt: skip
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        meta = {"net": os.path.basename(a.net), "dt": a.dt, "y0": a.y0, "dec": a.dec, "hz": a.hz, "board": "G",
                "tab_bits": a.tab_bits, "fy": m.f.fy, "fo": m.f.fo, "streams": a.streams}  # fmt: skip
        json.dump({"meta": meta, "trace": trace}, open(a.out, "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
