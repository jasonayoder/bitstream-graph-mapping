#!/usr/bin/env python3
"""Build the GLaDOS experiment zip for bgm (``build/glados/bgm_glados.zip``).

    .venv312/bin/python tools/glados/build_zip.py [--out build/glados/bgm_glados.zip] [--no-cache]

Why: GLaDOS (the lab's experiment-sweep service on the RHIT network) runs an uploaded zip with Python 3.9 in a
Kubernetes pod; bgm needs Python 3.12, IceStorm and its own packages, and reaches the boards through iCEFARM on
yatima. This collects everything a trial needs into one zip (entry file ``glados_main.py``, see its docstring):

- ``glados_main.py`` — the launcher (Python 3.9, standard library only);
- ``bgm-src/`` — bgm's source (``src/bgm``, ``pyproject.toml``, README, LICENSE), installed into the trial's
  Python 3.12;
- ``requirements.txt`` — exact versions of everything bgm and the iCEFARM client use, as installed on yatima now;
- ``configs/`` — the example configurations of ``tools/glados/configs`` (add your own there);
- ``lab/boards.yaml`` — board letters → serials (removed boards stay listed and are refused);
- ``icestorm/`` — yatima's IceStorm build (``icepack``, ``iceunpack``, ``icebox.py``, ``iceboxdb.py``,
  ``icebox_vlog``), so bitstreams and safety checks use the same chip database as on yatima;
- ``cache/`` — bgm's cache (templates, routing graph, validated safety masks) unless ``--no-cache`` (then the first
  trial rebuilds templates, and bitstreams get the full pin check until a mask is built);
- ``userProvidedFileReqs.txt`` (empty) — stops GLaDOS from guessing packages from the Python files and installing them
  into its own Python 3.9 (which would also try pydantic 2 over the runner's pydantic 1);
- ``packages.txt`` (``libstdc++6`` for ``icepack``; used only in privileged mode) and an empty ``commandsToRun.txt``.

The build checks that the launcher parses under Python 3.9 rules and prints the zip's size and contents summary."""

from __future__ import annotations

import argparse
import ast
import importlib.metadata as md
import os
import re
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ICESTORM = os.environ.get("BGM_ICEBOX_PATH", "/usr/local/bin")
CACHE = os.environ.get("BGM_CACHE", os.path.expanduser("~/.cache/bgm"))
ROOTS = ("numpy", "deap", "ribs", "pydantic", "pyyaml", "icefarm")  # bgm's dependencies and the iCEFARM client


def pinned_requirements() -> list[str]:
    """``name==version`` for every package bgm and the iCEFARM client need, from this (yatima's) environment."""

    def norm(n):
        return re.sub(r"[-_.]+", "-", n).lower()

    seen, stack = {}, list(ROOTS)
    while stack:
        n = stack.pop()
        if norm(n) in seen:
            continue
        try:
            d = md.distribution(n)
        except md.PackageNotFoundError:  # only needed on older Pythons (environment markers)
            continue
        seen[norm(n)] = d.version
        for r in d.requires or []:
            if "extra ==" not in r:
                stack.append(re.split(r"[ ;<>=!~\[(]", r, maxsplit=1)[0])
    return [f"{k}=={v}" for k, v in sorted(seen.items())]


def main() -> int:
    """Assemble the zip."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "glados", "bgm_glados.zip"))
    ap.add_argument("--no-cache", action="store_true", help="leave bgm's cache out (smaller zip, slower first trial)")
    a = ap.parse_args()
    launcher = os.path.join(HERE, "glados_main.py")
    ast.parse(open(launcher).read(), feature_version=(3, 9))  # the runner's Python is 3.9
    files: list[tuple[str, str]] = [(launcher, "glados_main.py")]  # (source, path in the zip)
    for d, _, fs in os.walk(os.path.join(ROOT, "src", "bgm")):
        if "__pycache__" in d:
            continue
        for f in fs:
            files.append((os.path.join(d, f), os.path.join("bgm-src", os.path.relpath(os.path.join(d, f), ROOT))))
    for f in ("pyproject.toml", "README.md", "LICENSE"):
        files.append((os.path.join(ROOT, f), os.path.join("bgm-src", f)))
    for f in sorted(os.listdir(os.path.join(HERE, "configs"))):
        files.append((os.path.join(HERE, "configs", f), os.path.join("configs", f)))
    files.append((os.path.join(ROOT, "lab", "yatima", "boards.yaml"), "lab/boards.yaml"))
    for f in ("icepack", "icebox.py", "iceboxdb.py", "icebox_vlog"):
        files.append((os.path.join(ICESTORM, f), os.path.join("icestorm", f)))
    files.append((os.path.join(ICESTORM, "icepack"), "icestorm/iceunpack"))  # icepack unpacks when called iceunpack
    if not a.no_cache:
        for d, _, fs in os.walk(CACHE):
            for f in fs:
                files.append((os.path.join(d, f), os.path.join("cache", os.path.relpath(os.path.join(d, f), CACHE))))
    text = {
        "requirements.txt": "\n".join(pinned_requirements()) + "\n",
        "userProvidedFileReqs.txt": "",
        "packages.txt": "libstdc++6\n",
        "commandsToRun.txt": "",
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    tmp = a.out + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for src, dst in files:
            info = zipfile.ZipInfo.from_file(src, dst)
            if dst.startswith("icestorm/") or dst == "glados_main.py":
                info.external_attr = (0o100755 & 0xFFFF) << 16  # executable (the launcher also sets it)
            with open(src, "rb") as fh:
                z.writestr(info, fh.read(), zipfile.ZIP_DEFLATED)
        for name, body in text.items():
            z.writestr(name, body)
    shutil.move(tmp, a.out)
    n_req, cache = len(text["requirements.txt"].splitlines()), "left out" if a.no_cache else "included"
    size = os.path.getsize(a.out) / 1e6
    print(f"wrote {a.out}: {size:.1f} MB, {len(files) + len(text)} files ({n_req} pinned packages, cache {cache})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
