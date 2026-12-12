#!/usr/bin/env python3
"""Run the user's task suite (8x8 settings) on hardware: one queue per board, runs in sequence on each board,
tools/host/hw_guard.sh before every run (a STOP ends that board's queue). Detach with setsid nohup.

    python tools/studies/hw_suite.py <algorithm-arm> <wall_hours_per_run> [board=task,task ...]
Run directories: runs/<date>_hw-suite-<task>-<arm>; log per board: runs/hw-suite-<board>.log
"""

import json
import os
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "analysis"))
from sweep_sim import ARMS, MODE  # noqa: E402

SUITE = {
    "delay8": ("delay-line", {"d": 8}),
    "seq10": ("seq-detect", {"pattern": "10"}),
    "seq101": ("seq-detect", {"pattern": "101"}),
    "seq1101": ("seq-detect", {"pattern": "1101"}),
    "seq11010": ("seq-detect", {"pattern": "11010"}),
    "count1": ("pulse-counter", {"k": 1, "scoring": "pin"}),
    "count2": ("pulse-counter", {"k": 2, "scoring": "pin"}),
    "count3": ("pulse-counter", {"k": 3, "scoring": "pin"}),
    "deb2": ("debounce", {"m": 2}),
    "deb3": ("debounce", {"m": 3}),
    "tone8": ("tone-discrim", {"target": 8}),
}


def run_one(board, key, arm, hours):
    if subprocess.run([os.path.join(ROOT, "tools", "host", "hw_guard.sh")], capture_output=True).returncode:
        return "guard-stop"
    task, params = SUITE[key]
    alg, descs = ARMS[arm]
    cfg = {"name": f"hw-suite-{key}-{arm}", "seed": 20261204, "mode": MODE, "task": {"name": task, "params": params},
           "algorithm": alg, "descriptors": descs,
           "backend": {"name": "clocked-digital-stream", "params": {"workers": 2}},
           "boards": {"serials": [board]}, "budget": {"wall_hours": hours, "stop_when_solved": True},
           "validate_every": 25}
    path = os.path.join(ROOT, "runs", f"hw-suite-{key}-{arm}.yaml")
    with open(path, "w") as f:
        yaml.safe_dump(cfg, f)
    r = subprocess.run([sys.executable, "-u", "-m", "bgm.cli", "run", path], cwd=ROOT)
    return "ok" if r.returncode == 0 else f"exit {r.returncode}"


def main():
    arm, hours = sys.argv[1], float(sys.argv[2])
    board, tasks = sys.argv[3].split("=")
    for key in tasks.split(","):
        st = run_one(board, key, arm, hours)
        print(json.dumps({"board": board, "task": key, "arm": arm, "status": st}), flush=True)
        if st != "ok":
            break


if __name__ == "__main__":
    main()
