#!/usr/bin/env python3
"""Board health check: is a pico2-ice board (FPGA + RP2350 + USB + iCEFARM worker) working normally?

Why it matters: every hardware step in this project ends with this check (docs/guide/operations.md), so a broken board,
a hung firmware or a bad worker image is caught before it corrupts an experiment. It loads ONE known-good circuit — a
16-stage ring oscillator whose output (FPGA pin 27) toggles at 1.5 MHz — into the board through iCEFARM's own
`pulsecount` state (iCEFARM's firmware counts rising edges on pin 27 for one second) and checks that the count is in
the expected band. It uses no bgm code path under test: the bitstream is a fixed file shipped with the tool.

  python tools/hardware_checks/health_check.py I                # board letter (lab/<lab>/boards.yaml) or serial
  python tools/hardware_checks/health_check.py I --repeats 3

Prints one line per evaluation and finally ``N/M evaluations passed their band`` (scripts grep for that line); exit code
0 if all passed. Every result is appended to runs/health_checks.jsonl. Replaces the legacy `pulse_run.py` check
(2026-12-12, WORKLOG item 4) with the same bitstream, prediction and band.
"""

import argparse
import atexit
import hashlib
import json
import logging
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BITSTREAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ring16.bin")
BITSTREAM_SHA256 = "25920a2eb387a547cda2d860faa634550aa36026fe9a8af83a836609d02bb2e2"
PREDICTED_HZ = 1_500_000.0  # ring16: 48 MHz FPGA clock / 32
SLACK_COUNTS = 67  # start-up edges and window rounding (as in the legacy check)
BAND = (-1e-3, 0.0)  # iCEFARM's window is 999-1000 ms: a correct circuit reads between -0.1 % and 0 %


def resolve(board: str) -> str:
    """Board letter -> serial via lab/<lab>/boards.yaml (a serial passes through). Why: configs and tools name boards by
    letter so that serials appear in one place only."""
    if len(board) <= 2:
        sys.path.insert(0, os.path.join(ROOT, "src"))
        from bgm.config.lab import resolve_serial

        return resolve_serial(board)
    return board


def check_bitstream():
    """Refuse to run if the shipped bitstream was altered (it is the reference every board is judged by)."""
    data = open(BITSTREAM, "rb").read()
    if len(data) != 104090 or hashlib.sha256(data).hexdigest() != BITSTREAM_SHA256:
        raise SystemExit(f"{BITSTREAM}: size or checksum differs from the known-good ring16 bitstream")


def reserve(client, serial: str, wait_s: float) -> None:
    """Reserve exactly this board, retrying while it is still busy (e.g. re-flashing after a previous reservation).
    Why: right after another tool releases a board, it is briefly unavailable; the check must wait, not fail."""
    deadline = time.time() + wait_s
    while True:
        got = client.reserveSpecific([serial])
        if got and list(got) == [serial]:
            return
        if time.time() > deadline:
            raise SystemExit(f"board {serial} could not be reserved within {wait_s:.0f} s")
        time.sleep(3)


def main():
    """Reserve the board, evaluate the ring oscillator --repeats times, print and record the results."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board", help="board letter (lab/<lab>/boards.yaml) or serial")
    ap.add_argument("--repeats", type=int, default=1, help="evaluations of the ring oscillator (default 1)")
    ap.add_argument("--wait", type=float, default=180, help="seconds to wait for the board to become available")
    ap.add_argument("--url", default="http://localhost:8080", help="iCEFARM control server")
    a = ap.parse_args()
    serial = resolve(a.board)
    check_bitstream()

    from icefarm.client.lib.pulsecount import PulseCountBaseClient

    logger = logging.getLogger("health_check")
    logger.setLevel(logging.WARNING)
    logger.addHandler(logging.StreamHandler(sys.stdout))
    client = PulseCountBaseClient(a.url, f"bgm-health-{os.getpid()}", logger)
    atexit.register(client.stop)  # always end the reservation
    reserve(client, serial, a.wait)

    start, rows = time.time(), []
    os.makedirs(os.path.join(ROOT, "runs"), exist_ok=True)
    with open(os.path.join(ROOT, "runs", "health_checks.jsonl"), "a") as log:
        for result in client.evaluateBitstreams([BITSTREAM] * a.repeats):
            try:
                measured = int(result.value)
            except (TypeError, ValueError):
                measured = None
            err = None if measured is None else (measured - PREDICTED_HZ) / PREDICTED_HZ
            lo, hi = BAND
            ok = (
                measured is not None
                and PREDICTED_HZ * (1 + lo) - SLACK_COUNTS <= measured <= PREDICTED_HZ * (1 + hi) + SLACK_COUNTS
            )
            rows.append(ok)
            log.write(json.dumps({"time": time.time(), "serial": result.serial, "test": "ring16", "measured": measured,
                                  "predicted": PREDICTED_HZ, "rel_error": err, "pass": ok}) + "\n")  # fmt: skip
            err_txt = "n/a" if err is None else f"{100 * err:+.4f}%"
            print(
                f"ring16         serial {result.serial}  measured {measured}  predicted {PREDICTED_HZ:,.2f}  "
                f"error {err_txt}  {'PASS' if ok else 'FAIL'}",
                flush=True,
            )
    print(f"{sum(rows)}/{len(rows)} evaluations passed their band ({time.time() - start:.1f} s)")
    return 0 if rows and all(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
