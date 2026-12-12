"""A hand-built multi-output test circuit (the "probe") for checking firmware that samples several FPGA pins.

One logic tile, four logic cells, input from pin 26 (called x):

- pin 27 = LC0 = x(t) (a buffer),
- pin 18 = LC1 = NOT x(t),
- pin 9  = LC2 = x registered once (equals x(t) when sampled after clock edge t),
- pin 19 = LC3 = LC2 registered again (x(t - 1)).

Because the expected output of every pin is known exactly (``expected``), the probe tests that the firmware
samples the right pins at the right moment. Built for the multi-output mode of the clocked-digital-stream firmware
(formerly the stream2 firmware; hardware stage H6 in tests/hw)."""

from __future__ import annotations

import tempfile

from bgm.chip.env import pin_locations
from bgm.chip.tables import dff_pos, lut_pos, tables
from bgm.chip.template import configure_output, io_template
from bgm.phenotype.pack import apply_colbuf, read_bin, write_bin
from bgm.route.local import solve
from bgm.route.pins import route_from_pin, route_to_pin

PROBE_OUTPUTS = {"27": 0, "18": 1, "9": 2, "19": 3}  # pin -> LC


def expected(x: list[int]) -> dict:
    """What each probe output pin must show for the input sequence ``x`` (see the module docstring)."""
    return {"27": list(x), "18": [1 - b for b in x], "9": list(x), "19": [0] + list(x[:-1])}


def build_probe(tile=(12, 20)):
    """Build the probe in ``tile``: route pin 26 to LC0, wire LC1-LC3 through the tile's local tracks, write the four
    truth tables and two flip-flop bits, route each LC to its output pin, repair the column buffers. Returns
    (configuration, netlist for the read-back check)."""
    t = tables()
    ic = io_template()
    pins = pin_locations()
    x, y = tile
    k, _ = route_from_pin(ic, pins["26"], (x, y, 0))
    sol = solve([(1, range(4), (0, 0, 0)), (2, range(4), (0, 0, 0)), (3, range(4), (0, 0, 2))])
    if sol is None:
        raise RuntimeError("probe: local routing failed")
    rows = [list(r) for r in ic.logic_tiles[tile]]
    for r, c, v in t.clk_pat:
        rows[r][c] = v
    pin_of = {}
    for (lc, p), (tr, src) in sol.items():
        for r, c, v in t.track_src[tr][src]:
            rows[r][c] = v
        for r, c, v in t.lcin[(lc, p)][tr]:
            rows[r][c] = v
        pin_of[lc] = p

    def lut(lc, fn):  # fn(bit of the LC's used input) over all 16 entries
        """Write LC ``lc``'s truth table so that its output is ``fn`` of the one input it uses (other inputs
        ignored)."""
        p = k if lc == 0 else pin_of[lc]
        for e in range(16):
            r, c = lut_pos(lc, e)
            rows[r][c] = "1" if fn((e >> p) & 1) else "0"

    lut(0, lambda a: a)
    lut(1, lambda a: 1 - a)
    lut(2, lambda a: a)
    lut(3, lambda a: a)
    for lc in (2, 3):
        r, c = dff_pos(lc)
        rows[r][c] = "1"
    ic.logic_tiles[tile] = ["".join(r) for r in rows]
    for pin, lc in PROBE_OUTPUTS.items():
        if pin != "27":
            configure_output(ic, pin)  # pin 27 is configured by the IO template
        route_to_pin(ic, (x, y, lc), pins[pin])
    with tempfile.TemporaryDirectory() as td:
        ic = read_bin(write_bin(apply_colbuf(ic, td), f"{td}/probe"), td)
    netlist = {
        (x, y, 0): {"lut": None, "dff": False, "pins": {k: f"io:{pins['26']}"}},
        "_outputs": {f"io:{pins[p]}": (x, y, lc) for p, lc in PROBE_OUTPUTS.items()},
    }
    for lc in (1, 2, 3):
        netlist[(x, y, lc)] = {"lut": None, "dff": lc in (2, 3), "pins": {pin_of[lc]: (x, y, 0 if lc < 3 else 2)}}
    return ic, netlist
