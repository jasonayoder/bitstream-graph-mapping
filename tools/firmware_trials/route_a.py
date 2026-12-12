#!/usr/bin/env python3
"""
Route A: temporarily replace the pulsecount firmware FILE inside the running iCEFARM worker,
run one test on one board, and always put the original back. No restart of iCEFARM.

    python3 tools/firmware_trials/route_a.py status
    python3 tools/firmware_trials/route_a.py run <variant: s0 s1 s2 s3 s1w s2a (or 0-3)> -- <pulse_run.py args>
    python3 tools/firmware_trials/route_a.py restore          # manual restore (normally automatic)

Safety:
  - The deployed firmware's SHA-256 is pinned below. Nothing is installed unless the file in the
    container currently matches it (or matches one of our stage files, i.e. a previous run was
    interrupted; then it is restored first).
  - `run` installs the stage file, runs the client, and restores the original in a `finally`
    block (also on Ctrl-C / errors), then verifies the restored SHA-256.
  - The worker reads this file only when it flashes a board for a pulsecount reservation, so the
    swap affects only reservations made while it is in place.
"""
import hashlib
import os
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CONTAINER = "icefarm-worker-1"
PATH_IN_CONTAINER = "/usr/local/app/src/icefarm/worker/firmware/pulse_count/build/bitstream_over_usb.uf2"
BACKUP = os.path.join(ROOT, "firmware", "out", "deployed_pulse_count.uf2")
DEPLOYED_SHA = None          # filled from the backup on first use and checked against the container
VARIANTS = ["s0", "s1", "s2", "s3", "s1w", "s2a", "s2b", "s2c", "s2x", "s2d", "s3d", "s3e"] + [f"s2{x}r{k}" for x in "cd" for k in range(1, 10)]
STAGES = {v: os.path.join(ROOT, "firmware", "out", f"pulse_count_v2_{v}.uf2") for v in VARIANTS}
STAGES.update({t: os.path.join(ROOT, "firmware", "out", f"{t}.uf2") for t in ("tone_t0", "tone_t1", "tone_t0d", "tone_t1d")})   # tone firmware (docs/09)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def container_sha():
    out = subprocess.run(["docker", "exec", CONTAINER, "sha256sum", PATH_IN_CONTAINER],
                         capture_output=True, text=True, check=True).stdout
    return out.split()[0]


def docker_cp_in(src):
    subprocess.run(["docker", "cp", src, f"{CONTAINER}:{PATH_IN_CONTAINER}"], check=True)


def status():
    c = container_sha()
    names = {sha(BACKUP): "ORIGINAL (deployed)"}
    names.update({sha(p): f"variant {s}" for s, p in STAGES.items() if os.path.exists(p)})
    print(f"container file: {c[:16]}...  -> {names.get(c, 'UNKNOWN')}")
    return c, names.get(c)


def restore():
    docker_cp_in(BACKUP)
    c = container_sha()
    ok = c == sha(BACKUP)
    print(f"restored original firmware: {'OK' if ok else 'MISMATCH!'} ({c[:16]}...)")
    if not ok:
        raise SystemExit("RESTORE FAILED - run `python3 tools/firmware_trials/route_a.py restore` again")


def run(stage, client_args):
    assert os.path.exists(BACKUP), "backup of the deployed firmware is missing"
    c, name = status()
    if name is None:
        raise SystemExit("container firmware is neither the original nor one of our stages - not touching it")
    if name != "ORIGINAL (deployed)":
        print("previous run was interrupted; restoring first")
        restore()
    src = STAGES[stage]
    print(f"installing stage {stage}: {os.path.basename(src)} ({sha(src)[:16]}...)")
    try:
        docker_cp_in(src)
        assert container_sha() == sha(src), "install verification failed"
        cmd = [os.path.join(ROOT, ".venv312", "bin", "python"), "-u", os.path.join(ROOT, "pulse_run.py")] + client_args
        print("running:", " ".join(cmd))
        subprocess.run(cmd, cwd=ROOT)
    finally:
        restore()


def _on_signal(signum, frame):
    # SIGTERM/SIGHUP (e.g. from `timeout` or a closed terminal) would otherwise skip the `finally`
    # restore and leave the variant installed (happened on 2026-11-26 with s2x).
    raise SystemExit(f"stopped by signal {signum}; restoring")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGHUP, _on_signal)
    if len(sys.argv) < 2 or sys.argv[1] not in ("status", "run", "restore"):
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "status":
        status()
    elif sys.argv[1] == "restore":
        restore()
    else:
        stage = sys.argv[2] if (sys.argv[2] in STAGES or sys.argv[2].startswith("s")) else f"s{sys.argv[2]}"
        assert stage in STAGES, f"unknown variant {stage}; choose from {list(STAGES)}"
        rest = sys.argv[3:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        run(stage, rest)
