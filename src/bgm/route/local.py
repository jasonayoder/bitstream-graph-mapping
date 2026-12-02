"""Local-track assignment inside one logic tile (exact backtracking search).

A requirement is (lc, pins, src): LUT input pin of logic cell ``lc`` (one of ``pins``) must read ``src``, where src is
(dx, dy, lc') for an LC output (own tile: dx = dy = 0) or ("fixed", track) for a track already carrying a signal
(e.g. a span arriving on a reserved track). Tracks carry one source; pins of an LC are distinct.
"""

from __future__ import annotations

from bgm.chip.tables import tables


def candidates(src) -> list[str]:
    if isinstance(src, tuple) and src and src[0] == "fixed":
        return [src[1]]
    return tables().sig_tracks.get(src, [])


def solve(reqs, avoid=frozenset(), reserved=None):
    """reqs: [(lc, pins, src)]. Returns {(lc, pin): (track, src)} or None.
    avoid: tracks not usable by LC-output sources; reserved: {track: src} fixed beforehand."""
    t = tables()
    order = sorted(range(len(reqs)), key=lambda i: len(reqs[i][1]) * max(1, len(candidates(reqs[i][2]))))
    used = dict(reserved or {})
    used_p: set = set()
    out: dict = {}

    def bt(i):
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
