"""Run reports: a text summary of a run directory and an optional fitness plot (``bgm report RUN_DIR [--plot]``)."""

from __future__ import annotations

import json
import os

from bgm.recorder.run import Recorder

# reference palette (categorical slots 1-3, fixed order) and text/surface tokens
SERIES = ("#2a78d6", "#eb6834", "#1baf7a")
SURFACE, TEXT, TEXT2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


def summarize(run_dir: str) -> str:
    """A short text summary of a run directory for ``bgm report``: the run's mode, task, algorithm and backend,
    progress (generations, evaluations, time, best training fitness, archive size), simulated circuits that never
    settled, and the held-out results."""
    rec = Recorder(run_dir)
    cfg = open(rec.file("config.yaml")).read() if os.path.exists(rec.file("config.yaml")) else ""
    meta = json.load(open(rec.file("meta.json"))) if os.path.exists(rec.file("meta.json")) else {}
    gens = rec.read_jsonl("generations.jsonl")
    val = rec.read_jsonl("validation.jsonl")
    lines = [
        f"run {os.path.basename(run_dir.rstrip('/'))}  (bgm {meta.get('bgm', '?')}, git {meta.get('git', '?')[:12]})"
    ]
    import yaml

    c = yaml.safe_load(cfg) or {}
    for key in ("mode", "task", "algorithm", "backend"):
        if key in c:
            lines.append(f"  {key}: {c[key].get('name')} {c[key].get('params') or ''}")
    if gens:
        g = gens[-1]
        lines.append(
            f"  generations {g['generation']}, evaluations {g['evaluations']}, elapsed {g['elapsed']:.0f} s, "
            f"best train {g['best']:.4f}"
        )
        if "elites" in g:
            lines.append(f"  elites {g['elites']}, qd score {g['qd_score']:.3f}")
        nc = sum(x.get("nonconverged", 0) for x in gens)
        lines.append(f"  non-converged evaluations (oscillating loops in the model): {nc}")
    if val:
        best = max(val, key=lambda v: v["fitness"])
        first = next((v for v in val if v.get("solved")), None)
        lines.append(
            f"  held-out: last {val[-1]['fitness']:.4f}, best {best['fitness']:.4f} (generation {best['generation']})"
            + (f"; first solved at generation {first['generation']}" if first else "; not solved")
        )
    for h in rec.read_jsonl("health.jsonl"):
        lines.append(f"  health ({h['when']}): {h['result']}")
    return "\n".join(lines)


def plot(run_dir: str, out: str | None = None) -> str:
    """Best and median training fitness per generation, held-out score of the best genome (one y axis: all are
    task scores on the same scale). Writes a PNG (default: <run_dir>/fitness.png)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rec = Recorder(run_dir)
    gens = rec.read_jsonl("generations.jsonl")
    val = rec.read_jsonl("validation.jsonl")
    if not gens:
        raise ValueError("no generations recorded")
    out = out or rec.file("fitness.png")
    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=150, facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    x = [g["generation"] for g in gens]
    ax.plot(x, [g["best"] for g in gens], color=SERIES[0], lw=2, label="best (train)")
    if all("median" in g for g in gens):
        ax.plot(x, [g["median"] for g in gens], color=SERIES[1], lw=2, label="median (train)")
    if val:
        ax.plot(
            [v["generation"] for v in val],
            [v["fitness"] for v in val],
            ls="none",
            marker="o",
            ms=6,
            color=SERIES[2],
            markeredgecolor=SURFACE,
            markeredgewidth=1.5,
            label="held-out (best genome)",
        )
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=TEXT2, labelsize=8)
    ax.set_xlabel("generation", color=TEXT2, fontsize=9)
    ax.set_ylabel("fitness", color=TEXT2, fontsize=9)
    ax.set_title(os.path.basename(run_dir.rstrip("/")), color=TEXT, fontsize=10, loc="left")
    leg = ax.legend(frameon=False, fontsize=8, loc="lower right")
    for t in leg.get_texts():
        t.set_color(TEXT)
    fig.tight_layout()
    fig.savefig(out, facecolor=SURFACE)
    plt.close(fig)
    return out
