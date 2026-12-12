"""Evaluation backends (``get_backend(name, **kw)``): sim (the model), and on iCEFARM boards clocked-digital-stream,
timed-analog-measurement and varmax (formerly also called "stream" and "tone"; those names still work)."""

from bgm.backends import icefarm, sim  # noqa: F401
from bgm.backends.base import BACKEND_ALIASES, BACKENDS, Evaluation, canonical_backend, get_backend, register_backend

__all__ = ["BACKENDS", "BACKEND_ALIASES", "Evaluation", "canonical_backend", "get_backend", "register_backend"]
