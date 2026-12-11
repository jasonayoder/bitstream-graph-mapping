#!/usr/bin/env python3
"""
Why did the router reject candidate edges in the max-density full-fabric run?

Replays full_fabric_test.py's edge generation (DENSITY=max, same random seed) for the
first TILES tiles and classifies every rejected edge:

  track capacity  - the tile needs more distinct source signals of some kind than there
                    are local tracks able to carry them (pure counting: no assignment of
                    signals to tracks exists, whatever the pins do)
  pin reach       - signals fit on tracks, but no arrangement lets every LC input pin
                    reach a track carrying its source (each pin sees only 16 of 32 tracks)
  search limit    - a valid routing exists; the normal 20,000-step search gave up first
                    (found with a 2,000,000-step search)
"""
import os
import random
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import graph_asc as G  # noqa: E402

TILES = int(os.environ.get("TILES", "120"))
rnd = random.Random(2026)
empty = G._empty
ISLANDS = [range(1, 6), range(7, 19), range(20, 25)]
order, island_of = [], {}
for ii, xs in enumerate(ISLANDS):
    xs = list(xs)
    for yi, y in enumerate(range(1, 31)):
        for x in (xs if yi % 2 == 0 else xs[::-1]):
            for lc in range(8):
                order.append((x, y, lc))
                island_of[(x, y, lc)] = ii
pos = {i: p for i, p in enumerate(order)}
N = len(pos)
graph = {i: {"dff": rnd.random() < 0.5, "inputs": []} for i in range(N)}
for i in range(1, N):
    if island_of[pos[i]] == island_of[pos[i - 1]]:
        graph[i]["inputs"].append(i - 1)
at = {p: i for i, p in pos.items()}
by_tile = defaultdict(list)
for i, p in pos.items():
    by_tile[p[:2]].append(i)


def candidates(i):
    x, y, _ = pos[i]
    out = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for lc in range(8):
                j = at.get((x + dx, y + dy, lc))
                if j is None or island_of[pos[j]] != island_of[pos[i]] or j in graph[i]["inputs"]:
                    continue
                if not graph[i]["dff"] and not (graph[j]["dff"] or j < i):
                    continue
                if j == i and not graph[i]["dff"]:
                    continue
                out.append(j)
    return out


def route(tile, budget=20000):
    nodes = sorted(by_tile[tile], key=lambda n: pos[n])
    try:
        G.route_tile(tile, nodes, graph, pos, G.tile_rng(0, tile, nodes, graph, pos), budget_steps=budget)
        return True
    except G.RouteError:
        return False


def signals(tile):
    x, y = tile
    return sorted({(pos[s][0] - x, pos[s][1] - y, pos[s][2]) for n in by_tile[tile] for s in graph[n]["inputs"]})


def tracks_assignable(sigs):
    """Bipartite matching: every signal gets its own track (ignores pins)."""
    match = {}

    def aug(s, seen):
        for t in G.SIG_TRACKS[s]:
            if t in seen:
                continue
            seen.add(t)
            if t not in match or aug(match[t], seen):
                match[t] = s
                return True
        return False
    return all(aug(s, set()) for s in sigs)


DIRNAME = {v: k for k, v in G.DIRS.items()}
DIRNAME[(0, 0)] = "own"
reasons = Counter()
examples = {}
tried = kept = 0
for tile in sorted(by_tile)[:TILES]:
    for i in sorted(by_tile[tile], key=lambda n: pos[n]):
        cands = candidates(i)
        rnd.shuffle(cands)
        for j in cands:
            if len(graph[i]["inputs"]) >= 4:
                break
            tried += 1
            graph[i]["inputs"].append(j)
            if route(tile):
                kept += 1
                continue
            sigs = signals(tile)
            if not tracks_assignable(sigs):
                why = "track capacity"
            elif route(tile, budget=2_000_000):
                why = "search limit"
            else:
                why = "pin reach"
            reasons[why] += 1
            if why not in examples:
                s = (pos[j][0] - tile[0], pos[j][1] - tile[1], pos[j][2])
                same_idx = [q for q in sigs if q[2] == s[2]]
                examples[why] = {
                    "tile": tile, "dest": f"LC{pos[i][2]}", "src": f"LC{pos[j][2]} of {DIRNAME[s[:2]]} tile",
                    "signals_with_same_lc_index": [f"LC{q[2]}@{DIRNAME[q[:2]]}" for q in same_idx],
                    "tracks_for_that_index": sorted({t for q in same_idx for t in G.SIG_TRACKS[q]}),
                    "dest_inputs_before": len(graph[i]["inputs"]) - 1,
                }
            graph[i]["inputs"].pop()

print(f"tiles replayed: {TILES}; candidate edges tried: {tried}; kept: {kept}; rejected: {tried - kept}")
for k, v in reasons.most_common():
    print(f"  {k}: {v} ({100 * v / max(1, tried - kept):.0f}% of rejections)")
for k, v in examples.items():
    print(f"example ({k}): {v}")
