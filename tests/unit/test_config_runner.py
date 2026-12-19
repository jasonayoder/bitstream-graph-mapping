"""Config validation, recorder, and an end-to-end sim run with checkpoint/resume."""

import json
import os

import pytest
import yaml

from bgm.config import load_config
from bgm.recorder import genome_hex, hex_genome
from bgm.scheduler import Runner

BASE = {
    "name": "t",
    "seed": 3,
    "mode": {"name": "twoin", "params": {"preset": "fabric8"}},
    "task": {"name": "delay-line", "params": {"d": 2}},
    "algorithm": {"name": "thompson_ga", "params": {"pop": 8}},
    "backend": {"name": "sim", "params": {"settle_iters": 10}},
    "budget": {"generations": 4},
    "validate_every": 2,
}


def write(tmp_path, cfg, name="c.yaml"):
    p = tmp_path / name
    p.write_text(yaml.safe_dump(cfg))
    return str(p)


def test_config_validation(tmp_path):
    cfg = load_config(write(tmp_path, BASE), ["algorithm.params.pop=12", f"recorder.root={tmp_path}"])
    assert cfg.algorithm.params["pop"] == 12
    bad = [
        dict(BASE, task={"name": "nope"}),
        dict(BASE, algorithm={"name": "map_elites"}),  # QD without descriptors
        dict(BASE, budget={}),
        dict(BASE, backend={"name": "sim"}, descriptors=["no_such"]),
        dict(BASE, unknown_key=1),
        dict(BASE, schedule="async"),
    ]
    for b in bad:
        with pytest.raises(ValueError):
            load_config(write(tmp_path, b))


def test_genome_hex_roundtrip():
    for n in (1, 5, 64, 577):
        g = [(i * 7) % 3 % 2 for i in range(n)]
        assert hex_genome(genome_hex(g)) == g


def test_run_and_resume_identical(tmp_path):
    cfg = load_config(write(tmp_path, BASE), [f"recorder.root={tmp_path}/a"])
    full = Runner.start(cfg, log=lambda s: None)
    sf = full.run()
    part_cfg = load_config(write(tmp_path, BASE), [f"recorder.root={tmp_path}/b", "budget.generations=2"])
    part = Runner.start(part_cfg, log=lambda s: None)
    part.run()
    # extend the budget in the saved config and resume
    p = os.path.join(part.rec.path, "config.yaml")
    c = yaml.safe_load(open(p))
    c["budget"]["generations"] = 4
    yaml.safe_dump(c, open(p, "w"))
    sr = Runner.resume(part.rec.path, log=lambda s: None).run()
    assert sf["best_genome"] == sr["best_genome"] and sf["best_train"] == sr["best_train"]
    files = set(os.listdir(full.rec.path))
    assert {
        "config.yaml",
        "meta.json",
        "generations.jsonl",
        "evaluations.jsonl",
        "validation.jsonl",
        "checkpoint.pkl",
        "best.json",
        "summary.json",
    } <= files
    assert len(full.rec.read_jsonl("evaluations.jsonl")) == 4 * 8
    assert json.load(open(os.path.join(full.rec.path, "summary.json")))["generations"] == 4


def test_reference_seeded_run_solves(tmp_path):
    cfg = load_config(
        write(tmp_path, dict(BASE, seed_references=True)), [f"recorder.root={tmp_path}", "budget.generations=1"]
    )
    s = Runner.start(cfg, log=lambda s: None).run()
    assert s["solved"] and s["heldout"] == 1.0


def test_qd_run_with_descriptors(tmp_path):
    c = dict(
        BASE,
        algorithm={"name": "map_elites", "params": {"dims": [4, 4], "batch_size": 8}},
        descriptors=["registered_fraction", "toggle_rate"],
    )
    cfg = load_config(write(tmp_path, c), [f"recorder.root={tmp_path}"])
    r = Runner.start(cfg, log=lambda s: None)
    r.run()
    assert r.alg.stats()["elites"] >= 1


def test_report(tmp_path):
    pytest.importorskip("matplotlib")
    from bgm.recorder.report import plot, summarize

    cfg = load_config(write(tmp_path, BASE), [f"recorder.root={tmp_path}"])
    r = Runner.start(cfg, log=lambda s: None)
    r.run()
    text = summarize(r.rec.path)
    assert "task: delay-line" in text and "generations 4" in text and "held-out" in text
    out = plot(r.rec.path)
    assert os.path.getsize(out) > 1000


def test_tone_analog_full_run_in_sim(tmp_path):
    c = {
        "name": "ta",
        "seed": 1,
        "mode": {"name": "thompson"},
        "task": {
            "name": "tone-analog",
            "params": {"blocks": 1, "seg_us": 20000, "settle_us": 1000, "heldout_blocks": 2},
        },
        "algorithm": {"name": "thompson_ga", "params": {"pop": 4}},
        "backend": {"name": "sim", "params": {"tone_hz": 50000}},
        "budget": {"generations": 2},
        "validate_every": 1,
    }
    cfg = load_config(write(tmp_path, c), [f"recorder.root={tmp_path}"])
    s = Runner.start(cfg, log=lambda s: None).run()
    assert s["generations"] == 2 and "heldout" in s


def test_oscillation_penalty(tmp_path):
    c = dict(
        BASE,
        algorithm={"name": "thompson_ga", "params": {"pop": 16}},
        budget={"generations": 2},
        oscillation={"policy": "penalize", "value": -1.0},
        mode={"name": "twoin", "params": {"preset": "fabric8", "inputs": "news_own_zero"}},
    )
    cfg = load_config(write(tmp_path, c), [f"recorder.root={tmp_path}"])
    r = Runner.start(cfg, log=lambda s: None)
    r.run()
    ev = r.rec.read_jsonl("evaluations.jsonl")
    osc = [e for e in ev if e["info"].get("converged") is False]
    assert osc and all(e["fitness"] == -1.0 and "unpenalized" in e["metrics"] for e in osc)
    assert all(e["fitness"] != -1.0 for e in ev if e["info"].get("converged"))


def test_analog_digital_backend_checks(tmp_path):
    ta = dict(BASE, mode={"name": "thompson"}, task={"name": "tone-analog"}, boards={"serials": ["0000000000000000"]})
    for bad in (
        dict(ta, backend={"name": "clocked-digital-stream"}),
        dict(ta, backend={"name": "sim"}, descriptors=["toggle_rate"]),
        dict(BASE, backend={"name": "timed-analog-measurement"}, boards={"serials": ["0000000000000000"]}),
    ):
        with pytest.raises(ValueError):
            load_config(write(tmp_path, bad))


def test_board_letters(tmp_path, monkeypatch):
    from bgm.config.lab import resolve_serial

    bf = tmp_path / "boards.yaml"
    bf.write_text("boards:\n  A: {serial: C47D0549D1C3DCA2}\n  I: {serial: 28D025075881B72E, analog: true}\n")
    monkeypatch.setenv("BGM_BOARDS", str(bf))
    assert resolve_serial("I") == "28D025075881B72E"
    assert resolve_serial("0DD72323B12CBB01") == "0DD72323B12CBB01"  # serials pass through
    with pytest.raises(ValueError, match="unknown board"):
        resolve_serial("Z")
    cfg = {**BASE, "backend": {"name": "clocked-digital-stream", "params": {}}, "boards": {"serials": ["A", "I"]}}
    c = load_config(write(tmp_path, cfg))
    assert c.boards.serials == ["C47D0549D1C3DCA2", "28D025075881B72E"]


def test_repo_boards_file_resolves_all_letters():
    """Every board still in the lab resolves to a 16-digit serial; a board marked ``removed`` is refused by letter
    but keeps a valid serial in the file (old results map serials to letters through it)."""
    from bgm.config.lab import SERIAL, active_letters, load_boards, resolve_serial

    b = load_boards()
    if not b:
        pytest.skip("no lab boards.yaml in this checkout")
    assert all(len(resolve_serial(k)) == 16 for k in active_letters(b))
    assert all(SERIAL.match(str(v["serial"])) for v in b.values())
    for k in set(b) - set(active_letters(b)):
        with pytest.raises(ValueError, match="removed"):
            resolve_serial(k)


def test_former_backend_names_still_load():
    """Configs written before the 2026-12-12 rename (backend `tone` / `stream`) load under the new names, so old run
    directories can still be resumed."""
    from bgm.backends import BACKEND_ALIASES, BACKENDS, canonical_backend
    from bgm.config.schema import RunConfig

    assert canonical_backend("tone") == "timed-analog-measurement"
    assert canonical_backend("stream") == "clocked-digital-stream"
    assert all(new in BACKENDS for new in BACKEND_ALIASES.values())
    cfg = RunConfig.model_validate(
        {**BASE, "task": {"name": "delay-line"}, "backend": {"name": "stream"}, "boards": {"serials": ["A"]}}
    )
    assert cfg.backend.name == "clocked-digital-stream"
