#!/usr/bin/env python3
"""Run the XOR time-delay reservoirs (``design4.py``, ``design5.py``) on a board through iCEFARM and log every trial.

    .venv312/bin/python pulse_decay/xres.py words  <out> --variant x1 [--board C] [--bits 2] [--repeats 60]
    .venv312/bin/python pulse_decay/xres.py stream <out> --variant y1 [--board C] [--trials 2000]
    .venv312/bin/python pulse_decay/xres.py esp    <out> --variant y4 [--board C] [--trials 300]
    .venv312/bin/python pulse_decay/xres.py kernel <out> --variant n9 [--board C] [--trials 4] [--repeats 48]
    .venv312/bin/python pulse_decay/xres.py equal  <out> --variant q1 [--board C] [--trials 2000] [--snr 24]
    .venv312/bin/python pulse_decay/xres.py chain  <out> --variant v1 [--board C] [--trials 200] [--pattern chain]

Why (WORKLOG item 26, ``RESERVOIR_NOTES.md``): the experiments of Haynes et al. 2015 on this chip. Stage ``words``:
every input word of ``--bits`` data bits (played first bit first, followed by the header bit 1, as in the paper),
``--repeats`` times each, in random order; before every trial the reservoirs are forced into their fixed point.
Stage ``stream`` (variants with a long word): ``--trials`` random input sequences, each as long as the variant's
word, no header; every 20th sequence is run five times (repeatability). Stage ``esp`` (the echo state property):
``--trials`` pairs of sequences whose first halves differ and whose second halves are the same; the first of a pair
is run twice (records carry ``pair`` and ``role`` a / a2 / b). Stage ``kernel`` (the paper's kernel quality and
generalisation): ``--trials`` draws; per draw ``--repeats`` sequences that share their first half and differ in the
second (kind ``kernel``) and as many that differ in the first half and share the second (kind ``general``), each run
three times. Stage ``equal`` (channel equalisation, ``channel.py``): ``--trials`` stretches of a 4-level symbol
stream sent through a distorting, noisy channel; the channel's output, quantised to the variant's input bits per
step, is the reservoir's input (records carry the symbols ``d`` and the channel output ``u``). Stage ``chain``
(the configurable bitstream, ``design6.py``): the network is configured as a test pattern (``chain_net``) and random
sequences are played; printed per node (``analyze_chain.py``): after how many samples a rising and a falling step
of the input show, and how exactly. Pattern ``chain``: node 0 passes the input on, every other node copies the node
before it — the time of one hop on the chip (it should be one sample) and how far a signal stays in step.
Pattern ``inputs``: every node passes the input on itself — no hop at all, only the registers that launch the
input and capture the nodes. Pattern ``pairs``: even nodes pass the input on, odd nodes copy the node before — one
hop each. One
JSON line per trial in ``<out>/trials.jsonl``: variant, the word (data bits in play order), and per captured signal
(``rdesign.signals``) its samples as a string of bits. Board handling as ``trial.py`` (only bitstreams of the checked
manifest; health check at the end)."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rdesign  # noqa: E402
import trial  # noqa: E402

BATCH = 6  # streams per upload batch


class Board(trial.Board):
    """``trial.Board`` with the XOR reservoirs' protocol."""

    def trials(self, stage, entry, words, meta=None, header="1", each=None, config=None) -> list[dict]:
        """Run one trial per word (data bits; ``header`` is appended here); log and return the records. ``meta``:
        fields for every record; ``each``: one dict of fields per word; ``config``: the configuration of a
        ``design6`` variant, sent at the start of every stream."""
        from bgm.backends.icefarm import stream_decode, stream_header
        from bgm.chip import bram

        data, v = entry["data"], entry["variant"]
        if self.loaded != v:  # the full, checked bitstream once; it becomes the board's base
            full = self.pt.write(self.td, v + ".bin", data)
            self.pt.send(self.be, [(full, stream_header([0] * 16, trial.HZ))], self.log, f"{v} (full)")
            self.loaded = v
        rec = (64).to_bytes(3, "big") + (1).to_bytes(2, "big") + data[64:65]  # rewrite one byte: reloads the FPGA
        patch = self.pt.write(self.td, "reload.patch", rec)
        pline = bram.patch_line(data, data, rec)
        per_trial = list(each) if each else []
        fr = rdesign.get(v)[1]
        cfg_args = {"config": config} if config is not None else {}  # goes to every stream of every batch
        per = (trial.MAX_CYCLES - len(fr.stream(v, [], **cfg_args)[0])) // len(fr.trial_bits(v, "1")[0])
        chunks = [words[i : i + per] for i in range(0, len(words), per)]
        out = []
        for i in range(0, len(chunks), BATCH):
            built = [fr.stream(v, [w + header for w in c], **cfg_args) for c in chunks[i : i + BATCH]]
            res = self.pt.send(self.be, [(patch, stream_header([int(c) for c in bits], trial.HZ) + pline)
                                         for bits, _ in built], self.log, f"{v} {stage}")  # fmt: skip
            self.log.clear()
            for c, (bits, at), r in zip(chunks[i : i + BATCH], built, res):
                if not isinstance(r, dict) or r.get("status") != "ok":
                    raise RuntimeError(f"{v} {stage}: {r}")
                sampled = "".join(map(str, stream_decode(str(r["out"]), len(bits))))
                for w, a in zip(c, at):
                    fields = per_trial.pop(0) if per_trial else {}
                    out.append(dict(fields, **(meta or {}), stage=stage, board=self.board, variant=v,
                                    sha256=entry["sha256"][:16],
                                    word=w, x=fr.decode(v, sampled, a), time=time.time()))  # fmt: skip
        with open(os.path.join(self.out, "trials.jsonl"), "a") as f:
            for r in out:
                f.write(json.dumps(r) + "\n")
        return out


def chain_net(variant: str, pattern: str) -> list[dict]:
    """The test networks of the ``chain`` stage for a ``design6`` variant (as ``design6.config_bits`` takes them):
    ``chain`` — node 0 passes the input on, node i copies node i - 1; ``inputs`` — every node passes the input on;
    ``pairs`` — even nodes pass the input on, odd nodes copy the node before. A node that passes the input on has
    the function constant 0 and its input switch on, so its two sources do not matter."""
    import design6

    n, cand = design6.spec(variant)["N"], design6.candidates(variant)
    feeds = {"chain": lambda i: i == 0, "inputs": lambda i: True, "pairs": lambda i: i % 2 == 0}[pattern]
    return [{"in": 0 if feeds(i) else None, "fn": "zero" if feeds(i) else "a",
             "links": [[cand[i][0][0], 3], [cand[i][1][0], 3]]} for i in range(n)]  # fmt: skip


class SimBoard:
    """Stands in for ``Board`` without hardware: the timing simulation (``sim.py``) of the built netlist, with a
    lookup-table delay of about 2.6 ns as measured on the chip and a little different for every board letter; the
    long wires of a network with matched links are included, all other wires take no time. For testing the tools that
    drive boards (``evolve_res.py``, ``measure_res.py``) end to end; far too slow for real work, and no prediction of
    the chip. Needs the netlist the build leaves in ``build/pulse_decay/<variant>.json``."""

    def __init__(self, board: str, out: str):
        """Only remembers the letter and where to log."""
        self.board, self.out = board, out
        self.lut = 2.55 + 0.03 * (sum(map(ord, board)) % 5)
        os.makedirs(out, exist_ok=True)

    def trials(self, stage, entry, words, meta=None, header="1", each=None, config=None) -> list[dict]:
        """As ``Board.trials``, simulated (all trials in one simulated stream)."""
        import sim

        v = entry["variant"]
        wires = rdesign.wire_delays(v, self.lut)
        res = sim.run4(v, [w + header for w in words], config=config, lut=self.lut, delays=wires)
        out = [dict(each[i] if each else {}, **(meta or {}), stage=stage, board=self.board, variant=v,
                    sha256=str(entry.get("sha256", "simulation"))[:16], word=w, x=x, time=time.time())
               for i, (w, x) in enumerate(zip(words, res))]  # fmt: skip
        with open(os.path.join(self.out, "trials.jsonl"), "a") as f:
            for r in out:
                f.write(json.dumps(r) + "\n")
        return out

    def close(self) -> bool:
        """Nothing to release; always healthy."""
        return True


def main() -> int:
    """Run one stage on the board."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("words", "stream", "esp", "kernel", "equal", "chain"))
    ap.add_argument("--snr", type=float, default=24.0, help="equal: signal-to-noise ratio of the channel in dB")
    ap.add_argument("--trials", type=int, default=2000, help="stream: number of random input sequences")
    ap.add_argument("out")
    ap.add_argument("--variant", default="x1")
    ap.add_argument("--board", default="C")
    ap.add_argument("--bits", type=int, default=2)
    ap.add_argument("--repeats", type=int, default=60)
    ap.add_argument("--pattern", choices=("chain", "inputs", "pairs"), default="chain", help="chain: the test network")
    a = ap.parse_args()
    e = trial.manifest()[a.variant]
    rnd = random.Random(f"{a.variant} {a.bits} {a.what}")
    if a.what == "stream":  # random sequences as long as the variant's word; every 20th is repeated five times
        wb = rdesign.steps(a.variant) * rdesign.channels(a.variant)
        words = ["".join(rnd.choice("01") for _ in range(wb)) for _ in range(a.trials)]
        words += [w for w in words[::20] for _ in range(4)]
    elif a.what == "esp":  # pairs of sequences with different first halves and the same second half
        half, words, each = rdesign.steps(a.variant) * rdesign.channels(a.variant) // 2, [], []
        bits = lambda n: "".join(rnd.choice("01") for _ in range(n))  # noqa: E731
        for pair in range(a.trials):
            first, other, common = bits(half), bits(half), bits(half)
            for role, w in (("a", first + common), ("a2", first + common), ("b", other + common)):
                words.append(w)
                each.append({"pair": pair, "role": role})
        order = list(range(len(words)))
        rnd.shuffle(order)
        words, each = [words[i] for i in order], [each[i] for i in order]
    elif a.what == "equal":  # channel equalisation: every trial is a stretch of the distorted, noisy channel output
        import channel

        words, each = [], []
        for _ in range(a.trials):
            dsym, u = channel.transmit(rdesign.steps(a.variant), a.snr, rnd)
            words.append(channel.encode(u, rdesign.channels(a.variant)))
            each.append({"d": dsym, "u": [round(x, 4) for x in u], "snr": a.snr})
    elif a.what == "chain":  # calibration of the configurable bitstream: one chain through all nodes
        import design6

        net = chain_net(a.variant, a.pattern)
        words = ["".join(rnd.choice("01") for _ in range(rdesign.steps(a.variant))) for _ in range(a.trials)]
        each = None
    elif a.what == "kernel":  # the paper's kernel quality and generalisation: sets of M sequences, each run 3 times
        half, words, each = rdesign.steps(a.variant) // 2, [], []
        bits = lambda n: "".join(rnd.choice("01") for _ in range(n))  # noqa: E731
        for draw in range(a.trials):
            fixed_start, fixed_end = bits(half), bits(half)
            for kind in ("kernel", "general"):
                for m in range(a.repeats):
                    w = fixed_start + bits(half) if kind == "kernel" else bits(half) + fixed_end
                    for rep_ in range(3):
                        words.append(w)
                        each.append({"draw": draw, "kind": kind, "m": m, "rep": rep_})
        order = list(range(len(words)))
        rnd.shuffle(order)
        words, each = [words[i] for i in order], [each[i] for i in order]
    else:
        words = [f"{i:0{a.bits}b}" for i in range(2**a.bits)] * a.repeats
    if a.what not in ("esp", "kernel", "equal", "chain"):
        rnd.shuffle(words)
        each = None
    b, ok = Board(a.board, a.out), True
    try:
        t0 = time.time()
        config = design6.config_bits(a.variant, net) if a.what == "chain" else None
        meta = {"bits": a.bits, "pattern": a.pattern} if a.what == "chain" else {"bits": a.bits}
        recs = b.trials(a.what, e, words, meta, header="" if a.what != "words" else "1", each=each, config=config)
        if a.what == "chain":
            import analyze_chain

            print(analyze_chain.report(recs), flush=True)
        sig = rdesign.signals(a.variant)
        print(f"{len(recs)} trials in {time.time() - t0:.0f} s; per reservoir: share of 1s in the node's samples, and "
              "of trials that end at 0 / at 1 / still changing in the last 16 samples", flush=True)  # fmt: skip
        for j, (r, name, _) in enumerate(sig):
            if name != "x":
                continue
            xs = [t["x"][j] for t in recs if "1" in t["word"] or True]
            ones = sum(x.count("1") for x in xs) / sum(map(len, xs))
            end0 = sum(set(x[-16:]) == {"0"} for x in xs) / len(xs)
            end1 = sum(set(x[-16:]) == {"1"} for x in xs) / len(xs)
            ch = rdesign.input_channel(a.variant, r)  # the node's first three samples must be 0, 0, first input
            echo = (sum(t["x"][j][:3] == "00" + (t["word"] + "1")[ch] for t in recs) / len(recs)
                    if ch is not None else float("nan"))  # fmt: skip
            print(f"  {rdesign.labels(a.variant)[r]}: ones {ones:.0%}; end at 0 {end0:.0%}, at 1 "
                  f"{end1:.0%}, changing {1 - end0 - end1:.0%}; capture sane (starts 0, 0, first input bit) in "
                  f"{echo:.1%} of the trials", flush=True)  # fmt: skip
    finally:
        ok = b.close() and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
