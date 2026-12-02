"""Evaluation backends (``get_backend(name, **kw)``): sim, stream and tone (iCEFARM)."""

from bgm.backends import icefarm, sim  # noqa: F401
from bgm.backends.base import BACKENDS, Evaluation, get_backend, register_backend

__all__ = ["BACKENDS", "Evaluation", "get_backend", "register_backend"]
