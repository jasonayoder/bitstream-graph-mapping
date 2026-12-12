"""Local-track assignment inside one logic tile (exact backtracking search).

Inside a logic tile, a logic cell's LUT inputs cannot read a neighbour directly: the signal must first be put on
one of the tile's *local tracks*, and each LUT input can only reach some of the tracks. Choosing which track
carries which signal so that every node gets its inputs is a small puzzle; ``solve`` finds an assignment exactly
(or proves there is none).

A requirement is ``(lc, pins, src)``: one of the LUT input ``pins`` of logic cell ``lc`` must read ``src``, where
src is ``(dx, dy, lc')`` for a logic cell's output (own tile: dx = dy = 0) or ``("fixed", track)`` for a track
that already carries a signal (e.g. a long wire arriving on a reserved track). A track carries one source; the
pins of an LC are distinct."""

from __future__ import annotations

from bgm.chip.tables import tables


def candidates(src) -> list[str]:
    """The local tracks that can carry ``src`` (the reserved track itself for a fixed source)."""
    if isinstance(src, tuple) and src and src[0] == "fixed":
        return [src[1]]
    return tables().sig_tracks.get(src, [])


def solve(reqs, avoid=frozenset(), reserved=None):
    """Assign every requirement a LUT pin and a local track; returns {(lc, pin): (track, src)} or None if impossible.

    reqs: [(lc, pins, src)]. avoid: tracks not usable by LC-output sources; reserved: {track: src} fixed beforehand.
    Requirements with the fewest options are placed first, which keeps the search small."""
    t = tables()
    order = sorted(range(len(reqs)), key=lambda i: len(reqs[i][1]) * max(1, len(candidates(reqs[i][2]))))
    used = dict(reserved or {})
    used_p: set = set()
    out: dict = {}

    def bt(i):
        """Backtracking step: assign requirement number ``i`` (in most-constrained-first order) to a free pin and a
        compatible track, then try the rest; undo and try the next option on failure."""
        if i == len(order):
            return True
        lc, pins, src = reqs[order[i]]
        fixed = isinstance(src, tuple) and src and src[0] == "fixed"
        for p in pins:
            if (lc, p) in used_p:
                continue
            for tr in candidates(src):
                if tr not in t.lcin[(lc, p)] or (not fixed and tr in avoid):
                    continue
                if tr in used and used[tr] != src:
                    continue
                new = tr not in used
                used[tr] = src
                used_p.add((lc, p))
                out[(lc, p)] = (tr, src)
                if bt(i + 1):
                    return True
                used_p.discard((lc, p))
                del out[(lc, p)]
                if new:
                    del used[tr]
        return False

    return dict(out) if bt(0) else None
