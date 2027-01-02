#!/usr/bin/env python3
"""Search over the wiring of a Boolean-network reservoir on one or more boards: mutate, build, measure on the chip,
keep the best.

    .venv312/bin/python pulse_decay/evolve_res.py <out> [--board C | --boards A,B,C [--across min|mean]]
        [--hours 3] [--seed 1] [--nodes 24] [--score strict|windowed|nonlinear] [--random 12] [--trials 700]
        [--seed-from genomes.json --seed-names e0643,e0633] [--task equal [--snr 24]] [--matched 1.0]
        [--pass-nodes] [--qd] [--vrc v1] [--sim]

Why (WORKLOG items 28 and 29): random Boolean networks in unclocked logic (``design5.boolean_net``) are repeatable
but have a modest processing capacity. This asks whether a search over wirings does better than drawing at random.
It is the project's own method — the circuit is changed, the chip judges — applied to a reservoir, here at the level
of the network description (every candidate is built by the toolchain and passes the same checks as every other
bitstream of this folder; nothing unchecked reaches a board).

- **A network** ("genome"): ``--nodes`` nodes (24); per node a two-input function (one of
  ``design5.FUNCTIONS``), two source nodes, per source a delay of one or two input bits, and whether the node XORs
  the input on. With ``--pass-nodes`` a node can also be a plain one that only passes its input bit on (in
  searches on the clocked model of a network this made no clear difference, journal 47).
- **Matched links** (``--matched 1.0``): a link is meant to take one or two input bits. Without this option it is a
  line of a fixed number of cells, and the wire from its source comes on top, so that almost every signal arrives too
  late and falls further behind the input clock with every node it passes. With it every link gets the number of cells
  with which it takes the intended time, its wire included (``design5.py``, "Matched links"). The number is the speed
  the links are made for: 1 = the delays measured on board C, 1.02 = a chip whose delays are 2 % longer.
- **Score**: the strict processing capacity (``analyze_xwalsh.capacity``, readout of the present sample: the sum
  over all subsets of up to four of the last eight input bits of the r² with which a linear readout gives the
  subset's parity, on unseen sequences), measured on the chip with ``--trials`` fresh random input sequences. A
  network measured more than once scores the mean. ``--score windowed`` uses the 6-sample readout instead,
  ``--score nonlinear`` only the orders 2 to 4 of the strict one (processing without plain memory), ``--score
  parity3`` the r² of one function: the parity of the bits 1, 2 and 3 steps back.
- **A task instead** (``--task equal``): the network gets the 4-bit samples of the distorting channel of
  ``channel.py`` on four input channels (an input node XORs one of them on; which one can mutate) and scores
  −log10 of the symbol error rate of a linear readout of its present state (2 = one error in a hundred, 3 = one in
  a thousand; it cannot read better than half an error in the test set).
- **Several boards** (``--boards``): every candidate is measured on all of them with the same input sequences
  (``boardpool.py``: one worker process per board) and scores the **lowest** of its boards (``--across min``; or
  their mean) — a search for networks that work on every chip, not only on the one they were found on.
- **Search**: steady state. ``MU`` best networks are the parents; a child is a parent with one to three mutations
  (another source, another function, another delay, input on or off). Up to ``WORKERS`` children are being built
  at any time; each finished one is measured and enters the population if it beats the worst parent. Every
  ``RECHECK`` measurements the best network is measured again, so that a lucky score does not stay on top.
- **A map instead of a winner** (``--qd``, MAP-Elites as in the project's oscillator studies): the networks are
  sorted into cells by what kind of reservoir they are — (memory: capacity of order 1, rounded down; nonlinear
  processing: capacity of orders 2 to 4, rounded down) — each cell keeps its best network (by the score), and
  parents are drawn from all cells alike. The result is the frontier between memory and nonlinearity that this
  substrate can reach, not one network. The network with the fewest measurements among the cell-holders is the
  one measured again.
- **Without the toolchain** (``--vrc v1``): the candidates are configurations of ONE bitstream (``design6.py``,
  built and checked once); a candidate costs its measurement only. A node's sources can then only be chosen among
  that bitstream's candidates for the node.
- **Start**: ``--random`` random networks (half with all functions, half without XOR and copies), measured the
  same way — they are also the random baseline the search is compared with — and, with ``--seed-from`` /
  ``--seed-names``, networks taken from another search (to continue it, or to adapt its winners to another board).
- **Staying alive:** a measurement that fails on some board (a hiccup of the board server) is logged and skipped —
  the board's worker releases it, runs the health check and reserves it again; after ``MAX_FAILS`` failures in a
  row, or when a health check fails, the search stops. All boards are released and health-checked every
  ``HEALTH_EVERY`` measurements and at the end.
- **Without a board** (``--sim``): the same loop on the timing simulation with tiny networks — a test of the tool
  itself (``xres.SimBoard``), not of reservoirs.

Files in ``<out>``: ``config.json`` (the options), ``genomes.json`` (every network by name; a ``design5`` variant
file), ``log.jsonl`` (one line per measurement: name, parent, mutations, score, capacity by order strict and windowed
and repeatability — means over the boards — and the same per board, time), ``board_<letter>/<name>/<time>/`` (the
raw trials), ``progress.log``. For long runs start it through ``snapshot_run.sh``."""

from __future__ import annotations

import argparse
import json
import math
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
SIM_SHAPE = {"S": 24, "B": 1, "L": 16, "taps": 0}  # --sim: short input sequences, or the simulation takes for ever
SCORES = {"strict": lambda m: sum(m["strict"]), "windowed": lambda m: sum(m["windowed"]),
          "nonlinear": lambda m: sum(m["strict"][1:]), "parity3": lambda m: m["named"]["parity3"],
          "ser": lambda m: -math.log10(max(m["ser"], 0.5 / m["n_test"]))}  # fmt: skip


def mutate(nodes: list, rnd: random.Random, channels: int = 1, cand: list | None = None,
           plain: bool = False) -> tuple[list, list[str]]:  # fmt: skip
    """A copy of ``nodes`` with one to three random changes; returns it and a description of the changes.
    ``channels``: the number of input channels an input node can choose from; ``cand``: per node and input the
    sources that can be chosen (the configurable bitstream; default: every node). ``plain`` (``--pass-nodes``): an
    input node can also become a plain one, which only passes its input bit on and has neither function nor sources:
    half of the nodes whose input is switched on do, and half of the function changes of an input node. A plain node
    that changes its function or loses its input gets a random function of two random nodes again."""
    import design5

    nodes = json.loads(json.dumps(nodes))
    notes = []

    def make_plain(i: int) -> None:
        """Node ``i`` only passes its input bit on from now on."""
        nodes[i] = {"in": nodes[i]["in"], "links": []}
        notes.append(f"node {i} plain input of channel {nodes[i]['in']}")

    def make_function(node: dict) -> None:
        """A node without sources gets a random function of two random nodes (drawn as in design5.boolean_net)."""
        node["links"] = [[rnd.randrange(len(nodes)), 7 if rnd.random() < 0.3 else 3, 0, 0, 1] for _ in range(2)]
        node["fn"] = rnd.choice(tuple(design5.FUNCTIONS))

    for _ in range(rnd.choice((1, 1, 2, 3))):
        i, kind = rnd.randrange(len(nodes)), rnd.choice(("source", "source", "function", "delay", "input"))
        if kind in ("source", "delay") and not nodes[i]["links"]:  # a plain node has no sources: take another node
            i = rnd.choice([j for j, q in enumerate(nodes) if q["links"]])
        node = nodes[i]
        if kind == "source":
            k = rnd.randrange(2)
            node["links"][k][0] = rnd.choice(cand[i][k]) if cand else rnd.randrange(len(nodes))
            notes.append(f"node {i} source {k} <- node {node['links'][k][0]}")
        elif kind == "function" and not node["links"]:
            make_function(node)
            notes.append(f"node {i} function {node['fn']} (no longer plain)")
        elif kind == "function" and plain and node["in"] is not None and rnd.random() < 0.5:
            make_plain(i)
        elif kind == "function":
            node["fn"] = rnd.choice([f for f in design5.FUNCTIONS if f != node["fn"]])
            notes.append(f"node {i} function {node['fn']}")
        elif kind == "delay":
            k = rnd.randrange(2)
            node["links"][k][1] = 7 if node["links"][k][1] == 3 else 3
            notes.append(f"node {i} source {k} delay {1 if node['links'][k][1] == 3 else 2} bit")
        else:  # input on, off or (several channels) on another channel: 2 input nodes … a third of the nodes
            n_in = sum(n["in"] is not None for n in nodes)
            if node["in"] is None and n_in < max(3, len(nodes) // 3):
                node["in"] = rnd.randrange(channels)
                if plain and rnd.random() < 0.5:
                    make_plain(i)
                    continue
            elif node["in"] is not None and channels > 1 and rnd.random() < 0.5:
                node["in"] = rnd.choice([c for c in range(channels) if c != node["in"]])
            elif node["in"] is not None and n_in > 2:
                node["in"] = None
                if not node["links"]:
                    make_function(node)
            notes.append(f"node {i} input " + ("off" if node["in"] is None else f"on (channel {node['in']})"))
    return nodes, notes


def build_one(args: tuple) -> tuple[str, dict | None, str]:
    """Worker: build and check one network (``build.build``); returns (name, manifest entry, or None and the
    reason). A shell that misses its speed is tried once more with another placement seed. ``args``: (name, the
    variants file, keep the toolchain's intermediate files — the simulation needs the netlist)."""
    name, genomes_path, keep = args
    os.environ["PULSE_VARIANTS"] = genomes_path
    import importlib

    import design5

    importlib.reload(design5)
    import build

    importlib.reload(build)
    reason = ""
    for seed in (1, 2):
        build.SEED = seed
        try:
            e = build.build(name)
        except SystemExit as ex:
            reason = str(ex)
            continue
        e["data_path"] = os.path.join(ROOT, e["bin"])
        for ext in () if keep else (".json", ".asc", ".routed.json", ".report.json", ".nextpnr.log", ".yosys.log",
                                   ".icetime.txt"):  # fmt: skip
            try:
                os.remove(os.path.join(ROOT, "build", "pulse_decay", name + ext))
            except OSError:
                pass
        return name, e, ""
    return name, None, reason


def load_entry(e: dict) -> dict:
    """A manifest entry with its bitstream read in (what ``Board.trials`` wants)."""
    return dict(e, data=open(e["data_path"], "rb").read())


def combine(res: dict, score, across: str) -> dict:
    """One record from the boards' measurements of a network: the score (lowest or mean over the boards), the means
    over the boards of every measured number (lists and named values element by element), and the boards' own
    results."""
    vals, ms = [score(m) for m in res.values()], list(res.values())
    avg = lambda xs: sum(xs) / len(xs)  # noqa: E731
    out = {"score": min(vals) if across == "min" else avg(vals), "per_board": res}
    for key, v in ms[0].items():
        if isinstance(v, list):
            out[key] = [avg(x) for x in zip(*(m[key] for m in ms))]
        elif isinstance(v, dict):
            out[key] = {k: avg([m[key][k] for m in ms]) for k in v}
        elif isinstance(v, (int, float)):
            out[key] = avg([m[key] for m in ms])
    return out


def describe(rec: dict) -> str:
    """The measured numbers of one record, for the progress log."""
    if "ser" in rec:
        return (f"error rate {rec['ser']:.4f} (input bits alone {rec['ser_bits']:.4f}, software bound "
                f"{rec['ser_bound']:.4f}, linear equaliser {rec['ser_linear']:.4f})")  # fmt: skip
    by = " ".join(f"{x:.1f}" for x in rec["strict"])
    return (f"strict {sum(rec['strict']):5.2f} ({by}) windowed {sum(rec['windowed']):5.1f} differ "
            f"{100 * rec['differ']:4.1f}%")  # fmt: skip


def main() -> int:
    """Run the search for the given time."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--board", default="C")
    ap.add_argument("--boards", default="", help="several boards, comma-separated (instead of --board)")
    ap.add_argument("--across", choices=("min", "mean"), default="min", help="a network's score from its boards")
    ap.add_argument("--hours", type=float, default=3.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--nodes", type=int, default=24)
    ap.add_argument("--score", choices=tuple(SCORES), default="strict")
    ap.add_argument("--random", type=int, default=12, help="random networks at the start")
    ap.add_argument("--trials", type=int, default=TRIALS, help="input sequences per measurement")
    ap.add_argument("--seed-from", default="", help="a genomes.json of another search")
    ap.add_argument("--seed-names", default="", help="networks of --seed-from to start from, comma-separated")
    ap.add_argument("--matched", type=float, default=0.0,
                    help="make every link take its one or two input bits, wire included, on a chip whose delays are so "
                         "many times board C's (1 = board C; default: lines of a fixed length)")  # fmt: skip
    ap.add_argument("--pass-nodes", action="store_true", help="a node may also just pass its input bit on")
    ap.add_argument("--qd", action="store_true", help="keep a map of networks (memory × nonlinearity), not 4 parents")
    ap.add_argument("--vrc", default="", help="a design6 variant: candidates are its configurations, no builds")
    ap.add_argument("--task", choices=("capacity", "equal"), default="capacity")
    ap.add_argument("--snr", type=float, default=24.0, help="--task equal: the channel's signal-to-noise ratio (dB)")
    ap.add_argument("--sim", action="store_true", help="no board: the timing simulation (a test of this tool)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    shape = dict(SIM_SHAPE if a.sim else SHAPE)
    task = {"kind": "capacity"}
    if a.task == "equal":  # four input bits per step; the samples beyond the input are not needed
        if a.qd:
            raise SystemExit("--qd sorts networks by their capacities: not with --task equal")
        a.score, task = "ser", {"kind": "equal", "snr": a.snr}
        shape.update(B=4, S=shape["L"] + 4)
    if a.matched:
        shape["matched"] = a.matched
    score, channels, cand = SCORES[a.score], shape["B"], None
    if a.vrc:  # the configurable bitstream fixes the network's size, the sequence length and the candidate sources
        import design6

        if a.task == "equal":
            raise SystemExit("--vrc has one input channel: not with --task equal")
        if a.pass_nodes:
            raise SystemExit("--vrc: every node of that bitstream has two sources: not with --pass-nodes")
        if a.matched:
            raise SystemExit("--vrc: the links of that bitstream are fixed: not with --matched")
        v = design6.spec(a.vrc)
        shape.update(S=v["S"], L=v["L"], vrc=a.vrc)
        a.nodes, cand = v["N"], design6.candidates(a.vrc)
    boards = a.boards.split(",") if a.boards else [a.board]
    json.dump(vars(a), open(os.path.join(a.out, "config.json"), "w"), indent=1)
    gpath, lpath = os.path.join(a.out, "genomes.json"), os.path.join(a.out, "log.jsonl")
    os.environ["PULSE_VARIANTS"] = gpath
    genomes = json.load(open(gpath)) if os.path.exists(gpath) else {}
    json.dump(genomes, open(gpath, "w"))
    import design5
    from boardpool import Workers

    rnd = random.Random(f"evolve {a.seed} {len(genomes)}")
    scores, meta, kinds = {}, {}, {}  # name -> [scores]; -> (parent, mutations); -> [(memory, nonlinear capacity)]
    if os.path.exists(lpath):  # resume: take up the measurements made so far
        for line in open(lpath):
            r = json.loads(line)
            scores.setdefault(r["name"], []).append(r.get("score", score(r)))
            meta[r["name"]] = (r["parent"], r["mutations"])
            if "strict" in r:
                kinds.setdefault(r["name"], []).append((r["strict"][0], sum(r["strict"][1:])))
    say = lambda *x: print(time.strftime("%H:%M:%S"), *x, flush=True)  # noqa: E731

    def add(nodes, parent, notes) -> str:
        name = f"e{len(genomes):04d}"
        genomes[name] = design5.VARIANTS[name] = dict(shape, nodes=nodes)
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
            if a.vrc:
                net = design6.random_net(a.vrc, 1000 * a.seed + i, functions=fns)
            else:
                net = design5.boolean_net(1000 * a.seed + i, n=a.nodes, n_in=max(2, a.nodes // 6, channels),
                                          functions=fns, channels=channels)  # fmt: skip
            queue.append(add(json.loads(json.dumps(net)), None,
                             [f"random, functions: {'all' if i % 2 == 0 else 'AND/OR types'}"]))  # fmt: skip
    mean = lambda n: sum(scores[n]) / len(scores[n])  # noqa: E731

    def parents() -> list[str]:
        """The networks children are made from, best first: the MU best, or (--qd) the best of every cell."""
        ranked = sorted(scores, key=mean, reverse=True)
        if not a.qd:
            return ranked[:MU]
        cells = {}
        for n in ranked:  # best first, so the first network to claim a cell keeps it
            k = kinds[n]
            cells.setdefault((int(sum(x[0] for x in k) / len(k)), int(sum(x[1] for x in k) / len(k))), n)
        return list(cells.values())

    def again() -> str:
        """The network to measure once more: the best, or (--qd) the cell-holder measured least often."""
        ps = parents()
        return min(ps, key=lambda n: len(scores[n])) if a.qd else ps[0]

    def child() -> str:
        p = rnd.choice(parents())
        nodes, notes = mutate(genomes[p]["nodes"], rnd, channels, cand, a.pass_nodes)
        return add(nodes, p, notes)

    pool = multiprocessing.Pool(WORKERS)
    pending = {}  # name -> async result of its build
    base = None
    if a.vrc:  # the one bitstream of this search: built and checked now
        _, base, reason = pool.apply(build_one, ((a.vrc, gpath, a.sim),))
        if base is None:
            raise SystemExit(f"{a.vrc}: not built ({reason})")
        base = base if a.sim else load_entry(base)
    workers = Workers(boards, a.out, sim=a.sim)
    done, fails, t_end = 0, 0, time.time() + a.hours * 3600
    entries, ok = {}, True
    try:
        while time.time() < t_end or pending:
            todo = []
            while len(pending) < WORKERS and time.time() < t_end and not (base and todo):
                name = queue.pop(0) if queue else (child() if len(scores) >= 2 else None)
                if name is None:
                    break
                if base:  # a configuration of the one bitstream: nothing to build
                    entries[name] = base
                    todo.append(name)
                else:
                    pending[name] = pool.apply_async(build_one, ((name, gpath, a.sim),))
            for n in [n for n, r in pending.items() if r.ready()]:
                try:
                    _, e, reason = pending.pop(n).get()
                except Exception as ex:  # a worker that failed counts as a network that was not built
                    e, reason = None, f"{type(ex).__name__}: {ex}"
                if e is None:
                    say(f"{n}: not built ({reason[:80]})")
                    continue
                entries[n] = e if a.sim else load_entry(e)
                todo.append(n)
            if done and done % RECHECK == 0 and scores and again() in entries and again() not in todo:
                todo.append(again())  # measure the best (or a little-measured cell-holder) again
            if not todo:
                time.sleep(2)
                continue
            for n in todo:
                res = workers.measure(n, genomes[n], entries[n], rnd.randrange(1 << 30), a.trials, task)
                bad = {b: m["error"] for b, m in res.items() if "error" in m}
                if bad or set(res) != set(boards):
                    fails += 1
                    say(f"{n}: measurement failed ({bad or 'a board left'}); failure {fails} in a row")
                    if fails >= MAX_FAILS or workers.left:
                        raise RuntimeError("too many failed measurements, or a board's health check failed")
                    continue
                fails = 0
                if min(m["sane"] for m in res.values()) < 0.999:
                    say(f"{n}: capture check failed — not scored")
                    continue
                rec = combine(res, score, a.across)
                scores.setdefault(n, []).append(rec["score"])
                if "strict" in rec:
                    kinds.setdefault(n, []).append((rec["strict"][0], sum(rec["strict"][1:])))
                with open(lpath, "a") as f:
                    f.write(json.dumps(dict(rec, name=n, parent=meta[n][0], mutations=meta[n][1],
                                            time=time.time())) + "\n")  # fmt: skip
                done += 1
                best = parents()[0]
                each = "" if len(boards) == 1 else "  boards " + " ".join(f"{b}:{score(m):.2f}" for b, m in res.items())
                cells = f", {len(parents())} cells" if a.qd else ""
                say(f"{done:4d} {n} score {rec['score']:5.2f} {describe(rec)}{each}  from {meta[n][0]}  | best "
                    f"{best} {mean(best):.2f} (n={len(scores[best])}){cells}")  # fmt: skip
                keep = set(parents()) | set(pending) | set(todo)
                for old in [k for k in entries if k not in keep]:  # forget bitstreams that are out of the race
                    del entries[old]
                if done % HEALTH_EVERY == 0:
                    health = workers.health()
                    if workers.left or not all(health.values()):
                        raise RuntimeError(f"health check failed: {health} {workers.left}")
        say("search done; parents:", ", ".join(f"{p} {mean(p):.2f} (n={len(scores[p])})" for p in parents()[:12]))
    finally:
        pool.terminate()
        left = workers.close()
        ok = all(left.values())
        say("boards released; health:", " ".join(f"{b} {'PASS' if v else 'FAIL'}" for b, v in left.items()))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
