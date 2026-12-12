#!/usr/bin/env python3
"""Exact-result-line-length check of a firmware's USB output (journal 28: the missing zero-length packet).

  python tools/hardware_checks/zlp_check.py timed-analog-measurement <board> --out runs/zlp_x [--rounds 5]
  python tools/hardware_checks/zlp_check.py clocked-digital-stream <board> --out runs/zlp_x [--rounds 5]
      (both also take [--lengths 628,756,884] [--controls 692,757])
  python tools/hardware_checks/zlp_check.py report runs/zlp_x

Constant 0 only (one bitstream per call). Each evaluation's stimulus is chosen so the firmware's result line has an
exact length L (bytes incl. CRLF): `tone` via the segment list (as `hang_repro.py lengths`), `stream` via the number of
stimulus bits (the line ends in `out=<hex>`, one hex digit per 4 bits; calibrated on the first evaluation from the
raw-line log). The upload AFTER an L line shows whether L stalls the USB output: with the old firmwares every
L = 116 (mod 128) line (628, 756, 884) was followed by a hang. Controls (--controls) are lengths that never hung.
A hang = no result within --timeout; recovery as in hang_repro.py (worker restart if the board stays stuck, health check
of every board). Needs the diag1 worker image (raw-line log in runs/icefarm_rawlog/) for the length calibration and the
per-length report."""

import argparse
import json
import math
import os
import random
import signal
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "debugging"))
from hang_repro import (  # noqa: E402
    RAWLOG,
    Hang,
    SegStimulus,
    _alarm,
    health,
    recover,
    report_by_length,
    segs_for_length,
    sh,
    status,
    worker_config,
    worker_diag,
)

QD_RUN = os.path.join(ROOT, "runs", "2026-12-10_qd-osc-boardI")
# the word each firmware puts in its result line ("pulses: N tone: ok ..." / "pulses: N stream: ok ...")
LINE_KIND = {"timed-analog-measurement": "tone", "clocked-digital-stream": "stream"}


def last_result_len(serial, kind):
    """Length (incl. CRLF) of the newest result line of this kind in the board's raw-line log."""
    p = os.path.join(RAWLOG, f"{serial}.log")
    with open(p) as f:
        lines = f.readlines()[-60:]
    for line in reversed(lines):
        r = line.rstrip("\n").split("\t")
        if len(r) == 3 and r[1] == "line" and r[2].startswith("pulses:") and f"{kind}:" in r[2]:
            return len(r[2]) + 2
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("state", choices=["timed-analog-measurement", "clocked-digital-stream", "report"])
    ap.add_argument("board", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--lengths", default="628,756,884")
    ap.add_argument("--controls", default="692,757")
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--max-hangs", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if a.state == "report":
        return report(a.board)
    from bgm.backends import get_backend
    from bgm.backends.icefarm import stream_header
    from bgm.config import load_config
    from bgm.config.lab import resolve_serial
    from bgm.modes import get_mode

    os.makedirs(a.out, exist_ok=True)
    serial = resolve_serial(a.board)
    if a.state == "timed-analog-measurement":
        cfg = load_config(os.path.join(QD_RUN, "config.yaml"))  # the mode the tone length model was checked with
        m = get_mode(cfg.mode.name, **cfg.mode.params)
    else:
        m = get_mode("twoin", preset="fabric8")
    g0 = m.constant_genome(0)
    targets = [int(x) for x in a.lengths.split(",") if x] + [int(x) for x in a.controls.split(",") if x]
    rnd = random.Random(a.seed)
    plan = []
    for _ in range(a.rounds):
        order = list(targets)
        rnd.shuffle(order)
        plan += order
    ev_path = os.path.join(a.out, "events.jsonl")

    def log(rec):
        rec = {"t": time.time(), **rec}
        with open(ev_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec)[:200], flush=True)

    log({"event": "session", "cmd": a.state, "board": a.board, "serial": serial, "evaluations": len(plan) + 1,
         "timeout_s": a.timeout, **worker_config()})  # fmt: skip
    signal.signal(signal.SIGALRM, _alarm)
    assert sh([os.path.join(ROOT, "tools", "host", "hw_guard.sh")]).returncode == 0, "hw_guard"
    assert health(a.board), "health check failed before the session"

    def backend():
        return get_backend(a.state, mode=m, serials=[serial], clocked=False, health_check=False, workers=1)

    be = backend()
    td = tempfile.mkdtemp(prefix="zlp_")
    (path0,) = be._build([g0], td)
    prefix4 = None  # stream: line length minus the hex digits, for 4-digit n (calibrated)

    def send(target):
        nonlocal prefix4
        if a.state == "timed-analog-measurement":
            st = SegStimulus(segs_for_length(target))
            return be.evaluate([g0], st), st.header(False)
        if prefix4 is None:
            n = 2000
        else:
            n = 4 * (target - prefix4)  # one hex digit per 4 bits
            assert 1000 <= n <= 9999, n
        header = stream_header([0] * n, be.hz, None)
        return be._send([path0], header), header

    hangs = 0
    i = -1 if a.state == "clocked-digital-stream" else 0  # stream: one calibration evaluation first (i = -1)
    try:
        while i < len(plan):
            target = plan[i] if i >= 0 else 0  # i = -1: calibration / warm-up evaluation
            t0 = time.time()
            signal.alarm(a.timeout)
            try:
                _, header = send(target)
                signal.alarm(0)
            except Hang:
                signal.alarm(0)
                hangs += 1
                log({"event": "eval", "i": i, "names": [f"const0@L{target}"], "status": "HANG",
                     "seconds": round(time.time() - t0, 1), "board_status": status(serial)})  # fmt: skip
                log({"event": "diag", **worker_diag(serial)})
                try:
                    signal.alarm(30)
                    be.close()
                except Hang:
                    log({"event": "close_timeout"})
                finally:
                    signal.alarm(0)
                if hangs >= a.max_hangs or not recover(serial, log):
                    log({"event": "stop", "reason": "max hangs" if hangs >= a.max_hangs else "health check failed"})
                    return
                be = backend()
                i += 1
                continue
            got = last_result_len(serial, LINE_KIND[a.state])
            if a.state == "clocked-digital-stream" and prefix4 is None and got:
                prefix4 = got - math.ceil(2000 / 4)
            log({"event": "eval", "i": i, "names": [f"const0@L{target}" if i >= 0 else "const0@calibration"],
                 "status": "ok", "seconds": round(time.time() - t0, 1), "target": target, "actual_len": got,
                 "header_len": len(header)})  # fmt: skip
            i += 1
    finally:
        try:
            signal.alarm(30)
            be.close()
        except Exception:
            pass
        finally:
            signal.alarm(0)
    log({"event": "end", "hangs": hangs, "health_after": health(a.board)})


def report(out):
    ev = [json.loads(x) for x in open(os.path.join(out, "events.jsonl"))]
    s = next(e for e in ev if e.get("event") == "session")
    print("session", {k: s.get(k) for k in ("cmd", "board", "evaluations", "image", "tone_firmware")})
    okl = [e for e in ev if e.get("event") == "eval" and e["status"] == "ok" and e.get("target")]
    miss = [e for e in okl if e.get("actual_len") != e["target"]]
    print(f"evaluations ok: {len(okl)}, of which length != target: {len(miss)}; hangs:",
          sum(1 for e in ev if e.get("status") == "HANG"))  # fmt: skip
    if s.get("cmd") in ("tone", "timed-analog-measurement"):  # event logs before 2026-12-12 say "tone"
        report_by_length(ev)
    else:
        _stream_by_length(ev, s["serial"])


def _stream_by_length(ev, serial):
    """Like hang_repro.report_by_length, for `stream:` result lines."""
    p = os.path.join(RAWLOG, f"{serial}.log")
    t0, t1 = ev[0]["t"], ev[-1]["t"] + 1
    res, prev, cur = {}, None, None
    with open(p) as f:
        for line in f:
            r = line.rstrip("\n").split("\t")
            if len(r) != 3 or not t0 <= float(r[0]) <= t1:
                continue
            k, x = r[1], r[2]
            if k == "open":
                prev = cur = None
            elif k == "line" and x.startswith("pulses:") and "stream:" in x:
                prev = len(x) + 2
            elif k == "wait_ready" and prev is not None:
                res.setdefault(prev, [0, 0])[0] += 1
                cur, prev = prev, None
            elif k == "stall_ready" and x.startswith("20s") and cur is not None:
                res[cur][1] += 1
    print("result-line length just before: next uploads / hangs  [L mod 128]")
    for L in sorted(res):
        print(f"  {L:5d}: {res[L][0]:4d} / {res[L][1]}  [{L % 128:3d}]")


if __name__ == "__main__":
    sys.exit(main())
