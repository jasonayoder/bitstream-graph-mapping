"""Board names of the local lab: configs may name a board by its letter (``boards: {serials: [I]}``) instead of its
serial. The letters come from ``lab/<lab>/boards.yaml`` (the only place serials are listed):

- ``BGM_BOARDS=<path to boards.yaml>`` selects the file directly;
- otherwise ``lab/<BGM_LAB>/boards.yaml`` in the repository (``BGM_LAB`` defaults to ``yatima``).

Serials (16 hex digits) pass through unchanged, so old configs keep working."""

from __future__ import annotations

import os
import re

import yaml

SERIAL = re.compile(r"^[0-9A-F]{16}$")
_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def boards_file() -> str:
    """Path of the board list: ``$BGM_BOARDS`` if set, else ``lab/<BGM_LAB or yatima>/boards.yaml`` in the
    repository."""
    if os.environ.get("BGM_BOARDS"):
        return os.environ["BGM_BOARDS"]
    return os.path.join(_REPO, "lab", os.environ.get("BGM_LAB", "yatima"), "boards.yaml")


def load_boards(path: str | None = None) -> dict:
    """-> {letter: {"serial": ..., ...}} (empty if the file does not exist)."""
    p = path or boards_file()
    if not os.path.exists(p):
        return {}
    return (yaml.safe_load(open(p)) or {}).get("boards", {}) or {}


def resolve_serial(name: str, boards: dict | None = None) -> str:
    """A serial stays as it is; a board letter becomes its serial. Unknown names raise ValueError."""
    if SERIAL.match(name):
        return name
    b = load_boards() if boards is None else boards
    if name in b:
        return str(b[name]["serial"])
    raise ValueError(f"unknown board {name!r}: not a serial and not a letter in {boards_file()} (known: {sorted(b)})")
