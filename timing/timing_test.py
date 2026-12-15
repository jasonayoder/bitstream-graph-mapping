#!/usr/bin/env python3
"""Empirical timing of one hardware evaluation, stage by stage (one-off test, WORKLOG item 14).

    .venv312/bin/python timing/timing_test.py pc                       # PC stages only, no hardware
    .venv312/bin/python timing/timing_test.py hw --board E             # + the board test (needs iCEFARM)
    .venv312/bin/python timing/timing_test.py report timing/data/<run> # tables + figure from recorded data

Why: to know the lower bound on how long an evaluation takes, and where the time goes, separately for compiling,
uploading and the board interaction, for digital (clocked-digital-stream) and analog (timed-analog-measurement)
evaluations — before deciding whether to move the evaluation loop onto the RP2350 (e.g. BRAM changes without the PC).

Three clocks, all recorded:
- PC (``time.perf_counter`` for stage durations, ``time.time`` to line up with the worker's log);
- the iCEFARM worker's raw-line log (``runs/icefarm_rawlog/<serial>.log``, host clock): when the worker started and
  finished writing each bitstream to the board and when each line of the firmware arrived;
- the RP2350's own clock, printed by the firmware: the bitstream's USB receive time and the five FPGA programming
  steps (init, start, CRAM open, write, close) in microseconds.

The PC test compiles and checks random genomes of the standard fabric (twoin 8x8, pin gene). The board test sends
such genomes in batches of 1, 8 and 32, with a minimal and a typical measurement per firmware, through bgm's own
iCEFARM backend (every bitstream passes the safety checks), and records when each result arrives. Nothing is
evolved; results are not scored. The board gets the health check afterwards."""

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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWLOG = os.path.join(ROOT, "runs", "icefarm_rawlog")
SAMPLE = 100  # the backends' default: the first and every 100th bitstream inside the mask still get the full check


def mode():
    """The standard fabric: twoin 8x8 with the pin gene."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")


def genomes(m, n, seed=20261214):
    """``n`` random genomes of mode ``m``."""
    rnd = random.Random(seed)
    return [[rnd.randint(0, 1) for _ in range(m.genome_length)] for _ in range(n)]


def pc_test(out, n=50):
    """Time the PC stages per genome: decode, compile, write the .bin, and the safety checks separately: the firmware
    interlock S3, the fast safety-mask check (WORKLOG item 16) and, for reference, the full client verifier S4
    (which runs only on samples and on bitstreams outside the mask); and the template load, cold and warm."""
    from bgm.chip.interlock import client_check, firmware_check
    from bgm.chip.safety_mask import load
    from bgm.phenotype.pack import write_bin

    m = mode()
    t = time.perf_counter()
    tpl = m.template()
    t_tpl = time.perf_counter() - t
    t = time.perf_counter()
    m.template()
    t_tpl2 = time.perf_counter() - t
    sm = load(m, True)
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for i, g in enumerate(genomes(m, n)):
            r = {}
            t = time.perf_counter()
            m.decode(g)
            r["decode_s"] = time.perf_counter() - t
            t = time.perf_counter()
            ic, _ = m.compile(tpl, g, clocked=True)
            r["compile_s"] = time.perf_counter() - t
            t = time.perf_counter()
            p = write_bin(ic, os.path.join(td, f"c{i:03d}"))
            r["write_bin_s"] = time.perf_counter() - t
            r["bin_bytes"] = os.path.getsize(p)
            t = time.perf_counter()
            data = open(p, "rb").read()
            ok3 = firmware_check(data)[0]
            r["s3_s"] = time.perf_counter() - t
            if sm is not None:
                t = time.perf_counter()
                r["mask_ok"] = bool(sm.check(data))
                r["mask_s"] = time.perf_counter() - t
            t = time.perf_counter()
            ok4 = client_check(p)[0]
            r["s4_s"] = time.perf_counter() - t
            r["verify_s"] = r["s3_s"] + r["s4_s"]  # the full check, as before the fast check
            r["verified"] = bool(ok3 and ok4)
            rows.append(r)
    res = {"template_first_s": t_tpl, "template_again_s": t_tpl2, "mask": sm is not None, "genomes": rows}
    with open(os.path.join(out, "pc.json"), "w") as f:
        json.dump(res, f, indent=1)
    return res


# measurement settings per firmware: (name, header factory); minimal and typical
def digital_header(n_bits):
    """A clocked-digital-stream header: ``n_bits`` input bits at 1 MHz (alternating 0/1)."""
    from bgm.backends.icefarm import stream_header

    return stream_header([i % 2 for i in range(n_bits)], 1_000_000)


def analog_header(lead_us, window_us, windows):
    """A timed-analog-measurement header (edge counting, no tone): a lead segment and ``windows`` windows."""
    from bgm.tasks.pulsecount import PulseCountStimulus

    return PulseCountStimulus(lead_us=lead_us, window_us=window_us, windows=windows).header(clocked=False)


PLAN = {  # firmware -> [(label, header args, measuring time in s, [(batch size, number of batches)])]
    "clocked-digital-stream": [
        ("digital 16 cycles", ("d", 16), 16e-6, [(1, 10), (8, 3), (32, 2)]),
        ("digital 4096 cycles", ("d", 4096), 4096e-6, [(1, 10), (8, 3), (32, 2)]),
    ],
    "timed-analog-measurement": [
        ("analog 2 ms", ("a", 1000, 1000, 1), 2e-3, [(1, 10), (8, 3), (32, 2)]),
        ("analog 1.1 s", ("a", 100_000, 200_000, 5), 1.1, [(1, 5), (8, 2), (32, 1)]),
    ],
}


def board_test(out, board, seed=20261214):
    """Send batches through bgm's iCEFARM backend and record PC timestamps of every stage and result arrival."""
    from bgm.backends.icefarm import ClockedDigitalStreamBackend, TimedAnalogMeasurementBackend

    m = mode()
    rnd = random.Random(seed)
    log = []
    for state, cases in PLAN.items():
        cls = ClockedDigitalStreamBackend if state == "clocked-digital-stream" else TimedAnalogMeasurementBackend
        clocked = state == "clocked-digital-stream"
        be = cls(m, serials=[board], clocked=clocked, workers=3, health_check=False)
        t0 = time.time()
        p0 = time.perf_counter()
        be.start()  # reservation; the worker flashes the state's firmware if the board was in another state
        log.append({"state": state, "event": "reserve", "t": t0, "dur_s": time.perf_counter() - p0})
        serial = be.serials[0]
        for label, hargs, meas_s, batches in cases:
            header = digital_header(hargs[1]) if hargs[0] == "d" else analog_header(*hargs[1:])
            for bsize, nb in batches:
                for _b in range(nb):
                    gs = [[rnd.randint(0, 1) for _ in range(m.genome_length)] for _ in range(bsize)]
                    with tempfile.TemporaryDirectory(dir=be.workdir) as td:
                        p = time.perf_counter()
                        c0 = (be.counts["safety_fast"], be.counts["safety_full"])
                        paths = be._build(gs, td)  # compile + write + safety check (mask, or full S4 in 3 processes)
                        build_s = time.perf_counter() - p
                        checks = {"fast": be.counts["safety_fast"] - c0[0], "full": be.counts["safety_full"] - c0[1]}
                        p = time.perf_counter()
                        ext = be.client.extend([serial])
                        extend_s = time.perf_counter() - p
                        if serial not in (ext or []):
                            raise RuntimeError(f"extend failed: {ext!r}")
                        evs = [be.client.make_eval(serial, q, header) for q in paths]
                        t_send = time.time()
                        p_send = time.perf_counter()
                        arrivals = []
                        for r in be.client.evaluateEvaluations(evs, result_timeout=be.result_timeout):
                            arrivals.append(
                                {
                                    "id": r.evaluation.id,
                                    "t": time.time(),
                                    "after_send_s": time.perf_counter() - p_send,
                                    "ok": isinstance(r.value, dict) and r.value.get("status") == "ok",
                                }
                            )
                        log.append(
                            {
                                "state": state,
                                "event": "batch",
                                "case": label,
                                "measure_s": meas_s,
                                "batch": bsize,
                                "build_s": build_s,
                                "checks": checks,
                                "extend_s": extend_s,
                                "t_send": t_send,
                                "total_s": time.perf_counter() - p_send,
                                "ids": [e.id for e in evs],
                                "arrivals": arrivals,
                            }
                        )
                    print(
                        f"{label:22s} batch {bsize:2d}: build {build_s:.2f} s, send→last result "
                        f"{log[-1]['total_s']:.2f} s",
                        flush=True,
                    )
        be.close()
    with open(os.path.join(out, "board.json"), "w") as f:
        json.dump({"board": board, "serial": serial, "log": log}, f, indent=1)
    return log


def parse_rawlog(serial, t_from, t_to):
    """Per evaluation id, from the worker's raw-line log: wait_ready, write_start, write_end (host clock), the
    firmware's USB receive time and FPGA programming times (RP2350 clock), and when the result line arrived."""
    ev, cur = {}, None
    with open(os.path.join(RAWLOG, f"{serial}.log"), errors="replace") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t", 2)
            if len(parts) < 3:
                continue
            try:
                t = float(parts[0])
            except ValueError:
                continue
            if t < t_from or t > t_to:
                continue
            kind, text = parts[1], parts[2]
            if kind in ("wait_ready", "write_start", "write_end"):
                cur = text.split()[0]
                ev.setdefault(cur, {})[kind] = t
            elif kind == "line" and cur:
                e = ev[cur]
                if text.startswith("Received bitstream in"):
                    e["rp_receive_us"] = int(text.split()[3])
                    e["t_received"] = t
                elif text.startswith("FPGA Flash times"):
                    nums = [int(x.split()[-1]) for x in text.split(":", 1)[1].split(",")[:5]]
                    e["rp_flash_us"] = dict(zip(("init", "start", "open", "write", "close"), nums))
                    e["t_flashed"] = t
                elif text.startswith("pulses:") or text.startswith(", pulses:"):
                    e.setdefault("t_result_line", t)
    return ev


def report(out):
    """Tables (median per stage) and a timeline figure from recorded data in ``out``."""
    pc = json.load(open(os.path.join(out, "pc.json")))
    med = lambda xs: statistics.median(xs) if xs else float("nan")  # noqa: E731
    lines = [
        "# Timing results",
        "",
        f"## PC stages (per genome, median of {len(pc['genomes'])})",
        "",
        "| Stage | Median (ms) |",
        "|---|---|",
    ]
    keys = [
        k
        for k in ("decode_s", "compile_s", "write_bin_s", "s3_s", "mask_s", "s4_s", "verify_s")
        if k in pc["genomes"][0]
    ]
    label = {
        "s3_s": "S3 firmware interlock",
        "mask_s": "fast check (safety mask)",
        "s4_s": "S4 full decode (samples only)",
        "verify_s": "full check S3 + S4 (before the fast check)",
    }
    for k in keys:
        lines.append(f"| {label.get(k, k[:-2])} | {1000 * med([g[k] for g in pc['genomes']]):.2f} |")
    lines.append(f"| template, first load | {1000 * pc['template_first_s']:.0f} |")
    lines.append(f"| template, again (cached in memory) | {1000 * pc['template_again_s']:.2f} |")
    summary = {
        "pc_ms": {k[:-2]: 1000 * med([g[k] for g in pc["genomes"]]) for k in keys},
        "mask": pc.get("mask", False),
    }
    bpath = os.path.join(out, "board.json")
    if os.path.exists(bpath):
        bd = json.load(open(bpath))
        log = bd["log"]
        t_from = min(x["t"] if "t" in x else x["t_send"] for x in log) - 5
        t_to = max(a["t"] for x in log if x["event"] == "batch" for a in x["arrivals"]) + 5
        raw = parse_rawlog(bd["serial"], t_from, t_to)
        rows, per_case = [], {}
        for x in log:
            if x["event"] != "batch":
                continue
            arr = {a["id"]: a for a in x["arrivals"]}
            for i in x["ids"]:
                r = raw.get(i, {})
                if "write_start" not in r or "t_result_line" not in r or i not in arr:
                    continue
                fl = r.get("rp_flash_us", {})
                rec = {
                    "case": x["case"],
                    "batch": x["batch"],
                    "send_to_board_s": r["wait_ready"] - x["t_send"] if "wait_ready" in r else None,
                    "usb_write_s": r["write_end"] - r["write_start"],
                    "rp_receive_s": r.get("rp_receive_us", 0) / 1e6,
                    "rp_program_s": sum(fl.values()) / 1e6 if fl else None,
                    "program_to_result_s": r["t_result_line"] - r.get("t_flashed", r["write_end"]),
                    "board_total_s": r["t_result_line"] - r["write_start"],
                    "result_to_pc_s": arr[i]["t"] - r["t_result_line"],
                    "pc_send_to_result_s": arr[i]["after_send_s"],
                }
                rows.append(rec)
                per_case.setdefault((x["case"], x["batch"]), []).append(rec)
            per_case.setdefault((x["case"], x["batch"], "batch"), []).append(
                {"build_s": x["build_s"], "extend_s": x["extend_s"], "total_s": x["total_s"]}
            )
        keys = ["usb_write_s", "rp_receive_s", "rp_program_s", "program_to_result_s", "board_total_s", "result_to_pc_s"]
        lines += [
            "",
            f"## On the board (board {bd['board']}; medians per evaluation, seconds)",
            "",
            "| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result "
            "| board total | result → PC | build per batch | send → last result | per evaluation |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        summary["board"] = {}
        for (case, b), recs in sorted((k, v) for k, v in per_case.items() if len(k) == 2):
            bt = per_case[(case, b, "batch")]
            vals = [med([r[k] for r in recs if r[k] is not None]) for k in keys]
            tot = med([q["total_s"] for q in bt])
            lines.append(
                f"| {case} | {b} | {len(recs)} | "
                + " | ".join(f"{v:.3f}" for v in vals)
                + f" | {med([q['build_s'] for q in bt]):.2f} | {tot:.2f} | {tot / b:.3f} |"
            )
            summary["board"][f"{case} | batch {b}"] = dict(zip(keys, vals)) | {
                "build_per_batch_s": med([q["build_s"] for q in bt]),
                "send_to_last_result_s": tot,
                "per_evaluation_s": tot / b,
                "n": len(recs),
            }
        reserves = [x for x in log if x["event"] == "reserve"]
        lines += [
            "",
            "Reservation (incl. firmware flash if the board changed state): "
            + ", ".join(f"{x['state']} {x['dur_s']:.1f} s" for x in reserves),
        ]
        summary["reserve_s"] = {x["state"]: x["dur_s"] for x in reserves}
        with open(os.path.join(out, "evaluations.json"), "w") as f:
            json.dump(rows, f, indent=1)
        timeline(per_case, summary, os.path.join(out, "timeline.png"))
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    with open(os.path.join(out, "RESULTS.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def timeline(per_case, summary, path):
    """One bar per case (batch 1): the median stages of one evaluation laid end to end, on a log time axis."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pcm = summary["pc_ms"]
    stages = [
        ("compile + write", "#9CC1EE"),
        ("safety check" if not summary.get("mask") else "safety check (S3 + mask + 1 % full)", "#2A78D6"),
        ("PC → board (iCEFARM)", "#C9C6BE"),
        ("USB transfer", "#F2B48F"),
        ("FPGA programming", "#EB6834"),
        ("measure + reply", "#1B9E77"),
        ("result → PC", "#8C97AA"),
    ]
    cases = sorted({k[0] for k in per_case if len(k) == 2})
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 2.4 + 1.8 * len(cases)), dpi=150)
    for yi, case in enumerate(cases):  # panel 2: the board side only, in ms, linear (batch of 1)
        recs = per_case.get((case, 1), [])
        if not recs:
            continue
        m = lambda k, recs=recs: statistics.median([r[k] for r in recs if r.get(k) is not None])  # noqa: E731
        x = 0.0
        for (_name, color), d in zip(stages[3:6], [m("usb_write_s"), m("rp_program_s"), m("program_to_result_s")]):
            ax2.barh(yi, 1000 * d, left=x, color=color, edgecolor="white")
            if d > 0.015:
                ax2.text(x + 500 * d, yi, f"{1000 * d:.0f}", ha="center", va="center", fontsize=8)
            x += 1000 * d
        ax2.text(x + 8, yi, f"{x:.0f} ms", va="center", fontsize=8)
    ax2.set_yticks(range(len(cases)), cases, fontsize=9)
    ax2.set_xlabel(
        "milliseconds on the board: USB transfer, FPGA programming, measure + reply (RP2350 / worker log)", fontsize=9
    )
    ax2.set_title("The board side alone", fontsize=10, loc="left")
    for sp in ("top", "right"):
        ax2.spines[sp].set_visible(False)
    for yi, case in enumerate(cases):
        recs = per_case.get((case, 1), [])
        if not recs:
            continue
        m = lambda k, recs=recs: statistics.median([r[k] for r in recs if r.get(k) is not None])  # noqa: E731
        usb = m("usb_write_s")
        prog = m("rp_program_s")
        durs = [
            (pcm["compile"] + pcm["write_bin"]) / 1000,
            (pcm["s3"] + pcm["mask"] + pcm["s4"] / SAMPLE) / 1000 if summary.get("mask") else pcm["verify"] / 1000,
            max(0.0, m("send_to_board_s") or 0.0),
            usb,
            prog,
            m("program_to_result_s"),
            m("result_to_pc_s"),
        ]
        x = 0.0
        for (name, color), d in zip(stages, durs):
            ax.barh(yi, d, left=x, color=color, edgecolor="white", label=name if yi == 0 else None)
            x += d
        ax.text(x * 1.02, yi, f"{x:.2f} s", va="center", fontsize=8)
    ax.set_yticks(range(len(cases)), cases, fontsize=9)
    ax.set_xlabel("seconds from the start of compiling (one evaluation sent alone, medians)", fontsize=9)
    ax.legend(ncol=4, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.28))
    ax.set_title("Where the time of one hardware evaluation goes (batch of 1)", fontsize=10, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)


SMALL_PLAN = {  # the per-board repeat: fewer batches, the same four measurements
    "clocked-digital-stream": [
        ("digital 16 cycles", ("d", 16), 16e-6, [(1, 5), (32, 1)]),
        ("digital 4096 cycles", ("d", 4096), 4096e-6, [(1, 5), (32, 1)]),
    ],
    "timed-analog-measurement": [
        ("analog 2 ms", ("a", 1000, 1000, 1), 2e-3, [(1, 5), (32, 1)]),
        ("analog 1.1 s", ("a", 100_000, 200_000, 5), 1.1, [(1, 3), (8, 1)]),
    ],
}


def prebuild(workdir, n=32, seed=20261214):
    """Compile and safety-check ``n`` random genomes once (both clocked and clockless variants), so the per-board
    runs measure only the board side. Returns {clocked: [paths]}."""
    from bgm.chip.interlock import verify_file
    from bgm.phenotype.pack import write_bin

    m = mode()
    tpl = m.template()
    out = {}
    for clocked in (True, False):
        paths = []
        for i, g in enumerate(genomes(m, n, seed)):
            ic, _ = m.compile(tpl, g, clocked=clocked)
            p = write_bin(ic, os.path.join(workdir, f"{'c' if clocked else 'u'}{i:03d}"))
            ok = verify_file(p)
            if not ok[0]:
                raise RuntimeError(f"safety check refused {p}: {ok[1]}")
            paths.append(p)
        out[clocked] = paths
    return out


def send_batches(be, serials, header, paths, log, base):
    """Send ``paths`` round robin over ``serials`` as one batch; record send time and every result's arrival."""
    for s in serials:
        ext = be.client.extend([s])
        if s not in (ext or []):
            raise RuntimeError(f"extend failed for {s}: {ext!r}")
    evs = [be.client.make_eval(serials[i % len(serials)], q, header) for i, q in enumerate(paths)]
    t_send, p_send = time.time(), time.perf_counter()
    arrivals = []
    for r in be.client.evaluateEvaluations(evs, result_timeout=be.result_timeout):
        arrivals.append(
            {
                "id": r.evaluation.id,
                "serial": r.serial,
                "t": time.time(),
                "after_send_s": time.perf_counter() - p_send,
                "ok": isinstance(r.value, dict) and r.value.get("status") == "ok",
            }
        )
    log.append(
        base
        | {
            "event": "batch",
            "build_s": 0.0,
            "extend_s": 0.0,
            "t_send": t_send,
            "total_s": time.perf_counter() - p_send,
            "ids": [e.id for e in evs],
            "arrivals": arrivals,
        }
    )


def boards_test(root, boards, parallel_boards, tag):
    """Per-board repeats (``boards``, one after another, SMALL_PLAN) and one run with ``parallel_boards`` all at once
    (32 circuits per board per case), reusing one prebuilt set of verified bitstreams."""
    import shutil

    from bgm.backends.icefarm import ClockedDigitalStreamBackend, TimedAnalogMeasurementBackend

    m = mode()
    wd = tempfile.mkdtemp(prefix="timing_")
    pre = prebuild(wd)
    pc_src = os.path.join(root, "timing", "data", "2026-12-14_board_E", "pc.json")
    for state, cases in SMALL_PLAN.items():
        cls = ClockedDigitalStreamBackend if state == "clocked-digital-stream" else TimedAnalogMeasurementBackend
        clocked = state == "clocked-digital-stream"
        for b in boards:  # one board at a time
            out = os.path.join(root, "timing", "data", f"{tag}_board_{b}")
            os.makedirs(out, exist_ok=True)
            shutil.copy(pc_src, os.path.join(out, "pc.json"))
            path = os.path.join(out, "board.json")
            prev = json.load(open(path)) if os.path.exists(path) else {"board": b, "log": []}
            be = cls(m, serials=[b], clocked=clocked, workers=1, health_check=False)
            p0, t0 = time.perf_counter(), time.time()
            be.start()
            prev["serial"] = be.serials[0]
            prev["log"].append({"state": state, "event": "reserve", "t": t0, "dur_s": time.perf_counter() - p0})
            for label, hargs, meas_s, batches in cases:
                header = digital_header(hargs[1]) if hargs[0] == "d" else analog_header(*hargs[1:])
                for bsize, nb in batches:
                    for _ in range(nb):
                        send_batches(
                            be,
                            be.serials,
                            header,
                            pre[clocked][:bsize],
                            prev["log"],
                            {"state": state, "case": label, "measure_s": meas_s, "batch": bsize},
                        )
                        print(f"board {b} {label:20s} batch {bsize:2d}: {prev['log'][-1]['total_s']:.2f} s", flush=True)
            be.close()
            json.dump(prev, open(path, "w"), indent=1)
        if parallel_boards:  # all boards at once: 32 circuits per board
            out = os.path.join(root, "timing", "data", f"{tag}_parallel")
            os.makedirs(out, exist_ok=True)
            path = os.path.join(out, "board.json")
            prev = json.load(open(path)) if os.path.exists(path) else {"boards": parallel_boards, "log": []}
            be = cls(m, serials=list(parallel_boards), clocked=clocked, workers=1, health_check=False)
            p0, t0 = time.time(), time.perf_counter()
            be.start()
            prev["serials"] = be.serials
            prev["log"].append({"state": state, "event": "reserve", "t": p0, "dur_s": time.perf_counter() - t0})
            for label, hargs, meas_s, _ in cases:
                if meas_s > 1:  # the long analog case: 8 per board
                    paths = pre[clocked][:8] * len(be.serials)
                else:
                    paths = pre[clocked] * len(be.serials)
                header = digital_header(hargs[1]) if hargs[0] == "d" else analog_header(*hargs[1:])
                send_batches(
                    be,
                    be.serials,
                    header,
                    paths,
                    prev["log"],
                    {"state": state, "case": label, "measure_s": meas_s, "batch": len(paths)},
                )
                x = prev["log"][-1]
                print(
                    f"parallel {label:20s} {len(paths)} on {len(be.serials)} boards: {x['total_s']:.2f} s "
                    f"({x['total_s'] / len(paths):.3f} s per circuit)",
                    flush=True,
                )
            be.close()
            json.dump(prev, open(path, "w"), indent=1)
    shutil.rmtree(wd, ignore_errors=True)


def parallel_report(out):
    """Throughput with all boards at once, and the board stages per board, from ``out``/board.json + raw logs."""
    bd = json.load(open(os.path.join(out, "board.json")))
    lines = [
        "# All boards at once",
        "",
        "| Case | Circuits | Boards | Send → last result (s) | Per circuit (s) "
        "| USB transfer, median (ms) | USB transfer, max (ms) |",
        "|---|---|---|---|---|---|---|",
    ]
    summary = {}
    for x in bd["log"]:
        if x["event"] != "batch":
            continue
        usb = []
        t_from, t_to = x["t_send"] - 5, max(a["t"] for a in x["arrivals"]) + 5
        for s in bd["serials"]:
            raw = parse_rawlog(s, t_from, t_to)
            usb += [
                1000 * (r["write_end"] - r["write_start"])
                for i, r in raw.items()
                if i in set(x["ids"]) and "write_end" in r and "write_start" in r
            ]
        n = len(x["ids"])
        lines.append(
            f"| {x['case']} | {n} | {len(bd['serials'])} | {x['total_s']:.1f} | {x['total_s'] / n:.3f} | "
            f"{statistics.median(usb):.0f} | {max(usb):.0f} |"
        )
        summary[x["case"]] = {
            "circuits": n,
            "total_s": x["total_s"],
            "per_circuit_s": x["total_s"] / n,
            "usb_median_ms": statistics.median(usb),
            "usb_max_ms": max(usb),
        }
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
    open(os.path.join(out, "RESULTS.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> int:
    """Run the PC test, the board test or the report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("pc", "hw", "report", "boards", "parallel-report"))
    ap.add_argument("out", nargs="?", help="data folder (default: timing/data/<date-time>)")
    ap.add_argument("--board", default="E", help="board letter for the board test")
    ap.add_argument("--boards", default="A,B,C,D,F,G,H,I", help="'boards': the boards to repeat the test on")
    ap.add_argument("--parallel", default="A,B,C,D,E,F,G,H,I", help="'boards': the boards to run all at once")
    ap.add_argument("--tag", default=time.strftime("%Y-%m-%d"), help="'boards': prefix of the data folders")
    a = ap.parse_args()
    out = a.out or os.path.join(ROOT, "timing", "data", time.strftime("%Y-%m-%d_%H%M"))
    if a.what == "parallel-report":
        parallel_report(a.out)
        return 0
    if a.what == "boards":
        bl, pl = [b for b in a.boards.split(",") if b], [b for b in a.parallel.split(",") if b]
        try:
            boards_test(ROOT, bl, pl, a.tag)
        finally:
            for b in sorted(set(bl) | set(pl)):
                hc = subprocess.run(
                    [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), resolve(b)],
                    capture_output=True,
                    text=True,
                    cwd=ROOT,
                )
                print(
                    f"health check board {b}: {'PASS' if '1/1 evaluations passed' in hc.stdout else 'FAIL'}", flush=True
                )
        for b in bl:
            report(os.path.join(ROOT, "timing", "data", f"{a.tag}_board_{b}"))
        if pl:
            parallel_report(os.path.join(ROOT, "timing", "data", f"{a.tag}_parallel"))
        return 0
    os.makedirs(out, exist_ok=True)
    if a.what in ("pc", "hw"):
        pc_test(out)
        print(f"PC test written to {out}/pc.json", flush=True)
    if a.what == "hw":
        try:
            board_test(out, a.board)
        finally:
            hc = subprocess.run(
                [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), resolve(a.board)],
                capture_output=True,
                text=True,
                cwd=ROOT,
            )
            ok = "1/1 evaluations passed" in hc.stdout
            print(f"health check board {a.board}: {'PASS' if ok else 'FAIL'}", flush=True)
            with open(os.path.join(out, "health.txt"), "w") as f:
                f.write(hc.stdout[-2000:])
    report(out)
    return 0


def resolve(board):
    """Board letter -> serial (lab/<lab>/boards.yaml)."""
    from bgm.config.lab import resolve_serial

    return resolve_serial(board)


if __name__ == "__main__":
    sys.exit(main())
