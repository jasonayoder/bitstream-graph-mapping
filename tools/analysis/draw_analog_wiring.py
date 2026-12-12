#!/usr/bin/env python3
"""Draw the pico2-ice J2/J3 header map for analog readout wiring (docs/reference/analog-wiring.md).

  python tools/analysis/draw_analog_wiring.py            # writes docs/figures/pico2ice_analog_channels.{svg,png}
  python tools/analysis/draw_analog_wiring.py --check    # also re-checks the pad table against the KiCad board file

The pad -> net table below was extracted from tinyVision's pico2-ice `Board/Rev2/pico2-ice.kicad_pcb` (local copy in
refs/, not in git; re-download per docs/history/REFERENCES_INDEX.md). FPGA pin -> RP2350 GPIO pairs come from the Rev2
schematic (docs/reference/j3-wiring-evidence.md) and the annotated pinout (docs/figures/pico2ice_J3_wiring.png).
"""

import os
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KICAD = os.path.join(ROOT, "refs", "pico2-ice", "repo-pico2-ice", "Board", "Rev2", "pico2-ice.kicad_pcb")
OUT = os.path.join(ROOT, "docs", "figures", "pico2ice_analog_channels")

# pad number -> KiCad net name (odd pads = the column with pin 1; pin 1 is at the end AWAY from USB-C)
J2 = {1: "/ICE_12|IO2", 2: "/~{ICE_RST}", 3: "/ICE_13|IO3", 4: "GND", 5: "+3V3_FPGA", 6: "+3V3_FPGA", 7: "GND",
      8: "GND", 9: "/ICE_28", 10: "/ICE_31", 11: "/ICE_32", 12: "/ICE_34", 13: "/ICE_36", 14: "/ICE_38",
      15: "/ICE_42", 16: "/ICE_43", 17: "/ICE_37", 18: "/ICE_35_G0", 19: "/ICE_11", 20: "/ICE_6", 21: "/ICE_10|PB",
      22: "/ICE_9", 23: "/VIO_BANK_2", 24: "/VIO_BANK_2", 25: "GND", 26: "GND", 27: "/ICE_48", 28: "/ICE_47",
      29: "/ICE_46", 30: "/ICE_45", 31: "/ICE_44_G6", 32: "/ICE_2", 33: "/ICE_3", 34: "/ICE_4", 35: "/SDA_GPIO2",
      36: "/~{RESET}", 37: "/SCL_GPIO3", 38: "/~{USB_BOOT}", 39: "/ADC7", 40: "GND"}  # fmt: skip
J3 = {1: "/ICE_SSN", 2: "/ICE_SO", 3: "/ICE_SI", 4: "/ICE_SCK", 5: "/ICE_25", 6: "/ICE_23", 7: "/ICE_19",
      8: "/ICE_18", 9: "/ICE_27", 10: "/ICE_26", 11: "/ICE_21", 12: "/ICE_20_G3", 13: "GND", 14: "GND",
      15: "+3V3_FPGA", 16: "+3V3_FPGA", 17: "/ICE_DONE|ADC0", 18: "/ICE_LED_R", 19: "/ADC1", 20: "/ICE_LED_G",
      21: "/ADC2|PB", 22: "/ICE_LED_B", 23: "/PICO_PMOD_A1", 24: "/PICO_PMOD_B1", 25: "/PICO_PMOD_A2",
      26: "/PICO_PMOD_B2", 27: "/PICO_PMOD_A3", 28: "/PICO_PMOD_B3", 29: "/PICO_PMOD_A4", 30: "/PICO_PMOD_B4",
      31: "GND", 32: "GND", 33: "+3V3", 34: "+3V3", 35: "V_{BUS}", 36: "V_{in}", 37: "/ADC3", 38: "/ADC4",
      39: "/ADC5|VREF", 40: "/ADC6"}  # fmt: skip

GPIO = {"ICE_27": 20, "ICE_26": 24, "ICE_25": 30, "ICE_23": 25, "ICE_19": 23, "ICE_18": 27, "ICE_21": 26,
        "ICE_20_G3": 22, "ICE_11": 29, "ICE_9": 28, "~{ICE_RST}": 31, "SDA_GPIO2": 2, "SCL_GPIO3": 3,
        "ICE_DONE|ADC0": 40, "ADC1": 41, "ADC2|PB": 42, "ADC3": 43, "ADC4": 44, "ADC5|VREF": 45, "ADC6": 46,
        "ADC7": 47, "PICO_PMOD_A1": 33, "PICO_PMOD_B1": 37, "PICO_PMOD_A2": 35, "PICO_PMOD_B2": 39,
        "PICO_PMOD_A3": 32, "PICO_PMOD_B3": 36, "PICO_PMOD_A4": 34, "PICO_PMOD_B4": 38}  # fmt: skip

# analog channels (docs/reference/analog-wiring.md, table "Channels"): number -> (FPGA output pad(s), ADC pad)
CHANNELS = {1: (["J3-9"], "J3-19"), 2: (["J3-5"], "J3-37"), 3: (["J3-6"], "J3-38"), 4: (["J3-7"], "J3-39"),
            5: (["J3-8"], "J3-40"), 6: (["J2-19"], "J2-39"), 7: (["J3-11", "J3-12"], "J3-21")}  # fmt: skip
BADGE_X = {("J2", True): 5.2, ("J2", False): 15.6, ("J3", True): 24.3, ("J3", False): 35.8}
CH_COLORS = {1: "#1f77b4", 2: "#2ca02c", 3: "#9467bd", 4: "#8c564b", 5: "#e377c2", 6: "#17becf", 7: "#bcbd22"}

KEEP_CLEAR = {"ICE_26", "ICE_35_G0", "ICE_SSN", "ICE_SO", "ICE_SI", "ICE_SCK", "ICE_DONE|ADC0", "~{ICE_RST}"}
STYLE = {  # category -> (pad face, pad edge, label color)
    "adc": ("#b5179e", "#7a0f6b", "#7a0f6b"),
    "out": ("#c9184a", "#80102f", "#80102f"),
    "keep": ("#ffffff", "#e85d04", "#e85d04"),
    "power5": ("#ffffff", "#d00000", "#d00000"),
    "gnd": ("#111111", "#111111", "#111111"),
    "p3v3": ("#ff8080", "#d00000", "#a00000"),
    "other": ("#d9d9d9", "#7f7f7f", "#555555"),
}


def category(net):
    n = net.lstrip("/")
    if n.startswith("ADC") and n != "ICE_DONE|ADC0":
        return "adc"
    if n in KEEP_CLEAR:
        return "keep"
    if n in ("V_{BUS}", "V_{in}"):
        return "power5"
    if n == "GND":
        return "gnd"
    if n in ("+3V3", "+3V3_FPGA", "VIO_BANK_2"):
        return "p3v3"
    return "other"


def label(net):
    n = net.lstrip("/")
    pretty = {"V_{BUS}": "VBUS (5 V)", "V_{in}": "VIN (5 V)", "~{ICE_RST}": "ICE_RST#", "~{RESET}": "RESET#",
              "~{USB_BOOT}": "USB_BOOT#"}.get(n, n)  # fmt: skip
    g = GPIO.get(n)
    return f"{pretty} · GP{g}" if g is not None and not n.startswith("SDA") and not n.startswith("SCL") else pretty


def check_kicad():
    s = open(KICAD).read()
    for ref, table in (("J2", J2), ("J3", J3)):
        i = s.find(f'"Reference" "{ref}"')
        st = s.rfind("(footprint", 0, i)
        blk = s[st : s.find("\n\t(footprint", i)]
        pads = re.findall(r'\(pad "(\d+)" thru_hole .*?\(net \d+ "([^"]*)"\)', blk, re.S)
        got = {int(p): n for p, n in pads}
        assert got == table, f"{ref}: table differs from {KICAD}"
    print("pad tables match", KICAD)


def main():
    if "--check" in sys.argv:
        check_kicad()
    out_pads = {p for pads, _ in CHANNELS.values() for p in pads}
    ch_of = {}
    for c, (pads, adc) in CHANNELS.items():
        for p in pads + [adc]:
            ch_of[p] = c

    fig = plt.figure(figsize=(13.5, 12.6), dpi=100)
    ax = fig.add_axes([0.0, 0.215, 1.0, 0.75])
    ax.set_xlim(-1, 41)
    ax.set_ylim(23.6, -3.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # board outline (schematic, not to scale between the two headers) and USB-C
    ax.add_patch(FancyBboxPatch((8.6, -1.4), 23.0, 23.6, boxstyle="round,pad=0.2,rounding_size=1.2",
                                fc="#f6efd9", ec="#8a7f5a", lw=1.5, zorder=0))  # fmt: skip
    ax.add_patch(Rectangle((18.3, 21.5), 3.6, 1.6, fc="#cfcfcf", ec="#555555", lw=1.2, zorder=1))
    ax.text(20.1, 22.3, "USB-C (J1)", ha="center", va="center", fontsize=9)
    note = "pico2-ice\ncomponent side up\nUSB-C at the bottom\n\n(J2 and J3 drawn closer\nthan on the board)"
    ax.text(20.1, 14.5, note, ha="center", va="center", fontsize=10, color="#6b6243")
    ax.text(20.1, -3.0, "pin 1 / pin 2 (square pad) — end AWAY from USB-C", ha="center", fontsize=10, color="#6b6243")

    # KiCad: J2 odd column x = 59.69 mm (outer, near the left edge), even 62.23; J3 odd 82.55 (inner, 3.81 mm from the
    # right edge), even 85.09 (outer). Odd-column labels go left, even-column labels right.
    headers = (("J2", J2, 9.6, 10.6, "left long edge"), ("J3", J3, 29.6, 30.6, "right long edge"))
    for name, table, x_odd, x_even, edge in headers:
        ax.text((x_odd + x_even) / 2, -1.6, f"{name}\n({edge})", ha="center", va="bottom", fontsize=11, weight="bold")
        for pin, net in table.items():
            row = (pin - 1) // 2
            odd = pin % 2 == 1
            x = x_odd if odd else x_even
            pad = f"{name}-{pin}"
            cat = "out" if pad in out_pads else category(net)
            face, edgec, txtc = STYLE[cat]
            shape = Rectangle((x - 0.32, row - 0.32), 0.64, 0.64) if pin == 1 else Circle((x, row), 0.32)
            shape.set(fc=face, ec=edgec, lw=2.0 if cat in ("keep", "power5") else 1.2, zorder=3)
            ax.add_patch(shape)
            ax.text(x, row, str(pin), ha="center", va="center", fontsize=6.5, zorder=4,
                    color="white" if cat in ("gnd", "adc", "out") else "black")  # fmt: skip
            # labels: the column nearer the board edge labels outward, the other inward
            left = odd
            lx = x - 0.55 if left else x + 0.55
            ha = "right" if left else "left"
            ax.text(lx, row, label(net), ha=ha, va="center", fontsize=8.3, color=txtc, zorder=4,
                    weight="bold" if cat in ("adc", "out") else "normal")  # fmt: skip
            if pad in ch_of:
                c = ch_of[pad]
                bx = BADGE_X[(name, left)]  # fixed badge column beyond the labels
                ax.add_patch(Circle((bx, row), 0.36, fc=CH_COLORS[c], ec="white", lw=1.0, zorder=5))
                ax.text(bx, row, str(c), ha="center", va="center", fontsize=8.5, color="white", weight="bold", zorder=6)

    # the wire that exists today on board I: J3-9 -> J3-19 (channel 1, raw)
    # (both pads are in the odd column; drawn between the two columns, as the wire runs on the board)
    ax.plot([29.6, 30.1, 30.1, 29.6], [4.0, 4.3, 8.7, 9.0], color=CH_COLORS[1], lw=3.0, zorder=2,
            solid_capstyle="round")  # fmt: skip

    # legend
    lg = fig.add_axes([0.02, 0.01, 0.50, 0.20])
    lg.axis("off")
    lg.set_xlim(0, 10)
    lg.set_ylim(8.5, -0.5)
    items = [("adc", "RP2350 ADC input (ADC1–7 = GP41–47); analog input only, never driven"),
             ("out", "FPGA output pad of an analog channel (also read digitally by its GPIO)"),
             ("keep", "KEEP CLEAR: tone input ICE_26, clock ICE_35, config SPI, CDONE, FPGA reset"),
             ("power5", "VBUS / VIN = 5 V — never touch with a probe or clip pin"),
             ("p3v3", "3.3 V supply pads"), ("gnd", "GND (J3-13/14, J3-31/32, J2-4/7/8/25/26/40)"),
             ("other", "other pads (FPGA IO, LEDs, PMOD GPIOs, I2C, resets)")]  # fmt: skip
    for i, (cat, txt) in enumerate(items):
        face, edgec, txtc = STYLE[cat]
        lg.scatter([0.3], [i], s=170, c=face, edgecolors=edgec, linewidths=1.6, zorder=3)
        lg.text(0.8, i, txt, va="center", fontsize=9, color="black")
    lg.scatter([0.3], [7.05], s=200, c=CH_COLORS[1], edgecolors="white", zorder=3)
    lg.text(0.3, 7.05, "n", ha="center", va="center", color="white", fontsize=8, weight="bold")
    lg.text(0.8, 7.05, "analog channel n: link its FPGA pad to its ADC pad (raw wire or RC, see right)", va="center",
            fontsize=9)  # fmt: skip
    lg.plot([0.05, 0.55], [8.0, 8.0], color=CH_COLORS[1], lw=3)
    lg.text(0.8, 8.0, "the wire fitted today on board I (J3-9 → J3-19 = channel 1, raw)", va="center", fontsize=9)

    # inset: one channel, raw vs RC
    sc = fig.add_axes([0.55, 0.02, 0.44, 0.17])
    sc.axis("off")
    sc.set_xlim(0, 12)
    sc.set_ylim(-0.6, 6.4)
    sc.text(0.1, 6.1, "One channel (n): choose the raw OR the RC link", fontsize=10, weight="bold", va="top")
    sc.add_patch(Rectangle((0.2, 2.3), 2.0, 1.4, fc=STYLE["out"][0], ec=STYLE["out"][1]))
    sc.text(1.2, 3.0, "FPGA\noutput pad", ha="center", va="center", fontsize=8.5, color="white", weight="bold")
    sc.plot([2.2, 3.0], [3.0, 3.0], color="black", lw=1.5)
    sc.plot([3.0, 3.0], [1.3, 4.7], color="black", lw=1.5)
    # digital path (already on the board)
    sc.plot([3.0, 4.2], [4.7, 4.7], color="#777777", lw=1.2, ls="--")
    sc.text(4.3, 4.7, "RP2350 GPIO (digital edges/high time, on the board)", va="center", fontsize=8, color="#555555")
    # raw
    sc.plot([3.0, 7.6], [3.0, 3.0], color=CH_COLORS[1], lw=2.2)
    sc.text(5.2, 3.25, "raw: plain wire", ha="center", va="bottom", fontsize=8.5, color=CH_COLORS[1])
    sc.add_patch(Rectangle((7.6, 2.55), 1.6, 0.9, fc=STYLE["adc"][0], ec=STYLE["adc"][1]))
    sc.text(8.4, 3.0, "ADCn", ha="center", va="center", fontsize=8.5, color="white", weight="bold")
    # RC
    sc.plot([3.0, 4.0], [1.3, 1.3], color="black", lw=1.5)
    zx = [4.0 + 0.15 * i for i in range(11)]
    zy = [1.3 + (0.22 if i % 2 else -0.22) * (0 < i < 10) for i in range(11)]
    sc.plot(zx, zy, color="black", lw=1.5)
    sc.text(4.75, 1.75, "R 10 kΩ", ha="center", fontsize=8.5)
    sc.plot([5.5, 7.6], [1.3, 1.3], color="black", lw=1.5)
    sc.add_patch(Rectangle((7.6, 0.85), 1.6, 0.9, fc=STYLE["adc"][0], ec=STYLE["adc"][1]))
    sc.text(8.4, 1.3, "ADCn", ha="center", va="center", fontsize=8.5, color="white", weight="bold")
    sc.plot([6.7, 6.7], [1.3, 0.55], color="black", lw=1.5)
    sc.plot([6.35, 7.05], [0.55, 0.55], color="black", lw=2)
    sc.plot([6.35, 7.05], [0.35, 0.35], color="black", lw=2)
    sc.plot([6.7, 6.7], [0.35, -0.15], color="black", lw=1.5)
    sc.plot([6.45, 6.95], [-0.15, -0.15], color="black", lw=1.5)
    sc.text(5.9, 0.15, "C 100 nF\n(film/C0G)", ha="right", va="center", fontsize=8)
    sc.text(7.15, -0.32, "GND", fontsize=8)
    sc.text(9.5, 1.3, "RC: τ = 1 ms low-pass /\nintegrator, < 0.33 mA", va="center", fontsize=8)
    sc.text(9.5, 3.0, "raw: full bandwidth\n(VarMax reads this)", va="center", fontsize=8)

    fig.suptitle("pico2-ice: analog readout channels on headers J2 / J3 (pads from the Rev2 KiCad board file)",
                 fontsize=13, weight="bold", y=0.995)  # fmt: skip
    fig.savefig(OUT + ".svg")
    fig.savefig(OUT + ".png", dpi=110)
    print("wrote", OUT + ".svg", OUT + ".png")


if __name__ == "__main__":
    main()
