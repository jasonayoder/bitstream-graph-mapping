"""The net tracer: given a wire, find what drives it, by following the switches that are switched ON.

Starting from a wire (e.g. a LUT input), the tracer walks backwards through every active buffer and routing switch —
across span wires and tiles — until it reaches a logic cell's output or an IO cell's input. The read-back check
(``phenotype/verify.py``) uses it to confirm that every LUT input of a compiled genome is driven by exactly the
source the mode intended. It replaced the legacy decompiler, which could not follow span wires (journal 14, first
evolution in Thompson mode, issue 4)."""

from __future__ import annotations

import re

from bgm.chip.env import active_entries


class Tracer:
    """Traces drivers in one configuration ``ic``; caches the active switches per tile and the net of each wire, so
    tracing many wires of the same configuration is fast."""

    def __init__(self, ic):
        """Remember the configuration and start empty caches."""
        self.ic = ic
        self._act: dict = {}
        self._net: dict = {}

    def active(self, x, y):
        """The switches that are ON in tile (x, y) (cached)."""
        if (x, y) not in self._act:
            self._act[(x, y)] = active_entries(self.ic, x, y)
        return self._act[(x, y)]

    def net(self, seg):
        """All segments that form the same physical wire as ``seg`` (cached)."""
        if seg not in self._net:
            segs = frozenset(self.ic.expand_net(seg))
            for s in segs:
                self._net[s] = segs
            self._net.setdefault(seg, segs)
        return self._net[seg]

    def driver(self, x, y, wire, limit=60):
        """(x, y, lc) of the driving LC, 'io:(x, y, z)' for an IO input, or None if undriven."""
        ic = self.ic
        start = self.net((x, y, wire))
        seen, frontier = {start}, [start]
        valid = set(ic.logic_tiles) | set(ic.ramb_tiles) | set(ic.ramt_tiles) | set(ic.io_tiles)
        for _ in range(limit):
            nxt = []
            for net in frontier:
                for sx, sy, nm in net:
                    m = re.match(r"lutff_(\d)/out$", nm)
                    if m:
                        return (sx, sy, int(m.group(1)))
                    m = re.match(r"io_(\d)/D_IN_0$", nm)
                    if m:
                        return f"io:{(sx, sy, int(m.group(1)))}"
                for tx, ty in {(a, b) for a, b, _ in net}:
                    if (tx, ty) not in valid:
                        continue
                    for e in self.active(tx, ty):
                        if (tx, ty, e[3]) in net:
                            cand = (tx, ty, e[2])
                        elif e[1] == "routing" and (tx, ty, e[2]) in net:
                            cand = (tx, ty, e[3])
                        else:
                            continue
                        n2 = self.net(cand)
                        if n2 not in seen:
                            seen.add(n2)
                            nxt.append(n2)
            if not nxt:
                return None
            frontier = nxt
        return None
