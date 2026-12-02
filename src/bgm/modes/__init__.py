"""Fabric modes: layout, genome codec, phenotype decode, templates (``get_mode(name, **options)``)."""

from bgm.modes import twoin  # noqa: F401  (registers the mode)
from bgm.modes.base import MODES, Mode, get_mode, register

__all__ = ["MODES", "Mode", "get_mode", "register"]
