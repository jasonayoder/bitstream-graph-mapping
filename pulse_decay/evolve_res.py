#!/usr/bin/env python3
"""Search over the wiring of a Boolean-network reservoir on a board: mutate, build, measure on the chip, keep the best.

    .venv312/bin/python pulse_decay/evolve_res.py <out> [--board C] [--hours 3] [--seed 1] [--nodes 24]
        [--score strict|windowed|nonlinear] [--random 12] [--seed-from genomes.json --seed-names e0643,e0633]

Why (WORKLOG item 28): random Boolean networks in unclocked logic (``design5.boolean_net``) are repeatable but have
a modest processing capacity (item 27, experiment 17). This asks whether a search over wirings does better than
drawing at random. It is the project's own method — the circuit is changed, the chip judges — applied to a
reservoir, here at the level of the network description (every candidate is built by the toolchain and passes the
same checks as every other bitstream of this folder; nothing unchecked reaches the board).

- **A network** ("genome"): ``--nodes`` nodes (24); per node a two-input function (one of
  ``design5.FUNCTIONS``), two source nodes, per source a delay of one or two input bits, and whether the node XORs
  the input on.
- **Score**: the strict processing capacity (``analyze_xwalsh.capacity``, readout of the present sample: the sum
  over all subsets of up to four of the last eight input bits of the r² with which a linear readout gives the
  subset's parity, on unseen sequences), measured on the chip with ``TRIALS`` fresh random input sequences. A
  network measured more than once scores the mean. ``--score windowed`` uses the 6-sample readout instead,
  ``--score nonlinear`` only the orders 2 to 4 of the strict one (processing without plain memory).
- **Search**: steady state. ``MU`` best networks are the parents; a child is a parent with one to three mutations
  (another source, another function, another delay, input on or off). Up to ``WORKERS`` children are being built
  at any time; each finished one is measured and enters the population if it beats the worst parent. Every
  ``RECHECK`` measurements the best network is measured again, so that a lucky score does not stay on top.
- **Start**: ``--random`` random networks (half with all functions, half without XOR and copies), measured the
  same way — they are also the random baseline the search is compared with — and, with ``--seed-from`` /
  ``--seed-names``, networks taken from another search (to continue it, or to adapt its winners to another board).
- **Staying alive:** a measurement that fails (a hiccup of the board server) is logged, the board is released,
  health-checked and reserved again, and the search goes on; after ``MAX_FAILS`` failures in a row it stops.

Files in ``<out>``: ``genomes.json`` (every network by name), ``log.jsonl`` (one line per measurement: name, parent,
mutations, capacity by order strict and windowed, repeatability, time), ``<name>/trials.jsonl`` (the raw trials),
``progress.log``. The board is released and health-checked every ``HEALTH_EVERY`` measurements and at the end."""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

MU, WORKERS, TRIALS, RECHECK, HEALTH_EVERY, MAX_FAILS = 4, 3, 700, 8, 60, 5
SHAPE = {"S": 80, "B": 1, "L": 64, "taps": 0}
SCORES = {"strict": lambda m: sum(m["strict"]), "windowed": lambda m: sum(m["windowed"]),
          "nonlinear": lambda m: sum(m["strict"][1:])}  # fmt: skip


def mutate(nodes: list, rnd: random.Random) -> tuple[list, list[str]]:
    """A copy of ``nodes`` with one to three random changes; returns it and a description of the changes."""
    import design5

    nodes = json.loads(json.dumps(nodes))
    notes = []
    for _ in range(rnd.choice((1, 1, 2, 3))):
        i, kind = rnd.randrange(len(nodes)), rnd.choice(("source", "source", "function", "delay", "input"))
        node = nodes[i]
        if kind == "source":
            k = rnd.randrange(2)
            node["links"][k][0] = rnd.randrange(len(nodes))
            notes.append(f"node {i} source {k} <- node {node['links'][k][0]}")
        elif kind == "function":
            node["fn"] = rnd.choice([f for f in design5.FUNCTIONS if f != node["fn"]])
            notes.append(f"node {i} function {node['fn']}")
        elif kind == "delay":
            k = rnd.randrange(2)
            node["links"][k][1] = 7 if node["links"][k][1] == 3 else 3
            notes.append(f"node {i} source {k} delay {1 if node['links'][k][1] == 3 else 2} bit")
        else:  # input on or off: between 2 input nodes and a third of the nodes
            n_in = sum(n["in"] is not None for n in nodes)
            if node["in"] is None and n_in < max(3, len(nodes) // 3):
                node["in"] = 0
            elif node["in"] is not None and n_in > 2:
                node["in"] = None
            notes.append(f"node {i} input {'on' if node['in'] is not None else 'off'}")
    return nodes, notes


def build_one(args: tuple) -> tuple[str, dict | None, str]:
    """Worker: build and check one network (``build.build``); returns (name, manifest entry with the bitstream, or
    None and the reason). A shell that misses its speed is tried once more with another placement seed."""
    name, genomes_path = args
    os.environ["PULSE_VARIANTS"] = genomes_path
    import importlib

    import design5

    importlib.reload(design5)
    import build

    importlib.reload(build)
    for seed in (1, 2):
        build.SEED = seed
        try:
            e = build.build(name)
        except SystemExit as ex:
            reason = str(ex)
            continue
        e["data_path"] = os.path.join(ROOT, e["bin"])
        for ext in (".json", ".asc", ".routed.json", ".report.json", ".nextpnr.log", ".yosys.log", ".icetime.txt"):
            try:
                os.remove(os.path.join(ROOT, "build", "pulse_decay", name + ext))
            except OSError:
                pass
        return name, e, ""
    return name, None, reason


def measure(board, entry: dict, name: str, out: str, rnd: random.Random) -> dict:
    """Run ``TRIALS`` random sequences (every 20th twice) on the loaded network; returns its scores."""
    import analyze_xwalsh
    import numpy as np

    folder = os.path.join(out, name)
    os.makedirs(folder, exist_ok=True)
    stamp = f"{time.time():.0f}"
    words = ["".join(rnd.choice("01") for _ in range(SHAPE["L"])) for _ in range(TRIALS)]
    words += words[::20]
    rnd.shuffle(words)
    board.out = os.path.join(folder, stamp)
    os.makedirs(board.out)
    recs = board.trials("stream", entry, words, {"bits": 0}, header="")
    first, diffs = {}, []
    for r in recs:
        if r["word"] in first:
            a = first[r["word"]]
            diffs.append(np.mean([c1 != c2 for x1, x2 in zip(a["x"], r["x"]) for c1, c2 in zip(x1[2:66], x2[2:66])]))
        else:
            first[r["word"]] = r
    sane = sum(r["x"][0][:2] == "00" for r in recs) / len(recs)
    _, strict, _ = analyze_xwalsh.capacity(board.out, 1)
    _, wide, _ = analyze_xwalsh.capacity(board.out)
    return {"strict": [strict[k][1] for k in strict], "windowed": [wide[k][1] for k in wide],
            "differ": float(np.mean(diffs)), "sane": sane, "folder": os.path.relpath(board.out, out)}  # fmt: skip


def main() -> int:
    """Run the search for the given time."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--board", default="C")
    ap.add_argument("--hours", type=float, default=3.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--nodes", type=int, default=24)
    ap.add_argument("--score", choices=tuple(SCORES), default="strict")
    ap.add_argument("--random", type=int, default=12, help="random networks at the start")
    ap.add_argument("--seed-from", default="", help="a genomes.json of another search")
    ap.add_argument("--seed-names", default="", help="networks of --seed-from to start from, comma-separated")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    score = SCORES[a.score]
    json.dump(vars(a), open(os.path.join(a.out, "config.json"), "w"), indent=1)
    gpath, lpath = os.path.join(a.out, "genomes.json"), os.path.join(a.out, "log.jsonl")
    os.environ["PULSE_VARIANTS"] = gpath
    genomes = json.load(open(gpath)) if os.path.exists(gpath) else {}
    json.dump(genomes, open(gpath, "w"))
    import design5
    from xres import Board

    rnd = random.Random(f"evolve {a.seed} {len(genomes)}")
    scores, meta = {}, {}  # name -> [strict totals]; name -> (parent, mutations)
    if os.path.exists(lpath):  # resume: take up the measurements made so far
        for line in open(lpath):
            r = json.loads(line)
            scores.setdefault(r["name"], []).append(score(r))
            meta[r["name"]] = (r["parent"], r["mutations"])
    say = lambda *x: print(time.strftime("%H:%M:%S"), *x, flush=True)  # noqa: E731

    def add(nodes, parent, notes) -> str:
        name = f"e{len(genomes):04d}"
        genomes[name] = design5.VARIANTS[name] = dict(SHAPE, nodes=nodes)
        meta[name] = (parent, notes)
        with open(gpath + ".tmp", "w") as f:  # written whole, then swapped in: the build workers read this file
            json.dump(genomes, f)
        os.replace(gpath + ".tmp", gpath)
        return name

    queue = []
    if not genomes:  # the start: networks from another search, and random ones
        if a.seed_from:
            other = json.load(open(a.seed_from))
            for nm in a.seed_names.split(","):
                queue.append(add(other[nm]["nodes"], None, [f"from {a.seed_from}: {nm}"]))
        for i in range(a.random):
            fns = tuple(design5.FUNCTIONS) if i % 2 == 0 else ("and", "or", "a&~b", "~a&b")
            net = design5.boolean_net(1000 * a.seed + i, n=a.nodes, n_in=max(2, a.nodes // 6), functions=fns)
            queue.append(add(json.loads(json.dumps(net)), None,
                             [f"random, functions: {'all' if i % 2 == 0 else 'AND/OR types'}"]))  # fmt: skip
    mean = lambda n: sum(scores[n]) / len(scores[n])  # noqa: E731
    parents = lambda: sorted(scores, key=mean, reverse=True)[:MU]  # noqa: E731

    def child() -> str:
        p = rnd.choice(parents())
        nodes, notes = mutate(genomes[p]["nodes"], rnd)
        return add(nodes, p, notes)

    pool = multiprocessing.Pool(WORKERS)
    pending = {}  # name -> async result
    board, done, t_end = Board(a.board, a.out), 0, time.time() + a.hours * 3600
    entries, ok, fails = {}, True, 0
    try:
        while time.time() < t_end or pending:
            while len(pending) < WORKERS and time.time() < t_end:
                name = queue.pop(0) if queue else (child() if len(scores) >= 2 else None)
                if name is None:
                    break
                pending[name] = pool.apply_async(build_one, ((name, gpath),))
            ready = [n for n, r in pending.items() if r.ready()]
            todo = []
            for n in ready:
                try:
                    _, e, reason = pending.pop(n).get()
                except Exception as ex:  # a worker that failed counts as a network that was not built
                    e, reason = None, f"{type(ex).__name__}: {ex}"
                if e is None:
                    say(f"{n}: not built ({reason[:80]})")
                    continue
                e["data"] = open(e["data_path"], "rb").read()
                entries[n] = e
                todo.append(n)
            if done and done % RECHECK == 0 and scores and parents()[0] in entries and parents()[0] not in todo:
                todo.append(parents()[0])  # measure the best again
            if not todo:
                time.sleep(2)
                continue
            for n in todo:
                try:
                    m = measure(board, entries[n], n, a.out, rnd)
                    fails = 0
                except Exception as ex:  # a hiccup of the board server: release, check, reserve again, go on
                    fails += 1
                    say(f"{n}: measurement failed ({type(ex).__name__}: {str(ex)[:120]}); failure {fails} in a row")
                    try:
                        ok = board.close() and ok
                    except Exception as ex2:
                        say(f"closing the board failed too: {ex2}")
                    if fails >= MAX_FAILS or not ok:
                        raise
                    time.sleep(60)
                    board = Board(a.board, a.out)
                    continue
                if m["sane"] < 0.999:
                    say(f"{n}: capture check failed ({m['sane']:.1%}) — not scored")
                    continue
                scores.setdefault(n, []).append(score(m))
                with open(lpath, "a") as f:
                    f.write(
                        json.dumps(dict(m, name=n, parent=meta[n][0], mutations=meta[n][1], time=time.time())) + "\n"
                    )
                done += 1
                best = parents()[0]
                by = " ".join(f"{x:.1f}" for x in m["strict"])
                say(f"{done:4d} {n} score {score(m):5.2f} strict {sum(m['strict']):5.2f} ({by}) windowed "
                    f"{sum(m['windowed']):5.1f} differ {100 * m['differ']:4.1f}%  from {meta[n][0]}  | best {best} "
                    f"{mean(best):.2f} (n={len(scores[best])})")  # fmt: skip
                keep = set(parents()) | set(pending) | set(todo)
                for old in [k for k in entries if k not in keep]:  # forget bitstreams that are out of the race
                    del entries[old]
                if done % HEALTH_EVERY == 0:
                    ok = board.close() and ok
                    board = Board(a.board, a.out)
        say("search done; parents:", ", ".join(f"{p} {mean(p):.2f} (n={len(scores[p])})" for p in parents()))
    finally:
        pool.terminate()
        ok = board.close() and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
