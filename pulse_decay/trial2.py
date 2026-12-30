#!/usr/bin/env python3
"""Run Phase 1 pulse-ring trials (``design2.py``) on a board through iCEFARM and log them.

    .venv312/bin/python pulse_decay/trial2.py calib   <out> [--board I] [--variant p1a]
    .venv312/bin/python pulse_decay/trial2.py control <out> ...
    .venv312/bin/python pulse_decay/trial2.py sweep   <out> ... [--repeats 30]
    .venv312/bin/python pulse_decay/trial2.py zoom    <out> ... --mixes 5,7 [--repeats 200] [--hz 125000] [--wait 12000]
    .venv312/bin/python pulse_decay/trial2.py agg     <out> ... --mixes 5,7 [--repeats 200]
    .venv312/bin/python pulse_decay/trial2.py drift   <out> ... --mixes 0,47 [--minutes 120] [--every 180]

Stages: ``calib`` = both delay chains and the lap time of every mix; ``control`` = no pulse, every mix; ``sweep`` =
every mix × both polarities × three widths; ``zoom`` = chosen mixes with many repeats and a long observation;
``agg`` = chosen mixes with the aggressors off / near / far / both, interleaved; ``drift`` = the same block of trials
(chosen mixes × both polarities, one width, plus the lap time of each mix) repeated every ``--every`` seconds for
``--minutes``, the board untouched in between — how the balance wanders with time (blocks are told apart by the
records' ``time``). Options of ``drift``: ``--pause-at`` / ``--pause`` insert minutes without trials and with the ring
idle; ``--temps`` adds quiet temperature reads at the start and end of every block and in the middle of every gap;
``--dose`` sets the use between blocks (``DOSES``: light = everything quiet, ring parked at 0; park1 = quiet with the
ring parked at 1; far = only the far aggressor bank; ring0 / ring63 = only the ring oscillating, in its fastest /
slowest mix; heavy = ring and both banks), ``--dose2`` replaces it from ``--switch-h`` hours on; ``--delay-h`` is a
late start (WORKLOG items 24 and 25). ``temp0`` validates the quiet temperature read.

Why (WORKLOG item 23): Phase 1's data. As ``trial.py`` (the same board handling: only bitstreams of the manifest, one
full upload per variant, then 1-byte reload patches; health check at the end), with ``frames2.py``'s protocol. One JSON
line per trial in ``<out>/trials.jsonl``: stage, board, variant, mix, polarity, width step, aggressor enables, mode,
the readings (times, lap counts, ring levels), the eight width counters, laps and fate."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frames2  # noqa: E402
import trial  # noqa: E402

# use between the blocks of a drift run (--dose): name -> (state of frames2.state_bits, mix), None = left quiet
DOSES = {"light": None, "park1": ("park1", 0), "far": ("far", 0), "ring0": ("lap", 0), "ring63": ("lap", 63),
         "heavy": ("heavy", 0)}  # fmt: skip
WIDTHS = (1, 3, 5)  # the pulse-width steps of the sweep (2, 4 and 9 delay stages)


class Board(trial.Board):
    """``trial.Board`` with the Phase 1 protocol."""

    def run(self, stage: str, entry: dict, specs: list[dict], hz: int = trial.HZ) -> list[dict]:
        """Run ``specs`` (``frames2.trial_bits`` arguments) on one variant; log and return one record per trial."""
        from bgm.backends.icefarm import stream_decode, stream_header
        from bgm.chip import bram

        data, v = entry["data"], entry["variant"]
        if self.loaded != v:
            full = self.pt.write(self.td, v + ".bin", data)
            self.pt.send(self.be, [(full, stream_header([0] * 16, trial.HZ))], self.log, f"{v} (full)")
            self.loaded = v
        rec = (64).to_bytes(3, "big") + (1).to_bytes(2, "big") + data[64:65]
        patch = self.pt.write(self.td, "reload.patch", rec)
        pline = bram.patch_line(data, data, rec)
        records, i = [], 0
        while i < len(specs):
            chunk, n = [], 2
            while i + len(chunk) < len(specs):
                length = len(frames2.trial_bits(**specs[i + len(chunk)])[0])
                if n + length > trial.MAX_CYCLES and chunk:
                    break
                chunk.append(specs[i + len(chunk)])
                n += length
            bits, where, zero = frames2.stream(chunk)
            (res,) = self.pt.send(self.be, [(patch, stream_header([int(c) for c in bits], hz) + pline)], self.log,
                                  f"{v} {stage}")  # fmt: skip
            if not isinstance(res, dict) or res.get("status") != "ok":
                raise RuntimeError(f"{v} {stage}: {res}")
            out = "".join(map(str, stream_decode(str(res["out"]), len(bits))))
            for spec, at, t0 in zip(chunk, where, zero):
                d = frames2.decode(out, at, spec.get("pol", 0))
                records.append({"stage": stage, "board": self.board, "variant": v, "sha256": entry["sha256"][:16],
                                "hz": hz, "pol": spec.get("pol", 0), "wsel": spec.get("wsel", 0),
                                "mix": spec.get("mix", 0), "aggn": spec.get("aggn", 0), "aggf": spec.get("aggf", 0),
                                "pulse": bool(spec.get("pulse", True)), "mode": spec.get("mode"),
                                "t_us": [(a - t0) * 1e6 / hz for a in at], **d, "time": time.time()})  # fmt: skip
            i += len(chunk)
        with open(os.path.join(self.out, "trials.jsonl"), "a") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")
        return records

    def state(self, stage: str, entry: dict, kind: str, mix: int = 0, pol: int = 0) -> float | None:
        """Leave the design in state ``kind`` (``frames2.state_bits``) and return the temperature the firmware read
        right after that stream. Only for ``kind`` = ``quiet`` is that a valid temperature (nothing in the FPGA
        toggles; the documented exception to the lab rule, ``docs/guide/operations.md``): it is logged as
        ``quiet_temp_c``. In every other state the reading is falsified by the activity and is logged as
        ``contaminated_temp_c``, for the validation of the quiet read only."""
        from bgm.backends.icefarm import stream_header
        from bgm.chip import bram

        data, v = entry["data"], entry["variant"]
        if self.loaded != v:
            self.run("load", entry, [{"pulse": False}])
        rec = (64).to_bytes(3, "big") + (1).to_bytes(2, "big") + data[64:65]
        patch = self.pt.write(self.td, "reload.patch", rec)
        bits = frames2.state_bits(kind, mix, pol)
        (res,) = self.pt.send(self.be, [(patch, stream_header([int(c) for c in bits], trial.HZ)
                                         + bram.patch_line(data, data, rec))], self.log, f"{v} {stage}")  # fmt: skip
        if not isinstance(res, dict) or res.get("status") != "ok":
            raise RuntimeError(f"{v} {stage}: {res}")
        t = res.get("temp_c")
        with open(os.path.join(self.out, "trials.jsonl"), "a") as f:
            f.write(json.dumps({"stage": stage, "board": self.board, "variant": v, "state": kind, "mix": mix,
                                "pol": pol, "quiet_temp_c" if kind == "quiet" else "contaminated_temp_c": t,
                                "time": time.time()}) + "\n")  # fmt: skip
        return t


def rate(r: dict) -> float | None:
    """Counts per microsecond between the first and last reading (None if the readings are not rising)."""
    return trial.rate_mhz(r)


def main() -> int:
    """Run one stage on the board."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("calib", "control", "sweep", "zoom", "agg", "drift", "temp0"))
    ap.add_argument("out")
    ap.add_argument("--board", default="I")
    ap.add_argument("--variant", default="p1a")
    ap.add_argument("--repeats", type=int, default=30)
    ap.add_argument("--mixes", default="")
    ap.add_argument("--hz", type=int, default=trial.HZ)
    ap.add_argument("--wait", type=int, default=0, help="idle cycles between the trigger and the first reading")
    ap.add_argument("--minutes", type=float, default=120, help="drift: total duration")
    ap.add_argument("--every", type=float, default=180, help="drift: seconds between the starts of two blocks")
    ap.add_argument("--pause-at", type=float, default=0, help="drift: start of a pause, minutes into the run")
    ap.add_argument("--pause", type=float, default=0, help="drift: minutes without trials, the ring held idle")
    ap.add_argument("--temps", action="store_true", help="drift: quiet temperature reads around every block")
    ap.add_argument("--dose", choices=tuple(DOSES), default="light", help="drift with --temps: use between blocks")
    ap.add_argument("--dose2", choices=tuple(DOSES), default="", help="drift: the dose after --switch-h hours")
    ap.add_argument("--switch-h", type=float, default=0, help="drift: hours into the run at which --dose2 starts")
    ap.add_argument("--delay-h", type=float, default=0, help="hours to wait, board unused, before starting")
    ap.add_argument("--pulse", default="55,1", help="temp0: mix,polarity of a pulse that keeps running on this board")
    a = ap.parse_args()
    if a.delay_h:
        print(f"waiting {a.delay_h:g} h before the start, board unused", flush=True)
        time.sleep(a.delay_h * 3600)
    e = trial.manifest()[a.variant]
    mixes = [int(x) for x in a.mixes.split(",")] if a.mixes else list(range(64))
    rnd = random.Random(sum(map(ord, a.what + a.variant)))
    b, ok = Board(a.board, a.out), True
    try:
        if a.what == "calib":
            for mode in ("cal", "cale"):
                recs = b.run(mode, e, [{"mode": mode, "wsel": k, "readings": 3} for k in range(8) for _ in range(3)])
                hp = []
                for k in range(8):
                    f = [x for x in (rate(r) for r in recs if r["wsel"] == k) if x]
                    hp.append(f"{500 / (sum(f) / len(f)):.2f}" if f else "—")
                print(f"{mode:4s} half period per tap (ns): " + "  ".join(hp), flush=True)
            recs = b.run("lap", e, [{"mode": "lap", "mix": m, "wsel": 7, "readings": 3} for m in range(64)] * 2)
            laps = {}
            for m in range(64):
                f = [x for x in (rate(r) for r in recs if r["mix"] == m) if x]
                laps[m] = 500 / (sum(f) / len(f)) if f else None
            print("lap time per mix (ns): " + " ".join(f"{m}:{v:.1f}" if v else f"{m}:—" for m, v in laps.items()),
                  flush=True)  # fmt: skip
        elif a.what == "control":
            recs = b.run("control", e, [{"pol": p, "mix": m, "pulse": False} for m in range(64) for p in (0, 1)] * 5)
            bad = [r for r in recs if r["fate"] != "none" or any(r["widths"])]
            print(f"control: {len(recs) - len(bad)}/{len(recs)} trials at 0 laps, ring idle, width counters 0"
                  + (f"  !! {[(r['mix'], r['pol'], r['counts'], r['widths']) for r in bad[:4]]}" if bad else ""),
                  flush=True)  # fmt: skip
            ok = not bad
        elif a.what == "sweep":
            specs = [{"pol": p, "wsel": w, "mix": m} for m in mixes for p in (0, 1) for w in WIDTHS
                     for _ in range(a.repeats)]  # fmt: skip
            rnd.shuffle(specs)
            recs = b.run("sweep", e, specs)
            for p in (0, 1):
                print(f"{'low ' if p else 'high'} pulse, width step {WIDTHS[1]}: mix:fate+median laps", flush=True)
                row = []
                for m in mixes:
                    rs = [r for r in recs if r["pol"] == p and r["mix"] == m and r["wsel"] == WIDTHS[1]]
                    laps = sorted(r["laps"] for r in rs)
                    fates = {r["fate"] for r in rs}
                    row.append(f"{m}:{'/'.join(sorted(x[0].upper() for x in fates))}{laps[len(laps) // 2]}")
                print("  " + " ".join(row), flush=True)
        elif a.what == "zoom":
            specs = [{"pol": p, "wsel": w, "mix": m, "wait": a.wait} for m in mixes for p in (0, 1) for w in WIDTHS
                     for _ in range(a.repeats)]  # fmt: skip
            rnd.shuffle(specs)
            recs = b.run("zoom", e, specs, hz=a.hz)
            for m in mixes:
                for p in (0, 1):
                    rs = [r for r in recs if r["pol"] == p and r["mix"] == m]
                    laps = sorted(r["laps"] for r in rs)
                    fates = {f: sum(r["fate"] == f for r in rs) for f in ("none", "died", "saturated", "running")}
                    print(f"mix {m:2d} {'low ' if p else 'high'}: laps {laps[0]}..{laps[len(laps) // 2]}..{laps[-1]}  "
                          + " ".join(f"{f} {n}" for f, n in fates.items() if n), flush=True)  # fmt: skip
        elif a.what == "temp0":  # is the quiet temperature read trustworthy? (WORKLOG item 24, stage 0)
            import statistics as st

            pm, pp = (int(x) for x in a.pulse.split(","))
            q = []
            for _ in range(100):
                q.append(b.state("temp0-repeat", e, "quiet"))
                time.sleep(5)
            sd1 = st.pstdev(q)
            print(f"1 repeatability: 100 quiet reads, mean {st.mean(q):.2f} C, sd {sd1:.2f}, range {min(q):.1f}.."
                  f"{max(q):.1f}, first 10 {st.mean(q[:10]):.2f}, last 10 {st.mean(q[-10:]):.2f}",
                  flush=True)  # fmt: skip
            kinds = ["quiet", "lap", "pulse", "agg"] * 40
            rnd.shuffle(kinds)
            act, after = {k: [] for k in set(kinds)}, {k: [] for k in set(kinds)}
            for k in kinds:
                act[k].append(b.state("temp0-state", e, k, pm, pp))
                after[k].append(b.state("temp0-state-after", e, "quiet"))
            for k in ("quiet", "lap", "pulse", "agg"):
                print(f"2 state {k:5s}: read in the state {st.mean(act[k]):6.2f} C (sd {st.pstdev(act[k]):.2f}); quiet "
                      f"read right after {st.mean(after[k]):6.2f} C (sd {st.pstdev(after[k]):.2f})",
                      flush=True)  # fmt: skip
            pairs = {"heavy": [], "quiet": []}
            for i in range(80):
                k = ("heavy", "quiet")[(i + i // 2) % 2]  # h q q h h q q h …: balanced against a slow trend
                b.state("temp0-dose", e, k)
                time.sleep(5)
                pairs[k].append(b.state("temp0-dose-after", e, "quiet"))
            d3 = st.mean(pairs["heavy"]) - st.mean(pairs["quiet"])
            print(f"3 after-effect: quiet read after 5 s heavy {st.mean(pairs['heavy']):.2f} C, after 5 s quiet "
                  f"{st.mean(pairs['quiet']):.2f} C, difference {d3:+.2f} C", flush=True)  # fmt: skip
            ok = sd1 <= 0.3 and abs(d3) <= 0.2
            print(f"stage 0 {'PASS' if ok else 'FAIL'} (criteria: sd <= 0.3 C, after-effect <= 0.2 C)", flush=True)
        elif a.what == "drift":
            t0, block, paused = time.time(), 0, False

            def dose():
                """Put the design into the current between-blocks state (after a quiet read left it quiet)."""
                name = a.dose2 if a.dose2 and time.time() - t0 >= a.switch_h * 3600 else a.dose
                if DOSES[name]:
                    b.state("drift-dose", e, *DOSES[name])

            while time.time() - t0 < a.minutes * 60:
                specs = [{"pol": p, "wsel": WIDTHS[1], "mix": m, "wait": a.wait} for m in mixes for p in (0, 1)
                         for _ in range(a.repeats)]  # fmt: skip
                rnd.shuffle(specs)
                tq = [b.state("drift-temp-start", e, "quiet")] if a.temps else []
                recs = b.run("drift", e, specs, hz=a.hz)
                lap = b.run("drift-lap", e, [{"mode": "lap", "mix": m, "wsel": 7, "readings": 3} for m in mixes] * 2)
                row = []
                for m in mixes:
                    rs = sorted(r["laps"] for r in recs if r["mix"] == m and r["pol"] == 0)
                    run = sum(r["fate"] == "running" for r in recs if r["mix"] == m and r["pol"] == 0)
                    f = [x for x in (rate(r) for r in lap if r["mix"] == m) if x]
                    row.append(
                        f"{m}:{rs[len(rs) // 2]}/{run}r/{500 / (sum(f) / len(f)):.3f}ns"
                        if f
                        else f"{m}:{rs[len(rs) // 2]}/{run}r"
                    )
                if a.temps:
                    tq.append(b.state("drift-temp-end", e, "quiet"))
                    dose()
                print(f"block {block} at {(time.time() - t0) / 60:5.1f} min (high pulse: median laps / still running / "
                      f"lap time): " + "  ".join(row) + (f"  quiet temp {tq[0]:.1f}/{tq[1]:.1f} C" if a.temps else ""),
                      flush=True)  # fmt: skip
                if a.temps:  # one more quiet read in the middle of the gap
                    time.sleep(max(0.0, t0 + (block + 0.5) * a.every - time.time()))
                    b.state("drift-temp-gap", e, "quiet")
                    dose()
                block += 1
                if a.pause and not paused and block * a.every >= a.pause_at * 60:
                    b.run(
                        "drift-idle", e, [{"pol": 0, "mix": 0, "pulse": False}]
                    )  # leaves the ring cleared, not oscillating
                    print(f"pause of {a.pause:g} min from {(time.time() - t0) / 60:.1f} min, ring idle", flush=True)
                    time.sleep(a.pause * 60)
                    paused = True
                    block = int((time.time() - t0) // a.every) + 1
                time.sleep(max(0.0, t0 + block * a.every - time.time()))
            print("drift done", flush=True)
        else:  # agg: the four aggressor conditions interleaved trial by trial
            specs = [{"pol": p, "wsel": WIDTHS[1], "mix": m, "aggn": n, "aggf": f, "wait": a.wait} for m in mixes
                     for p in (0, 1) for n in (0, 1) for f in (0, 1) for _ in range(a.repeats)]  # fmt: skip
            rnd.shuffle(specs)
            recs = b.run("agg", e, specs, hz=a.hz)
            for m in mixes:
                for p in (0, 1):
                    row = []
                    for n, f, label in ((0, 0, "off"), (1, 0, "near"), (0, 1, "far"), (1, 1, "near+far")):
                        key = (p, m, n, f)
                        laps = sorted(r["laps"] for r in recs if (r["pol"], r["mix"], r["aggn"], r["aggf"]) == key)
                        row.append(f"{label} {laps[len(laps) // 2]}")
                    print(f"mix {m:2d} {'low ' if p else 'high'}: median laps  " + "   ".join(row), flush=True)
    finally:
        ok = b.close() and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
