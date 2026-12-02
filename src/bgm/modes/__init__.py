"""Fabric modes: layout, genome codec, phenotype decode, templates (``get_mode(name, **options)``)."""

from bgm.modes import lutgrid, thompson, twoin  # noqa: F401  (register the modes)
from bgm.modes.base import MODES, Mode, get_mode, register

__all__ = ["MODES", "Mode", "get_mode", "register"]
