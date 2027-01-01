#!/usr/bin/env python3
"""Event-driven timing simulation of the synthesized pulse-ring netlist (no board, no vendor simulator).

    .venv312/bin/python pulse_decay/sim.py n9c            # a few demonstration trials, printed

Why: the ring and the pulse generator are unclocked loops whose behaviour lives in gate delays; the installed
simulators either have no delays or cannot run a combinational loop. This simulates the netlist Yosys wrote for
nextpnr (``build/pulse_decay/<variant>.json``: lookup tables, carry cells and flip-flops of every kind the design
uses) with a delay per cell, so the real design — command frames, pulse generator, ring, ripple lap counter, readout —
is tested together, and the cycle layout in ``frames.py`` is checked against it. It is a logic check, not a
prediction of the chip: delays are nominal (1 ns per lookup table, rise and fall settable separately for the ring
stages to make pulses shrink or grow), wires have no delay, and a pulse shorter than a cell's delay is swallowed
(inertial delay)."""

from __future__ import annotations

import heapq
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import frames  # noqa: E402

FF = re.compile(r"^SB_DFF(N?)(E?)(SR|SS|R|S)?$")


class Netlist:
    """The design's cells and nets, with the simulation state (one value per net bit)."""

    def __init__(self, path: str, ring_rise=1.0, ring_fall=1.0, lut=1.0, tco=0.3, delays=(), osc_period=1000 / 48):
        """Load Yosys's JSON netlist; ``ring_rise`` / ``ring_fall``: delay of the ring stages r0…; ``lut``: of every
        other lookup table; ``tco``: clock-to-output of the flip-flops (ns); ``delays``: (name pattern, rise, fall)
        for other cells, the first matching pattern wins (e.g. the far buffers of Phase 1's detours)."""
        m = json.load(open(path))["modules"]["pulse_ring"]
        self.port = {k: v["bits"][0] for k, v in m["ports"].items()}
        self.val, self.cells, self.readers = {}, [], {}
        for name, c in m["cells"].items():
            con = {k: v[0] for k, v in c["connections"].items()}
            cell = {"name": name, "type": c["type"], "con": con}
            if c["type"] == "SB_LUT4":
                cell["init"] = int(c["parameters"]["LUT_INIT"], 2)
                ring = re.fullmatch(r"r\d+", name) is not None
                special = next(((a, b) for pat, a, b in delays if re.fullmatch(pat, name)), None)
                cell["delay"] = special or ((ring_rise, ring_fall) if ring else (lut, lut))
            elif c["type"] in ("SB_CARRY", "SB_GB"):
                cell["delay"] = (0.1, 0.1)
            elif c["type"] == "SB_HFOSC":
                cell["osc"] = osc_period / 2
            elif c["type"] == "SB_RAM40_4K":  # block RAM, both ports clocked. Modelled as: the 16 data lines of
                # the addressed word are stored and returned as they are — right for every width mode as long as
                # the read and the write port use the same mode (they do: Yosys infers both from one memory)
                cell.update(ram=dict(c["connections"]), mem={}, tco=tco)
                i = len(self.cells)
                self.cells.append(cell)
                for port in ("RCLK", "WCLK"):
                    self.readers.setdefault(cell["ram"][port][0], []).append(i)
                for nets in cell["ram"].values():
                    for b in nets:
                        if isinstance(b, int):
                            self.val.setdefault(b, 0)
                continue
            elif FF.match(c["type"]):
                neg, en, rs = FF.match(c["type"]).groups()
                cell.update(neg=bool(neg), en=bool(en), rs=rs or "", tco=tco)
            else:
                raise ValueError(f"cell type {c['type']} is not modelled")
            i = len(self.cells)
            self.cells.append(cell)
            out = con[{"SB_LUT4": "O", "SB_CARRY": "CO", "SB_GB": "GLOBAL_BUFFER_OUTPUT",
                       "SB_HFOSC": "CLKHF"}.get(c["type"], "Q")]  # fmt: skip
            cell["out"] = out
            for k, b in con.items():
                if b != out or k not in ("O", "CO", "Q", "GLOBAL_BUFFER_OUTPUT", "CLKHF"):
                    if isinstance(b, int):
                        self.readers.setdefault(b, []).append(i)
                        self.val.setdefault(b, 0)
            self.val.setdefault(out, 0)
        self.t, self.heap, self.seq, self.pending = 0.0, [], 0, {}
        for i, c in enumerate(self.cells):  # let every combinational cell settle from the all-zero start
            if "delay" in c:
                self._schedule(i)
            if "osc" in c:  # the chip's own oscillator: toggles for ever
                self.seq += 1
                heapq.heappush(self.heap, (c["osc"], self.seq, i, 1))
        self.run(50.0)

    def v(self, b) -> int:
        """Value of a net bit (constants are the strings "0" / "1")."""
        return self.val[b] if isinstance(b, int) else int(b == "1")

    def _target(self, c) -> int:
        """What a combinational cell's output should be for its present inputs."""
        g = c["con"]
        if c["type"] == "SB_LUT4":
            k = self.v(g["I0"]) | self.v(g["I1"]) << 1 | self.v(g["I2"]) << 2 | self.v(g["I3"]) << 3
            return c["init"] >> k & 1
        if c["type"] == "SB_GB":
            return self.v(g["USER_SIGNAL_TO_GLOBAL_BUFFER"])
        a, b, ci = self.v(g["I0"]), self.v(g["I1"]), self.v(g["CI"])
        return (a & b) | ((a | b) & ci)

    def _schedule(self, i):
        """(Re)plan a combinational cell's output change; a change undone before it happens is dropped."""
        c = self.cells[i]
        want = self._target(c)
        if want != self.val[c["out"]]:
            if i not in self.pending:
                self.seq += 1
                self.pending[i] = self.seq
                heapq.heappush(self.heap, (self.t + c["delay"][0 if want else 1], self.seq, i, None))
        else:
            self.pending.pop(i, None)

    def _set(self, b, value):
        """Change a net and tell its readers (flip-flops see clock edges and asynchronous resets here)."""
        if self.val[b] == value:
            return
        self.val[b] = value
        for i in self.readers.get(b, ()):
            c = self.cells[i]
            if "ram" in c:
                if value == 1:
                    self._ram_edge(c, b)
                continue
            if "delay" in c:
                self._schedule(i)
                continue
            g = c["con"]
            asyn = c["rs"] in ("R", "S")
            if asyn and g.get(c["rs"]) == b and value == 1:
                self._ff_out(i, 0 if c["rs"] == "R" else 1)
            elif g["C"] == b and value == (0 if c["neg"] else 1):
                if asyn and self.v(g[c["rs"]]):
                    continue  # held by the asynchronous reset / set
                if c["en"] and not self.v(g["E"]):
                    continue
                d = self.v(g["D"])
                if c["rs"] == "SR" and self.v(g["R"]):
                    d = 0
                if c["rs"] == "SS" and self.v(g["S"]):
                    d = 1
                self._ff_out(i, d)

    def _ram_edge(self, c, clock_net):
        """A rising clock edge at a block RAM: write the addressed word, or put the addressed word on the outputs."""
        g = c["ram"]
        num = lambda nets: sum(self.v(x) << n for n, x in enumerate(nets))  # noqa: E731
        if g["WCLK"][0] == clock_net and self.v(g["WE"][0]) and self.v(g["WCLKE"][0]):
            c["mem"][num(g["WADDR"])] = num(g["WDATA"])
        if g["RCLK"][0] == clock_net and self.v(g["RE"][0]) and self.v(g["RCLKE"][0]):
            word = c["mem"].get(num(g["RADDR"]), 0)
            for n, net in enumerate(g["RDATA"]):
                if isinstance(net, int):
                    self.seq += 1
                    heapq.heappush(self.heap, (self.t + c["tco"], self.seq, ("net", net), word >> n & 1))

    def _ff_out(self, i, value):
        """A flip-flop's output takes ``value`` after its clock-to-output delay."""
        self.seq += 1
        heapq.heappush(self.heap, (self.t + self.cells[i]["tco"], self.seq, i, value))

    def run(self, until: float):
        """Process events up to time ``until``."""
        while self.heap and self.heap[0][0] <= until:
            self.t, sq, i, value = heapq.heappop(self.heap)
            if isinstance(i, tuple):  # a block RAM output bit
                self._set(i[1], value)
                continue
            c = self.cells[i]
            if value is None:  # a combinational cell
                if self.pending.get(i) != sq:
                    continue
                del self.pending[i]
                value = self._target(c)
            elif "osc" in c:
                self.seq += 1
                heapq.heappush(self.heap, (self.t + c["osc"], self.seq, i, 1 - value))
            self._set(c["out"], value)
        self.t = until

    def stream(self, bits: str, period: float = 400.0) -> str:
        """Run a stream as the firmware does: put each input bit, raise the clock, lower it, sample pin 27 at the end
        of the cycle. Returns the sampled output bits."""
        out = []
        for b in bits:
            self._set(self.port["din"], int(b))
            self.run(self.t + period * 0.25)
            self._set(self.port["clk"], 1)
            self.run(self.t + period * 0.5)
            self._set(self.port["clk"], 0)
            self.run(self.t + period * 0.25)
            out.append(str(self.val[self.port["dout"]]))
        return "".join(out)


def run3(variant: str, u: str, features=("alive",), period: float = 400.0, pol=0, wsel=3, mix=0, **delays) -> dict:
    """Simulate the reservoir probe (``design3.py``) on input sequence ``u``; returns {feature: its bit per input
    step}. As on the board, every feature is a separate run of the same input (a fresh netlist)."""
    import frames3

    out = {}
    for f in features:
        bits, t0 = frames3.run_bits(u, f, pol=pol, wsel=wsel, mix=mix)
        out[f] = frames3.decode(netlist(variant, **delays).stream(bits, period), t0, len(u))
    return out


def run4(variant: str, words: list[str], period: float = 1000.0, config: str | None = None, **delays) -> list:
    """Simulate trials of the XOR time-delay reservoirs (``design4.py``): per trial, per captured signal, its
    samples. ``period``: the stream cycle in ns (the board: 1000); the oscillator runs at 48 MHz. ``config``: the
    configuration of a ``design6`` variant (which network it is)."""
    import rdesign

    fr = rdesign.get(variant)[1]
    bits, at = fr.stream(variant, words, **({"config": config} if config is not None else {}))
    out = netlist(variant, **delays).stream(bits, period)
    return [fr.decode(variant, out, a) for a in at]


def settles(variant: str, bits: str, period: float = 400.0, after: float = 2000.0) -> bool:
    """Whether the design is static after the stream ``bits``: no event left ``after`` ns after its last cycle (a
    free-running oscillation always has one pending). Used to check Phase 1's quiet state (``frames2.state_bits``)."""
    n = netlist(variant)
    n.stream(bits, period)
    n.run(n.t + after)
    return not n.heap


def netlist(variant: str, **kw) -> Netlist:
    """The simulated design of a built variant."""
    return Netlist(os.path.join(ROOT, "build", "pulse_decay", variant + ".json"), **kw)


def trials(variant: str, specs: list[dict], period: float = 400.0, **delays) -> list[tuple]:
    """Simulate a list of trials (``frames.trial_bits`` arguments); returns each trial's (laps, stopped at reading,
    fate, readings)."""
    bits, where, _ = frames.stream(specs)
    out = netlist(variant, **delays).stream(bits, period)
    res = []
    for spec, at in zip(specs, where):
        counts = frames.counts(out, at)
        res.append((*frames.outcome(counts, frames.levels(out, at), spec["pol"]), counts))
    return res


def trials2(variant: str, specs: list[dict], period: float = 400.0, **delays) -> list[dict]:
    """Simulate Phase 1 trials (``frames2.trial_bits`` arguments); returns each trial's decoded readings."""
    import frames2

    bits, where, _ = frames2.stream(specs)
    out = netlist(variant, **delays).stream(bits, period)
    return [frames2.decode(out, at, spec.get("pol", 0)) for spec, at in zip(specs, where)]


if __name__ == "__main__":
    v = sys.argv[1] if len(sys.argv) > 1 else "n9c"
    demo = [("no pulse (control)", {"pol": 0, "wsel": 3, "pulse": False}, {}),
            ("high pulse, equal rise and fall", {"pol": 0, "wsel": 3}, {}),
            ("high pulse, rise slower than fall", {"pol": 0, "wsel": 3}, {"ring_rise": 1.03, "ring_fall": 1.0}),
            ("low pulse, rise slower than fall", {"pol": 1, "wsel": 3}, {"ring_rise": 1.03, "ring_fall": 1.0}),
            ("calibration, tap 3", {"pol": 0, "wsel": 3, "cal": True}, {}),
            ("lap mode", {"pol": 0, "wsel": 7, "lap": True}, {})]  # fmt: skip
    for label, spec, delays in demo:
        laps, stopped, fate, r = trials(v, [spec], **delays)[0]
        print(f"{label:36s} readings {r}  -> {fate}, {laps} laps")
