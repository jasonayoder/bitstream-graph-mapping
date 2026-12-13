"""Reproducible runs and the results script (WORKLOG item 12): ``bgm run`` keeps the original YAML, the command and
a ``reproduce.sh``; ``bgm results`` turns a finished run into a results folder whose README states the data's facts,
takes the question from the config's ``notes:`` and leaves the conclusion to a person. Simulation only, small runs."""

from __future__ import annotations

import json
import os

import pytest
import yaml

from bgm.cli import main

try:
    import matplotlib  # noqa: F401

    HAVE_MPL = True
except ImportError:
    HAVE_MPL = False

EXAMPLE = os.path.join(os.path.dirname(__file__), "..", "..", "examples", "01_sim_delay_line.yaml")


def _run(tmp_path, notes=None):
    """Run example 01 briefly through the command line into tmp_path/runs; return the run directory."""
    args = ["run", EXAMPLE, "--set", f"recorder.root={tmp_path / 'runs'}", "--set", "budget.evaluations=400"]
    if notes:
        args += ["--set", f"notes={json.dumps(notes)}"]
    assert main(args) == 0
    (run,) = (tmp_path / "runs").iterdir()
    return run


def test_run_keeps_original_yaml_command_and_reproduce(tmp_path):
    """The run directory holds the YAML as written (byte for byte), the exact command and overrides, and a
    reproduce.sh that runs the saved resolved config from the script's own folder."""
    run = _run(tmp_path)
    assert (run / "config.original.yaml").read_bytes() == open(EXAMPLE, "rb").read()
    meta = json.loads((run / "meta.json").read_text())
    assert meta["command"][:3] == ["bgm", "run", EXAMPLE] and "budget.evaluations=400" in meta["overrides"]
    assert os.path.samefile(meta["config_source"], EXAMPLE)
    rep = (run / "reproduce.sh").read_text()
    assert os.access(run / "reproduce.sh", os.X_OK) and 'bgm run "$HERE/config.yaml"' in rep and meta["git"] in rep
    # the saved resolved config reproduces the same settings
    assert yaml.safe_load((run / "config.yaml").read_text())["budget"]["evaluations"] == 400


def test_results_folder_and_readme(tmp_path):
    """bgm results copies the files worth keeping, draws the fitness figure and writes a README: question from
    notes:, setup and numbers from the data, a marked conclusion placeholder; it never overwrites a README."""
    run = _run(tmp_path, notes="Does the GA solve a 2-cycle delay line within 400 evaluations?")
    out = tmp_path / "results" / "2026-01-01_test"
    assert main(["results", str(run), str(out)]) == 0
    for f in ("README.md", "config.yaml", "config.original.yaml", "reproduce.sh", "summary.json"):
        assert (out / f).exists(), f
    if HAVE_MPL:  # figures need the optional extra `plot`; CI's fast job runs without it
        assert (out / "fitness.png").exists()
    assert not (out / "evaluations.jsonl").exists() and not (out / "checkpoint.pkl").exists()
    text = (out / "README.md").read_text()
    summary = json.loads((run / "summary.json").read_text())
    assert "**Question.** Does the GA solve a 2-cycle delay line within 400 evaluations?" in text
    assert f"{summary['heldout']:.4f}" in text and "`delay-line` (d = 2)" in text
    assert ("![" in text) == HAVE_MPL
    assert "<CONCLUSION" in text and "## Files" in text
    with pytest.raises(FileExistsError):
        main(["results", str(run), str(out)])
    assert main(["results", str(run), str(out), "--force"]) == 0


def test_results_question_placeholder_without_notes(tmp_path):
    """Without notes: the README asks for the question instead of inventing one."""
    run = _run(tmp_path)
    out = tmp_path / "res"
    assert main(["results", str(run), str(out)]) == 0
    assert "<QUESTION" in (out / "README.md").read_text()
