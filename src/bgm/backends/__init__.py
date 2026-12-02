"""Evaluation backends (``get_backend(name, **kw)``): sim; stream and tone (iCEFARM) in M6."""

from bgm.backends import sim  # noqa: F401
from bgm.backends.base import BACKENDS, Evaluation, get_backend, register_backend

__all__ = ["BACKENDS", "Evaluation", "get_backend", "register_backend"]
