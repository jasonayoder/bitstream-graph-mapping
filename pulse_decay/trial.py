#!/usr/bin/env python3
"""Run pulse-ring trials on a board through iCEFARM (production clocked-digital-stream firmware) and log them.

    .venv312/bin/python pulse_decay/trial.py cal     <out> [--board I]     # delay of every pulse-width tap
    .venv312/bin/python pulse_decay/trial.py control <out> [--board I]     # 30 trials without a pulse per ring
    .venv312/bin/python pulse_decay/trial.py look    <out> [--board I]     # one ring, all widths, both polarities
    .venv312/bin/python pulse_decay/trial.py sweep   <out> [--board I] [--repeats 30]
    .venv312/bin/python pulse_decay/trial.py long    <out> [--board I]     # conditions that were still running
    .venv312/bin/python pulse_decay/trial.py lap     <out> [--board I]     # lap time of every ring (lap mode)

Why (WORKLOG item 21): the experiment's data. Each command appends one JSON line per trial to ``<out>/trials.jsonl``
(stage, variant, ring length, placement, polarity, width step, the readings with their times, laps, fate) and ends
with the board health check. Only bitstreams from ``build/pulse_decay/manifest.json`` are used — built from the HDL
and passed by the safety checks in ``build.py``; their SHA-256 is checked again here. A variant's bitstream is
uploaded once; every later stream reloads it on the board with a 1-byte patch that rewrites one byte with its own
value (the firmware rebuilds the bitstream from its verified copy, checks both CRCs and runs its interlock again),
so every stream starts from a freshly configured FPGA. Streams run at 1 MHz: one cycle = 1 µs.

A trial (``frames.py``): clear the ring and the lap counter, release, trigger one pulse of the chosen width and
polarity, then read the ring level and the lap count every 36 µs. Fates: ``none`` (nothing circulated), ``died``
(count stopped, ring idle), ``saturated`` (count stopped, ring at the other level), ``running`` (still counting at
the last reading → ``timed_out``; the ``long`` stage follows those for 14 ms)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "timing", "bram"))
import design  # noqa: E402
import frames  # noqa: E402

HZ = 1_000_000
MAX_CYCLES = 16000  # per stream (the firmware's limit is 16,384)


def manifest() -> dict:
    """{variant: entry} of the built and checked bitstreams; each file's SHA-256 is verified."""
    out = {}
    for e in json.load(open(os.path.join(ROOT, "build", "pulse_decay", "manifest.json"))):
        data = open(os.path.join(ROOT, e["bin"]), "rb").read()
        if hashlib.sha256(data).hexdigest() != e["sha256"] or not (e["s3"] and e["s4"]):
            raise SystemExit(f"{e['variant']}: bitstream differs from the checked build — run build.py again")
        out[e["variant"]] = dict(e, data=data)
    return out


class Board:
    """One board in the clocked-digital-stream state; runs lists of trials on a variant's bitstream."""

    def __init__(self, board: str, out: str):
        """Reserve ``board``; trials are appended to ``<out>/trials.jsonl``."""
        import patch_trial

        self.pt, self.board, self.out = patch_trial, board, out
        os.makedirs(out, exist_ok=True)
        self.be = patch_trial.backend(board, patch_trial.ARMED)
        self.log, self.td, self.loaded = [], tempfile.mkdtemp(prefix="pulse_decay_"), None
        self.be.start()

    def close(self) -> bool:
        """End the reservation and run the board health check; returns whether it passed."""
        self.be.close()
        r = subprocess.run([os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), self.board],
                           capture_output=True, text=True, cwd=ROOT)  # fmt: skip
        ok = "1/1 evaluations passed" in r.stdout
        print(f"board {self.board}: health {'PASS' if ok else 'FAIL'}", flush=True)
        return ok

    def run(self, stage: str, entry: dict, specs: list[dict]) -> list[dict]:
        """Run ``specs`` (``frames.trial_bits`` arguments) on one variant, as many streams as needed; log and return
        one record per trial."""
        from bgm.backends.icefarm import stream_decode, stream_header
        from bgm.chip import bram

        data, v = entry["data"], entry["variant"]
        if self.loaded != v:  # the full, checked bitstream once; it becomes the board's base
            full = self.pt.write(self.td, v + ".bin", data)
            self.pt.send(self.be, [(full, stream_header([0] * 16, HZ))], self.log, f"{v} (full)")
            self.loaded = v
        rec = (64).to_bytes(3, "big") + (1).to_bytes(2, "big") + data[64:65]  # rewrite byte 64 with its own value
        patch = self.pt.write(self.td, "reload.patch", rec)
        pline = bram.patch_line(data, data, rec)
        records, i = [], 0
        while i < len(specs):
            chunk, n = [], 2
            while i + len(chunk) < len(specs):
                length = len(frames.trial_bits(**specs[i + len(chunk)])[0])
                if n + length > MAX_CYCLES and chunk:
                    break
                chunk.append(specs[i + len(chunk)])
                n += length
            bits, where, zero = frames.stream(chunk)
            (res,) = self.pt.send(self.be, [(patch, stream_header([int(c) for c in bits], HZ) + pline)], self.log,
                                  f"{v} {stage}")  # fmt: skip
            if not isinstance(res, dict) or res.get("status") != "ok":
                raise RuntimeError(f"{v} {stage}: {res}")
            out = "".join(map(str, stream_decode(str(res["out"]), len(bits))))
            for spec, at, t0 in zip(chunk, where, zero):
                counts, lev = frames.counts(out, at), frames.levels(out, at)
                laps, stopped, fate = frames.outcome(counts, lev, spec["pol"])
                records.append({"stage": stage, "board": self.board, "variant": v, "ring_len": entry["ring_len"],
                                "placement": entry["placement"], "pol": spec["pol"], "wsel": spec["wsel"],
                                "pulse": bool(spec.get("pulse", True)), "cal": bool(spec.get("cal", False)),
                                "lap": bool(spec.get("lap", False)), "sha256": entry["sha256"][:16],
                                "t_us": [(a - t0) * 1e6 / HZ for a in at], "counts": counts, "levels": lev,
                                "laps": laps, "stopped_at": stopped, "fate": fate, "time": time.time()})  # fmt: skip
            i += len(chunk)
        with open(os.path.join(self.out, "trials.jsonl"), "a") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")
        return records


def rate_mhz(r: dict) -> float | None:
    """Counts per microsecond between the first and last reading of a trial (None if the readings are not rising)."""
    c, t = r["counts"], r["t_us"]
    if len(c) < 2 or any(b < a for a, b in zip(c, c[1:])) or c[-1] == c[0]:
        return None
    return (c[-1] - c[0]) / (t[-1] - t[0])


def cmd_cal(b: Board, mf: dict):
    """Every tap of every variant's delay chain: 3 calibration trials of 6 readings."""
    for v, e in mf.items():
        recs = b.run("cal", e, [{"pol": 0, "wsel": k, "cal": True, "readings": 6} for k in range(8) for _ in range(3)])
        line = []
        for k in range(8):
            f = [rate_mhz(r) for r in recs if r["wsel"] == k]
            f = [x for x in f if x]
            line.append(f"{design.TAPS[k]}:{500 / (sum(f) / len(f)):.2f}ns" if f else f"{design.TAPS[k]}:—")
        print(f"{v:5s} half period per tap (stages:ns)  " + "  ".join(line), flush=True)


def cmd_control(b: Board, mf: dict):
    """30 trials without a pulse per variant and polarity: the counter must stay 0 and the ring idle."""
    bad = 0
    for v, e in mf.items():
        recs = b.run("control", e, [{"pol": p, "wsel": 3, "pulse": False} for p in (0, 1) for _ in range(30)])
        n = sum(r["fate"] != "none" for r in recs)
        bad += n
        bad_ex = [(r["pol"], r["counts"], r["levels"]) for r in recs if r["fate"] != "none"][:4]
        print(f"{v:5s} control: {len(recs) - n}/{len(recs)} trials stayed at 0 laps and idle"
              + (f"  !! {n} did not: {bad_ex}" if n else ""), flush=True)  # fmt: skip
    if bad:
        print("CONTROL FAILED: a ring counts without an injected pulse — stop and report", flush=True)
    return bad == 0


def sweep_specs(repeats: int, rnd: random.Random) -> list[dict]:
    """Every width step and polarity ``repeats`` times, in random order."""
    specs = [{"pol": p, "wsel": k} for p in (0, 1) for k in range(8) for _ in range(repeats)]
    rnd.shuffle(specs)
    return specs


def summarize(recs: list[dict]):
    """Print fate counts and laps per polarity and width step."""
    for p in (0, 1):
        for k in range(8):
            rs = [r for r in recs if r["pol"] == p and r["wsel"] == k]
            if not rs:
                continue
            fates = {f: sum(r["fate"] == f for r in rs) for f in ("none", "died", "saturated", "running")}
            laps = sorted(r["laps"] for r in rs if r["fate"] in ("died", "saturated"))
            txt = f"laps {laps[0]}..{laps[-1]} (median {laps[len(laps) // 2]})" if laps else ""
            print(f"   {'low ' if p else 'high'} pulse, {design.TAPS[k]:2d} stages: "
                  + " ".join(f"{f} {n}" for f, n in fates.items() if n) + "  " + txt, flush=True)  # fmt: skip


def main() -> int:
    """Run one stage on the board."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("cal", "control", "look", "sweep", "long", "lap"))
    ap.add_argument("out")
    ap.add_argument("--board", default="I")
    ap.add_argument("--repeats", type=int, default=30)
    ap.add_argument("--variants", default="")
    a = ap.parse_args()
    mf = manifest()
    if a.variants:
        mf = {v: mf[v] for v in a.variants.split(",")}
    b, ok = Board(a.board, a.out), True
    try:
        if a.what == "cal":
            cmd_cal(b, mf)
        elif a.what == "lap":  # the ring oscillates in lap mode: period = 2 laps, the counter counts periods
            for v, e in mf.items():
                recs = b.run("lap", e, [{"pol": p, "wsel": 7, "lap": True, "readings": 6} for p in (0, 1)] * 5)
                f = [x for x in map(rate_mhz, recs) if x]
                txt = f"{500 / (sum(f) / len(f)):.2f} ns per lap ({len(f)}/{len(recs)} trials)" if f else "no count"
                print(f"{v:5s} {txt}", flush=True)
        elif a.what == "control":
            ok = cmd_control(b, mf)
        elif a.what == "look":
            v = a.variants.split(",")[0] if a.variants else "n9c"
            recs = b.run("look", mf[v], sweep_specs(5, random.Random(1)))
            print(v)
            summarize(recs)
        elif a.what == "sweep":
            for i, (v, e) in enumerate(mf.items()):
                recs = b.run("sweep", e, sweep_specs(a.repeats, random.Random(100 + i)))
                print(v)
                summarize(recs)
        else:  # long: every condition that was still running in the sweep, 3 trials of 390 readings (14 ms)
            done = [json.loads(x) for x in open(os.path.join(a.out, "trials.jsonl"))]
            for v, e in mf.items():
                cond = sorted({(r["pol"], r["wsel"]) for r in done if r["stage"] == "sweep" and r["variant"] == v
                               and r["fate"] == "running"})  # fmt: skip
                if not cond:
                    continue
                recs = b.run("long", e, [{"pol": p, "wsel": k, "readings": 390} for p, k in cond for _ in range(3)])
                for r in recs:
                    f = rate_mhz(r)
                    print(f"{v:5s} {'low ' if r['pol'] else 'high'} {design.TAPS[r['wsel']]:2d} stages: {r['fate']}, "
                          f"{r['laps']} laps" + (f", {f:.2f} laps/µs" if f else ""), flush=True)  # fmt: skip
    finally:
        ok = b.close() and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
