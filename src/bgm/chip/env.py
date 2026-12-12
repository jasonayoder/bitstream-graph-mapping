"""Access to Project IceStorm and the chip-wide constants of the iCE40UP5K on the pico2-ice board.

Project IceStorm is the open documentation of the iCE40 bitstream format: its Python module ``icebox`` knows, for
every tile of the chip, which configuration bit does what, and its command-line tools convert between the text
form of a configuration (``.asc``) and the binary bitstream (``.bin``). bgm uses it to write circuits directly
into the configuration bits. The modules are imported from ``$BGM_ICEBOX_PATH`` (default ``/usr/local/bin``);
without them, decoding genomes, the simulator and the tasks still work, but no bitstreams can be built.

The constants below are facts about this board: the chip variant and package, the bitstream size, the tiles of the
clock, input and output pins, the two pins the RP2350 drives (which no design may drive), and where the logic and
RAM columns are."""

from __future__ import annotations

import functools
import os
import re
import subprocess
import sys

ICEBOX_PATH = os.environ.get("BGM_ICEBOX_PATH", "/usr/local/bin")
if ICEBOX_PATH not in sys.path:
    sys.path.insert(0, ICEBOX_PATH)
try:
    import icebox  # noqa: E402
except ImportError:  # decoding, models and tasks work without IceStorm; building bitstreams does not
    icebox = None
HAVE_ICEBOX = icebox is not None

DEVICE = "5k"
PACKAGE = "sg48"
BITSTREAM_SIZE = 104090  # bytes; firmware and interlock require exactly this size
CLK_TILE = (12, 31)  # IO tile of the clock input (FPGA pin 35)
IO_TILE_26_27 = (18, 31)  # IO tile of FPGA pins 26 (input) and 27 (output)
RP2350_DRIVEN_PINS = ("26", "35")  # FPGA pins driven by the RP2350: never outputs
RAM_COLUMNS = (6, 19)
LOGIC_COLUMNS = (1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24)
LOGIC_ROWS = tuple(range(1, 31))
SPAN = re.compile(r"^(sp4|sp12|span4|span12)_")
BIT = re.compile(r"(!?)B(\d+)\[(\d+)\]")


@functools.cache
def empty_chip() -> icebox.iceconfig:
    """A shared, empty UP5K configuration (read-only use: tile databases, nets)."""
    if icebox is None:
        raise ImportError(f"icebox (Project IceStorm) not found; set BGM_ICEBOX_PATH (tried {ICEBOX_PATH})")
    ic = icebox.iceconfig()
    ic.setup_empty_5k()
    return ic


def new_chip() -> icebox.iceconfig:
    """A fresh, empty UP5K configuration that the caller may modify (unlike the shared ``empty_chip``)."""
    ic = icebox.iceconfig()
    ic.setup_empty_5k()
    return ic


@functools.cache
def pin_locations() -> dict[str, tuple[int, int, int]]:
    """FPGA package pin -> IO cell (x, y, z), from the IceStorm pinloc database."""
    return {p[0]: tuple(p[1:]) for p in empty_chip().pinloc_db(PACKAGE)}


def run(cmd: list[str] | str, cwd: str | None = None) -> str:
    """Run an IceStorm command-line tool (or a shell command given as a string) and return its output; raises with
    the tool's last output if it fails, so a broken tool chain is never mistaken for a result."""
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise RuntimeError(f"{cmd}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
    return r.stdout


def tile_dict(ic, x: int, y: int) -> dict:
    """The iceconfig dict (logic/ram/io/...) that holds tile (x, y)."""
    for d in [ic.logic_tiles, ic.ramb_tiles, ic.ramt_tiles, ic.io_tiles, ic.ipcon_tiles, *ic.dsp_tiles]:
        if (x, y) in d:
            return d
    raise KeyError((x, y))


def set_pattern(rows: list[str], pattern) -> list[str]:
    """Write an IceStorm bit pattern (e.g. ['!B12[3]', 'B13[3]']) into tile rows."""
    rr = [list(r) for r in rows]
    for b in pattern:
        m = BIT.match(b)
        rr[int(m.group(2))][int(m.group(3))] = "0" if m.group(1) else "1"
    return ["".join(r) for r in rr]


def active_entries(ic, x: int, y: int) -> list:
    """Routing/buffer switches that are ON in tile (x, y)."""
    tc = icebox.tileconfig(tile_dict(ic, x, y)[(x, y)])
    return [e for e in ic.tile_db(x, y) if e[1] in ("buffer", "routing") and tc.match(e[0])]


def all_tiles(ic) -> list[tuple[int, int]]:
    """Coordinates of every logic, IO and RAM tile of a configuration."""
    return list(ic.logic_tiles) + list(ic.io_tiles) + list(ic.ramb_tiles) + list(ic.ramt_tiles)
