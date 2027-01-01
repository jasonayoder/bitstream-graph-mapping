"""One worker process per board: reserve it, measure networks on request, check its health, release it.

Why (WORKLOG item 29): the search over reservoir wirings (``evolve_res.py``) and the transfer test
(``measure_res.py``) measure the same network on one board or on several at once — on several to ask whether a
network works on more than the chip it was found on, or to select for networks that do. Each board gets its own
process (the board client is not shared between threads); the caller hands every worker the same task and collects
the answers. A worker that hits a hiccup of the board server releases its board (which runs the health check),
waits and reserves it again; a failed health check ends that worker and is reported — the caller must stop.

``measure`` is the one measurement all these tools use: fresh random input sequences, every 20th twice, and the
processing capacity from ``analyze_xwalsh``."""

from __future__ import annotations

import multiprocessing
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def measure(board, entry: dict, name: str, out: str, rnd: random.Random, trials: int) -> dict:
    """Run ``trials`` random input sequences (every 20th twice) on network ``name`` on ``board``; returns its
    scores: strict and windowed processing capacity by order, the share of samples in which repeats differ, the
    share of trials that pass the capture check, and the folder with the raw trials (relative to ``out``)."""
    import analyze_xwalsh
    import design5
    import numpy as np

    steps = design5.VARIANTS[name]["L"]
    words = ["".join(rnd.choice("01") for _ in range(steps)) for _ in range(trials)]
    words += words[::20]
    rnd.shuffle(words)
    board.out = os.path.join(out, name, f"{time.time():.0f}")
    os.makedirs(board.out, exist_ok=True)
    recs = board.trials("stream", entry, words, {"bits": 0}, header="")
    first, diffs = {}, []
    for r in recs:
        if r["word"] in first:
            a = first[r["word"]]
            diffs.append(np.mean([c1 != c2 for x1, x2 in zip(a["x"], r["x"]) for c1, c2 in zip(x1[2:], x2[2:])]))
        else:
            first[r["word"]] = r
    sane = sum(r["x"][0][:2] == "00" for r in recs) / len(recs)
    _, strict, _ = analyze_xwalsh.capacity(board.out, 1)
    _, wide, _ = analyze_xwalsh.capacity(board.out)
    return {"strict": [strict[k][1] for k in strict], "windowed": [wide[k][1] for k in wide],
            "differ": float(np.mean(diffs)) if diffs else 0.0, "sane": sane,
            "folder": os.path.relpath(board.out, out)}  # fmt: skip


def _serve(letter: str, out: str, tasks, results, sim: bool):
    """The worker: reserve ``letter``, then serve tasks until told to stop; always report how the board was left."""
    import design5
    from xres import Board, SimBoard

    make = lambda: (SimBoard if sim else Board)(letter, out)  # noqa: E731
    board = None
    try:
        board = make()
        results.put((letter, "ready", True))
        while True:
            task = tasks.get()
            if task[0] == "stop":
                break
            if task[0] == "health":  # release (runs the health check) and reserve again
                ok, board = board.close(), None
                results.put((letter, "health", ok))
                if not ok:
                    return
                board = make()
                continue
            _, name, spec, entry, seed, trials = task
            design5.VARIANTS[name] = spec
            try:
                results.put((letter, "result", measure(board, entry, name, out, random.Random(seed), trials)))
            except Exception as ex:  # a hiccup: release, check, wait, reserve again
                err = f"{type(ex).__name__}: {str(ex)[:200]}"
                try:
                    ok = board.close()
                except Exception:
                    ok = False
                board = None
                results.put((letter, "result", {"error": err, "health": ok}))
                if not ok:
                    return
                time.sleep(2 if sim else 60)
                board = make()
    except Exception as ex:
        results.put((letter, "result", {"error": f"worker died: {type(ex).__name__}: {str(ex)[:200]}", "health": None}))
    finally:
        ok = True
        if board is not None:
            try:
                ok = board.close()
            except Exception:
                ok = False
        results.put((letter, "closed", ok))


class Workers:
    """The caller's side: one worker per board."""

    def __init__(self, boards: list[str], out: str, sim: bool = False):
        """Start the workers and wait until every board is reserved (raises if one cannot be)."""
        ctx = multiprocessing.get_context("fork")
        self.boards, self.results = list(boards), ctx.Queue()
        self.tasks = {b: ctx.Queue() for b in boards}
        self.left = {}  # board -> health result when its worker ended
        self.procs = {b: ctx.Process(target=_serve, args=(b, os.path.join(out, f"board_{b}"), self.tasks[b],
                                                          self.results, sim)) for b in boards}  # fmt: skip
        for p in self.procs.values():
            p.start()
        got = self._collect("ready")
        if set(got) != set(boards) or self.left:
            self.close()
            raise RuntimeError(f"could not reserve every board: ready {sorted(got)}, ended {self.left}")

    def _collect(self, kind: str) -> dict:
        """Wait for one answer of ``kind`` from every board still working (a worker that ended counts as answered)."""
        got = {}
        while set(got) | set(self.left) != set(self.boards):
            letter, k, value = self.results.get()
            if k == "closed":
                self.left[letter] = value
            elif k == kind or (kind == "ready" and k == "result"):
                got[letter] = value
        return got

    def alive(self) -> list[str]:
        """Boards whose worker is still serving."""
        return [b for b in self.boards if b not in self.left]

    def measure(self, name: str, spec: dict, entry: dict, seed: int, trials: int) -> dict:
        """Measure network ``name`` on every board with the same input sequences; {board: scores or {"error": …}}."""
        for b in self.alive():
            self.tasks[b].put(("measure", name, spec, entry, seed, trials))
        return self._collect("result")

    def health(self) -> dict:
        """Release, health-check and reserve every board again; {board: passed}."""
        for b in self.alive():
            self.tasks[b].put(("health",))
        return self._collect("health")

    def close(self) -> dict:
        """Stop the workers (each releases its board and runs the health check); {board: passed}."""
        for b in self.alive():
            self.tasks[b].put(("stop",))
        while set(self.left) != set(self.boards):
            letter, k, value = self.results.get()
            if k == "closed":
                self.left[letter] = value
        for p in self.procs.values():
            p.join(timeout=30)
        return dict(self.left)
