#!/usr/bin/env python3
"""Offline routability study for the grid modes (docs/13): regions, torus, gap-crossing spans.

Builds, for a chosen mode and geometry, the per-tile routing requirements (which LC input must read
which source) and solves each tile against the chip tables used by the compiler. No bitstreams.
"""
import itertools
import random
import sys
from collections import defaultdict

import graph_asc as g

sys.path.insert(0, "/usr/local/bin")
import icebox  # noqa: E402

IC = icebox.iceconfig()
IC.setup_empty_5k()
LOGIC_DB = IC.tile_db(13, 10)
NEIGH = {v: k for k, v in g.DIRS.items()}          # (dx,dy) -> name
SPAN_TRACKS = defaultdict(set)                       # span wire name in a logic tile -> local tracks
for e in LOGIC_DB:
    if e[1] == "buffer" and e[3].startswith("local_g") and e[2].startswith("sp"):
        SPAN_TRACKS[e[2]].add(e[3])
LC_SPANS = {i: sorted({e[3] for e in LOGIC_DB if e[1] == "buffer" and e[2] == f"lutff_{i}/out"
                       and e[3].startswith("sp")}) for i in range(8)}


def tracks_for(src):
    if src[0] == "span":
        return sorted(SPAN_TRACKS.get(src[1], ()))
    return [t for t, s in g.TRACK_SRC.items() if src in s]


def solve_tile(reqs):
    """reqs: list of (lc, pins, src); src = (dx, dy, lc) or ("span", name).
    Each requirement gets one pin (from pins) and one track; tracks carry one source; pins unique."""
    reqs = sorted(reqs, key=lambda r: len(r[1]) * len(tracks_for(r[2])))
    used_t, used_p, out = {}, set(), {}

    def bt(k):
        if k == len(reqs):
            return True
        lc, pins, src = reqs[k]
        for p in pins:
            if (lc, p) in used_p:
                continue
            for t in tracks_for(src):
                if t not in g.LCIN[(lc, p)] or (t in used_t and used_t[t] != src):
                    continue
                new = t not in used_t
                used_t[t] = src
                used_p.add((lc, p))
                out[k] = (p, t)
                if bt(k + 1):
                    return True
                used_p.discard((lc, p))
                if new:
                    del used_t[t]
        return False

    ok = bt(0)
    return ok, ({tuple(map(str, reqs[k])): v for k, v in out.items()} if ok else None)


# ---------------------------------------------------------------- geometry
DIRV = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}


def place(mode, W, H, u, v, torus, fold, layers):
    """Logical node (u, v) of a W x H grid -> (px, py, lc) in footprint coordinates.
    fold=True: folded torus (W, H even); footprint W/2 x H/2, four layers."""
    if fold:
        fu, fv = u >= W // 2, v >= H // 2
        px = W - 1 - u if fu else u
        pv = H - 1 - v if fv else v
        lc = layers[fu * 2 + fv]
    else:
        px, pv, lc = u, v, layers[0]
    if mode == "alt":                      # mode 2: LC alternates with physical column parity
        lc = lc + (px % 2)
    py = pv + px if mode == "skew" else pv
    return px, py, lc


def node_reqs(mode, W, H, torus, fold, layers, pins, choose=None, phys=False):
    """Return {tile: [(lc, pins, src)]} and a list of edges that are not local (need spans)."""
    tiles, nonlocal_edges = defaultdict(list), []
    for u in range(W):
        for v in range(H):
            px, py, lc = place(mode, W, H, u, v, torus, fold, layers)
            dirs = choose(u, v) if choose else "NSEW"
            for d in dirs:
                du, dv = DIRV[d]
                nu, nv = u + du, v + dv
                if not torus and not (0 <= nu < W and 0 <= nv < H):
                    continue                # dead end: pin left unconnected, LUT folded
                nu %= W
                nv %= H
                qx, qy, qlc = place(mode, W, H, nu, nv, torus, fold, layers)
                dx, dy = qx - px, qy - py
                if max(abs(dx), abs(dy)) > 1:
                    nonlocal_edges.append(((u, v), d, (dx, dy)))
                    continue
                pd = d
                if phys and fold:          # pins follow the physical direction on reversed layers
                    if u >= W // 2 and phys != "v":
                        pd = {"E": "W", "W": "E"}.get(pd, pd)
                    if v >= H // 2:
                        pd = {"N": "S", "S": "N"}.get(pd, pd)
                tiles[(px, py)].append((lc, pins[pd] if pins else range(4), (dx, dy, qlc)))
    return tiles, nonlocal_edges


def check(name, mode, W, H, torus, fold, layer_sets, pins, choose=None, quiet=False, phys=False):
    allt = defaultdict(list)
    nl = []
    for layers in layer_sets:
        t, n = node_reqs(mode, W, H, torus, fold, layers, pins, choose, phys)
        nl += n
        for k, v in t.items():
            allt[k] += v
    bad = [k for k, v in allt.items() if not solve_tile(v)[0]]
    if not quiet:
        print(f"{name:58s} tiles={len(allt):4d} nonlocal={len(nl):4d} failing tiles={len(bad)}"
              + (f" e.g. {bad[:3]}" if bad else ""))
    return not bad and not nl, nl


def find_pins(mode, W, H, torus, fold, layer_sets):
    for perm in itertools.permutations(range(4)):
        pins = {d: [p] for d, p in zip("NSEW", perm)}
        if check("", mode, W, H, torus, fold, layer_sets, pins, quiet=True)[0]:
            return pins
    return None


def main_torus():
    print("== Folded torus / dead-end grids, local routing only (fixed pins where stated) ==")
    SK = {d: [p] for d, p in zip("NSEW", (0, 1, 2, 3))}
    for W, H in ((8, 8), (24, 60), (10, 6)):
        # mode 3 skewed, 2 tori x 4 layers = 100 %
        check(f"skew  {W}x{H} dead-end, 8 layers", "skew", W, H, False, False, [[i] for i in range(8)], SK)
        check(f"skew  {W}x{H} folded torus, 2 tori, pins by physical dir", "skew", W, H, True, True,
              [[0, 2, 4, 6], [1, 3, 5, 7]], SK, phys=True)
        p = find_pins("alt", W, H, True, True, [[0, 2, 4, 6]])
        print(f"  alt   {W}x{H} folded torus, 1 torus (pairs 01 23 45 67): fixed pins -> {p}")
        check(f"alt   {W}x{H} dead-end, 4 grids", "alt", W, H, False, False, [[0], [2], [4], [6]],
              find_pins("alt", W, H, False, False, [[0], [2], [4], [6]]))
        # mode 1: 2 inputs, random pair per node, pins free
        rnd = random.Random(1)
        ok = all(check("", "sq", W, H, True, True, [[0, 2, 4, 6], [1, 3, 5, 7]], None,
                       choose=lambda u, v: rnd.sample("NSEW", 2), quiet=True)[0] for _ in range(20))
        print(f"  2-in  {W}x{H} folded torus, 2 tori, random pairs x20: {'all route' if ok else 'FAIL'}")
        ok = all(check("", "sq", W, H, True, True, [[0, 2, 4, 6], [1, 3, 5, 7]],
                       {d: [p] for d, p in zip('NSEW', (0, 1, 2, 3))},
                       choose=lambda u, v: rnd.sample("NSEW", 1), quiet=True)[0] for _ in range(20))
        print(f"  1-in  {W}x{H} folded torus, 2 tori, random dir x20, fixed pins: {'all route' if ok else 'FAIL'}")
    # unfolded torus: which wrap edges are non-local?
    _, nl = check("skew 12x30 plain (unfolded) torus, 1 layer", "skew", 12, 30, True, False, [[0]],
                  {d: [p] for d, p in zip("NSEW", (0, 1, 2, 3))})
    print("  plain torus wrap edges need spans:", len(nl), "e.g.", nl[:2])


if __name__ == "__main__" and len(sys.argv) == 1:
    main_torus()


# ---------------------------------------------------------------- RAM-gap crossing on spans
def span_net(x, y, w):
    seen, todo = {(x, y, w)}, [(x, y, w)]
    while todo:
        for m in IC.follow_net(todo.pop()):
            if m not in seen:
                seen.add(m)
                todo.append(m)
    return frozenset(seen)


def span_options(src_tile, lc, dst_tile, kinds=("sp4_h", "sp12_h")):
    """Wires LC `lc` in src_tile can drive that are visible in dst_tile under a name local tracks accept."""
    out = []
    for w in LC_SPANS[lc]:
        if not w.startswith(kinds):
            continue
        n = span_net(src_tile[0], src_tile[1], w)
        for (x, y, nm) in n:
            if (x, y) == dst_tile and nm in SPAN_TRACKS:
                out.append((w, nm, n))
    return out


def gap_row(local_reqs, crossings, kinds=("sp4_h", "sp12_h")):
    """Unified solve over all tiles of a row segment.
    local_reqs: {tile: [(lc, pins, src)]}; crossings: [(src_tile, src_lc, dst_tile, dst_lc, pins)].
    Each crossing picks a wire (distinct physical nets), a track in the destination tile and a pin."""
    reqs = []
    for t, rs in local_reqs.items():
        for lc, pins, src in rs:
            reqs.append((t, lc, list(pins), [(src, None, None)]))
    for c in crossings:
        opts = [(("span", nm), n, w) for w, nm, n in span_options(c[0], c[1], c[2], kinds)]
        reqs.append((c[2], c[3], list(c[4]), opts))

    def cands(r):
        t, lc, pins, opts = r
        out = []
        for src, n, w in opts:
            for p in pins:
                for tr in tracks_for(src):
                    if tr in g.LCIN[(lc, p)]:
                        out.append((p, tr, src, n, w))
        return out

    C = [cands(r) for r in reqs]
    order = sorted(range(len(reqs)), key=lambda k: len(C[k]))
    used_t, used_p, used_n, sol = {}, set(), set(), {}

    def bt(j):
        if j == len(order):
            return True
        k = order[j]
        t, lc = reqs[k][0], reqs[k][1]
        for p, tr, src, n, w in C[k]:
            if (t, lc, p) in used_p:
                continue
            if (t, tr) in used_t and used_t[(t, tr)] != src:
                continue
            if n is not None and n in used_n:
                continue
            newt = (t, tr) not in used_t
            used_t[(t, tr)] = src
            used_p.add((t, lc, p))
            if n is not None:
                used_n.add(n)
            sol[k] = (p, tr, src, w)
            if bt(j + 1):
                return True
            if n is not None:
                used_n.discard(n)
            used_p.discard((t, lc, p))
            if newt:
                del used_t[(t, tr)]
        return False

    ok = bt(0)
    if not ok:
        return False, None
    return True, [(reqs[k][0], reqs[k][1]) + sol[k] for k in range(len(reqs)) if reqs[k][3][0][1] is not None]


def main_gap(y=10):
    print(f"== Crossing RAM column x=6 on row y={y} (tiles (5,y) <-> (7,y)), fixed bits ==")
    A, B = (5, y), (7, y)
    P = {"top": [0], "bot": [1], "tnr": [2], "bnl": [3]}
    # mode 3 skewed, 8 layers, pins by physical direction; region offset makes the crossing horizontal
    loc = {B: [], A: []}
    cross = []
    for i in range(8):
        loc[B] += [(i, P["top"], (0, 1, i)), (i, P["bot"], (0, -1, i)), (i, P["tnr"], (1, 1, i))]
        loc[A] += [(i, P["top"], (0, 1, i)), (i, P["bot"], (0, -1, i)), (i, P["bnl"], (-1, -1, i))]
        cross += [(A, i, B, i, P["bnl"]), (B, i, A, i, P["tnr"])]
    for kinds in (("sp4_h",), ("sp4_h", "sp12_h")):
        ok, sol = gap_row(loc, cross, kinds)
        print(f"  skew, 8 layers, both directions, {'+'.join(kinds)}: {'OK' if ok else 'no solution'}")
        if ok:
            for r in sorted(sol, key=lambda r: (r[0], r[1])):
                print("      dest", r[0], "LC", r[1], "pin", r[2], r[3], "<-", r[4][1], "(driven as", r[5], ")")
    # 4 layers only
    for keep in ([0, 2, 4, 6], [0, 1, 2, 3]):
        l2 = {t: [r for r in rs if r[0] in keep] for t, rs in loc.items()}
        c2 = [c for c in cross if c[1] in keep]
        print(f"  skew, layers {keep}, sp4_h only: {'OK' if gap_row(l2, c2, ('sp4_h',))[0] else 'no solution'}")
    # mode 2 alternating (x=5 is an even logical column, x=7 odd): pins N0 S1 W2 E3
    loc = {B: [], A: []}
    cross = []
    for b in (0, 2, 4, 6):
        loc[A] += [(b, [0], (0, 1, b)), (b, [1], (0, -1, b)), (b, [2], (-1, 0, b + 1))]
        loc[B] += [(b + 1, [0], (0, 1, b + 1)), (b + 1, [1], (0, -1, b + 1)), (b + 1, [3], (1, 0, b))]
        cross += [(A, b, B, b + 1, [2]), (B, b + 1, A, b, [3])]
    ok, sol = gap_row(loc, cross, ("sp4_h",))
    print(f"  alt (mode 2), 4 grids, sp4_h only: {'OK' if ok else 'no solution'}")
    # mode 1, 2 inputs, random pairs, pins free; 8 layers
    rnd = random.Random(2)
    D = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
    fails = 0
    for _ in range(30):
        loc = {A: [], B: []}
        cross = []
        for i in range(8):
            for t, side in ((A, "E"), (B, "W")):
                for d in rnd.sample("NSEW", 2):
                    if d == side:
                        cross.append((B if t == A else A, i, t, i, range(4)))
                    else:
                        loc[t].append((i, range(4), D[d] + (i,)))
        fails += not gap_row(loc, cross, ("sp4_h",))[0]
    print(f"  2-input, 8 layers, random pairs x30, sp4_h only: {30 - fails}/30 route")


if __name__ == "__main__" and "gap" in sys.argv:
    main_gap()


# ---------------------------------------------------------------- multi-hop gap router (PathFinder)
import heapq  # noqa: E402

_NET = {}


def net_id(x, y, w):
    k = (x, y, w)
    if k not in _NET:
        n = span_net(x, y, w) if w.startswith("sp") else frozenset([k])
        nid = min(n)
        for m in n:
            _NET[m] = nid
    return _NET[k]


def row_graph(y, x0, x1, horizontal_only=True):
    """Directed graph over nets in row y, tiles x0..x1: LC outputs -> spans -> spans -> local tracks."""
    adj = defaultdict(set)
    for x in range(x0, x1 + 1):
        if (x, y) not in IC.logic_tiles and (x, y) not in IC.ramb_tiles and (x, y) not in IC.ramt_tiles:
            continue
        for e in IC.tile_db(x, y):
            if e[1] not in ("buffer", "routing"):
                continue
            s, d = e[2], e[3]
            okname = lambda w: (w.startswith(("sp4_h", "sp12_h")) or w.startswith("local_g")
                                or w.startswith("lutff_")) if horizontal_only else True
            if not (okname(s) and okname(d)):
                continue
            if s.startswith("local_g") or d.startswith("lutff_"):
                continue            # don't route out of local tracks or into LC inputs here
            a, b = net_id(x, y, s), net_id(x, y, d)
            adj[a].add((b, (x, y, e[1], s, d)))
            if e[1] == "routing":
                adj[b].add((a, (x, y, e[1], d, s)))
    return adj


def pathfinder(adj, signals, blocked, iters=60):
    """signals: [(source_net, [target_nets])]; blocked: nets already in use (local inputs).
    Returns per signal a list of switch steps, or None."""
    hist = defaultdict(float)
    routes = [None] * len(signals)
    for it in range(iters):
        occ = defaultdict(int)
        for r in routes:
            if r:
                for n in r[0]:
                    occ[n] += 1
        pres = 0.5 * (1.6 ** it)
        for k, (src, targets) in enumerate(signals):
            if routes[k]:
                for n in routes[k][0]:
                    occ[n] -= 1
            tg = set(targets) - blocked
            dist, prev, pq = {src: 0}, {}, [(0, src)]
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


def local_solution(reqs):
    """Solve a tile's local requirements; return {(lc, pin): track} or None."""
    ok, sol = solve_tile(reqs)
    if not ok:
        return None
    rs = sorted(reqs, key=lambda r: len(r[1]) * len(tracks_for(r[2])))
    return {(rs[k][0], v[0]): v[1] for k, v in enumerate(sol.values())}


def route_row(mode, y=10, seed=0):
    """Route every RAM-gap crossing of one row (both gaps), given the mode's local inputs."""
    rnd = random.Random(seed)
    gaps = [((5, y), (7, y)), ((18, y), (20, y))]
    local, cross = defaultdict(list), []   # cross: (src_tile, src_lc, dst_tile, dst_lc, pins)
    for A, B in gaps:
        if mode in ("skew8", "skew4"):
            for i in (range(8) if mode == "skew8" else (0, 2, 4, 6)):
                local[B] += [(i, [0], (0, 1, i)), (i, [1], (0, -1, i)), (i, [2], (1, 1, i))]
                local[A] += [(i, [0], (0, 1, i)), (i, [1], (0, -1, i)), (i, [3], (-1, -1, i))]
                cross += [(A, i, B, i, [3]), (B, i, A, i, [2])]
        elif mode == "alt":
            for b in (0, 2, 4, 6):
                local[A] += [(b, [0], (0, 1, b)), (b, [1], (0, -1, b)), (b, [2], (-1, 0, b + 1))]
                local[B] += [(b + 1, [0], (0, 1, b + 1)), (b + 1, [1], (0, -1, b + 1)), (b + 1, [3], (1, 0, b))]
                cross += [(A, b, B, b + 1, [2]), (B, b + 1, A, b, [3])]
        elif mode == "onein":
            cross += [(A, i, B, i, [3]) for i in range(8)] + [(B, i, A, i, [2]) for i in range(8)]
        elif mode == "twoin":       # worst case: every gap node reads across + one random other direction
            D = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
            for i in range(8):
                for t, side, other in ((A, "E", B), (B, "W", A)):
                    d = rnd.choice([c for c in "NSEW" if c != side])
                    local[t].append((i, range(4), D[d] + (i,)))
                    cross.append((other, i, t, i, range(4)))
    sols = {t: local_solution(r) for t, r in local.items()}
    if any(s is None for s in sols.values()):
        return "local inputs do not route", None
    blocked, signals = set(), []
    for t, s in sols.items():
        for tr in s.values():
            blocked.add(net_id(t[0], t[1], tr))
    for src, slc, dst, dlc, pins in cross:
        usedp = {p for (lc, p) in sols.get(dst, {}) if lc == dlc}
        tg = [net_id(dst[0], dst[1], tr) for p in pins if p not in usedp for tr in g.LCIN[(dlc, p)]]
        signals.append((net_id(src[0], src[1], f"lutff_{slc}/out"), tg))
    adj = row_graph(y, 1, 24)
    r = pathfinder(adj, signals, blocked)
    if r is None:
        return "no routing found", None
    # note: two crossings into the same LC with free pins could pick the same pin; check
    return "OK", [(cross[k], len(r[k][1]), r[k][1]) for k in range(len(cross))]


def main_route():
    print("== RAM-gap crossings, multi-hop horizontal spans (PathFinder), one full row, both gaps ==")
    for mode in ("onein", "alt", "skew4", "skew8", "twoin"):
        st, res = route_row(mode)
        if res:
            hops = [h for _, h, _ in res]
            print(f"  {mode:6s}: {st}; {len(res)} crossings; switches per path min/max {min(hops)}/{max(hops)}")
        else:
            print(f"  {mode:6s}: {st}")
    return


if __name__ == "__main__" and "route" in sys.argv:
    main_route()


# ---------------------------------------------------------------- generic placement on the real fabric
REGIONS = {"center": [list(range(7, 19))],
           "full": [list(range(1, 6)), list(range(7, 19)), list(range(20, 25))]}
ZIG_SHIFT = {0: 0, 1: 0, 2: -1}     # row type (y mod 3) -> column shift; N steps: top, tnl, tnr


def logical_cols(mode, region):
    regs = REGIONS[region]
    return sum(len(r) - (1 if mode == "zig" else 0) for r in regs)


def colmap(mode, region, px, y):
    regs = REGIONS[region]
    if mode != "zig":
        return sum(regs, [])[px]
    for r in regs:
        n = len(r) - 1
        if px < n:
            return r[px + 1 + ZIG_SHIFT[y % 3]]
        px -= n
    raise IndexError


def build(mode, W, H, torus, fold, layers, pins, region="center", y0=1, x_off=0, choose=None, phys=False):
    """Place a W x H logical grid; return ({tile: local reqs}, [crossings], [bad edges])."""
    def phys_of(u, v):
        if fold:
            fu, fv = u >= W // 2, v >= H // 2
            px, pv = (W - 1 - u if fu else u), (H - 1 - v if fv else v)
            lc = layers[fu * 2 + fv]
        else:
            px, pv, lc = u, v, layers[0]
        if mode == "alt":
            lc += px % 2
        y = y0 + pv + (px if mode == "skew" else 0)
        return colmap(mode, region, px + x_off, y), y, lc

    tiles, cross, bad = defaultdict(list), [], []
    for u in range(W):
        for v in range(H):
            x, y, lc = phys_of(u, v)
            assert (x, y) in IC.logic_tiles, (x, y)
            for d in (choose(u, v) if choose else "NSEW"):
                du, dv = DIRV[d]
                nu, nv = u + du, v + dv
                if not torus and not (0 <= nu < W and 0 <= nv < H):
                    continue
                qx, qy, qlc = phys_of(nu % W, nv % H)
                pd = d
                if phys and fold:
                    if u >= W // 2 and phys != "v":
                        pd = {"E": "W", "W": "E"}.get(pd, pd)
                    if v >= H // 2:
                        pd = {"N": "S", "S": "N"}.get(pd, pd)
                pp = pins[pd] if pins else range(4)
                dx, dy = qx - x, qy - y
                if max(abs(dx), abs(dy)) <= 1:
                    tiles[(x, y)].append((lc, pp, (dx, dy, qlc)))
                elif dy == 0:
                    cross.append(((qx, qy), qlc, (x, y), lc, pp))
                else:
                    bad.append(((u, v), d, (dx, dy)))
    return tiles, cross, bad


def verify(name, mode, W, H, torus, fold, layer_sets, pins, region="center", choose=None, phys=False,
           y0=1, x_off=0, route=True):
    tiles, cross, bad = defaultdict(list), [], []
    for ls in layer_sets:
        t, c, b = build(mode, W, H, torus, fold, ls, pins, region, y0, x_off, choose, phys)
        for k, v in t.items():
            tiles[k] += v
        cross += c
        bad += b
    rows = sorted({c[2][1] for c in cross})
    nlocal_fail = 0
    row_fail = []
    if not bad:
        if not cross:
            nlocal_fail = sum(not solve_tile(r)[0] for r in tiles.values())
        else:
            # tiles without crossings: plain solve; rows with crossings: local solve + PathFinder
            dst_tiles = {c[2] for c in cross}
            nlocal_fail = sum(not solve_tile(r)[0] for t, r in tiles.items() if t not in dst_tiles)
            if route:
                for y in rows:
                    rc = [c for c in cross if c[2][1] == y]
                    loc = {t: tiles[t] for t in {c[2] for c in rc}}
                    sols = {t: local_solution(r) for t, r in loc.items()}
                    if any(s is None for s in sols.values()):
                        row_fail.append(y)
                        continue
                    blocked = {net_id(t[0], t[1], tr) for t, s in sols.items() for tr in s.values()}
                    sig = []
                    for src, slc, dst, dlc, pp in rc:
                        usedp = {p for (lc, p) in sols[dst] if lc == dlc}
                        tg = [net_id(dst[0], dst[1], tr) for p in pp if p not in usedp for tr in g.LCIN[(dlc, p)]]
                        sig.append((net_id(src[0], src[1], f"lutff_{slc}/out"), tg))
                    if pathfinder(row_graph(y, 1, 24), sig, blocked) is None:
                        row_fail.append(y)
    ok = not bad and not nlocal_fail and not row_fail
    print(f"  {name:62s} {'OK ' if ok else 'FAIL'} tiles={len(tiles)} crossings={len(cross)}"
          + (f" bad_edges={len(bad)}" if bad else "") + (f" tile_fail={nlocal_fail}" if nlocal_fail else "")
          + (f" rows_fail={row_fail[:5]}" if row_fail else ""))
    return ok


def main_matrix():
    rnd = random.Random(7)
    P1 = {d: [p] for d, p in zip("NSEW", (0, 1, 2, 3))}          # 1-input, skew
    PA = {"N": [0], "S": [1], "E": [3], "W": [2]}                 # mode 2 (alternating)
    PZ = {"N": [0], "S": [2], "E": [1], "W": [3]}                 # zigzag
    E8, T2 = [[i] for i in range(8)], [[0, 2, 4, 6], [1, 3, 5, 7]]
    A4, A1 = [[0], [2], [4], [6]], [[0, 2, 4, 6]]
    one = lambda u, v: rnd.sample("NSEW", 1)
    two = lambda u, v: rnd.sample("NSEW", 2)
    for region, Wl in (("center", 12), ("full", 22)):
        Wz = logical_cols("zig", region)
        print(f"== region {region}: {Wl} logic columns x 30 rows ==")
        verify(f"1-in   dead-end {Wl}x30, 8 layers", "sq", Wl, 30, False, False, E8, P1, region, one)
        verify(f"1-in   folded torus {2*Wl}x60, 2 tori", "sq", 2 * Wl, 60, True, True, T2, P1, region, one, phys=True)
        verify(f"2-in   dead-end {Wl}x30, 8 layers", "sq", Wl, 30, False, False, E8, None, region, two)
        verify(f"2-in   folded torus {2*Wl}x60, 2 tori", "sq", 2 * Wl, 60, True, True, T2, None, region, two)
        verify(f"alt    dead-end {Wl}x30, 4 grids", "alt", Wl, 30, False, False, A4, PA, region)
        verify(f"alt    folded torus {2*Wl}x60, 1 torus", "alt", 2 * Wl, 60, True, True, A1, PA, region, phys="v")
        verify(f"zig    dead-end {Wz}x30, 8 layers", "zig", Wz, 30, False, False, E8, PZ, region)
        verify(f"zig    folded torus {2*Wz}x60, 2 tori", "zig", 2 * Wz, 60, True, True, T2, PZ, region, phys="v")
        if region == "center":
            verify("skew   dead-end 12x19, 8 layers", "skew", 12, 19, False, False, E8, P1, region)
            verify("skew   folded torus 24x38, 2 tori", "skew", 24, 38, True, True, T2, P1, region, phys=True)
    print("== sub-grids at offsets ==")
    verify("zig    dead-end 7x5 at center x_off=2 y0=9", "zig", 7, 5, False, False, E8, PZ, "center", y0=9, x_off=2)
    verify("zig    folded torus 9x13 (odd) full x_off=3 y0=4", "zig", 9, 13, True, True, T2, PZ, "full", y0=4, x_off=3, phys="v")
    verify("alt    folded torus 15x21 (odd) full x_off=1", "alt", 15, 21, True, True, A1, PA, "full", y0=2, x_off=1, phys="v")
    verify("1-in   folded torus 13x7 full x_off=2", "sq", 13, 7, True, True, T2, P1, "full", one, phys=True, y0=3, x_off=2)
    verify("2-in   folded torus 10x8 full x_off=3 (crosses gap)", "sq", 10, 8, True, True, T2, None, "full", two, y0=3, x_off=3)


if __name__ == "__main__" and "matrix" in sys.argv:
    main_matrix()


# ---------------------------------------------------------------- mode 5: Thompson cell (5 LCs per tile)
TH_LC = {"F": 0, "N": 1, "S": 2, "E": 3, "W": 4}       # function unit + the four directional output LCs
# Flat-torus span routing is sensitive to which LC plays which role (router congestion), so the template
# generator tries these role sets in order and keeps the first that routes (genome meaning is unaffected).
TH_ROLE_SETS = [(0, 1, 2, 3, 4), (1, 3, 5, 7, 0), (1, 0, 2, 4, 6), (7, 0, 2, 4, 6), (0, 2, 4, 6, 1)]
TH_PIN = {"N": 0, "S": 1, "E": 2, "W": 3}               # F reads N/S/E/W here; output LC X puts F on X's pin
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}


def span_family(w):
    if w.startswith(("sp4_h", "sp12_h")):
        return "h"
    if w.startswith(("sp4_v", "sp4_r_v", "sp12_v")):
        return "v"
    return None


def region_graph(xs, ys, mixed=False):
    """Directed net graph over tiles (x in xs, y in ys): LC out -> spans -> spans (same family) -> local tracks."""
    adj = defaultdict(set)
    for x in xs:
        for y in ys:
            if (x, y) not in IC.logic_tiles and (x, y) not in IC.ramb_tiles and (x, y) not in IC.ramt_tiles:
                continue
            for e in IC.tile_db(x, y):
                if e[1] not in ("buffer", "routing"):
                    continue
                s, d = e[2], e[3]
                fs, fd = span_family(s), span_family(d)
                if s.startswith("lutff_") and s.endswith("/out") and fd:
                    pass
                elif fs and fd and (fs == fd or mixed):
                    pass
                elif fs and d.startswith("local_g"):
                    pass
                else:
                    continue
                a, b = net_id(x, y, s), net_id(x, y, d)
                adj[a].add(b)
                if e[1] == "routing":
                    adj[b].add(a)
    return adj


def pathfinder_multi(adj, sinks, blocked, iters=80, growth=1.6):
    """sinks: [(signal_id, source_net, target_nets)]. Sinks of one signal may share nets; different signals not."""
    hist = defaultdict(float)
    routes = [None] * len(sinks)
    for it in range(iters):
        occ = defaultdict(set)
        for k, r in enumerate(routes):
            if r:
                for n in r:
                    occ[n].add(sinks[k][0])
        pres = 0.5 * (growth ** it)
        for k, (sid, src, targets) in enumerate(sinks):
            if routes[k]:
                for n in routes[k]:
                    if not any(routes[j] and n in routes[j] and sinks[j][0] == sid for j in range(len(sinks)) if j != k):
                        occ[n].discard(sid)
            tg = set(targets) - blocked
            dist, prev, pq = {src: 0}, {}, [(0, src)]
            found = None
            while pq:
                d, n = heapq.heappop(pq)
                if d > dist.get(n, 1e18):
                    continue
                if n in tg:
                    found = n
                    break
                for m in adj.get(n, ()):
                    if m in blocked and m not in tg:
                        continue
                    others = len(occ[m] - {sid})
                    c = d + (0.05 if sid in occ[m] else 1 + hist[m] + pres * others)
                    if c < dist.get(m, 1e18):
                        dist[m], prev[m] = c, n
                        heapq.heappush(pq, (c, m))
            if found is None:
                return None
            path, n = [found], found
            while n != src:
                n = prev[n]
                path.append(n)
            routes[k] = path[:-1]
            for n in routes[k]:
                occ[n].add(sid)
        over = [n for n, s in occ.items() if len(s) > 1]
        if not over:
            return routes
        for n in over:
            hist[n] += 1
    return None


def thompson(W, H, region="center", x_off=0, y0=1, torus=False, route=True, quiet=False, mixed=None):
    """Try role sets / router settings until one routes; print the outcome."""
    tries = 0
    for roles in TH_ROLE_SETS:
        for mx in ((False, True) if mixed is None else (mixed,)):
            TH_LC.update(dict(zip("FNSEW", roles)))
            tries += 1
            ok, info = _thompson(W, H, region, x_off, y0, torus, route, mx)
            if ok or not info["needs_spans"]:
                break
        if ok or not info["needs_spans"]:
            break
    if not quiet:
        print(f"  thompson {W}x{H} {region} x_off={x_off} y0={y0} {'torus' if torus else 'dead-end':8s}"
              f" {'OK ' if ok else 'FAIL'} span signals={info['nsig']}"
              + (f" roles F,N,S,E,W=LC{roles} {'mixed h/v' if mx else 'h|v only'} (attempt {tries})" if info["needs_spans"] and ok else ""))
    return ok


def _thompson(W, H, region, x_off, y0, torus, route, mixed):
    """Place a W x H grid of Thompson cells (one per tile) and check local + span routing."""
    cols = sum(REGIONS[region], [])
    tile = lambda u, v: (cols[u + x_off], y0 + v)
    local = defaultdict(list)
    sinks = []        # (signal, src_tile, src_lc, dst_tile, dst_lc, pin)
    for u in range(W):
        for v in range(H):
            t = tile(u, v)
            assert t in IC.logic_tiles
            arriving = {}
            for d, (du, dv) in DIRV.items():
                nu, nv = u + du, v + dv
                if not (0 <= nu < W and 0 <= nv < H):
                    if not torus:
                        continue                         # dead end: pins unconnected, LUTs folded
                    nu, nv = nu % W, nv % H
                arriving[d] = (tile(nu, nv), TH_LC[OPP[d]])   # neighbour's output LC facing us
            consumers = [(TH_LC["F"], TH_PIN[d], d) for d in arriving]
            for X in "NSEW":
                consumers.append((TH_LC[X], TH_PIN[X], "F"))
                consumers += [(TH_LC[X], TH_PIN[d], d) for d in arriving if d != X]
            for lc, pin, s in consumers:
                if s == "F":
                    local[t].append((lc, [pin], (0, 0, TH_LC["F"])))
                    continue
                st, slc = arriving[s]
                dx, dy = st[0] - t[0], st[1] - t[1]
                if max(abs(dx), abs(dy)) <= 1:
                    local[t].append((lc, [pin], (dx, dy, slc)))
                else:
                    sinks.append(((st, slc), st, slc, t, lc, pin))
    sols = {t: local_solution(r) for t, r in local.items()}
    bad_tiles = [t for t, s in sols.items() if s is None]
    ok_span = True
    if sinks and route and not bad_tiles:
        xs = range(min(c for c in cols), max(c for c in cols) + 1)
        ys = range(y0, y0 + H)
        adj = region_graph(xs, ys, mixed)
        blocked = {net_id(t[0], t[1], tr) for t, s in sols.items() for tr in s.values()}
        items = []
        for sig, st, slc, t, lc, pin in sinks:
            tg = [net_id(t[0], t[1], tr) for tr in g.LCIN[(lc, pin)]]
            items.append((sig, net_id(st[0], st[1], f"lutff_{slc}/out"), tg))
        ok_span = pathfinder_multi(adj, items, blocked) is not None
    ok = not bad_tiles and ok_span
    return ok, {"needs_spans": bool(sinks), "nsig": len({s[0] for s in sinks}), "bad_tiles": bad_tiles}


def main_thompson():
    print("== mode 5: Thompson cell (F + 4 directional output LCs per tile) ==")
    thompson(10, 10, "center")                       # Thompson's own size
    thompson(12, 30, "center")
    thompson(22, 30, "full")                         # crosses both RAM columns
    thompson(10, 10, "center", torus=True)
    thompson(12, 30, "center", torus=True)
    thompson(22, 30, "full", torus=True)
    thompson(7, 9, "full", x_off=2, y0=5, torus=True)    # crosses one gap, odd size
    thompson(20, 24, "full", x_off=1, y0=4, torus=True)
    for H in range(3, 31):
        if not thompson(10, H, "center", y0=1, torus=True, quiet=True):
            print("    torus height sweep FAIL at H =", H)
    for W_ in range(3, 13):
        if not thompson(W_, 10, "center", y0=3, torus=True, quiet=True):
            print("    torus width sweep FAIL at W =", W_)
    print("  sweeps done (10 x 3..30 and 3..12 x 10 tori, center)")


if __name__ == "__main__" and "thompson" in sys.argv:
    main_thompson()
