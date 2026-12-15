#!/usr/bin/env python3
"""Hardware trial of clocked-digital-stream version 4 — patch uploads and the RP2350-only BRAM loop (WORKLOG item 15).

    .venv312/bin/python timing/bram/patch_trial.py s8      --board E   # 1. interlock test on the DISARMED build
    .venv312/bin/python timing/bram/patch_trial.py measure --board E   # 2. timing on the armed build (M1 + M2)
    .venv312/bin/python timing/bram/patch_trial.py report  <data folder>

Why: today every evaluation sends the whole 104,090-byte bitstream (175 ms of USB). Firmware version 4 keeps a base
and accepts patches, and can change block-RAM contents and reprogram the FPGA on its own. This script answers how
fast that is, using the method of ``timing/timing_test.py`` (the iCEFARM worker's raw-line log on the host clock and
the firmware's own microsecond timers).

``s8`` (rule S8, docs/guide/safety-checks.md: a new firmware must refuse deliberately bad bitstreams before any
evolved bitstream is sent) reserves the board in the state ``clocked-digital-stream-patch-t0`` — the disarmed build,
which never drives the FPGA's input — and sends, one at a time: a full bitstream and a patch that each make pin 26 or
35 an output (the PC's safety checks are deliberately bypassed here, and only here), patches with a wrong base, a
wrong result and bad parameters, then a good base, a good patch and a short bench. Every bad one must be refused.

``measure`` uses the armed state ``clocked-digital-stream-patch``. Every bitstream it sends passed bgm's checks (S3
and the safety mask or S4); BRAM variants of the base get S3 + the full S4. Cases (digital stimulus: 4,096 cycles at
1 MHz): full uploads; fabric patches (random circuits); BRAM patches of 2, 512 and 15,360 bytes; and the bench (the
RP2350 alone) with 0, 2, 512 and 15,360 BRAM bytes changed per iteration, without and with the stream. Results go to
``timing/data/<date>_patch_board_<X>/``. The board gets the health check afterwards in both cases."""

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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAWLOG = os.path.join(ROOT, "runs", "icefarm_rawlog")
ARMED, DISARMED = "clocked-digital-stream-patch", "clocked-digital-stream-patch-t0"
SHORT = "S hz=1000000 n=16 bits=5555\n"  # 16 cycles: enough to complete an evaluation


def mode():
    """The standard fabric (twoin 8x8 with the pin gene), as in timing_test.py."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")


def digital_header(n_bits):
    """``n_bits`` alternating input bits at 1 MHz."""
    from bgm.backends.icefarm import stream_header

    return stream_header([i % 2 for i in range(n_bits)], 1_000_000)


def backend(board, state):
    """bgm's digital backend in patch mode, reserving ``board`` in ``state`` (the armed or the disarmed trial state)."""
    from bgm.backends.icefarm import ClockedDigitalStreamBackend

    be = ClockedDigitalStreamBackend(mode(), serials=[board], workers=3, health_check=False, upload="patch")
    be.state = state
    return be


def send(be, items, log, label):
    """Send ``items`` = [(file, header)] to the board as one batch; record send time and each result's arrival."""
    serial = be.serials[0]
    ext = be.client.extend([serial])
    if serial not in (ext or []):
        raise RuntimeError(f"extend failed: {ext!r}")
    evs = [be.client.make_eval(serial, p, h) for p, h in items]
    t_send, p0 = time.time(), time.perf_counter()
    res = {}
    for r in be.client.evaluateEvaluations(evs, result_timeout=300):
        res[r.evaluation.id] = (time.perf_counter() - p0, r.value)
    log.append(
        {
            "case": label,
            "batch": len(items),
            "t_send": t_send,
            "total_s": time.perf_counter() - p0,
            "evals": [{"id": e.id, "after_send_s": res[e.id][0], "result": res[e.id][1]} for e in evs if e.id in res],
        }
    )
    if len(res) != len(evs):
        raise RuntimeError(f"{label}: {len(evs) - len(res)} evaluation(s) without result")
    return [res[e.id][1] for e in evs]


def bram_variant(base: bytes, nbytes: int, rnd: random.Random) -> bytes:
    """The base with its first ``nbytes`` BRAM data bytes (in layout order) set to new random values, checksum fixed —
    the same change the firmware's bench makes."""
    from bgm.chip import bram

    out = bytearray(base)
    left = nbytes
    for s, n in bram.bram_runs():
        k = min(n, left)
        for i in range(s, s + k):
            out[i] = (base[i] + 1 + rnd.randrange(255)) & 0xFF  # always a different value
        left -= k
        if not left:
            break
    bram.fix_crc(out)
    return bytes(out)


def write(td, name, data):
    """Write ``data`` to ``td/name`` and return the path."""
    p = os.path.join(td, name)
    with open(p, "wb") as f:
        f.write(data)
    return p


def patch_item(td, name, base, new, header):
    """(patch file, header + P line) that turns ``base`` into ``new``."""
    from bgm.chip import bram

    p = bram.make_patch(base, new)
    return write(td, name + ".patch", p), header + bram.patch_line(base, new, p)


# ---------------------------------------------------------------- 1. the interlock test (disarmed build)
def s8_test(board, out):
    """Rule S8 on the disarmed build: every deliberately bad bitstream or patch must be refused; good ones accepted."""
    from bgm.chip import bram
    from bgm.chip.interlock import interlock_config

    be = backend(board, DISARMED)
    assert be.state.endswith("-t0"), "bad bitstreams only ever go to the disarmed build"
    base = be.base_bitstream()  # checked by S3 + S4
    rnd = random.Random(15)
    good_genome = mode().random_genome(rnd)
    log, checks = [], []
    with tempfile.TemporaryDirectory() as td:
        (good_path,) = be._build([good_genome], td)  # checked by S3 + mask/S4
        good = open(good_path, "rb").read()
        bads = {}
        for name, (byte, bit) in interlock_config()["bits"].items():
            b = bytearray(base)
            b[byte] |= 1 << bit
            bram.fix_crc(b)
            bads[name] = bytes(b)
        empty = write(td, "empty", b"")
        cases = [  # (label, (file, header), expected status, expected reason prefix)
            ("full: base (good)", (write(td, "base.bin", base), SHORT), "ok", None),
        ]
        for name, data in bads.items():
            item = (write(td, f"{name}.bin", data), SHORT)
            cases.append((f"full: {name} set", item, "rejected", f"interlock {name}"))
        cases.append(("full: base again (good)", (write(td, "base2.bin", base), SHORT), "ok", None))
        for name, data in bads.items():
            cases.append((f"patch: {name} set", patch_item(td, f"p_{name}", base, data, SHORT), "rejected",
                          f"interlock {name}"))  # fmt: skip
        pf, ph = patch_item(td, "p_good", base, good, SHORT)
        cases += [
            ("patch: wrong base CRC", (pf, ph.replace(f"base={bram.crc32(base):08x}", "base=00000000")), "rejected",
             "patch base"),
            ("patch: wrong result CRC", (pf, ph.replace(f"crc={bram.crc32(good):08x}", "crc=00000000")), "rejected",
             "patch crc"),
            ("patch: bad parameters", (pf, SHORT + "P n=3 base=00000000 crc=00000000\n"), "rejected",
             "patch params"),
            ("patch: good circuit", (pf, ph), "ok", None),
            ("bench: k=3, 512 BRAM bytes", (empty, SHORT + "R k=3 seed=1 bytes=512\n"), "ok", None),
            ("bench: bad parameters", (empty, "R k=0 seed=1 bytes=512\n"), "rejected", "bench params"),
        ]  # fmt: skip
        be.start()
        try:
            for label, item, want, why in cases:
                (v,) = send(be, [item], log, label)
                st = v.get("status") if isinstance(v, dict) else None
                reason = str(v.get("reason", "")) if isinstance(v, dict) else ""
                ok = st == want and (why is None or reason.startswith(why))
                if want == "ok":
                    ok = ok and v.get("armed") == 0 if "bench" not in label else ok and v.get("bench") == 1
                checks.append({"case": label, "expected": f"{want} {why or ''}".strip(), "got": v, "pass": ok})
                print(f"{'PASS' if ok else 'FAIL'}  {label:34s} -> {str(v)[:110]}", flush=True)
        finally:
            be.close()
    with open(os.path.join(out, "s8.json"), "w") as f:
        json.dump({"board": board, "serial": be.serials[0], "state": DISARMED, "checks": checks, "log": log}, f,
                  indent=1)  # fmt: skip
    return all(c["pass"] for c in checks)


# ---------------------------------------------------------------- 2. the timing (armed build)
def measure(board, out, n=16):
    """M1 (patch uploads) and M2 (the RP2350 alone) on the armed build; every bitstream verified on the PC first."""
    from bgm.chip.interlock import firmware_check, verify_file

    be = backend(board, ARMED)
    m = mode()
    rnd = random.Random(20261214)
    hdr = digital_header(4096)
    log = []
    with tempfile.TemporaryDirectory() as td:
        base = be.base_bitstream()
        bp = write(td, "base.bin", base)
        t = time.perf_counter()
        paths = be._build([m.random_genome(rnd) for _ in range(n)], td)
        build_s = time.perf_counter() - t
        circuits = [open(p, "rb").read() for p in paths]
        variants = {}
        for nb in (2, 512, 15360):  # BRAM variants of the base: S3 + full S4 (the mask does not cover BRAM yet)
            vs = []
            for i in range(6):
                data = bram_variant(base, nb, rnd)
                p = write(td, f"bram{nb}_{i}.bin", data)
                if not (firmware_check(data)[0] and verify_file(p)[0]):
                    raise RuntimeError(f"safety check refused BRAM variant {p}")
                vs.append(data)
            variants[nb] = vs
        empty = write(td, "empty", b"")
        be.start()
        try:
            send(be, [(paths[0], hdr)], log, "warm-up (full)")
            for p in paths[:5]:
                send(be, [(p, hdr)], log, "full, alone")
            send(be, [(p, hdr) for p in paths], log, f"full, batch of {n}")
            send(be, [(bp, hdr)], log, "base (full)")
            for i in range(5):
                send(be, [patch_item(td, f"s{i}", base, circuits[i], hdr)], log, "fabric patch, alone")
            send(be, [patch_item(td, f"b{i}", base, c, hdr) for i, c in enumerate(circuits)], log,
                 f"fabric patch, batch of {n}")  # fmt: skip
            for nb, vs in variants.items():
                send(be, [patch_item(td, f"r{nb}_{i}", base, v, hdr) for i, v in enumerate(vs)], log,
                     f"BRAM patch {nb} B, batch of 6")  # fmt: skip
            for nb in (0, 2, 512, 15360):
                send(be, [(empty, f"R k=100 seed=7 bytes={nb}\n")], log, f"bench {nb} B, no stream")
            for nb in (0, 512):
                send(be, [(empty, hdr + f"R k=100 seed=7 bytes={nb}\n")], log, f"bench {nb} B + stream 4,096 cycles")
        finally:
            be.close()
    with open(os.path.join(out, "trial.json"), "w") as f:
        json.dump({"board": board, "serial": be.serials[0], "state": ARMED, "build_s": build_s, "n": n,
                   "patch_bytes": be.counts.get("patch_bytes"), "log": log}, f, indent=1)  # fmt: skip


# ---------------------------------------------------------------- report
def rawlog_lines(serial, t_from, t_to):
    """Per evaluation id: the worker's events and every firmware line, with host times."""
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
            if not t_from <= t <= t_to:
                continue
            kind, text = parts[1], parts[2]
            if kind in ("wait_ready", "write_start", "write_end"):
                cur = text.split()[0]
                ev.setdefault(cur, {"lines": []})[kind] = t
            elif kind == "line" and cur:
                ev[cur]["lines"].append((t, text))
    return ev


def per_eval(raw):
    """Board-side stages of one evaluation, from its raw-log entry."""
    out = {}
    if "write_start" in raw and "write_end" in raw:
        out["usb_write_ms"] = (raw["write_end"] - raw["write_start"]) * 1000
    for t, text in raw["lines"]:
        if text.startswith("Received patch in") or text.startswith("Received bitstream in"):
            out["rp_receive_ms"] = int(text.split()[3]) / 1000
        elif text.startswith("Patch applied in"):
            out["patch_apply_ms"] = int(text.split()[3]) / 1000
        elif text.startswith("Base stored"):
            out["base_store_ms"] = int(text.split()[4]) / 1000
        elif text.startswith("FPGA Flash times"):
            nums = [int(x.split()[-1]) for x in text.split(":", 1)[1].split(",")[:5]]
            out["program_ms"] = sum(nums) / 1000
            out["t_flashed"] = t
        elif "pulses:" in text:
            out.setdefault("t_result", t)
    if "t_flashed" in out and "t_result" in out:
        out["measure_reply_ms"] = (out.pop("t_result") - out.pop("t_flashed")) * 1000
    if "write_start" in raw:
        res = [t for t, x in raw["lines"] if "pulses:" in x]
        if res:
            out["write_to_result_ms"] = (res[0] - raw["write_start"]) * 1000
    return out


def med(xs):
    """Median, or None for no data."""
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def report(out):
    """RESULTS.md from trial.json and the raw-line log."""
    d = json.load(open(os.path.join(out, "trial.json")))
    log = d["log"]
    raw = rawlog_lines(d["serial"], log[0]["t_send"] - 1, log[-1]["t_send"] + log[-1]["total_s"] + 5)
    rows, bench = [], []
    for b in log:
        if b["case"].startswith("bench"):
            v = b["evals"][0]["result"]
            bench.append((b["case"], v))
            continue
        ev = [per_eval(raw[e["id"]]) for e in b["evals"] if e["id"] in raw]
        n = b["batch"]
        rows.append({
            "case": b["case"], "batch": n, "s_per_circuit": b["total_s"] / n,
            **{k: med([e.get(k) for e in ev]) for k in ("usb_write_ms", "rp_receive_ms", "patch_apply_ms",
                                                         "program_ms", "measure_reply_ms", "write_to_result_ms")},
        })  # fmt: skip
    agg = {}
    for r in rows:
        key = (r["case"], r["batch"])
        agg.setdefault(key, []).append(r)

    def f(x, nd=1):
        return "—" if x is None else f"{x:,.{nd}f}"

    lines = [
        f"# Patch uploads and the RP2350-only loop — board {d['board']} (clocked-digital-stream v4)",
        "",
        "Medians. Digital stimulus: 4,096 cycles at 1 MHz (measure + reply ≈ 6 ms). *USB write* = the worker writing"
        " the file (host clock); *receive*, *apply*, *program* = the firmware's own timers; *per circuit* = send → last"
        " result divided by the batch size.",
        "",
        "| Case | Batch | Per circuit (s) | USB write (ms) | RP receive (ms) | Patch apply (ms) | FPGA program (ms)"
        " | Measure + reply (ms) | Write → result (ms) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for (case, n), rs in agg.items():
        if case.startswith("warm-up") or case.startswith("base"):
            continue
        g = {k: med([r[k] for r in rs]) for k in rs[0] if k not in ("case", "batch")}
        lines.append(
            f"| {case} | {n} | {f(g['s_per_circuit'], 3)} | {f(g['usb_write_ms'])} | {f(g['rp_receive_ms'])} | "
            f"{f(g['patch_apply_ms'])} | {f(g['program_ms'])} | {f(g['measure_reply_ms'])} | "
            f"{f(g['write_to_result_ms'])} |"
        )
    lines += [
        "",
        "**The RP2350 alone (bench, 100 iterations each; firmware timers, medians in µs):**",
        "",
        "| Case | Change BRAM | Checksum | Interlock | Load (init … close + CDONE) | Load min–max | Stream |"
        " One iteration | Total (100) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for case, v in bench:
        if not isinstance(v, dict) or v.get("status") != "ok":
            lines.append(f"| {case} | failed: {str(v)[:80]} |||||||")
            continue
        lines.append(
            f"| {case} | {v['gen_us']:,} | {v['crc_us']:,} | {v['il_us']:,} | {v['load_us']:,} | "
            f"{v['load_min_us']:,}–{v['load_max_us']:,} | {v['stream_us']:,} | {v['iter_us']:,} | "
            f"{v['total_ms']:,} ms |"
        )
    lines += ["", f"PC: building {d['n']} circuits took {d['build_s']:.1f} s (compile, write, safety checks).", ""]
    with open(os.path.join(out, "RESULTS.md"), "w") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))


def health(board, out):
    """The board health check after the hardware step (rule: after every hardware step)."""
    from bgm.config.lab import resolve_serial

    hc = subprocess.run([os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"),
                         resolve_serial(board)], capture_output=True, text=True, cwd=ROOT)  # fmt: skip
    ok = "1/1 evaluations passed" in hc.stdout
    with open(os.path.join(out, "health.txt"), "a") as f:
        f.write(hc.stdout[-2000:])
    print(f"health check board {board}: {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def main() -> int:
    """Run the interlock test, the measurement or the report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("s8", "measure", "report"))
    ap.add_argument("out", nargs="?")
    ap.add_argument("--board", default="E")
    a = ap.parse_args()
    if a.what == "report":
        report(a.out)
        return 0
    out = a.out or os.path.join(ROOT, "timing", "data", f"{time.strftime('%Y-%m-%d')}_patch_board_{a.board}")
    os.makedirs(out, exist_ok=True)
    try:
        if a.what == "s8":
            ok = s8_test(a.board, out)
            print("S8 interlock test:", "PASS" if ok else "FAIL", flush=True)
        else:
            measure(a.board, out)
            ok = True
    finally:
        hok = health(a.board, out)
    if a.what == "measure":
        report(out)
    return 0 if ok and hok else 1


if __name__ == "__main__":
    sys.exit(main())
