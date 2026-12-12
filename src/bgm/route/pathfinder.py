"""PathFinder: a congestion-negotiating router over span wires, for the fixed long paths of a template.

Some connections of a fabric layout cannot use neighbour wiring: for example, a node next to one of the chip's RAM
columns must reach the node on the other side, so the signal travels on a *span* wire across the column. Several
such paths must be found at once without sharing any wire. PathFinder (McMurchie and Ebeling, 1995) routes every
signal on its cheapest path, then repeatedly makes over-used wires more expensive (present congestion grows each
round, history accumulates) until no wire is shared. The graphs are restricted to the given tiles and their
adjacency lists are sorted, so the result is the same on every run. Ported from the legacy grid_study.py."""

from __future__ import annotations

import heapq
from collections import defaultdict

from bgm.chip.env import empty_chip
from bgm.route.nets import net_id


def _family(w: str):
    """Direction family of a span wire name: ``h`` (horizontal), ``v`` (vertical) or None (not a span)."""
    if w.startswith(("sp4_h", "sp12_h")):
        return "h"
    if w.startswith(("sp4_v", "sp4_r_v", "sp12_v")):
        return "v"
    return None


def _freeze(adj) -> dict:
    """Sorted adjacency lists: deterministic routes (set order depends on the string hash seed)."""
    return {k: sorted(v, key=repr) for k, v in adj.items()}


def row_graph(y: int, x0: int, x1: int) -> dict:
    """Net graph of row y, tiles x0..x1, horizontal spans only: LC outputs -> spans -> spans -> local tracks
    (legacy grid_study.row_graph, made deterministic)."""
    ic = empty_chip()
    adj: dict = defaultdict(set)

    def ok(w):
        """Wire names usable in a row graph: horizontal spans, local tracks and logic-cell pins."""
        return w.startswith(("sp4_h", "sp12_h", "local_g", "lutff_"))

    for x in range(x0, x1 + 1):
        if (x, y) not in ic.logic_tiles and (x, y) not in ic.ramb_tiles and (x, y) not in ic.ramt_tiles:
            continue
        for e in ic.tile_db(x, y):
            if e[1] not in ("buffer", "routing"):
                continue
            s, d = e[2], e[3]
            if not (ok(s) and ok(d)) or s.startswith("local_g") or d.startswith("lutff_"):
                continue
            a, b = net_id(x, y, s), net_id(x, y, d)
            adj[a].add((b, (x, y, e[1], s, d)))
            if e[1] == "routing":
                adj[b].add((a, (x, y, e[1], d, s)))
    return _freeze(adj)


def region_graph(xs, ys, families=("h",), mixed=False) -> dict:
    """Directed net graph: LC outputs -> spans (given families) -> spans -> local tracks.
    Edge values are (dst net, step) with step = (x, y, kind, src name, dst name)."""
    ic = empty_chip()
    adj: dict = defaultdict(set)
    for x in xs:
        for y in ys:
            if (x, y) not in ic.logic_tiles and (x, y) not in ic.ramb_tiles and (x, y) not in ic.ramt_tiles:
                continue
            for e in ic.tile_db(x, y):
                if e[1] not in ("buffer", "routing"):
                    continue
                s, d = e[2], e[3]
                fs, fd = _family(s), _family(d)
                ok = (
                    (s.startswith("lutff_") and s.endswith("/out") and fd in families)
                    or (fs in families and fd in families and (fs == fd or mixed))
                    or (fs in families and d.startswith("local_g"))
                )
                if not ok:
                    continue
                a, b = net_id(x, y, s), net_id(x, y, d)
                adj[a].add((b, (x, y, e[1], s, d)))
                if e[1] == "routing":
                    adj[b].add((a, (x, y, e[1], d, s)))
    return _freeze(adj)


def pathfinder(adj, signals, blocked, iters=60, growth=1.6):
    """signals: [(source net, [target nets])]; blocked: nets not usable (except as a signal's own target).
    Returns [(nets, steps)] per signal with pairwise-disjoint nets, or None."""
    hist: dict = defaultdict(float)
    routes: list = [None] * len(signals)
    for it in range(iters):
        occ: dict = defaultdict(int)
        for r in routes:
            if r:
                for n in r[0]:
                    occ[n] += 1
        pres = 0.5 * (growth**it)
        for k, (src, targets) in enumerate(signals):
            if routes[k]:
                for n in routes[k][0]:
                    occ[n] -= 1
            tg = set(targets) - blocked
            dist, prev, pq = {src: 0.0}, {}, [(0.0, src)]
            found = None
            while pq:
                d, n = heapq.heappop(pq)
                if d > dist.get(n, 1e18):
                    continue
                if n in tg:
                    found = n
                    break
                for m, step in adj.get(n, ()):
                    if m in blocked and m not in tg:
                        continue
                    c = d + 1 + hist[m] + pres * occ[m]
                    if c < dist.get(m, 1e18):
                        dist[m], prev[m] = c, (n, step)
                        heapq.heappush(pq, (c, m))
            if found is None:
                return None
            nets, steps, n = [found], [], found
            while n != src:
                n, st = prev[n]
                steps.append(st)
                nets.append(n)
            routes[k] = (nets[:-1], steps[::-1])
            for n in routes[k][0]:
                occ[n] += 1
        over = [n for n, c in occ.items() if c > 1]
        if not over:
            return routes
        for n in over:
            hist[n] += 1
    return None


def apply_steps(ic, steps) -> list:
    """Write PathFinder steps into ic; returns the db entries used (for stray-switch accounting)."""
    from bgm.chip.env import set_pattern, tile_dict

    used = []
    for x, y, kind, s_, d_ in steps:
        ents = [
            e
            for e in ic.tile_db(x, y)
            if e[1] == kind and ((e[2], e[3]) == (s_, d_) or (kind == "routing" and (e[2], e[3]) == (d_, s_)))
        ]
        if not ents:
            raise RuntimeError(f"no switch {kind} {s_}->{d_} in tile {(x, y)}")
        d = tile_dict(ic, x, y)
        d[(x, y)] = set_pattern(d[(x, y)], ents[0][0])
        used.append((x, y, ents[0]))
    return used
