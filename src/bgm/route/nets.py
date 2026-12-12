"""The chip's routing fabric as a graph of nets, and checks on which nets a configuration drives.

A *segment* is a wire name in one tile (``(x, y, "sp4_h_r_3")``); a *net* is a set of segments that are physically
the same wire (a long "span" wire crosses several tiles under different names). Switches connect nets: a *buffer*
drives one net from another, a *routing* switch joins two nets in both directions. ``routing_graph`` builds this
graph for the whole chip once (cached on disk in ``$BGM_CACHE`` / ``~/.cache/bgm``); the other functions answer
the questions routing needs: which nets already have a driver, and does any net have two drivers (*contention*,
which on real hardware means two outputs fighting). Ported from the legacy span_route.py / experiment_lib.py /
grid_study.py (behaviour verified identical in tests/slow)."""

from __future__ import annotations

import collections
import functools
import os
import pickle
from collections import defaultdict

from bgm.chip.env import active_entries, all_tiles, empty_chip

CACHE_DIR = os.environ.get("BGM_CACHE", os.path.expanduser("~/.cache/bgm"))


@functools.cache
def routing_graph() -> tuple[dict, dict]:
    """(seg2net, edges): segment (x, y, name) -> net index; src net -> [(dst net, x, y, db entry)]."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache = os.path.join(CACHE_DIR, "routing_graph_5k.pkl")
    if os.path.exists(cache):
        with open(cache, "rb") as f:
            return pickle.load(f)
    ic = empty_chip()
    seg2net = {}
    for i, net in enumerate(ic.all_group_segments()):
        for s in net:
            seg2net[s] = i
    edges = collections.defaultdict(list)
    for x in range(ic.max_x + 1):
        for y in range(ic.max_y + 1):
            try:
                db = ic.tile_db(x, y)
            except AssertionError:
                continue
            for e in db:
                if e[1] not in ("buffer", "routing") or len(e) < 4:
                    continue
                s, d = (x, y, e[2]), (x, y, e[3])
                if s in seg2net and d in seg2net:
                    edges[seg2net[s]].append((seg2net[d], x, y, e))
    data = (seg2net, dict(edges))
    with open(cache + ".tmp", "wb") as f:
        pickle.dump(data, f)
    os.replace(cache + ".tmp", cache)
    return data


def driven_nets(ic) -> set:
    """Nets that already have a driver (or are merged by a routing switch) in ic."""
    seg2net, _ = routing_graph()
    used = set()
    for t in all_tiles(ic):
        for e in active_entries(ic, *t):
            used.add(seg2net.get((t[0], t[1], e[3])))
            if e[1] == "routing":
                used.add(seg2net.get((t[0], t[1], e[2])))
    used.discard(None)
    return used


_PHYS: dict = {}


def phys(ic, seg):
    """Canonical id of the physical wire a (x, y, name) segment belongs to."""
    if seg not in _PHYS:
        try:
            segs = ic.expand_net(seg)
        except Exception:
            segs = [seg]
        canon = min(segs)
        for s in segs:
            _PHYS[s] = canon
        _PHYS.setdefault(seg, canon)
    return _PHYS[seg]


def contention(ic, tiles=None) -> dict:
    """Nets with more than one distinct driver among the switches that are ON (empty dict = OK).
    'routing' switches merge wires into one net; switches with identical tile + bits are one driver."""
    tiles = all_tiles(ic) if tiles is None else tiles
    parent: dict = {}

    def find(a):
        """Union-find: the representative of ``a``'s group of joined wires (with path halving)."""
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    ents = {t: active_entries(ic, *t) for t in tiles}
    for (x, y), es in ents.items():
        for e in es:
            if e[1] == "routing":
                ra, rb = find(phys(ic, (x, y, e[2]))), find(phys(ic, (x, y, e[3])))
                if ra != rb:
                    parent[ra] = rb
    drivers: dict = defaultdict(dict)
    for (x, y), es in ents.items():
        for e in es:
            if e[1] == "buffer":
                key = (x, y, frozenset(e[0]))
                drivers[find(phys(ic, (x, y, e[3])))].setdefault(key, (x, y, e[2]))
    return {n: set(d.values()) for n, d in drivers.items() if len(d) > 1}


_NETID: dict = {}


def span_net(x: int, y: int, w: str) -> frozenset:
    """All (x, y, name) segments of the wire, following fixed connections (closure of follow_net)."""
    ic = empty_chip()
    seen, todo = {(x, y, w)}, [(x, y, w)]
    while todo:
        for m in ic.follow_net(todo.pop()):
            if m not in seen:
                seen.add(m)
                todo.append(m)
    return frozenset(seen)


def net_id(x: int, y: int, w: str):
    """Canonical id for PathFinder graphs: spans are merged over their whole length; other names are local."""
    k = (x, y, w)
    if k not in _NETID:
        n = span_net(x, y, w) if w.startswith("sp") else frozenset([k])
        nid = min(n)
        for m in n:
            _NETID[m] = nid
    return _NETID[k]
