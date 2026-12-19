#!/usr/bin/env python3
"""GLaDOS entry point for bgm: run one bgm configuration as one GLaDOS trial and report its result as a CSV.

GLaDOS (https://automatingsciencepipeline.github.io/Monorepo/) runs this file once per trial with Python 3.9, from the
trial's folder, as ``python ../glados_main.py ../configFiles/<n>.ini`` (or ``.yaml``). bgm needs Python 3.12 and its
own packages, so this launcher uses only the standard library and:

1. **Setup (once per experiment, shared by all trials):** installs ``uv`` with the runner's pip, a Python 3.12 and a
   virtual environment next to this file (``.bgm/``), then the pinned packages (``requirements.txt``) and bgm itself
   (``bgm-src/``). All trials start at the same time, so the first one does the setup under a file lock and the others
   wait. ``BGM_PYTHON=<python 3.12 with bgm>`` skips it (local testing).
2. **Parameters → bgm:** the GLaDOS config file holds flat ``key = value`` parameters. ``config`` names the base
   configuration in ``configs/`` (default ``sim_example.yaml``); ``board`` picks one board by letter (one board per
   trial: every trial starts at once, and two trials must not ask for the same board); ``icefarm_url`` the iCEFARM
   control server; ``seed``, ``wall_hours`` and ``evaluations`` the usual settings; every key with a dot (or ``__`` for
   a dot), e.g. ``algorithm.params.batch_size``, is passed to bgm unchanged as ``--set key=value``.
3. **Run:** ``bgm run`` in the trial's folder (run folder ``runs/<date>_glados-<trial>``), with the bundled IceStorm
   tools (``icestorm/``, the same build as on yatima, so the safety checks see the same chip database), bgm's cache of
   templates and validated safety masks (``cache/``) and the lab's board list (``lab/boards.yaml``). Everything bgm
   prints goes to ``bgm.log`` and to standard output: GLaDOS marks a trial failed on ANY output to standard error.
4. **Result:** ``bgm_result.csv`` (a header line and one value line): status, generations, evaluations, best training
   and held-out fitness, solved, seconds, board health, map cells filled (quality-diversity runs) and the run folder.
   A failed run writes status ``failed`` and one line to standard error, so GLaDOS shows the trial as failed.

Safety: nothing here changes bgm's checks — every bitstream still passes the firmware interlock (S3) and the validated
safety mask or the full pin check (S4) before it is sent to a board. Built by ``tools/glados/build_zip.py``."""

import configparser
import csv
import fcntl
import glob
import json
import os
import re
import subprocess
import sys

EXP = os.path.dirname(os.path.abspath(__file__))  # the unpacked experiment (zip contents)
STATE = os.path.join(EXP, ".bgm")  # Python 3.12, the virtual environment, uv and the setup log
UV_VERSION = "0.5.11"
PYTHON_VERSION = "3.12"
RESULT = "bgm_result.csv"


def log(msg):
    """Progress to standard output (never standard error: GLaDOS would mark the trial failed)."""
    print("[glados-bgm] " + msg, flush=True)


def setup():
    """The Python 3.12 that runs bgm: ``$BGM_PYTHON``, or the experiment's own environment, created on first use."""
    if os.environ.get("BGM_PYTHON"):
        return os.environ["BGM_PYTHON"]
    py = os.path.join(STATE, "venv", "bin", "python")
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, "setup.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # the first trial installs, the others wait here
        if os.path.exists(os.path.join(STATE, "setup.done")):
            return py
        log("setting up Python " + PYTHON_VERSION + " and bgm (first trial only; log in .bgm/setup.log)")
        env = dict(os.environ, UV_PYTHON_INSTALL_DIR=os.path.join(STATE, "python"),
                   UV_CACHE_DIR=os.path.join(STATE, "uv-cache"))  # fmt: skip
        uv = os.path.join(STATE, "uvpkg", "bin", "uv")
        steps = [
            [sys.executable, "-m", "pip", "install", "--quiet", "--target", os.path.join(STATE, "uvpkg"),
             "uv==" + UV_VERSION],
            [uv, "venv", os.path.join(STATE, "venv"), "--python", PYTHON_VERSION],
            [uv, "pip", "install", "--python", py, "-r", os.path.join(EXP, "requirements.txt")],
            [uv, "pip", "install", "--python", py, "--no-deps", os.path.join(EXP, "bgm-src")],
        ]  # fmt: skip
        with open(os.path.join(STATE, "setup.log"), "a") as out:
            for cmd in steps:
                out.write("$ " + " ".join(cmd) + "\n")
                out.flush()
                if subprocess.call(cmd, stdout=out, stderr=subprocess.STDOUT, env=env) != 0:
                    raise RuntimeError("setup step failed: " + " ".join(cmd) + " (see .bgm/setup.log)")
        open(os.path.join(STATE, "setup.done"), "w").close()
        log("setup done")
    return py


def read_params(path):
    """The trial's parameters from GLaDOS's config file: .ini ([DEFAULT] and any section) or flat YAML."""
    params = {}
    if path.endswith((".yaml", ".yml")):
        for line in open(path):
            m = re.match(r"^([A-Za-z0-9_.]+)\s*:\s*(.*?)\s*$", line)
            if m and not line.startswith((" ", "\t")):
                params[m.group(1)] = m.group(2).strip("'\"")
    else:
        cp = configparser.ConfigParser()
        cp.optionxform = str  # keep the case of keys
        cp.read(path)
        params.update(cp.defaults())
        for s in cp.sections():
            params.update(cp[s])
    return params


def bgm_command(py, params, name):
    """The ``bgm run`` command for these parameters."""
    cfg = os.path.join(EXP, "configs", params.get("config", "sim_example.yaml"))
    sets = ["name=" + name]
    if params.get("board"):
        sets += ["boards.serials=[" + params["board"] + "]", "boards.strategy=pool"]
    if params.get("icefarm_url"):
        sets.append("backend.params.url=" + params["icefarm_url"])
    for key, target in (("seed", "seed"), ("wall_hours", "budget.wall_hours"), ("evaluations", "budget.evaluations")):
        if params.get(key):
            sets.append(target + "=" + params[key])
    for k, v in params.items():
        if "." in k or "__" in k:
            sets.append(k.replace("__", ".") + "=" + v)
    cmd = [py, "-m", "bgm.cli", "run", cfg]
    for s in sets:
        cmd += ["--set", s]
    return cmd


def run(cmd, env):
    """Run bgm, copying every line of its output to bgm.log and standard output; returns the exit code."""
    with open("bgm.log", "a") as out:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
        for line in p.stdout:
            out.write(line)
            sys.stdout.write(line)
        sys.stdout.flush()
        return p.wait()


COVERAGE = r"""
import json, sys
from bgm.config import load_config
d = sys.argv[1]
cfg = load_config(d + "/config.yaml")
p = cfg.algorithm.params
if cfg.algorithm.name not in ("map_elites", "cma_me") or "dims" not in p:
    print("")
else:
    cells, tmin = set(), p.get("threshold_min", 0.0) or 0.0
    for line in open(d + "/evaluations.jsonl"):
        e = json.loads(line)
        if e["fitness"] > tmin and e.get("measures"):
            cells.add(tuple(min(int(v), n - 1) for v, n in zip(e["measures"], p["dims"])))
    total = 1
    for n in p["dims"]:
        total *= n
    print(round(100 * len(cells) / total, 2))
"""


def write_result(py, env, name, code):
    """bgm_result.csv from the run's summary.json (and the map coverage of a quality-diversity run)."""
    dirs = sorted(glob.glob(os.path.join("runs", "*_" + name)), key=os.path.getmtime)
    row = {"status": "failed", "generations": "", "evaluations": "", "best_train": "", "heldout": "", "solved": "",
           "seconds": "", "health_ok": "", "coverage_pct": "", "run_dir": dirs[-1] if dirs else ""}  # fmt: skip
    if code == 0 and dirs and os.path.exists(os.path.join(dirs[-1], "summary.json")):
        s = json.load(open(os.path.join(dirs[-1], "summary.json")))
        health = s.get("health") or {}
        row.update(status="ok", generations=s.get("generations"), evaluations=s.get("evaluations"),
                   best_train=s.get("best_train"), heldout=s.get("heldout"), solved=s.get("solved"),
                   seconds=round(s.get("elapsed") or 0, 1),
                   health_ok=all(health.values()) if health else "")  # fmt: skip
        try:
            row["coverage_pct"] = subprocess.check_output([py, "-c", COVERAGE, dirs[-1]], env=env, text=True,
                                                          stderr=subprocess.STDOUT).strip()  # fmt: skip
        except subprocess.CalledProcessError as e:
            log("coverage not computed: " + e.output.strip().splitlines()[-1])
    with open(RESULT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        w.writeheader()
        w.writerow(row)
    return row["status"] == "ok"


def main():
    """Set up (once), run bgm for this trial, write the result; exit 1 (and one stderr line) on failure."""
    params = read_params(sys.argv[1])
    log("parameters: " + json.dumps(params))
    name = "glados-" + os.path.basename(os.getcwd())
    try:
        py = setup()
    except Exception as e:  # noqa: BLE001 - reported as a failed trial
        log("setup failed: " + str(e))
        write_result(None, None, name, 1)
        sys.stderr.write("bgm setup failed (see .bgm/setup.log)\n")
        return 1
    tools = os.path.join(EXP, "icestorm")
    for f in glob.glob(os.path.join(tools, "*")):  # GLaDOS's zip extraction drops the executable bit (every trial)
        if not os.access(f, os.X_OK):
            try:
                os.chmod(f, 0o755)
            except OSError:  # another trial owns the file and already made it executable
                pass
    env = dict(os.environ, PATH=tools + os.pathsep + os.environ.get("PATH", ""), BGM_ICEBOX_PATH=tools,
               BGM_CACHE=os.path.join(EXP, "cache"), BGM_BOARDS=os.path.join(EXP, "lab", "boards.yaml"),
               PYTHONUNBUFFERED="1")  # fmt: skip
    cmd = bgm_command(py, params, name)
    log("running: " + " ".join(cmd))
    code = run(cmd, env)
    if write_result(py, env, name, code):
        log("done: " + RESULT)
        return 0
    sys.stderr.write("bgm run failed (exit " + str(code) + "; see bgm.log)\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
