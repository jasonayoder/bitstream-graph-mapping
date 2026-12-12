"""Collateral-free routes between logic cells and the board's pins (IO cells).

Every design needs a path from input pin 26 to the input node and from the output node to pin 27. Turning on a
switch in the iCE40 can turn on others as a side effect (several switches share configuration bits), which would
add unintended connections. These routines search the routing graph (breadth-first) for a path through nets that
nobody drives yet, apply it to a *copy* of the configuration, and commit it only if exactly the intended switches
came on; otherwise the offending switch is banned and the search repeats. Ported from the legacy span_route /
tone/designs (identical routes, tests/slow).

``route_to_pin(ic, (x, y, lc), pin_loc)``: LC output → the IO cell's output (D_OUT_0); ``route_from_pin(ic,
pin_loc, (x, y, lc))``: the IO cell's input (D_IN_0) → one LUT input of the LC (returns which input k it reached)."""

from __future__ import annotations

import collections
import copy
import re

from bgm.chip.env import SPAN, active_entries, set_pattern, tile_dict
from bgm.route.nets import driven_nets, routing_graph


def _bfs(src, sink, allowed, forbidden, banned):
    """Breadth-first search from net ``src`` to ``sink`` over allowed switches, avoiding forbidden nets and banned
    switches; returns the list of switches (x, y, entry) or None."""
    _, edges = routing_graph()
    prev = {src: None}
    q = collections.deque([src])
    while q:
        n = q.popleft()
        if n == sink:
            break
        for d, x, y, e in edges.get(n, ()):
            if d in prev or (d in forbidden and d != sink):
                continue
            if (x, y, tuple(e[0]), e[2], e[3]) in banned or not allowed(x, y, e):
                continue
            prev[d] = (n, x, y, e)
            q.append(d)
    if sink not in prev:
        return None
    path, n = [], sink
    while prev[n] is not None:
        p, x, y, e = prev[n]
        path.append((x, y, e))
        n = p
    return path[::-1]


def _commit_if_clean(ic, path):
    """Apply path to a copy; commit only if exactly the intended switches turned on. Returns bad (tile, es)."""
    trial = copy.deepcopy(ic)
    touched = collections.defaultdict(list)
    for x, y, e in path:
        d = tile_dict(trial, x, y)
        d[(x, y)] = set_pattern(d[(x, y)], e[0])
        touched[(x, y)].append(e)
    for t, es in touched.items():
        before = {(e[1], e[2], e[3]) for e in active_entries(ic, *t)}
        after = {(e[1], e[2], e[3]) for e in active_entries(trial, *t)}
        want = before | {(e[1], e[2], e[3]) for e in es}
        alias_ok = {
            (a[1], a[2], a[3])
            for a in trial.tile_db(*t)
            if a[1] in ("buffer", "routing") and any(sorted(a[0]) == sorted(e[0]) for e in es)
        }
        if (after - want - alias_ok) or not want <= after:
            return t, es
    for t in touched:
        tile_dict(ic, *t)[t] = tile_dict(trial, *t)[t]
    return None


def _route(ic, src, sink, allowed, extra_forbidden=frozenset(), max_tries=50):
    """Find a path and commit it only if clean, banning switches that caused side effects and retrying (up to
    ``max_tries``); nets already driven in ``ic`` are never used. Returns the path or None."""
    forbidden = (driven_nets(ic) | set(extra_forbidden)) - {src}
    banned: set = set()
    for _ in range(max_tries):
        path = _bfs(src, sink, allowed, forbidden, banned)
        if path is None:
            return None
        bad = _commit_if_clean(ic, path)
        if bad is None:
            return path
        for e in bad[1]:
            banned.add((bad[0][0], bad[0][1], tuple(e[0]), e[2], e[3]))
    return None


def route_to_pin(ic, src_lc, pin_loc, extra_forbidden=frozenset(), max_tries=50):
    """Route logic cell ``src_lc``'s output to the output of the IO cell at ``pin_loc`` (spans only, plus the pin
    tile's local tracks), writing the switches into ``ic``; raises if no collateral-free route exists."""
    seg2net, _ = routing_graph()
    sx, sy, slc = src_lc
    px, py, z = pin_loc
    src = seg2net[(sx, sy, f"lutff_{slc}/out")]
    sink = seg2net[(px, py, f"io_{z}/D_OUT_0")]

    def allowed(x, y, e):
        """Switches the search may use: span wires anywhere, local tracks and the IO output only in the pin's tile."""
        d = e[3]
        if (x, y) == (px, py) and (d.startswith("local_g") or d == f"io_{z}/D_OUT_0"):
            return True
        return bool(SPAN.match(d))

    path = _route(ic, src, sink, allowed, extra_forbidden, max_tries)
    if path is None:
        raise RuntimeError(f"no collateral-free route from {src_lc} to {pin_loc}")
    return path


def route_from_pin(ic, pin_loc, dst_lc, max_tries=50):
    """Route the IO cell's input at ``pin_loc`` to one of the four LUT inputs of ``dst_lc`` (trying input 0 to 3);
    returns (input index, path); raises if none works."""
    seg2net, _ = routing_graph()
    px, py, z = pin_loc
    x, y, lc = dst_lc
    src = seg2net[(px, py, f"io_{z}/D_IN_0")]

    def allowed(tx, ty, e):
        """Switches the search may use: span wires anywhere, local tracks and LUT inputs only in the destination
        tile."""
        d = e[3]
        if (tx, ty) == (x, y) and (d.startswith("local_g") or re.match(r"lutff_\d/in_\d", d)):
            return True
        return bool(SPAN.match(d))

    for k in range(4):
        sink = seg2net[(x, y, f"lutff_{lc}/in_{k}")]
        path = _route(ic, src, sink, allowed, max_tries=max_tries)
        if path is not None:
            return k, path
    raise RuntimeError(f"no collateral-free route from pin {pin_loc} to LC {dst_lc}")
