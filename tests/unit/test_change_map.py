"""The dependency map (tools/repo/change_map.yaml, binding rule 7 of docs/guide/contributing.md): it is well formed,
its readable page is generated from it and current, and a firmware change is matched to the firmware area. Why: a
stale or broken map would silently stop reminding us what a change affects."""

from __future__ import annotations

import os
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.join(ROOT, "tools", "repo", "change_map.py")


def test_map_is_well_formed():
    """Every area has an id, a name, a reason, file patterns, places to check and a done condition."""
    m = yaml.safe_load(open(os.path.join(ROOT, "tools", "repo", "change_map.yaml")))
    assert m["always"] and m["questions"]
    ids = [a["id"] for a in m["areas"]]
    assert len(ids) == len(set(ids))
    for a in m["areas"]:
        assert a["name"] and a["why"] and a["when"] and a["check"] and a["done"], a["id"]


def test_page_is_current():
    """docs/guide/change-map.md equals what the tool generates from the YAML (edit the YAML, then --write-page)."""
    r = subprocess.run([sys.executable, TOOL, "--check-page"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout


def test_firmware_change_lists_firmware_area_and_questions():
    """A changed firmware file brings up the firmware area, the always-steps and the questions for the user."""
    r = subprocess.run([sys.executable, TOOL, "firmware/clocked-digital-stream/main.cpp"], capture_output=True,
                       text=True, cwd=ROOT, check=True)  # fmt: skip
    assert "== Firmware" in r.stdout and "ASK the user" in r.stdout and "== Every change" in r.stdout
    assert "== bgm hardware backends" not in r.stdout
