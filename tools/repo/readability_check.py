#!/usr/bin/env python3
"""Readability check: how far the repository follows the development rules (docs/guide/contributing.md).

Why this exists: the rules ask that every folder explains itself (a README), every file states its purpose at the top,
and every function says what it does and why. This script measures that, so the cleanup (WORKLOG items 1-8) can be
tracked and, later, enforced. CI runs it in report-only mode.

  python tools/repo/readability_check.py              # summary per top-level folder
  python tools/repo/readability_check.py --list       # also every missing item (folder, file, function)
  python tools/repo/readability_check.py --strict     # exit code 1 if anything is missing (for a future CI gate)
  python tools/repo/readability_check.py src/bgm      # only part of the tree

What counts:
- folder README: every folder with tracked files needs `README.md` (`index.md` also counts, for docs folders);
- file header: Python — a module docstring or a leading comment; C/C++/headers/PIO — a leading comment; shell and
  YAML — a comment right at the top (after a shebang line);
- docstrings: every Python function, method and class (dunder methods are exempt: the class docstring covers them).
Only files tracked by git are checked; `legacy/` (retired), generated files and data files are skipped.
"""

import argparse
import ast
import os
import subprocess
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKIP_PREFIXES = ("legacy/", "refs/", "site/", "build/", "runs/", "firmware/out/")
CODE_COMMENT = {".c": ("/*", "//"), ".cpp": ("/*", "//"), ".h": ("/*", "//"), ".hpp": ("/*", "//"), ".pio": (";",),
                ".sh": ("#",), ".yml": ("#",), ".yaml": ("#",), ".py": None}  # fmt: skip
README_NAMES = ("README.md", "index.md")


def tracked_files(root, subpaths):
    """List the git-tracked files under `subpaths` (relative to `root`), minus skipped areas. Why: only what is in the
    repository matters to a reader; local run data and retired code would drown the signal."""
    out = subprocess.run(["git", "-C", root, "ls-files", "--", *subpaths], capture_output=True, text=True, check=True)
    files = [f for f in out.stdout.splitlines() if f]
    return [f for f in files if not f.startswith(SKIP_PREFIXES) and "/." not in "/" + f and not f.startswith(".")]


def has_header(path, text):
    """True if a source file starts with a comment (or, for Python, a module docstring) — the file's stated purpose.
    Why: the first lines are where a reader looks to learn what a file is for."""
    ext = os.path.splitext(path)[1]
    lines = text.splitlines()
    if lines and lines[0].startswith("#!"):
        lines = lines[1:]
    while lines and not lines[0].strip():
        lines = lines[1:]
    if not lines:
        return True  # empty file (e.g. __init__.py): nothing to explain
    if ext == ".py":
        try:
            if ast.get_docstring(ast.parse(text)):
                return True
        except SyntaxError:
            pass
        return lines[0].lstrip().startswith("#")
    return lines[0].lstrip().startswith(CODE_COMMENT[ext])


def missing_docstrings(text):
    """Names (with line numbers) of Python functions, methods and classes that have no docstring. Dunder methods are
    exempt. Why: a docstring is the smallest unit of 'what this does and why it matters' (rule iii)."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            if not ast.get_docstring(node):
                out.append((node.lineno, f"{node.name} (line {node.lineno})"))
    return [name for _, name in sorted(out)]  # in file order (ast.walk is breadth-first)


def scan(root, files):
    """Check the given files; return {"folders": [...], "headers": [...], "docstrings": [(file, [names])]}. Why: one
    pure function that tests can call on a temporary tree without git."""
    dirs = defaultdict(set)
    for f in files:
        dirs[os.path.dirname(f) or "."].add(os.path.basename(f))
    folders = sorted(d for d, names in dirs.items() if not any(n in names for n in README_NAMES))
    headers, docstrings = [], []
    for f in files:
        ext = os.path.splitext(f)[1]
        if ext not in CODE_COMMENT:
            continue
        try:
            text = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if not has_header(f, text):
            headers.append(f)
        if ext == ".py":
            miss = missing_docstrings(text)
            if miss:
                docstrings.append((f, miss))
    return {"folders": folders, "headers": sorted(headers), "docstrings": sorted(docstrings)}


def area(path, is_dir=False):
    """The area a path belongs to: `src/bgm/<subpackage>` inside the package, else the first path component. Why: the
    summary should point at areas a person can clean up in one go."""
    d = path if is_dir else os.path.dirname(path)
    parts = [p for p in d.split("/") if p and p != "."]
    if parts[:2] == ["src", "bgm"]:
        return "/".join(parts[:3])
    return parts[0] if parts else "."


def main():
    """Command-line entry: scan, print the summary (and details with --list), exit 1 with --strict if anything is
    missing."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."])
    ap.add_argument("--list", action="store_true", help="list every missing folder README, file header and docstring")
    ap.add_argument("--strict", action="store_true", help="exit code 1 if anything is missing")
    a = ap.parse_args()
    files = tracked_files(ROOT, a.paths)
    r = scan(ROOT, files)
    per = defaultdict(lambda: [0, 0, 0])
    for d in r["folders"]:
        per[area(d, is_dir=True)][0] += 1
    for f in r["headers"]:
        per[area(f)][1] += 1
    for f, names in r["docstrings"]:
        per[area(f)][2] += len(names)
    print(f"readability check ({len(files)} tracked files; rules: docs/guide/contributing.md)")
    print(f"{'area':28s} {'folders w/o README':>19s} {'files w/o header':>17s} {'functions w/o docstring':>24s}")
    for k in sorted(per):
        print(f"{k:28s} {per[k][0]:19d} {per[k][1]:17d} {per[k][2]:24d}")
    total = (len(r["folders"]), len(r["headers"]), sum(len(n) for _, n in r["docstrings"]))
    print(f"{'TOTAL':28s} {total[0]:19d} {total[1]:17d} {total[2]:24d}")
    if a.list:
        print("\nfolders without README.md:", *r["folders"], sep="\n  ")
        print("\nfiles without a purpose header:", *r["headers"], sep="\n  ")
        print("\nfunctions/classes without a docstring:")
        for f, names in r["docstrings"]:
            print(f"  {f}: {', '.join(names)}")
    return 1 if a.strict and any(total) else 0


if __name__ == "__main__":
    sys.exit(main())
