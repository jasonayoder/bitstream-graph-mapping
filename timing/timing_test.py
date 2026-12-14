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


def mode():
    """The standard fabric: twoin 8x8 with the pin gene."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")


def genomes(m, n, seed=20261214):
    """``n`` random genomes of mode ``m``."""
    rnd = random.Random(seed)
    return [[rnd.randint(0, 1) for _ in range(m.genome_length)] for _ in range(n)]


def pc_test(out, n=50):
    """Time the PC stages per genome: decode, compile, write the .bin, the safety check (S3 firmware interlock +
    S4 client verifier); and the template load, cold (built or read from cache) and warm."""
    from bgm.chip.interlock import verify_file
    from bgm.phenotype.pack import write_bin

    m = mode()
    t = time.perf_counter()
    tpl = m.template()
    t_tpl = time.perf_counter() - t
    t = time.perf_counter()
    m.template()
    t_tpl2 = time.perf_counter() - t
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
            ok = verify_file(p)
            r["verify_s"] = time.perf_counter() - t
            r["verified"] = bool(ok[0])
            rows.append(r)
    res = {"template_first_s": t_tpl, "template_again_s": t_tpl2, "genomes": rows}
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
                        paths = be._build(gs, td)  # compile + write + safety check (3 processes)
                        build_s = time.perf_counter() - p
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
    for k in ("decode_s", "compile_s", "write_bin_s", "verify_s"):
        lines.append(f"| {k[:-2]} | {1000 * med([g[k] for g in pc['genomes']]):.1f} |")
    lines.append(f"| template, first load | {1000 * pc['template_first_s']:.0f} |")
    lines.append(f"| template, again (cached in memory) | {1000 * pc['template_again_s']:.2f} |")
    summary = {
        "pc_ms": {
            k[:-2]: 1000 * med([g[k] for g in pc["genomes"]])
            for k in ("decode_s", "compile_s", "write_bin_s", "verify_s")
        }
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
        ("safety check", "#2A78D6"),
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
            pcm["verify"] / 1000,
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


def main() -> int:
    """Run the PC test, the board test or the report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("pc", "hw", "report"))
    ap.add_argument("out", nargs="?", help="data folder (default: timing/data/<date-time>)")
    ap.add_argument("--board", default="E", help="board letter for the board test")
    a = ap.parse_args()
    out = a.out or os.path.join(ROOT, "timing", "data", time.strftime("%Y-%m-%d_%H%M"))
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
