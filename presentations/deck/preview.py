#!/usr/bin/env python3
"""Render deck slides to PNG at 1920 x 1080 for checking, without publishing (headless Chrome).

    python presentations/deck/preview.py --out <folder> <slide id> [<slide id> ...]
    python presentations/deck/preview.py --out <folder> --all

Why: slides must be looked at before they are published (overflow, overlaps, readability). Each slide's HTML is
wrapped with deck.css; figure references are mapped to local files: ``/_blob/<id>`` through ``assets.json`` (the
uploaded figures) and ``asset:<repository path>`` (figures not yet uploaded). Speaker notes are hidden and
animations switched off. Fonts come from Google Fonts when the network allows, else a fallback is used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FONTS = "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap"


def page(slide_id: str) -> str:
    """The slide wrapped as a standalone 1920 x 1080 page with local figure paths."""
    html = open(os.path.join(HERE, "project", "slides", f"{slide_id}.html")).read()
    css = open(os.path.join(HERE, "project", "deck.css")).read()
    assets = json.load(open(os.path.join(HERE, "assets.json")))
    for blob, path in assets.items():
        if blob.startswith("_") or f"/_blob/{blob}" not in html:
            continue
        html = html.replace(f"/_blob/{blob}", "file://" + os.path.join(REPO, path))
        sha = hashlib.sha256(open(os.path.join(REPO, path), "rb").read()).hexdigest()
        if assets.get("_sha256", {}).get(blob) != sha:  # the deck still shows the old upload
            print(f"WARNING {slide_id}: {path} changed since it was uploaded as /_blob/{blob}; re-upload it",
                  file=sys.stderr)
    html = html.replace('src="asset:', 'src="file://' + REPO + "/")
    html = html.replace("<aside>", "<aside style='display:none'>")
    return (f'<html><head><meta charset="utf-8"><link href="{FONTS}" rel="stylesheet">'
            f"<style>*{{margin:0;box-sizing:border-box}} "
            f"body{{width:1920px;height:1080px;overflow:hidden}} section{{width:1920px;height:1080px;position:relative;"
            f"overflow:hidden;counter-reset:page}} *{{animation:none!important}} {css}</style></head>"
            f"<body>{html}</body></html>")  # fmt: skip


def render(slide_id: str, out: str) -> str:
    """Write <out>/<id>.png; returns the path."""
    src = os.path.join(out, f"{slide_id}.html")
    with open(src, "w") as f:
        f.write(page(slide_id))
    png = os.path.join(out, f"{slide_id}.png")
    cmd = ["google-chrome", "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--allow-file-access-from-files", "--window-size=1920,1200", "--virtual-time-budget=4000",
           f"--screenshot={png}", src]  # fmt: skip
    try:
        subprocess.run(cmd, capture_output=True, timeout=90)
    except subprocess.TimeoutExpired:
        print(f"{slide_id}: Chrome timed out", file=sys.stderr)
        return png
    try:  # headless Chrome's viewport is shorter than its window: render taller, keep the top 1080 rows
        from PIL import Image

        Image.open(png).crop((0, 0, 1920, 1080)).save(png)
    except (ImportError, OSError):
        pass
    return png


def main() -> int:
    """Render the named slides (or all of them)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ids = a.ids or []
    if a.all:
        ids = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "project", "slides")) if f.endswith(".html"))
    for i in ids:
        print(render(i, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
