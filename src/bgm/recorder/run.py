"""Run directories: every run's complete record, in ``runs/<date>_<name>/`` (outside git).

Files: ``config.yaml`` (the resolved configuration), ``config.original.yaml`` (the YAML file as written, comments
included), ``reproduce.sh`` (the one line that repeats the run), ``meta.json`` (git commit, library versions, host,
start time, the exact command and overrides), ``generations.jsonl`` (algorithm statistics per generation),
``evaluations.jsonl`` (every evaluation: generation, genome as hex, fitness, descriptors, task metrics, backend
info), ``validation.jsonl`` (held-out checks of the best genome), ``health.jsonl`` (board health checks),
``checkpoint.pkl`` (the resumable state), ``best.json`` and ``summary.json`` (at the end). Why: a result is only
worth something if it can be traced back to the exact configuration, code version and genome that produced it.
(Decision 18 in docs/decisions/0001-bgm-v1.md.)"""

from __future__ import annotations

import datetime as dt
import json
import os
import pickle
import platform
import shutil
import subprocess

from bgm import __version__


def genome_hex(g) -> str:
    """A genome as compact text: ``<length>:<hex digits>`` (e.g. ``712:3fa0...``). The length is kept because the
    last hex digit may be padded."""
    bits = "".join("1" if b else "0" for b in g)
    bits += "0" * (-len(bits) % 4)
    return f"{len(g)}:" + "".join(f"{int(bits[i : i + 4], 2):x}" for i in range(0, len(bits), 4))


def hex_genome(s: str) -> list[int]:
    """The inverse of ``genome_hex``: ``<length>:<hex>`` back to a list of 0/1."""
    n, h = s.split(":")
    bits = "".join(f"{int(c, 16):04b}" for c in h)
    return [int(b) for b in bits[: int(n)]]


def _git_hash() -> str:
    """The current git commit of the repository, with ``+dirty`` if ``src/`` has uncommitted changes (then the code
    of a run cannot be recovered exactly from git); ``unknown`` without git."""
    try:
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        h = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "src"], cwd=root, capture_output=True, text=True
        ).stdout.strip()
        return h + ("+dirty" if dirty else "")
    except OSError:
        return "unknown"


class Recorder:
    """Reads and writes one run directory. Writes are safe against interruption: JSON files and checkpoints are
    written to a temporary file first and then renamed, so a crash never leaves a half-written file."""

    def __init__(self, path: str):
        """Open (and create if needed) the run directory at ``path``."""
        self.path = path
        os.makedirs(path, exist_ok=True)

    @classmethod
    def create(
        cls, root: str, name: str, config_yaml: str, source: str | None = None, command=None, overrides=()
    ) -> Recorder:
        """Create a new run directory ``<root>/<today>_<name>`` (with ``_2``, ``_3``, ... if it exists already)
        holding the resolved config (``config.yaml``), ``meta.json`` and, when the run was started from a file,
        ``config.original.yaml`` (that file byte for byte, comments included) and ``reproduce.sh``.

        Why: a result must be repeatable from its folder alone. ``config.yaml`` is everything the run used (defaults
        filled in, ``--set`` overrides applied); the original file keeps the author's comments; ``meta.json``
        records the exact command, the overrides and the git commit; ``reproduce.sh`` is the one line to run it
        again."""
        base = os.path.join(root, f"{dt.date.today().isoformat()}_{name}")
        path, i = base, 1
        while os.path.exists(path):
            i += 1
            path = f"{base}_{i}"
        rec = cls(path)
        with open(rec.file("config.yaml"), "w") as f:
            f.write(config_yaml)
        if source:
            shutil.copyfile(source, rec.file("config.original.yaml"))
        import deap
        import numpy
        import ribs

        meta = {
            "bgm": __version__,
            "git": _git_hash(),
            "python": platform.python_version(),
            "host": platform.node(),
            "numpy": numpy.__version__,
            "deap": deap.__version__,
            "ribs": ribs.__version__,
            "started": dt.datetime.now().isoformat(timespec="seconds"),
            "config_source": os.path.abspath(source) if source else None,
            "command": list(command) if command else None,
            "overrides": list(overrides),
        }
        rec.write_json("meta.json", meta)
        if source:
            rec._write_reproduce(meta["git"])
        return rec

    def _write_reproduce(self, git: str) -> None:
        """Write ``reproduce.sh``: run the saved resolved configuration again (a new, dated run directory), with a
        note on the code version. Why: the shortest possible answer to "how was this made?"."""
        commit = git.split("+")[0]
        dirty = git.endswith("+dirty")
        lines = [
            "#!/bin/sh",
            "# Repeat this run: the resolved configuration saved next to this script (every default filled in, the",
            "# --set overrides applied). The result goes to a new, dated run directory.",
            f"# Code version of the original run: git {git}"
            + (" (it had uncommitted changes in src/, which are not recorded)" if dirty else ""),
            f"# To use exactly that code first:  git checkout {commit}",
            "# (works from the run directory and from a copy of it in results/)",
            'HERE=$(cd "$(dirname "$0")" && pwd)',
            'cd "$(git -C "$HERE" rev-parse --show-toplevel 2>/dev/null || pwd)"',
            'bgm run "$HERE/config.yaml"',
            "",
        ]
        with open(self.file("reproduce.sh"), "w") as f:
            f.write("\n".join(lines))
        os.chmod(self.file("reproduce.sh"), 0o755)

    def file(self, name: str) -> str:
        """Full path of a file inside the run directory."""
        return os.path.join(self.path, name)

    def append(self, name: str, record: dict) -> None:
        """Append one record as a JSON line (the ``*.jsonl`` logs grow line by line, so a run that stops early keeps
        everything up to that point)."""
        with open(self.file(name), "a") as f:
            f.write(json.dumps(record, default=float) + "\n")

    def write_json(self, name: str, obj) -> None:
        """Write a whole JSON file atomically (temporary file, then rename)."""
        tmp = self.file(name + ".tmp")
        with open(tmp, "w") as f:
            json.dump(obj, f, indent=1, default=float)
        os.replace(tmp, self.file(name))

    def save_checkpoint(self, state) -> None:
        """Save the resumable state (the pickled algorithm and elapsed time) atomically."""
        tmp = self.file("checkpoint.pkl.tmp")
        with open(tmp, "wb") as f:
            pickle.dump(state, f)
        os.replace(tmp, self.file("checkpoint.pkl"))

    def load_checkpoint(self):
        """The saved state, or None if the run has no checkpoint yet."""
        p = self.file("checkpoint.pkl")
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return pickle.load(f)

    def read_jsonl(self, name: str) -> list[dict]:
        """All records of a ``*.jsonl`` log (empty list if the file does not exist)."""
        p = self.file(name)
        if not os.path.exists(p):
            return []
        with open(p) as f:
            return [json.loads(line) for line in f if line.strip()]
