"""Package smoke tests (milestone M1, the package skeleton): imports, version, the `bgm info` command."""

import importlib

import pytest

SUBPACKAGES = [
    "config",
    "chip",
    "route",
    "modes",
    "phenotype",
    "models",
    "tasks",
    "descriptors",
    "algorithms",
    "backends",
    "scheduler",
    "recorder",
]


def test_version():
    import bgm

    assert bgm.__version__.startswith("0.1")


@pytest.mark.parametrize("name", SUBPACKAGES)
def test_subpackages_import(name):
    importlib.import_module(f"bgm.{name}")


def test_cli_info(capsys):
    from bgm.cli import main

    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "bgm 0.1" in out and "ribs 0.12.2" in out
