"""Writing configurations to .asc/.bin (icepack) and reading them back (iceunpack)."""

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
    asc = write_asc(ic, path_noext + ".asc")
    run(["icepack", asc, path_noext + ".bin"])
    if not keep_asc:
        os.remove(asc)
    return path_noext + ".bin"


def apply_colbuf(ic, workdir: str, name: str = "colbuf"):
    """Run icebox_colbuf (column-buffer repair) and return the repaired iceconfig."""
    a = write_asc(ic, os.path.join(workdir, f"{name}_in.asc"))
    b = os.path.join(workdir, f"{name}_out.asc")
    out = run(f"icebox_colbuf -f {a} {b} 2>&1 || true")
    src = b if os.path.exists(b) else a  # colbuf writes nothing if no fix is needed
    if "rror" in out and not os.path.exists(b):
        raise RuntimeError(out[-500:])
    ic2 = icebox.iceconfig()
    ic2.read_file(src)
    return ic2


def colbuf_ok(ic, workdir: str) -> bool:
    a = write_asc(ic, os.path.join(workdir, "colbuf_check.asc"))
    return "No errors found" in run(f"icebox_colbuf -c {a} 2>&1 || true")


def read_bin(path: str, workdir: str):
    asc = os.path.join(workdir, os.path.basename(path) + "_rt.asc")
    run(["iceunpack", path, asc])
    ic = icebox.iceconfig()
    ic.read_file(asc)
    return ic
