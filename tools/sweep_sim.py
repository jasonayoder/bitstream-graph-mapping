#!/usr/bin/env python3
"""Offline algorithm sweep (sim backend, no run directories): one task, several algorithm settings, several seeds.
    .venv312/bin/python tools/sweep_sim.py <task> '<params json>' <evaluations> <seeds> [arm ...]
Prints held-out score per arm and seed. Runs sequentially (low memory)."""

import json
import sys

from bgm.config import RunConfig
from bgm.scheduler import Runner

MODE = {"name": "twoin", "params": {"preset": "fabric8", "inputs": "news_own_zero", "output": "pin_gene"}}
ARMS = {
    "microbial32": ({"name": "microbial", "params": {"pop": 32, "radius": 2, "infection": 0.5, "flips": 2.0}}, []),
    "microbial128": ({"name": "microbial", "params": {"pop": 128, "radius": 2, "infection": 0.5, "flips": 2.0}}, []),
    "microbial32_f4": ({"name": "microbial", "params": {"pop": 32, "radius": 2, "infection": 0.5, "flips": 4.0}}, []),
    "tournament128": ({"name": "tournament_ga", "params": {"pop": 128, "k": 3, "cxpb": 0.5, "flips": 2.0}}, []),
    "map_elites": ({"name": "map_elites", "params": {"dims": [8, 8], "batch_size": 32, "flips": 2.0, "cxpb": 0.3}},
                   ["active_fraction", "active_registered_fraction"]),
    "map_elites_beh": ({"name": "map_elites", "params": {"dims": [10, 10], "batch_size": 32, "flips": 2.0, "cxpb": 0.3}},
                       ["duty", "toggle_rate"]),
    "cma_mae": ({"name": "cma_mae", "params": {"dims": [8, 8], "batch_size": 32, "flips": 2.0, "cxpb": 0.3,
                                               "learning_rate": 0.01, "threshold_min": 0.5}},
                ["active_fraction", "active_registered_fraction"]),
}


def main():
    task, params, evals, seeds = sys.argv[1], json.loads(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    arms = sys.argv[5:] or list(ARMS)
    for arm in arms:
        alg, descs = ARMS[arm]
        res = []
        for s in range(seeds):
            cfg = RunConfig.model_validate({
                "name": "sweep", "seed": 20261203 + s, "mode": MODE, "task": {"name": task, "params": params},
                "algorithm": alg, "backend": {"name": "sim", "params": {"settle_iters": 20}}, "descriptors": descs,
                "budget": {"evaluations": evals, "stop_when_solved": True}, "validate_every": 0})
            r = Runner(cfg, None, log=lambda m: None)
            r.alg = r.new_algorithm()
            res.append(round(r.run()["heldout"], 3))
        solved = sum(x >= 0.95 for x in res)
        print(f"{arm:16s} {res}  mean {sum(res) / len(res):.3f}  solved {solved}/{seeds}", flush=True)


if __name__ == "__main__":
    main()
