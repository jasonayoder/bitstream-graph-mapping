#!/usr/bin/env python3
"""Run-time block-RAM writes on a board with the BRAM loader (WORKLOG item 15, measurement M3).

    .venv312/bin/python timing/bram/loader/loader_trial.py sim                 # simulation check (no hardware)
    .venv312/bin/python timing/bram/loader/loader_trial.py measure --board E   # on a board (needs the go-ahead)
    .venv312/bin/python timing/bram/loader/loader_trial.py report <data folder>

Why: route (b) of the design note (``timing/bram/README.md``): change block-RAM contents while a design runs, without
reprogramming the FPGA. The loader (``bram_loader.v``) does that over the stream pins every bgm design has (clock 35,
data in 26, data out 27), so it runs on the clocked-digital-stream firmware unchanged, and its bitstream passes the
same safety checks as any design (S3 and the full S4, checked here before anything is sent).

``measure`` reserves the board in the armed trial state ``clocked-digital-stream-patch`` (firmware v4: the loader is
sent in full once, then reloaded per evaluation by a 1-byte patch). In each evaluation it writes random words to
random places in all 30 block RAMs at run time and reads them back in the same stream; every word read must equal the
word written. It does so at every stream clock rate the firmware offers (125 kHz … 1 MHz), and with 1 … 512 writes
per evaluation at 1 MHz to measure the time per word from the board's own timing (the worker's raw-line log). The
board gets the health check afterwards. Results: ``timing/data/<date>_loader_board_<X>/``."""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import frames  # noqa: E402
import patch_trial  # noqa: E402

BIN = os.path.join(ROOT, "build", "loader", "bram_loader.bin")
NB = 30


def random_ops(rnd, n_writes, n_blocks=NB):
    """``n_writes`` writes of random words to distinct random (block, addr), then a read of each; returns the
    operations and the expected words in read order."""
    places = rnd.sample([(b, a) for b in range(n_blocks) for a in range(256)], n_writes)
    data = [rnd.randrange(1 << 16) for _ in places]
    ops = [("w", b, a, d) for (b, a), d in zip(places, data)] + [("r", b, a) for b, a in places]
    return ops, data


def sim_check(seed=1, n=40) -> bool:
    """The protocol in the CXXRTL twin of the stream firmware (4 block RAMs): every word read back equals the word
    written, including back-to-back frames and the first/last address."""
    rnd = random.Random(seed)
    ops, data = random_ops(rnd, n, n_blocks=4)
    ops += [("w", 3, 255, 0xFFFF), ("w", 0, 0, 0x8001), ("r", 3, 255), ("r", 0, 0)]
    data += [0xFFFF, 0x8001]
    bits, reads = frames.program(ops)
    out = subprocess.run([os.path.join(HERE, "build.sh"), "sim", bits], capture_output=True, text=True, check=True)
    got = frames.read_words(out.stdout.strip(), reads)
    ok = got == data and len(out.stdout.strip()) == len(bits)
    print(f"simulation: {sum(g == d for g, d in zip(got, data))}/{len(data)} words read back correctly")
    return ok


def build_and_verify() -> bytes:
    """Build the loader bitstream and check it with S3 and the full S4 (outputs: pin 27 only); raises if refused."""
    from bgm.chip.interlock import firmware_check, verify_file

    subprocess.run([os.path.join(HERE, "build.sh"), "bitstream"], check=True, capture_output=True)
    data = open(BIN, "rb").read()
    ok3, ok4 = firmware_check(data), verify_file(BIN)
    if not (ok3[0] and ok4[0]):
        raise RuntimeError(f"the loader bitstream fails the safety checks: S3 {ok3}, S4 {ok4}")
    return data


def header(bits: str, hz: int) -> str:
    """The stream header line for a 0/1 string."""
    from bgm.backends.icefarm import stream_header

    return stream_header([int(c) for c in bits], hz)


def measure(board, out):
    """Run-time writes + read-back at every clock rate, and the time per word against the number of writes."""
    from bgm.backends.icefarm import stream_decode
    from bgm.chip import bram

    data = build_and_verify()
    be = patch_trial.backend(board, patch_trial.ARMED)
    rnd = random.Random(20261215)
    log, checks = [], []
    with tempfile.TemporaryDirectory() as td:
        full = patch_trial.write(td, "loader.bin", data)
        # a 1-byte patch that rewrites byte 64 with its own value: the firmware reloads the loader without the transfer
        rec = (64).to_bytes(3, "big") + (1).to_bytes(2, "big") + data[64:65]
        pp = patch_trial.write(td, "reload.patch", rec)
        pline = bram.patch_line(data, data, rec)

        def run(ops, hz, label):
            bits, reads = frames.program(ops)
            (v,) = patch_trial.send(be, [(pp, header(bits, hz) + pline)], log, label)
            if not isinstance(v, dict) or v.get("status") != "ok":
                raise RuntimeError(f"{label}: {v}")
            return frames.read_words("".join(map(str, stream_decode(str(v["out"]), len(bits)))), reads), bits

        be.start()
        try:
            patch_trial.send(be, [(full, header("0" * 16, 1_000_000))], log, "loader (full)")
            for hz in (125_000, 250_000, 500_000, 1_000_000):
                for rep in range(3):
                    ops, want = random_ops(rnd, 250)
                    got, bits = run(ops, hz, f"write+read 250 words at {hz} Hz")
                    ok = got == want
                    checks.append({"hz": hz, "rep": rep, "words": len(want), "correct": sum(g == w for g, w in
                                   zip(got, want)), "pass": ok, "cycles": len(bits)})  # fmt: skip
                    print(f"{'PASS' if ok else 'FAIL'}  {hz:>7} Hz: {checks[-1]['correct']}/250 words", flush=True)
            for k in (1, 16, 128, 256, 512):  # the time per written word, from the board's timing
                for _rep in range(3):
                    ops, _ = random_ops(rnd, k)
                    run(ops[:k], 1_000_000, f"{k} writes at 1 MHz")
        finally:
            be.close()
    with open(os.path.join(out, "loader.json"), "w") as f:
        json.dump({"board": board, "serial": be.serials[0], "state": patch_trial.ARMED, "checks": checks,
                   "log": log}, f, indent=1)  # fmt: skip
    return all(c["pass"] for c in checks)


def report(out):
    """RESULTS.md: read-back checks and the time per word (a straight line through measure + reply against cycles)."""
    d = json.load(open(os.path.join(out, "loader.json")))
    log = d["log"]
    raw = patch_trial.rawlog_lines(d["serial"], log[0]["t_send"] - 1, log[-1]["t_send"] + log[-1]["total_s"] + 5)
    pts = []
    for b in log:
        if not b["case"].endswith("writes at 1 MHz"):
            continue
        k = int(b["case"].split()[0])
        e = patch_trial.per_eval(raw[b["evals"][0]["id"]])
        if e.get("measure_reply_ms") is not None:
            pts.append((frames.WRITE_CYCLES * k + 4, e["measure_reply_ms"], k))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y, _ in pts) / sum((x - mx) ** 2 for x in xs)
    icpt = my - slope * mx
    by_k = {}
    for _, y, k in pts:
        by_k.setdefault(k, []).append(y)
    per_word_us = slope * 1000 * frames.WRITE_CYCLES
    lines = [
        f"# Run-time block-RAM writes with the BRAM loader — board {d['board']}",
        "",
        "Every evaluation: the loader (reloaded by a 1-byte patch), then writes of random words to random places in the"
        " 30 block RAMs and a read-back of each, in one stream (firmware clocked-digital-stream v4).",
        "",
        "| Stream clock | Evaluations | Words written and read back | Correct |",
        "|---|---|---|---|",
    ]
    for hz in sorted({c["hz"] for c in d["checks"]}):
        cs = [c for c in d["checks"] if c["hz"] == hz]
        lines.append(f"| {hz:,} Hz | {len(cs)} | {sum(c['words'] for c in cs)} | {sum(c['correct'] for c in cs)} |")
    lines += [
        "",
        "**Time per word at 1 MHz** (measure + reply on the worker's clock, from the FPGA programmed to the result"
        " line; medians):",
        "",
        "| Writes per evaluation | Stream cycles | Measure + reply (ms) |",
        "|---|---|---|",
    ]
    for k in sorted(by_k):
        lines.append(f"| {k} | {frames.WRITE_CYCLES * k + 4:,} | {statistics.median(by_k[k]):.2f} |")
    lines += [
        "",
        f"Straight line: {slope * 1000:.3f} µs per stream cycle + {icpt:.2f} ms → **{per_word_us:.1f} µs per written"
        f" word end to end**, {1e6 / per_word_us:,.0f} words/s ({2e6 / per_word_us / 1000:,.0f} kB/s). The slope also"
        " contains the result line, which grows with the stream (one hex digit per 4 cycles); the stream alone runs at"
        f" 1.074 µs per cycle (the bench: 4,096 cycles in 4.40 ms), i.e. {frames.WRITE_CYCLES * 1.074:.1f} µs per word"
        f" on the board, {1e6 / (frames.WRITE_CYCLES * 1.074):,.0f} words/s.",
        "",
    ]
    with open(os.path.join(out, "RESULTS.md"), "w") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


def main() -> int:
    """The simulation check, the board measurement or the report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("sim", "measure", "report"))
    ap.add_argument("out", nargs="?")
    ap.add_argument("--board", default="E")
    a = ap.parse_args()
    if a.what == "sim":
        return 0 if sim_check() else 1
    if a.what == "report":
        report(a.out)
        return 0
    out = a.out or os.path.join(ROOT, "timing", "data", f"{time.strftime('%Y-%m-%d')}_loader_board_{a.board}")
    os.makedirs(out, exist_ok=True)
    if not sim_check():
        print("simulation check failed: nothing sent")
        return 1
    try:
        ok = measure(a.board, out)
        print("read-back:", "PASS" if ok else "FAIL", flush=True)
    finally:
        hok = patch_trial.health(a.board, out)
    report(out)
    return 0 if ok and hok else 1


if __name__ == "__main__":
    sys.exit(main())
