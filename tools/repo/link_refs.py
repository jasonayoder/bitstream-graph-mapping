#!/usr/bin/env python3
"""Turn plain references in Markdown files into links: journal numbers and backticked file names.

    python tools/repo/link_refs.py results/*/README.md results/README.md timing/README.md   # rewrite in place
    python tools/repo/link_refs.py --check results/*/README.md                            # list, change nothing

Why: a reader on GitHub or the docs site should reach what a README cites with one tap (the user's review of
WORKLOG item 7: "where possible references should link"). Two kinds of reference are linked:

- **journal numbers** — "journal 25", "journals 24 and 25", "journals 27–29": each number becomes a link to its entry
  in ``docs/history/`` (``25_REP2_VARMAX_TEMP_ABLATION.md`` etc.);
- **file and folder names in backticks** — ``config.yaml``, ``tools/debugging/hang_repro.py`` — when that path exists,
  relative to the Markdown file or to the repository root.

Text that is already a link, code blocks and headings are left alone; running the tool twice changes nothing more.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HISTORY = os.path.join(ROOT, "docs", "history")
LINK = re.compile(r"!?\[[^\]]*\]\([^)]*\)")  # an existing Markdown link or image
JOURNALS = re.compile(r"\b([Jj]ournals?) ((?:\d{2})(?:(?:\s*(?:,|and|–|-|&)\s*)\d{2})*)\b")
BACKTICK = re.compile(r"`([A-Za-z0-9_][A-Za-z0-9_./-]*)`")


def journal_files() -> dict[str, str]:
    """Journal number ("25") -> its file name in docs/history."""
    out = {}
    for p in glob.glob(os.path.join(HISTORY, "[0-9][0-9]_*.md")):
        out[os.path.basename(p)[:2]] = os.path.basename(p)
    return out


def link_line(line: str, md_dir: str, jfiles: dict) -> str:
    """One line with its journal numbers and existing backticked paths linked (existing links untouched)."""
    spans = [m.span() for m in LINK.finditer(line)]

    def free(a, b):
        """True if the span a..b lies outside every existing link on the line."""
        return not any(s <= a < e or s < b <= e for s, e in spans)

    out, pos = [], 0
    hits = []
    rel_hist = os.path.relpath(HISTORY, md_dir)
    for m in JOURNALS.finditer(line):
        if free(*m.span()):
            hits.append((m.start(), m.end(), "j", m))
    for m in BACKTICK.finditer(line):
        if free(*m.span()):
            hits.append((m.start(), m.end(), "b", m))
    for start, end, kind, m in sorted(hits, key=lambda h: h[0]):
        if start < pos:
            continue
        out.append(line[pos:start])
        text = m.group(0)
        if kind == "j":

            def num(n):
                """One journal number as a link to its entry (or unchanged if there is no such entry)."""
                f = jfiles.get(n.group(0))
                return f"[{n.group(0)}]({rel_hist}/{f})" if f else n.group(0)

            nums = re.sub(r"\d{2}", num, m.group(2))
            if m.group(1).lower() == "journal" and nums.startswith("["):  # "journal 25" -> one link over both words
                f = jfiles.get(m.group(2))
                text = f"[{m.group(1)} {m.group(2)}]({rel_hist}/{f})" if f else text
            else:
                text = f"{m.group(1)} {nums}"
        else:
            path = m.group(1)
            for base in (md_dir, ROOT):
                cand = os.path.normpath(os.path.join(base, path))
                if os.path.exists(cand) and cand.startswith(ROOT):
                    rel = os.path.relpath(cand, md_dir)
                    if os.path.isdir(cand) and not rel.endswith("/"):
                        rel += "/"
                    text = f"[`{path}`]({rel})"
                    break
        out.append(text)
        pos = end
    out.append(line[pos:])
    return "".join(out)


def link_file(path: str, check: bool) -> int:
    """Link the references in one Markdown file; returns how many lines changed."""
    jfiles = journal_files()
    md_dir = os.path.dirname(os.path.abspath(path))
    lines = open(path, encoding="utf-8").read().split("\n")
    fence, changed = False, 0
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence or line.startswith("#"):
            continue
        new = link_line(line, md_dir, jfiles)
        if new != line:
            changed += 1
            if check:
                print(f"{path}:{i + 1}: {line.strip()[:100]}")
            lines[i] = new
    if changed and not check:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    return changed


def main() -> int:
    """Link references in the given files (or only list them with --check)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--check", action="store_true", help="list the lines that would change; change nothing")
    a = ap.parse_args()
    total = sum(link_file(f, a.check) for f in a.files)
    print(f"{total} line(s) {'would change' if a.check else 'changed'} in {len(a.files)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
