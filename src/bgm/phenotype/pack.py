"""Turning a chip configuration into the files a board loads, and reading such files back.

A configuration lives in memory as an ``icebox.iceconfig``. ``write_asc`` writes its text form (``.asc``),
IceStorm's ``icepack`` turns that into the binary bitstream (``.bin``, 104,090 bytes) that the board's RP2350
loads into the FPGA, and ``read_bin`` goes the other way (``iceunpack``) — used to check what a board will really
see. ``apply_colbuf`` / ``colbuf_ok`` handle the chip's *column buffers*: the clock reaches the logic cells of a
column only if that column's buffer is switched on, which IceStorm's ``icebox_colbuf`` repairs or checks."""

from __future__ import annotations

import os

from bgm.chip.env import icebox, run


def write_asc(ic, path: str) -> str:
    """Write .asc with the empty `.comment` line icepack needs for a 104,090-byte bitstream."""
    ic.write_file(path)
    lines = open(path).read().splitlines()
    if len(lines) < 2 or lines[1] != ".comment":
        with open(path, "w") as f:
            f.write("\n".join([lines[0], ".comment", *lines[1:]]) + "\n")
    return path


def write_bin(ic, path_noext: str, keep_asc: bool = False) -> str:
    """Write a configuration as a ``.bin`` bitstream (via a temporary ``.asc`` and ``icepack``) and return its path."""
    asc = write_asc(ic, path_noext + ".asc")
    run(["icepack", asc, path_noext + ".bin"])
    if not keep_asc:
        os.remove(asc)
    return path_noext + ".bin"


def apply_colbuf(ic, workdir: str, name: str = "colbuf"):
    """Run icebox_colbuf (column-buffer repair) and return the repaired iceconfig."""
    a = write_asc(ic, os.path.join(workdir, f"{name}_in.asc"))
    b = os.path.join(workdir, f"{name}_out.asc")
    run(["icebox_colbuf", "-f", a, b])
    ic2 = icebox.iceconfig()
    ic2.read_file(b)
    return ic2


def colbuf_ok(ic, workdir: str) -> bool:
    """True if the configuration needs no column-buffer repair (every column whose cells use the clock has its buffer
    on). Templates are built so that no genome ever changes this."""
    a = write_asc(ic, os.path.join(workdir, "colbuf_check.asc"))
    return "No errors found" in run(f"icebox_colbuf -c {a} 2>&1 || true")


def read_bin(path: str, workdir: str):
    """Read a ``.bin`` bitstream back into a configuration (``iceunpack``), exactly as the board's FPGA will
    interpret it."""
    asc = os.path.join(workdir, os.path.basename(path) + "_rt.asc")
    run(["iceunpack", path, asc])
    ic = icebox.iceconfig()
    ic.read_file(asc)
    return ic
