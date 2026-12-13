#!/usr/bin/env python3
"""Crop the annotated pico2-ice pinout to header J3 and its planned analog wiring, for the deck (slide hw-wiring-plan).

    python presentations/deck/figures/j3_wiring_crop.py

What it draws: nothing new. It cuts the J3 half of ``docs/figures/pico2ice_J3_wiring.png`` (the board's annotated
pinout with the layout-A links of docs/reference/analog-wiring.md drawn on it: (1) plain wire J3-9 -> J3-19, (2)
10 kOhm J3-9 -> J3-37, (3) 100 nF J3-37 -> J3-31, plus the keep-clear marks on J3-10 and VBUS/VIN) so that its labels
are large enough to read on a 1920 x 1080 slide; the whole drawing is too tall to show legibly at slide size.
Output: ``j3_wiring_crop.png`` next to this script.
"""

from __future__ import annotations

import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SRC = os.path.join(REPO, "docs", "figures", "pico2ice_J3_wiring.png")
BOX = (1450, 850, 2800, 2240)  # left, top, right, bottom in the 2800 x 3960 source: board's J3 side, rows 1..40


def main() -> None:
    """Cut the J3 region out of the annotated pinout and save it as a PNG next to this script."""
    Image.open(SRC).convert("RGB").crop(BOX).save(os.path.join(HERE, "j3_wiring_crop.png"), dpi=(150, 150))


if __name__ == "__main__":
    main()
