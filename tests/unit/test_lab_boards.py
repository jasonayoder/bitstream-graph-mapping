"""Board names of the lab (``bgm.config.lab``): letters, ``all`` and boards marked ``removed``. Why: one board will
leave the lab (user, 2026-12-17); configs that say ``all`` must keep working, old results must still map serials to
letters, and naming a removed board must fail clearly instead of waiting for a board that is not there."""

from __future__ import annotations

import pytest

from bgm.config.lab import active_letters, expand_names, resolve_serial

BOARDS = {
    "A": {"serial": "0000000000000001"},
    "B": {"serial": "0000000000000002", "removed": "2026-12-18"},
    "C": {"serial": "0000000000000003"},
}


def test_all_means_boards_not_removed():
    """``all`` expands to the active letters only, in order; other names pass through."""
    assert active_letters(BOARDS) == ["A", "C"]
    assert expand_names(["all"], BOARDS) == ["A", "C"]
    assert expand_names(["C", "0000000000000009"], BOARDS) == ["C", "0000000000000009"]


def test_removed_letter_is_refused_but_serials_pass():
    """A removed board's letter raises (naming the alternatives); its serial and active letters resolve."""
    with pytest.raises(ValueError, match="removed"):
        resolve_serial("B", BOARDS)
    assert resolve_serial("A", BOARDS) == "0000000000000001"
    assert resolve_serial("0000000000000002", BOARDS) == "0000000000000002"


def test_config_with_all(tmp_path, monkeypatch):
    """A config's ``boards.serials: [all]`` becomes the serials of the active boards."""
    import yaml

    from bgm.config.schema import Boards

    f = tmp_path / "boards.yaml"
    f.write_text(yaml.safe_dump({"boards": BOARDS}))
    monkeypatch.setenv("BGM_BOARDS", str(f))
    assert Boards(serials=["all"]).serials == ["0000000000000001", "0000000000000003"]
