#!/usr/bin/env python3
"""Both pico2-ice headers (J2, J3) pad by pad, laid out wide for a slide and coloured by what each pad connects to.

    python presentations/deck/figures/pin_map_landscape.py [path/to/pico2-ice.kicad_pcb]

What it draws: the same facts as ``docs/figures/pico2ice_pin_map.png`` (drawn by ``tools/analysis/pin_map.py``), but
with the board turned a quarter turn counter-clockwise so the two 2x20 headers become two wide strips that are
readable on a 1920 x 1080 slide: J3 (the board's right long edge) on top, J2 (left long edge) below, pads 1-2 (the end
away from USB-C) on the left; in both headers the odd pads form the lower row, as on the real board after the turn.
Each box gives the pad number and a short label (F27 = FPGA pin 27, GP20 = RP2350 GPIO 20, ADC1 = analog input 1).

Data: the Rev2 KiCad board and schematic (default ``refs/pico2-ice/repo-pico2-ice/Board/Rev2/``, not in git), read
with the categories and parsing of ``tools/analysis/pin_map.py`` so the colours mean exactly what they mean there.
Output: ``pin_map_landscape.png`` next to this script (150 dpi, about 1660 px wide; text 9 pt).
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "tools", "analysis"))
import pin_map  # noqa: E402  (the repository's own pin-map tool: parsing and colour categories)

BOARD = os.path.join(REPO, "refs", "pico2-ice", "repo-pico2-ice", "Board", "Rev2", "pico2-ice.kicad_pcb")
INK = "#14213D"
DARK = ("rp_drives", "wired", "rp_only", "config")  # categories drawn with white text


def short(label: str) -> tuple[str, str]:
    """Two short lines for a pad label of pin_map.header_pads (e.g. 'FPGA 27 · GP20' -> ('F27', 'GP20'))."""
    fixed = {"+3V3_FPGA": ("3.3 V", ""), "+3V3": ("3.3 V", ""), "VBUS": ("5 V", "VBUS"), "Vin": ("5 V", "VIN"),
             "VIO bank 2": ("VIO", ""), "GND": ("GND", ""), "RESET": ("RP", "reset"), "USB_BOOT": ("BOOT", ""),
             "CDONE · GP40": ("DONE", "GP40")}  # fmt: skip
    if label in fixed:
        return fixed[label]
    parts = [p.strip() for p in label.split("·")]
    first = parts[0].replace("FPGA ", "F")
    second = parts[1] if len(parts) > 1 else ""
    if second.startswith("ADC"):  # 'GP41 · ADC1' -> ADC first: it is what the pad is used for
        first, second = second, first
    if first in ("F14", "F15", "F16", "F17"):
        second = "SPI"
    if first == "F8":
        second = "reset"
    return first, second


def main() -> None:
    """Read the board file through pin_map, draw the two header strips and save the PNG next to this script."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    board = sys.argv[1] if len(sys.argv) > 1 else BOARD
    fps = pin_map.parse(board)
    gpio = pin_map.rp2350_pad_to_gpio(board.replace(".kicad_pcb", ".kicad_sch"))
    hp = pin_map.header_pads(fps, pin_map.build_map(fps, gpio), pin_map.gpio_map(fps, gpio))

    w, h = 1.0, 0.86  # box size in data units; one column per pad pair
    fig, ax = plt.subplots(figsize=(11.1, 3.05), dpi=150)
    for top, j, name in ((4.15, "J3", "J3 · right long edge"), (1.25, "J2", "J2 · left long edge")):
        ax.text(-0.05, top + 0.52, name, ha="left", va="bottom", fontsize=11, fontweight="bold", color=INK)
        for pad, label, cat in hp[j]:
            n = int(pad)
            col = (n - 1) // 2
            y = top if n % 2 == 0 else top - 0.95  # even pads on the upper row, odd pads on the lower row
            x = col * 1.07
            ax.add_patch(FancyBboxPatch((x, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.08",
                                        fc=pin_map.CATEGORIES[cat][0], ec="white", lw=1))  # fmt: skip
            color = "white" if cat in DARK else INK
            a, b = short(label)
            ax.text(x + 0.07, y + 0.27, pad, ha="left", va="center", fontsize=9, color=color, alpha=0.85)
            ax.text(x + w / 2, y - 0.02 if b else y - 0.1, a, ha="center", va="center", fontsize=9, color=color,
                    fontweight="bold")  # fmt: skip
            if b:
                ax.text(x + w / 2, y - 0.29, b, ha="center", va="center", fontsize=9, color=color)
    ax.text(0, -0.55, "← pads 1–2: end away from USB-C", ha="left", va="center", fontsize=9, color="#5F6878")
    ax.text(20 * 1.07 - 0.07, -0.55, "USB-C end →", ha="right", va="center", fontsize=9, color="#5F6878")
    ax.set_xlim(-0.1, 20 * 1.07)
    ax.set_ylim(-0.8, 5.05)
    ax.axis("off")
    fig.subplots_adjust(left=0.005, right=0.995, top=0.99, bottom=0.01)
    fig.savefig(os.path.join(HERE, "pin_map_landscape.png"), facecolor="#FCFCFB")


if __name__ == "__main__":
    main()
