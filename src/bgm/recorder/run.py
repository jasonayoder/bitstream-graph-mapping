"""Run directories (decision 18): ``runs/<date>_<name>/`` outside git.

Files: ``config.yaml`` (resolved), ``meta.json`` (git hash, versions, start time), ``generations.jsonl`` (algorithm
stats per generation), ``evaluations.jsonl`` (every evaluation: generation, genome hex, fitness, measures, info),
``validation.jsonl`` (held-out scores of the best genome), ``checkpoint.pkl`` (resumable state), ``best.json``,
``summary.json`` (at the end).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pickle
import platform
import subprocess

from bgm import __version__


def genome_hex(g) -> str:
    bits = "".join("1" if b else "0" for b in g)
    bits += "0" * (-len(bits) % 4)
    return f"{len(g)}:" + "".join(f"{int(bits[i : i + 4], 2):x}" for i in range(0, len(bits), 4))


def hex_genome(s: str) -> list[int]:
    n, h = s.split(":")
    bits = "".join(f"{int(c, 16):04b}" for c in h)
    return [int(b) for b in bits[: int(n)]]


def _git_hash() -> str:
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
    def __init__(self, path: str):
        self.path = path
        os.makedirs(path, exist_ok=True)

    @classmethod
    def create(cls, root: str, name: str, config_yaml: str) -> Recorder:
        base = os.path.join(root, f"{dt.date.today().isoformat()}_{name}")
        path, i = base, 1
        while os.path.exists(path):
            i += 1
            path = f"{base}_{i}"
        rec = cls(path)
        with open(rec.file("config.yaml"), "w") as f:
            f.write(config_yaml)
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
        }
        rec.write_json("meta.json", meta)
        return rec

    def file(self, name: str) -> str:
        return os.path.join(self.path, name)

    def append(self, name: str, record: dict) -> None:
        with open(self.file(name), "a") as f:
            f.write(json.dumps(record, default=float) + "\n")

    def write_json(self, name: str, obj) -> None:
        tmp = self.file(name + ".tmp")
        with open(tmp, "w") as f:
            json.dump(obj, f, indent=1, default=float)
        os.replace(tmp, self.file(name))

    def save_checkpoint(self, state) -> None:
        tmp = self.file("checkpoint.pkl.tmp")
        with open(tmp, "wb") as f:
            pickle.dump(state, f)
        os.replace(tmp, self.file("checkpoint.pkl"))

    def load_checkpoint(self):
        p = self.file("checkpoint.pkl")
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return pickle.load(f)

    def read_jsonl(self, name: str) -> list[dict]:
        p = self.file(name)
        if not os.path.exists(p):
            return []
        with open(p) as f:
            return [json.loads(line) for line in f if line.strip()]
