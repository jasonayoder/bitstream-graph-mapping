"""``bgm results``: turn a finished run directory into a results folder with a README — deterministic, no LLM.

    bgm results runs/<date>_<name> results/<date>_<what>

What it does, from the run's own files only:

- copies what is worth keeping (both configs, ``reproduce.sh``, ``meta.json``, ``summary.json``, ``best.json``,
  ``generations.jsonl``, ``validation.jsonl``, ``health.jsonl``; for quality-diversity runs the archive as
  ``elites.json``) — not the large ``evaluations.jsonl`` or the checkpoint;
- draws the standard figures: ``fitness.png`` (training and held-out fitness per generation) and, for a QD run with
  two descriptors, ``archive.png`` (the archive as a map);
- writes ``README.md`` following ``results/TEMPLATE.md`` (rule 6 of docs/guide/contributing.md): the **question** is
  the config's ``notes:`` field (written before the run), the **setup**, **result** numbers, figures and **files**
  are filled in from the data, and the **conclusion** is left as a marked placeholder for a person.

Why: writing up a result should take minutes and never involve copying numbers by hand; what a machine can state
from the data, it states; what needs judgement (what it means, what next) stays with people. An optional
agent prompt for that second part is ``results/AGENT_PROMPT.md``. The script refuses to overwrite an existing
README unless asked (``--force``), so a hand-edited write-up is never lost.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pickle
import shutil

import yaml

from bgm.recorder.run import Recorder

KEEP = (
    "config.yaml",
    "config.original.yaml",
    "reproduce.sh",
    "meta.json",
    "summary.json",
    "best.json",
    "generations.jsonl",
    "validation.jsonl",
    "health.jsonl",
)
FILE_NOTES = {
    "config.yaml": "the resolved configuration of the run (every default filled in, overrides applied)",
    "config.original.yaml": "the YAML file the run was started from, byte for byte (comments included)",
    "reproduce.sh": "the one line that repeats the run (and the git commit of the code used)",
    "meta.json": "bgm and library versions, git commit, host, start time, the exact command and overrides",
    "summary.json": "final numbers: generations, evaluations, best training and held-out fitness, solved, best genome",
    "best.json": "the best genome (hex) with its training and held-out scores",
    "generations.jsonl": "statistics per generation (best, median, archive size, elapsed time)",
    "validation.jsonl": "every held-out check of the best genome",
    "health.jsonl": "board health checks at the end of the run (and after any anomaly)",
    "elites.json": "every archive member: genome, objective, behaviour descriptors",
    "fitness.png": "training and held-out fitness per generation (figure above)",
    "archive.png": "the quality-diversity archive as a map (figure above)",
}
FIRMWARE = {
    "sim": "none — the software model (`sim` backend), no boards",
    "clocked-digital-stream": "iCEFARM state and firmware `clocked-digital-stream` (one input bit per clock cycle)",
    "timed-analog-measurement": "iCEFARM state and firmware `timed-analog-measurement` (timed segments)",
    "varmax": "iCEFARM's own `variance` state",
}
QUESTION_TODO = (
    "<QUESTION — the config's `notes:` field was empty. Write what this run was meant to find out and why. "
    "Next time put it into `notes:` before the run; it then appears here by itself.>"
)
CONCLUSION_TODO = (
    "<CONCLUSION — to be written by a person: what the result means, what it does not show (one seed, one "
    "board, noise ...), and what comes next. results/AGENT_PROMPT.md is a prompt for asking an agent for a first "
    "draft.>"
)


def _board_letters() -> dict:
    """serial → board letter from the lab's board list (empty if there is none)."""
    try:
        from bgm.config.lab import load_boards

        return {str(v["serial"]): k for k, v in load_boards().items()}
    except Exception:  # no lab file: serials are shown as they are
        return {}


def _component(c: dict) -> str:
    """``name`` plus its parameters, written compactly for the setup paragraph."""
    params = c.get("params") or {}
    if not params:
        return f"`{c['name']}`"
    return f"`{c['name']}` ({', '.join(f'{k} = {v}' for k, v in params.items())})"


def _budget(b: dict) -> str:
    """The budget limits that were set, in words."""
    parts = []
    if b.get("generations"):
        parts.append(f"{b['generations']:,} generations")
    if b.get("evaluations"):
        parts.append(f"{b['evaluations']:,} evaluations")
    if b.get("wall_hours"):
        parts.append(f"{b['wall_hours']} h of evaluation time")
    text = ", ".join(parts) or "no limit recorded"
    return text + (", stopping early when solved" if b.get("stop_when_solved") else "")


def _load_qd(run_dir: str):
    """The algorithm from the run's checkpoint if it is a quality-diversity algorithm, else None."""
    path = os.path.join(run_dir, "checkpoint.pkl")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        alg = pickle.load(f)["algorithm"]
    return alg if getattr(alg, "uses_measures", False) and hasattr(alg, "elites") else None


def archive_figure(alg, descriptors: list, out: str) -> str | None:
    """Draw a two-descriptor archive as a map (colour = objective of each cell's elite, empty cells blank); returns
    the file written, or None if the archive is not a two-axis grid. Why: the archive is the result of a QD run."""
    dims = getattr(alg, "dims", None)
    ranges = getattr(alg, "measure_ranges", None)
    if not dims or len(dims) != 2 or not ranges or len(ranges) != 2:
        return None
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    grid = np.full((dims[1], dims[0]), np.nan)
    for e in alg.elites():
        ix = [
            min(d - 1, max(0, int((m - lo) / (hi - lo) * d)))
            for m, (lo, hi), d in zip(e["measures"], ranges, dims)
        ]  # fmt: skip
        grid[ix[1], ix[0]] = e["objective"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    (x0, x1), (y0, y1) = ranges
    im = ax.imshow(grid, origin="lower", aspect="auto", extent=(x0, x1, y0, y1), cmap="viridis")
    fig.colorbar(im, ax=ax, label="objective of the cell's elite")
    names = list(descriptors) + ["", ""]
    ax.set_xlabel(names[0] or "descriptor 1")
    ax.set_ylabel(names[1] or "descriptor 2")
    n = int(np.isfinite(grid).sum())
    ax.set_title(f"Archive: {n} of {dims[0] * dims[1]} cells filled", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def write_readme(out_dir: str, cfg: dict, meta: dict, summary: dict, figures: list, files: list, last_gen=None) -> str:
    """Write the results README from the template's sections; returns its text. ``last_gen``: the run's last
    generation record (archive size and QD score for quality-diversity runs)."""
    letters = _board_letters()
    date = (meta.get("started") or "")[:10] or dt.date.today().isoformat()
    backend = cfg.get("backend", {}) or {}
    serials = (cfg.get("boards") or {}).get("serials") or []
    boards = ", ".join(f"board {letters[s]}" if s in letters else s for s in serials) or "—"
    hours = summary.get("elapsed", 0) / 3600
    question = (cfg.get("notes") or "").strip() or QUESTION_TODO
    descs = cfg.get("descriptors") or []
    cmd = " ".join(meta.get("command") or []) or f"bgm run {meta.get('config_source') or 'config.yaml'}"
    run_on = (
        "no boards — the software model (`sim` backend)"
        if backend.get("name") == "sim"
        else f"{boards}; {FIRMWARE.get(backend.get('name'), backend.get('name', '?'))}"
    )
    setup = [
        f"- **Where:** {run_on}.",
        f"- **Mode:** {_component(cfg['mode'])}; "
        + ("clocked." if cfg.get("clocked", True) else "clockless (no clock, registers disabled)."),
        f"- **Task:** {_component(cfg['task'])}.",
        f"- **Algorithm:** {_component(cfg['algorithm'])}"
        + (f"; behaviour descriptors {', '.join(f'`{d}`' for d in descs)}." if descs else "."),
        f"- **Backend:** {_component(backend)}.",
        f"- **Seed and budget:** seed {cfg.get('seed')}; {_budget(cfg.get('budget') or {})}.",
        f"- **When and which code:** started {meta.get('started', '?')}; git {meta.get('git', '?')}"
        f" (bgm {meta.get('bgm', '?')}). Repeat it with [`reproduce.sh`](reproduce.sh). The command was:",
        "",
        "```bash",
        cmd,
        "```",
    ]
    rows = [
        ("generations / evaluations", f"{summary.get('generations', 0):,} / {summary.get('evaluations', 0):,}"),
        ("evaluation time", f"{hours:.2f} h" if hours >= 1 else f"{hours * 60:.1f} min"),
        ("best training fitness", f"{summary.get('best_train', float('nan')):.4f}"),
        ("held-out fitness of the best genome", f"**{summary.get('heldout', float('nan')):.4f}**"),
        ("solved", "**yes**" if summary.get("solved") else "no"),
    ]
    if last_gen and "elites" in last_gen:
        rows.append(("archive: elites / QD score", f"{last_gen['elites']:,} / {last_gen.get('qd_score', 0):.2f}"))
    if summary.get("health"):
        h = summary["health"]
        rows.append(("board health check after the run", "passed" if all(h.values()) else f"FAILED: {h}"))
    alt = {
        "fitness.png": "Best and median training fitness and held-out fitness of the best genome per generation",
        "archive.png": "The quality-diversity archive: one cell per combination of behaviour bins, coloured by the "
        "objective of its elite",
    }
    lines = [
        f"# {cfg.get('name', 'run')} ({date})",
        "",
        "<!-- Written by `bgm results` from the run's files (src/bgm/recorder/results.py). Every number below comes",
        "     from the data; only the Question (from the config's notes:) and the Conclusion need a person.",
        "     Rule 6 of docs/guide/contributing.md; template: results/TEMPLATE.md. -->",
        "",
        f"**Question.** {question}",
        "",
        "**Setup.**",
        "",
        *setup,
        "",
        "## Result",
    ]
    for fig in figures:
        lines += [f"![{alt.get(fig, fig)}]({fig})", ""]
    lines += ["| | |", "|---|---|"] + [f"| {k} | {v} |" for k, v in rows] + [""]
    lines += [f"**Conclusion.** {CONCLUSION_TODO}", "", "## Files", "| File | What |", "|---|---|"]
    lines += [f"| [`{f}`]({f}) | {FILE_NOTES.get(f, '')} |" for f in files]
    text = "\n".join(lines) + "\n"
    with open(os.path.join(out_dir, "README.md"), "w") as f:
        f.write(text)
    return text


def make_results(run_dir: str, out_dir: str, force: bool = False) -> dict:
    """Create ``out_dir`` from ``run_dir``: copy the files worth keeping, draw the figures, write the README.
    Returns {"files": [...], "readme": path, "index_row": the row to add to results/README.md}."""
    rec = Recorder(run_dir)
    for need in ("config.yaml", "summary.json"):
        if not os.path.exists(rec.file(need)):
            raise FileNotFoundError(f"{run_dir}: no {need} — is the run finished?")
    os.makedirs(out_dir, exist_ok=True)
    readme = os.path.join(out_dir, "README.md")
    if os.path.exists(readme) and not force:
        raise FileExistsError(f"{readme} exists (written by hand?); use --force to replace it")
    files = []
    for name in KEEP:
        if os.path.exists(rec.file(name)):
            shutil.copy2(rec.file(name), os.path.join(out_dir, name))
            files.append(name)
    cfg = yaml.safe_load(open(rec.file("config.yaml")))
    meta = json.load(open(rec.file("meta.json"))) if os.path.exists(rec.file("meta.json")) else {}
    summary = json.load(open(rec.file("summary.json")))
    figures = []
    try:  # figures need the optional extra `plot` (matplotlib); without it the README is written without them
        import matplotlib  # noqa: F401

        can_plot = True
    except ImportError:
        can_plot = False
    if can_plot and rec.read_jsonl("generations.jsonl"):
        from bgm.recorder.report import plot

        plot(run_dir, os.path.join(out_dir, "fitness.png"))
        figures.append("fitness.png")
    alg = _load_qd(run_dir)
    if alg is not None:
        with open(os.path.join(out_dir, "elites.json"), "w") as f:
            json.dump({"descriptors": cfg.get("descriptors") or [], "elites": alg.elites()}, f)
        files.append("elites.json")
        if can_plot and archive_figure(alg, cfg.get("descriptors") or [], os.path.join(out_dir, "archive.png")):
            figures.append("archive.png")
    files += figures
    gens = rec.read_jsonl("generations.jsonl")
    write_readme(out_dir, cfg, meta, summary, figures, files, gens[-1] if gens else None)
    folder = os.path.basename(out_dir.rstrip("/"))
    row = (
        f"| [`{folder}`]({folder}/README.md) | {cfg.get('name')}: held-out {summary.get('heldout', 0):.3f}"
        f"{', solved' if summary.get('solved') else ''} | <journal entry> |"
    )
    return {"files": files, "readme": readme, "index_row": row, "figures": can_plot}
