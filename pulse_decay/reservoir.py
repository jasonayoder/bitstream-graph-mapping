#!/usr/bin/env python3
"""Run the reservoir probe (``design3.py``) on a board through iCEFARM and log every run.

    .venv312/bin/python pulse_decay/reservoir.py impulse <out> [--board C]
    .venv312/bin/python pulse_decay/reservoir.py drive   <out> [--board C] [--density 0.5] [--states 39:0,47:0]
    (``--sim``: no board, the timing simulation with toy delays; ``--mixes``, ``--prefix``, ``--common`` keep it small)

Why (WORKLOG item 26, ``PLAN_RESERVOIR.md``): can the pulse ring serve as a reservoir — a fading, repeatable memory
of its input that a linear readout can use? Two stages:

- ``impulse``: one pulse, then silence, in every mix and both polarities: for how many input steps (microseconds) is
  it remembered, and how does it end (dies, fills the ring, still running)? Writes ``choice.json``: up to eight
  "states" (mix:polarity) whose pulses die, with memory lengths spread from 1 step upwards.
- ``drive``: a random input sequence into each chosen state, every feature read by replaying the same input.
  Two inputs share their last ``N_COMMON`` steps and differ in the ``N_PREFIX`` steps before (does the state forget
  the different past: the echo state property); input 1 is repeated ``R1`` times (is the response repeatable).

Board handling as ``trial.py`` (only bitstreams of the checked manifest; the FPGA is reloaded for every stream, which
also ends run mode; health check at the end). One JSON line per run in ``<out>/runs.jsonl``: stage, board, mix,
polarity, feature, input name, repeat, the feature's bit per input step; the inputs are in ``<out>/inputs.json``."""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frames3  # noqa: E402
import trial  # noqa: E402
from design3 import FEATURES  # noqa: E402

VARIANT = "r1"
QUIET, TAIL = 8, 600  # impulse stage: silent steps before the pulse and after it
N_PREFIX, N_COMMON, R1, R2 = 300, 2000, 4, 2  # drive stage: differing / common steps; repeats of input 1 / 2
TARGETS = (1, 2, 4, 8, 16, 32, 64, 128)  # memory lengths (steps) the chosen states should be near
BATCH = 8  # streams per upload batch


class Board(trial.Board):
    """``trial.Board`` with the reservoir probe's protocol."""

    def runs(self, stage: str, entry: dict, specs: list[dict], inputs: dict) -> list[dict]:
        """Run ``specs`` (mix, pol, feature, input, rep) and log and return them with their feature strings."""
        from bgm.backends.icefarm import stream_decode, stream_header
        from bgm.chip import bram

        data, v = entry["data"], entry["variant"]
        if self.loaded != v:  # the full, checked bitstream once; it becomes the board's base
            full = self.pt.write(self.td, v + ".bin", data)
            self.pt.send(self.be, [(full, stream_header([0] * 16, trial.HZ))], self.log, f"{v} (full)")
            self.loaded = v
        rec = (64).to_bytes(3, "big") + (1).to_bytes(2, "big") + data[64:65]  # rewrite one byte: reloads the FPGA
        patch = self.pt.write(self.td, "reload.patch", rec)
        pline = bram.patch_line(data, data, rec)
        out = []
        for i in range(0, len(specs), BATCH):
            chunk = specs[i : i + BATCH]
            built = [frames3.run_bits(inputs[s["input"]], s["feature"], pol=s["pol"], mix=s["mix"]) for s in chunk]
            res = self.pt.send(self.be, [(patch, stream_header([int(c) for c in bits], trial.HZ) + pline)
                                         for bits, _ in built], self.log, f"{v} {stage}")  # fmt: skip
            self.log.clear()  # the timing log is not needed here and would grow without bound
            for s, (bits, t0), r in zip(chunk, built, res):
                if not isinstance(r, dict) or r.get("status") != "ok":
                    raise RuntimeError(f"{v} {stage}: {r}")
                sampled = "".join(map(str, stream_decode(str(r["out"]), len(bits))))
                out.append(dict(s, stage=stage, board=self.board, variant=v, sha256=entry["sha256"][:16],
                                x=frames3.decode(sampled, t0, len(inputs[s["input"]])), time=time.time()))  # fmt: skip
        with open(os.path.join(self.out, "runs.jsonl"), "a") as f:
            for r in out:
                f.write(json.dumps(r) + "\n")
        return out


class SimBoard:
    """Stands in for ``Board`` without hardware: the timing simulation (``sim.py``) with toy delays in which compact
    stages shrink high pulses slowly and the detours' far buffers grow them — for testing the runner and the
    analysis, not a prediction of the chip."""

    PHYS = {"ring_rise": 1.004, "ring_fall": 1.0, "delays": [(r"f\d", 1.0, 1.012)]}

    def __init__(self, board: str, out: str):
        """Only remembers where to log."""
        self.board, self.out = "sim", out
        os.makedirs(out, exist_ok=True)

    def runs(self, stage: str, entry: dict, specs: list[dict], inputs: dict) -> list[dict]:
        """As ``Board.runs``, simulated."""
        import sim

        out = []
        for s in specs:
            x = sim.run3(VARIANT, inputs[s["input"]], features=(s["feature"],), pol=s["pol"], mix=s["mix"],
                         **self.PHYS)[s["feature"]]  # fmt: skip
            out.append(dict(s, stage=stage, board="sim", variant=VARIANT, sha256="simulation", x=x, time=time.time()))
        with open(os.path.join(self.out, "runs.jsonl"), "a") as f:
            for r in out:
                f.write(json.dumps(r) + "\n")
        return out

    def close(self) -> bool:
        """Nothing to release."""
        return True


def impulse_summary(recs: list[dict]) -> dict:
    """{(mix, pol): (memory lengths in steps per repeat, fates per repeat)} from impulse runs. Memory length: the
    steps from the pulse to the last step with an event; fate: ``died``, ``filled`` (level stuck at the other
    value) or ``running`` (events up to the last step)."""
    out = {}
    for m, p in sorted({(r["mix"], r["pol"]) for r in recs}):
        lens, fates = [], []
        for rep in sorted({r["rep"] for r in recs}):
            x = {r["feature"]: r["x"] for r in recs if (r["mix"], r["pol"], r["rep"]) == (m, p, rep)}
            alive, level = x["alive"][QUIET:], x["level"][QUIET:]
            last = alive.rfind("1")
            filled = level[-20:].count(str(1 - p)) >= 18
            fates.append("filled" if filled else "running" if last >= len(alive) - 2 else "died" if last >= 0
                         else "none")  # fmt: skip
            lens.append(level.find(str(1 - p) * 20) if filled else last + 1)
        out[(m, p)] = (lens, fates)
    return out


def choose(summary: dict) -> list[str]:
    """Up to eight states "mix:pol" whose pulses die in every repeat, nearest in memory length to ``TARGETS``."""
    ok = {k: statistics.median(v[0]) for k, v in summary.items() if set(v[1]) == {"died"}}
    chosen = []
    for t in TARGETS:
        cand = [k for k in ok if k not in chosen and t / 1.5 <= ok[k] <= t * 1.5]
        if cand:
            chosen.append(min(cand, key=lambda k: (max(summary[k][0]) - min(summary[k][0]), abs(ok[k] - t))))
    return [f"{m}:{p}" for m, p in chosen]


def main() -> int:
    """Run one stage on the board."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("impulse", "drive"))
    ap.add_argument("out")
    ap.add_argument("--board", default="C")
    ap.add_argument("--density", type=float, default=0.5, help="drive: share of 1s in the input")
    ap.add_argument("--states", default="", help="drive: mix:pol,… (default: choice.json of the impulse stage)")
    ap.add_argument("--sim", action="store_true", help="no board: the timing simulation with toy delays (slow)")
    ap.add_argument("--mixes", default="", help="impulse: only these mixes (default: all 64)")
    ap.add_argument("--common", type=int, default=N_COMMON, help="drive: common steps of the two inputs")
    ap.add_argument("--prefix", type=int, default=N_PREFIX, help="drive: differing steps before them")
    a = ap.parse_args()
    mixes = [int(x) for x in a.mixes.split(",")] if a.mixes else list(range(64))
    e = {"variant": VARIANT, "sha256": "simulation"} if a.sim else trial.manifest()[VARIANT]
    b, ok = (SimBoard if a.sim else Board)(a.board, a.out), True
    try:
        if a.what == "impulse":
            inputs = {"impulse": "0" * QUIET + "1" + "0" * TAIL}
            specs = [{"mix": m, "pol": p, "feature": f, "input": "impulse", "rep": rep} for rep in range(3)
                     for m in mixes for p in (0, 1) for f in ("alive", "level")]  # fmt: skip
            summ = impulse_summary(b.runs("impulse", e, specs, inputs))
            for p in (0, 1):
                print(f"{'low ' if p else 'high'} pulse, mix:memory in steps (median; d died, f filled, r running)")
                cells = [f"{m}:{statistics.median(summ[(m, p)][0]):.0f}"
                         + "/".join(sorted({x[0] for x in summ[(m, p)][1]})) for m in mixes]  # fmt: skip
                print("  " + " ".join(cells))
            chosen = choose(summ)
            json.dump(chosen, open(os.path.join(a.out, "choice.json"), "w"))
            print("chosen states (mix:polarity):", " ".join(chosen), flush=True)
        else:
            states = a.states.split(",") if a.states else json.load(open(os.path.join(a.out, "choice.json")))
            rnd = random.Random(f"reservoir {a.density}")
            bits = lambda n: "".join("1" if rnd.random() < a.density else "0" for _ in range(n))  # noqa: E731
            common, tag = bits(a.common), f"d{a.density:g}"
            inputs = {f"{tag}-1": bits(a.prefix) + common, f"{tag}-2": bits(a.prefix) + common}
            path = os.path.join(a.out, "inputs.json")
            old = json.load(open(path)) if os.path.exists(path) else {}
            json.dump({**old, **inputs}, open(path, "w"))
            specs = [{"mix": int(s.split(":")[0]), "pol": int(s.split(":")[1]), "feature": f, "input": name,
                      "rep": rep, "prefix": a.prefix} for name, reps in ((f"{tag}-1", R1), (f"{tag}-2", R2))
                     for rep in range(reps) for s in states for f in FEATURES]  # fmt: skip
            recs = b.runs("drive", e, specs, inputs)
            for s in states:
                m, p = (int(x) for x in s.split(":"))
                x = [r["x"][a.prefix :] for r in recs if (r["mix"], r["pol"], r["feature"], r["input"]) ==
                     (m, p, "alive", f"{tag}-1")]  # fmt: skip
                same = sum(len(set(c)) == 1 for c in zip(*x)) / a.common
                print(f"state {s}: alive in {x[0].count('1') / a.common:.0%} of the steps; all {R1} repeats agree in "
                      f"{same:.1%} of the steps", flush=True)  # fmt: skip
    finally:
        ok = b.close() and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
