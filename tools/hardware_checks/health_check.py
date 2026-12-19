#!/usr/bin/env python3
"""Board health check (command-line wrapper): is a pico2-ice board (FPGA + RP2350 + USB + iCEFARM worker) working?

Why it matters: every hardware step in this project ends with this check (docs/guide/operations.md). It loads one
known-good 16-stage ring oscillator (1.5 MHz on pin 27) into the board through iCEFARM's `pulsecount` state and checks
the edge count. The check itself lives in the bgm package since 2026-12-19 (``bgm.backends.health``, bitstream
``src/bgm/data/ring16.bin``), so bgm installed elsewhere (e.g. on a GLaDOS runner) can run it; this wrapper keeps the
lab's command line and log file (``runs/health_checks.jsonl`` in the repository).

  python tools/hardware_checks/health_check.py I                # board letter (lab/<lab>/boards.yaml) or serial
  python tools/hardware_checks/health_check.py I --repeats 3

Prints one line per evaluation and finally ``N/M evaluations passed their band``; exit code 0 if all passed."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
from bgm.backends.health import main  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    if not any(x == "--log" or x.startswith("--log=") for x in args):
        args += ["--log", os.path.join(ROOT, "runs", "health_checks.jsonl")]
    sys.exit(main(args))
