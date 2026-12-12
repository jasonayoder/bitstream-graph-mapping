#!/usr/bin/env python3
"""Reproduce the tone3 firmware hang (journal 27, phase 1) with the UNCHANGED system. No AI agent involved.

  python tools/debugging/hang_repro.py exact  <qd run dir> <board> --out runs/hang_repro_x
  python tools/debugging/hang_repro.py replay <qd run dir> <board> --out runs/hang_repro_x --rounds 30
  python tools/debugging/hang_repro.py soak   <qd run dir> <board> --out runs/hang_repro_x --rounds 100
  python tools/debugging/hang_repro.py pairs  <qd run dir> <board> --out runs/hang_repro_x --rounds 200
  python tools/debugging/hang_repro.py lengths <qd run dir> <board> --out runs/hang_repro_x --rounds 3
          (lengths mode: --lengths 756,628,884 --controls 692,820,755,757)
  python tools/debugging/hang_repro.py report  runs/hang_repro_x   (+ hangs by result-line length, raw log)

exact   re-sends the validation batches that hung, in their original composition and order (16 elites with rank 253 at
        position 14; then ranks 389-392), with the held-out stimulus (100 ms lead + 10 x 500 ms windows).
replay  each round sends, one bitstream per evaluation and in a random order: the two hang genomes (ranks 253, 391), a
        validated mostly-high control (duty > 0.99), a steady ~10 MHz control and constant 0 / constant 1.
soak    tests the "lost ready line" hypothesis (journal 27): constant 0 only (no glitchy circuit), alternating a
        stimulus with a LONG result line (lead + 50 x 20 ms windows: ~3 kB) and one with a SHORT line (lead +
        1 x 1 s); if the race between the result line and the firmware's non-blocking "Waiting for bitstream
        transfer" write causes the hang, the long-line variant hangs and the genome does not matter. (Result:
        200/200 ok — but the TX residue is <= 512 bytes whatever the line length, so this is a weak test.)
pairs   the verification protocol (journal 27): rank 391 then constant 0, repeated --rounds times (one bitstream per
        call); the hang shows on the upload that follows rank 391 (baseline: 3/100 with tone3).
lengths constant 0 only; each evaluation's stimulus is chosen so that its result line has an exact length L (bytes incl.
        CRLF; const0 lines have fixed field widths). Raw-line log finding (journal 27): the hang follows a 756-byte
        result line — the burst result + 76 status bytes ends with a full 64-byte packet that half-fills a 128-byte
        host read buffer. Per round: each --lengths target, each --controls target, in a random order (seeded);
        the upload AFTER an L evaluation shows whether L hangs.
Every evaluation has a timeout (--timeout, default 60 s). A timeout counts as a HANG; recovery: end the reservation,
wait for the board, restart the worker if it stays `flashing_default` (re-flashes all boards), health check on every
board of the lab; the session stops after --max-hangs hangs or any failed health check. Everything is written to
<out>/events.jsonl as it happens (resumable: rerun the same command). The session record names the worker image and
the firmware of the `timed-analog-measurement` state (ICEFARM_TIMED_ANALOG_MEASUREMENT; before 2026-12-12 `tone`,
ICEFARM_TONE); with the diag1 image each hang record carries the tail of the worker's
raw-line log for the board (lab/yatima/icefarm/icefarm_diag1)."""

import argparse
import json
import os
import random
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "analysis"))
DB = ["docker", "exec", "icefarm-db-1", "psql", "-U", "postgres", "-p", "5433", "-At", "-c"]


class Hang(Exception):
    pass


class SegStimulus:
    """Arbitrary segment list (first = lead) in the pulsecount header format; tonesrc=none, so any duration is valid."""

    kind = "pulsecount"
    div = 1

    def __init__(self, segs):
        self.segs = list(segs)
        self.windows = len(self.segs) - 1

    def header(self, clocked: bool, report: str = "edges", tonesrc: str = "none") -> str:
        seq = ",".join(f"A{u}" for u in self.segs)
        return (
            f"T clk={int(clocked)} div={self.div} fa=1000 fb=1000 settle_us=0 report=edges tonesrc=none vdec=25 "
            f"seq={seq}\n"
        )


def const0_line_len(segs):
    """Length (incl. CRLF) of the tone3 result line of constant 0 for this segment list (fields: dur = us - ~64,
    adc1 2 digits, adc3 4 digits, var 2+2 digits; checked against 226 logged held-out lines of 467 bytes)."""
    n = len(segs)
    return 126 + (len(str(n)) - 2) + 2 + sum(24 + len(str(u - 64)) for u in segs) + (n - 1)


def segs_for_length(target):
    """Shortest stimulus (lead 100 ms + windows of 10 / 20 / 200 ms, >= 10 segments) with a const0 line of `target`."""
    best = None
    for a in range(40):
        for b in range(40):
            for c in range(6):
                segs = [100_000] + [10_000] * a + [20_000] * b + [200_000] * c
                if len(segs) >= 10 and const0_line_len(segs) == target and (best is None or sum(segs) < sum(best)):
                    best = segs
    if best is None:
        raise SystemExit(f"no stimulus gives a {target}-byte line")
    return best


def _alarm(*_):
    raise Hang


def sh(cmd, timeout=600):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def status(serial):
    return sh(DB + [f"select device_status from device where id='{serial}'"]).stdout.strip()


def n_available():
    return int(sh(DB + ["select count(*) from device where device_status='available'"]).stdout.strip() or 0)


def health(name):
    r = sh([os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), name])
    return "1/1 evaluations passed" in r.stdout


WORKER_DIAG = r"""for t in /proc/1/task/*; do
  sc=$(cat $t/syscall 2>/dev/null); set -- $sc; fd=""
  if [ -n "$2" ]; then fd=$(readlink /proc/1/fd/$(printf %d $2) 2>/dev/null); fi
  echo "TASK $(basename $t) wchan=$(cat $t/wchan) syscall=$1 fdtarget=$fd"
  case "$fd" in /dev/ttyACM*) cat $t/stack;; esac
done"""


RAWLOG = os.path.join(ROOT, "runs", "icefarm_rawlog")


def worker_config():
    """Image and tone firmware of the running worker (recorded with every session)."""
    r = sh(["docker", "inspect", "icefarm-worker-1", "--format", "{{.Config.Image}}|{{json .Config.Env}}"])
    img, _, env = r.stdout.strip().partition("|")
    names = ("ICEFARM_TIMED_ANALOG_MEASUREMENT=", "ICEFARM_TONE=")  # the setting's name after / before 2026-12-12
    tone = next((e.split("=", 1)[1] for e in json.loads(env or "[]") if e.startswith(names)), None)
    return {"image": img, "tone_firmware": tone}


def rawlog_tail(serial, n=25):
    p = os.path.join(RAWLOG, f"{serial}.log")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return [x.rstrip("\n")[:400] for x in f.readlines()[-n:]]


def worker_diag(serial):
    """Kernel-level state of every worker thread at the moment of a hang: a thread blocked in write() on the board's
    tty = the firmware stopped accepting the bitstream; no such thread (all in futex/poll) = the worker is waiting for a
    line it never got (e.g. the firmware's 'Waiting for bitstream transfer')."""
    d = sh(["docker", "exec", "icefarm-worker-1", "sh", "-c", WORKER_DIAG], timeout=60).stdout
    tty = [x for x in d.splitlines() if "ttyACM" in x or x.startswith("[<")]
    tail = sh(["docker", "logs", "--since", "10m", "icefarm-worker-1"], timeout=60)
    lines = [x for x in (tail.stdout + tail.stderr).splitlines() if serial in x][-12:]
    return {"threads_on_tty": tty, "worker_log_tail": lines, "rawlog_tail": rawlog_tail(serial)}


def recover(serial, log):
    """After a hang: wait for the board; restart the worker if it stays stuck; health-check every board."""
    from bgm.config.lab import load_boards

    for _ in range(12):
        if status(serial) == "available":
            log({"event": "recovered_by_itself"})
            break
        time.sleep(5)
    else:
        n = len(load_boards())
        t0 = time.time()
        sh(["docker", "restart", "icefarm-worker-1"], timeout=120)
        for _ in range(60):
            if n_available() >= n:
                break
            time.sleep(5)
        log(
            {
                "event": "worker_restart",
                "seconds": round(time.time() - t0, 1),
                "available": n_available(),
                "expected": n,
            }
        )
    hc = {k: health(k) for k in sorted(load_boards())}
    log({"event": "health", "result": hc})
    return all(hc.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["exact", "replay", "soak", "pairs", "lengths", "report"])
    ap.add_argument("run", nargs="?")
    ap.add_argument("board", nargs="?")
    ap.add_argument("--out", default=None)
    ap.add_argument("--rounds", type=int, default=30)
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--max-hangs", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--lengths", default="756", help="lengths: result-line lengths predicted to hang")
    ap.add_argument("--controls", default="692,820,755,757", help="lengths: result-line lengths predicted not to hang")
    a = ap.parse_args()
    if a.cmd == "report":
        return report(a.run)
    os.makedirs(a.out, exist_ok=True)
    from plot_qd_archive import load_elites

    from bgm.backends import get_backend
    from bgm.config import load_config
    from bgm.config.lab import resolve_serial
    from bgm.modes import get_mode
    from bgm.recorder import genome_hex
    from bgm.tasks import get_task

    serial = resolve_serial(a.board)
    cfg = load_config(os.path.join(a.run, "config.yaml"))
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    task = get_task(cfg.task.name, **cfg.task.params)
    stim = task.stimulus("heldout", cfg.seed)
    _, el = load_elites(a.run)
    el = sorted(el, key=lambda e: -e["objective"])
    for r in (253, 391):  # the ranking must match the one the validation used
        saved = json.load(
            open(os.path.join(ROOT, "results", "2026-12-10_qd_oscillation_boardI", f"hang_elite_rank{r}.json"))
        )
        assert genome_hex(el[r]["genome"]) == saved["genome"], f"rank {r} does not match the saved hang genome"
    G = {f"rank{r}": el[r]["genome"] for r in range(len(el))}
    G["const0"], G["const1"] = m.constant_genome(0), m.constant_genome(1)

    from bgm.tasks.pulsecount import PulseCountStimulus

    STIM = {
        "heldout": stim,
        "long50x20ms": PulseCountStimulus(lead_us=100_000, window_us=20_000, windows=50),
        "short1x1s": PulseCountStimulus(lead_us=100_000, window_us=1_000_000, windows=1),
    }
    if a.cmd == "lengths":
        tl = [int(x) for x in a.lengths.split(",") if x] + [int(x) for x in a.controls.split(",") if x]
        for t in tl:
            STIM[f"L{t}"] = SegStimulus(segs_for_length(t))
        rnd = random.Random(a.seed)
        plan = []
        for _ in range(a.rounds):
            order = [f"L{t}" for t in tl]
            rnd.shuffle(order)
            plan += [[("const0", v)] for v in order]
    elif a.cmd == "soak":
        plan = [[("const0", v)] for _ in range(a.rounds) for v in ("long50x20ms", "short1x1s")]
    elif a.cmd == "pairs":
        plan = [[(c, "heldout")] for _ in range(a.rounds) for c in ("rank391", "const0")]
    elif a.cmd == "exact":
        plan = [
            [(f"rank{r}", "heldout") for r in range(240, 256)],
            [(f"rank{r}", "heldout") for r in (389, 390, 391, 392)],
        ]
    else:
        val = {o["rank"]: o for o in json.load(open(os.path.join(a.run, "validated.json")))["elites"]}
        hi = next(
            r for r in sorted(val) if val[r]["alive"] and val[r]["f_new_hz"] < 1e5 and val[r]["consistency"] > 0.05
        )
        tenm = min(
            (r for r in val if val[r]["alive"] and val[r]["spread"] < 0.01), key=lambda r: abs(val[r]["f_new_hz"] - 1e7)
        )
        conds = ["rank253", "rank391", f"rank{hi}", f"rank{tenm}", "const0", "const1"]
        rnd = random.Random(a.seed)
        plan = []
        for _ in range(a.rounds):
            order = list(conds)
            rnd.shuffle(order)
            plan += [[(c, "heldout")] for c in order]

    ev_path = os.path.join(a.out, "events.jsonl")
    done = sum(1 for x in open(ev_path) if json.loads(x).get("event") == "eval") if os.path.exists(ev_path) else 0
    hangs = sum(1 for x in open(ev_path) if json.loads(x).get("status") == "HANG") if os.path.exists(ev_path) else 0

    def log(rec):
        rec = {"t": time.time(), **rec}
        with open(ev_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec)[:200], flush=True)

    flat = [(bi, name) for bi, batch in enumerate(plan) for name in batch]
    log(
        {
            "event": "session",
            "cmd": a.cmd,
            "board": a.board,
            "serial": serial,
            "evaluations": len(flat),
            "resume_at": done,
            "timeout_s": a.timeout,
            **worker_config(),
        }
    )
    signal.signal(signal.SIGALRM, _alarm)
    assert sh([os.path.join(ROOT, "tools", "host", "hw_guard.sh")]).returncode == 0, "hw_guard"
    assert health(a.board), "health check failed before the session"
    be = get_backend("timed-analog-measurement", mode=m, serials=[serial], clocked=False, health_check=False, workers=1)
    i = done
    try:
        while i < len(flat):
            bi = flat[i][0]
            batch = [n for b, n in flat[i:] if b == bi]  # the rest of this batch, sent as ONE evaluate call
            st = STIM[batch[0][1]]
            t0 = time.time()
            signal.alarm(a.timeout + 15 * (len(batch) - 1))
            try:
                evs = be.evaluate([G[n] for n, _ in batch], st)
                signal.alarm(0)
            except Hang:
                signal.alarm(0)
                hangs += 1
                log(
                    {
                        "event": "eval",
                        "batch": bi,
                        "names": [f"{n}@{v}" if a.cmd == "lengths" else n for n, v in batch],
                        "stim": batch[0][1],
                        "status": "HANG",
                        "seconds": round(time.time() - t0, 1),
                        "board_status": status(serial),
                    }
                )
                log({"event": "diag", **worker_diag(serial)})
                i += len(batch)  # the whole batch counts as sent (which one hung: worker log, see report)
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
                be = get_backend(
                    "timed-analog-measurement", mode=m, serials=[serial], clocked=False, health_check=False, workers=1
                )
                continue
            dt = round(time.time() - t0, 1)
            for (n, v), e in zip(batch, evs):
                if a.cmd == "lengths":
                    log({"event": "eval", "batch": bi, "names": [f"{n}@{v}"], "stim": v, "status": "ok", "seconds": dt})
                    continue
                sc = task.heldout_evaluation(st, e)
                log(
                    {
                        "event": "eval",
                        "batch": bi,
                        "names": [n],
                        "stim": v,
                        "status": "ok",
                        "seconds": dt,
                        "f_mean_hz": sc.metrics["f_mean_hz"],
                        "spread": sc.metrics["spread"],
                        "alive": sc.metrics["alive"],
                        "duty": sum(s["high_us"] for s in e.info["segments"][1:])
                        / sum(s["dur_us"] for s in e.info["segments"][1:]),
                    }
                )
            i += len(batch)
    finally:
        try:
            signal.alarm(30)
            be.close()
        except Exception:
            pass
        finally:
            signal.alarm(0)
    log({"event": "end", "hangs": hangs, "health_after": health(a.board)})


def report_by_length(ev):
    """diag1 raw-line log: uploads and hangs per ACTUAL length (incl. CRLF) of the result line just before. A hang =
    a `stall_ready` record while waiting for the ready line that followed that result."""
    serial = next((e["serial"] for e in ev if e.get("event") == "session"), None)
    p = os.path.join(RAWLOG, f"{serial}.log")
    if not serial or not os.path.exists(p):
        return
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
            elif k == "line" and x.startswith("pulses:") and "tone:" in x:
                prev = len(x) + 2
            elif k == "wait_ready" and prev is not None:
                res.setdefault(prev, [0, 0, set()])[0] += 1
                cur, prev = prev, None
            elif k == "stall_ready" and x.startswith("20s") and cur is not None:
                res[cur][1] += 1
                res[cur][2].add(x.split("partial=")[-1])
    if res:
        print("result-line length just before: next uploads / hangs  [L mod 128]  partial line at the stall")
        for L in sorted(res):
            n, h, part = res[L]
            print(f"  {L:5d}: {n:4d} / {h}  [{L % 128:3d}]  {' '.join(sorted(part))}")


def report(out):
    ev = [json.loads(x) for x in open(os.path.join(out, "events.jsonl"))]
    per = {}
    for e in ev:
        if e.get("event") == "eval":
            for n in e["names"]:
                d = per.setdefault(f"{n}/{e.get('stim', 'heldout')}", {"ok": 0, "hang_batches": 0})
                d["ok" if e["status"] == "ok" else "hang_batches"] += 1
    print("condition: ok / in a batch that hung")
    for n, d in sorted(per.items()):
        print(f"  {n:24s} {d['ok']:4d} / {d['hang_batches']}")
    # The hang shows on the upload AFTER the culprit (journal 27): count per preceding single-bitstream evaluation.
    # A worker restart re-flashes the board, so the evaluation after a hang has no predecessor.
    after, prev = {}, None
    for e in ev:
        if e.get("event") == "worker_restart" or e.get("event") == "session":
            prev = None
        if e.get("event") != "eval":
            continue
        if prev is not None:
            d = after.setdefault(prev, [0, 0])
            d[0] += 1
            d[1] += e["status"] == "HANG"
        prev = e["names"][-1] if e["status"] == "ok" else None
    print("evaluated just before: next uploads / hangs")
    for n, (k, h) in sorted(after.items()):
        print(f"  {n:24s} {k:4d} / {h}")
    for e in ev:
        if e.get("event") == "session":
            keys = ("cmd", "board", "evaluations", "resume_at", "image", "tone_firmware")
            print("  session", {k: e.get(k) for k in keys})
    report_by_length(ev)
    for e in ev:
        if (
            e.get("event") in ("worker_restart", "recovered_by_itself", "stop", "end", "health")
            or e.get("status") == "HANG"
        ):
            print(" ", {k: v for k, v in e.items() if k != "t"})


if __name__ == "__main__":
    sys.exit(main())
