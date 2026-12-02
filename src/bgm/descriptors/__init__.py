"""QD descriptors: registry + built-ins (``get_descriptors(names)``, ``compute(descs, ctx)``)."""

from bgm.descriptors.registry import DESCRIPTORS, Context, Descriptor, compute, get_descriptors, register_descriptor

__all__ = ["DESCRIPTORS", "Context", "Descriptor", "compute", "get_descriptors", "register_descriptor"]
