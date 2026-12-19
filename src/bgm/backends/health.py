"""Board health check: is a pico2-ice board (FPGA + RP2350 + USB + iCEFARM worker) working normally?

Why it matters: every hardware step in this project ends with this check (docs/guide/operations.md), so a broken board,
a hung firmware or a bad worker image is caught before it corrupts an experiment. It loads ONE known-good circuit — a
16-stage ring oscillator whose output (FPGA pin 27) toggles at 1.5 MHz — into the board through iCEFARM's own
`pulsecount` state (iCEFARM's firmware counts rising edges on pin 27 for one second) and checks that the count is in
the expected band. It uses no bgm code path under test: the bitstream is a fixed file shipped with bgm
(``bgm/data/ring16.bin``, checksum pinned).

    python -m bgm.backends.health I [--repeats 3] [--log runs/health_checks.jsonl]
    python -m bgm.backends.health I --url http://yatima.csse.rose-hulman.edu:8080      # from another machine

Prints one line per evaluation and finally ``N/M evaluations passed their band`` (scripts grep for that line); exit code
0 if all passed. Every result is appended to the log (default ``runs/health_checks.jsonl`` under the current folder).
Part of the package (not only of the repository's tools) so that bgm installed elsewhere — e.g. a GLaDOS runner reaching
iCEFARM on yatima — still ends every hardware run with it; ``tools/hardware_checks/health_check.py`` calls this. The
backends run it in its own process (iCEFARM clients must not share a process). Moved here from the tool on 2026-12-19
(same bitstream, prediction and band)."""

from __future__ import annotations

import argparse
import atexit
import hashlib
import json
import logging
import os
import sys
import time

BITSTREAM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ring16.bin")
BITSTREAM_SHA256 = "25920a2eb387a547cda2d860faa634550aa36026fe9a8af83a836609d02bb2e2"
PREDICTED_HZ = 1_500_000.0  # ring16: 48 MHz FPGA clock / 32
SLACK_COUNTS = 67  # start-up edges and window rounding (as in the legacy check)
BAND = (-1e-3, 0.0)  # iCEFARM's window is 999-1000 ms: a correct circuit reads between -0.1 % and 0 %
PASSED = "evaluations passed their band"  # the summary line's text (the backend looks for it)


def resolve(board: str) -> str:
    """Board letter -> serial via the lab's boards.yaml (a serial passes through). Why: configs and tools name boards
    by letter so that serials appear in one place only."""
    from bgm.config.lab import resolve_serial

    return resolve_serial(board) if len(board) <= 2 else board


def check_bitstream():
    """Refuse to run if the shipped bitstream was altered (it is the reference every board is judged by)."""
    data = open(BITSTREAM, "rb").read()
    if len(data) != 104090 or hashlib.sha256(data).hexdigest() != BITSTREAM_SHA256:
        raise SystemExit(f"{BITSTREAM}: size or checksum differs from the known-good ring16 bitstream")


def in_band(measured) -> bool:
    """Whether an edge count is within the expected band of the 1.5 MHz ring."""
    lo, hi = BAND
    return measured is not None and (
        PREDICTED_HZ * (1 + lo) - SLACK_COUNTS <= measured <= PREDICTED_HZ * (1 + hi) + SLACK_COUNTS
    )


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


def main(argv=None) -> int:
    """Reserve the board, evaluate the ring oscillator --repeats times, print and record the results."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board", help="board letter (the lab's boards.yaml) or serial")
    ap.add_argument("--repeats", type=int, default=1, help="evaluations of the ring oscillator (default 1)")
    ap.add_argument("--wait", type=float, default=180, help="seconds to wait for the board to become available")
    ap.add_argument("--url", default="http://localhost:8080", help="iCEFARM control server")
    ap.add_argument("--log", default=os.path.join("runs", "health_checks.jsonl"), help="results are appended here")
    a = ap.parse_args(argv)
    serial = resolve(a.board)
    check_bitstream()

    from icefarm.client.lib.pulsecount import PulseCountBaseClient

    from bgm.backends.icefarm import worker_url_for

    class _Client(PulseCountBaseClient):
        """iCEFARM's pulse-count client, reaching workers at an address this machine can use."""

        def addSerial(self, serial, worker_url):
            """Remember a board's worker address, rewritten for a remote control server."""
            super().addSerial(serial, worker_url_for(a.url, worker_url))

    logger = logging.getLogger("health_check")
    logger.setLevel(logging.WARNING)
    logger.addHandler(logging.StreamHandler(sys.stdout))
    client = _Client(a.url, f"bgm-health-{os.getpid()}", logger)
    atexit.register(client.stop)  # always end the reservation
    reserve(client, serial, a.wait)

    start, rows = time.time(), []
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    with open(a.log, "a") as log:
        for result in client.evaluateBitstreams([BITSTREAM] * a.repeats):
            try:
                measured = int(result.value)
            except (TypeError, ValueError):
                measured = None
            err = None if measured is None else (measured - PREDICTED_HZ) / PREDICTED_HZ
            ok = in_band(measured)
            rows.append(ok)
            log.write(json.dumps({"time": time.time(), "serial": result.serial, "test": "ring16", "measured": measured,
                                  "predicted": PREDICTED_HZ, "rel_error": err, "pass": ok}) + "\n")  # fmt: skip
            err_txt = "n/a" if err is None else f"{100 * err:+.4f}%"
            print(
                f"ring16         serial {result.serial}  measured {measured}  predicted {PREDICTED_HZ:,.2f}  "
                f"error {err_txt}  {'PASS' if ok else 'FAIL'}",
                flush=True,
            )
    print(f"{sum(rows)}/{len(rows)} {PASSED} ({time.time() - start:.1f} s)")
    return 0 if rows and all(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
