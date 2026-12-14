#!/usr/bin/env python3
"""Map every signal path between the RP2350 and the iCE40 on a pico2-ice, from the board's KiCad file (WORKLOG item 13).

    python tools/analysis/pin_map.py <path to pico2-ice.kicad_pcb>            # prints the table, writes JSON
    python tools/analysis/pin_map.py <kicad_pcb> --json docs/reference/pin_map.json
    python tools/analysis/pin_map.py <kicad_pcb> --figure docs/figures/pico2ice_pin_map.png  # headers, coloured

For every pad of the iCE40UP5K (U6, SG48 package) the tool follows its net and lists everything else on that net:
the RP2350B pad (U3) and its GPIO number, header pads (J2, J3), the 22-pin connector J6, LEDs, resistors, the flash.
Why: the board file is the ground truth of what is wired; the docs and the pinout drawings were checked against it
(journal 03 found an earlier schematic reading wrong for 6 of 9 pins). No AI involved; reads the file only.

GPIO numbers of the RP2350B pads are read from the RP2350B symbol in the board's schematic (``pico2-ice.kicad_sch``,
next to the board file: pin names such as ``GPIO20`` or ``GPIO41_ADC1``), so nothing is typed by hand.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys


def rp2350_pad_to_gpio(sch_path: str) -> dict:
    """RP2350B package pad -> GPIO number, from the RP2350 symbol's pin names in the KiCad schematic."""
    text = open(sch_path).read()
    i = text.index('(symbol "MCU_RaspberryPi_RP2350:RP2350_80QFN"')
    depth = 0
    for j in range(i, len(text)):  # the symbol's block, by matching parentheses
        depth += {"(": 1, ")": -1}.get(text[j], 0)
        if depth == 0:
            break
    pins = re.findall(r'\(pin \w+ \w+.*?\(name "([^"]+)".*?\(number "([^"]+)"', text[i : j + 1], re.S)
    return {int(n): int(m.group(1)) for name, n in pins if (m := re.match(r"GPIO(\d+)", name))}


def parse(path: str) -> dict:
    """{reference: {"footprint": name, "pads": {pad: net}}} for every footprint of the board file."""
    text = open(path).read()
    starts = [m.start() for m in re.finditer(r"\n\s*\((?:footprint|module) ", text)]
    out = {}
    for i, s in enumerate(starts):
        block = text[s : starts[i + 1] if i + 1 < len(starts) else len(text)]
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)
        name = re.search(r'\((?:footprint|module) "([^"]+)"', block)
        pads = {}
        for m in re.finditer(r'\(pad "([^"]*)"(.*?)\n\t\t\)', block, re.S):
            net = re.search(r'\(net \d+ "([^"]*)"\)', m.group(2))
            if net:
                pads[m.group(1)] = net.group(1)
        if ref:
            out[ref.group(1)] = {"footprint": name.group(1) if name else "?", "pads": pads}
    return out


def is_power(net: str) -> bool:
    """True for supply and ground nets (a resistor to one of these is a pull-up/-down, not a signal path)."""
    n = net.lstrip("/")
    return n.startswith(("+", "GND", "VIO", "V_", "VCC", "VBUS")) or n in ("", "V_{BUS}", "V_{in}")


def nets(fps: dict) -> dict:
    """net name -> [(reference, pad)] of every pad on that net."""
    on_net = collections.defaultdict(list)
    for ref, fp in fps.items():
        for pad, net in fp["pads"].items():
            on_net[net].append((ref, pad))
    return on_net


def build_map(fps: dict, pad_to_gpio: dict, fpga: str = "U6", rp: str = "U3") -> list[dict]:
    """One record per iCE40 pad: its net and everything else on that net (RP2350 GPIO, headers, other parts)."""
    on_net = collections.defaultdict(list)
    for ref, fp in fps.items():
        for pad, net in fp["pads"].items():
            on_net[net].append((ref, pad))
    rows = []
    for pad, net in sorted(fps[fpga]["pads"].items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 999):
        others = [(r, p) for r, p in on_net[net] if r != fpga]
        rp_pads = [p for r, p in others if r == rp]
        via = []  # one hop through a series resistor (a 2-pad R footprint) to the RP2350, signal nets only
        for r, p in others if not is_power(net) else []:
            if r.startswith("R") and len(fps[r]["pads"]) == 2:
                far = [n for q, n in fps[r]["pads"].items() if q != p][0]
                if is_power(far):  # a pull-up or pull-down, not a series path
                    continue
                hop = [q for rr, q in on_net[far] if rr == rp]
                if hop:
                    rp_pads += hop
                    via.append(r)
        gpios = [pad_to_gpio.get(int(p)) for p in rp_pads if p.isdigit()]
        rows.append({
            "fpga_pad": pad,
            "net": net,
            "rp2350_gpio": [g for g in gpios if g is not None],
            "via": via,
            "headers": [f"{r}-{p}" for r, p in others if r in ("J2", "J3")],
            "j6": [f"J6-{p}" for r, p in others if r == "J6"],
            "other": [f"{r}.{p}" for r, p in others if r not in (rp, "J2", "J3", "J6")],
        })  # fmt: skip
    return rows


def gpio_map(fps: dict, pad_to_gpio: dict, rp: str = "U3", fpga: str = "U6") -> list[dict]:
    """One record per RP2350 GPIO: its net and where it goes (iCE40 pad, headers, other parts)."""
    on_net = nets(fps)
    rows = []
    for pad, gpio in sorted(pad_to_gpio.items(), key=lambda kv: kv[1]):
        net = fps[rp]["pads"].get(str(pad), "")
        others = [(r, p) for r, p in on_net.get(net, []) if r != rp] if net else []
        rows.append({
            "gpio": gpio,
            "rp2350_pad": pad,
            "net": net,
            "fpga_pad": [p for r, p in others if r == fpga],
            "headers": [f"{r}-{p}" for r, p in others if r in ("J2", "J3")],
            "j6": [f"J6-{p}" for r, p in others if r == "J6"],
            "other": [f"{r}.{p}" for r, p in others if r not in (fpga, "J2", "J3", "J6")],
        })  # fmt: skip
    return rows


def check_names(rows: list[dict]) -> list[str]:
    """Nets whose name states a GPIO number that disagrees with the pad table (should be empty)."""
    bad = []
    for r in rows:
        m = re.search(r"GPIO(\d+)", r["net"])
        if m and r["rp2350_gpio"] and int(m.group(1)) not in r["rp2350_gpio"]:
            bad.append(f"{r['net']}: name says GPIO {m.group(1)}, pad table gives {r['rp2350_gpio']}")
    return bad


# colour and legend text of each header-pad category (figure)
CATEGORIES = {
    "rp_drives": ("#8B1A1A", "FPGA pin driven by the RP2350 (26 = input, 35 = clock): a design must never drive it"),
    "wired": ("#2A78D6", "FPGA pin wired to an RP2350 GPIO on the board (usable now)"),
    "fpga_only": ("#EB6834", "FPGA pin on the header only: free to wire"),
    "fpga_shared": ("#F2D16B", "FPGA pin shared with an LED, the button or the flash"),
    "rp_only": ("#1B9E77", "RP2350 GPIO not wired to the FPGA (ADC = analog input)"),
    "config": ("#9B7BC8", "configuration or reset (FPGA or RP2350): not for signals"),
    "power": ("#C9C6BE", "power or ground"),
}


def header_pads(fps: dict, rows: list[dict], grows: list[dict]) -> dict:
    """{"J2": [(pad, label, category)], "J3": [...]}: every header pad, what it connects to and its figure category."""
    by_hdr = {}
    for r in rows:
        for h in r["headers"]:
            by_hdr[h] = ("fpga", r)
    for g in grows:
        for h in g["headers"]:
            by_hdr.setdefault(h, ("rp", g))
    out = {}
    for j in ("J2", "J3"):
        pads = []
        for pad, net in sorted(fps[j]["pads"].items(), key=lambda kv: int(kv[0])):
            kind, r = by_hdr.get(f"{j}-{pad}", (None, None))
            name = net.lstrip("/")
            adc = re.search(r"ADC(\d)", name)
            if is_power(net):  # before the FPGA test: the FPGA's own supply and ground pads share these nets
                cat, label = "power", name.replace("_{", "").replace("}", "").replace("VIO_BANK_2", "VIO bank 2")
            elif "DONE" in name:
                cat, label = "config", "CDONE" + (f" · GP{r['gpio']}" if kind == "rp" else "")
            elif kind == "fpga":
                fp, gp = r["fpga_pad"], r["rp2350_gpio"]
                if fp in ("26", "35"):
                    cat = "rp_drives"
                elif fp in ("8", "14", "15", "16", "17") or "DONE" in name:
                    cat = "config"
                elif gp:
                    cat = "wired"
                elif r["other"] and any(o.startswith(("D", "SW", "U")) for o in r["other"]):
                    cat = "fpga_shared"
                else:
                    cat = "fpga_only"
                label = f"FPGA {fp}" + (f" · GP{gp[0]}" if gp else "")
            elif kind == "rp":
                cat = "rp_only"
                label = f"GP{r['gpio']}" + (f" · ADC{adc.group(1)}" if adc else "")
            elif adc:  # an ADC input reached through a part (not a direct GPIO net)
                cat, label = "rp_only", f"ADC{adc.group(1)}"
            else:
                cat, label = "config", name.replace("~{", "").replace("}", "")
            pads.append((pad, label, cat))
        out[j] = pads
    return out


def draw_headers(hp: dict, path: str) -> None:
    """Both 2x20 headers as on the schematic (pad 1 at the top, odd pads left), each pad coloured by its category."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    fig, ax = plt.subplots(figsize=(10, 11), dpi=150)
    for hx, j in ((0, "J2"), (6.6, "J3")):
        ax.text(hx + 2.7, 20.9, j, ha="center", fontsize=12, fontweight="bold", color="#14213D")
        for pad, label, cat in hp[j]:
            n = int(pad)
            col, row = (n - 1) % 2, (n - 1) // 2
            x, y = hx + col * 2.75, 20 - row
            color = CATEGORIES[cat][0]
            ax.add_patch(FancyBboxPatch((x, y - 0.42), 2.65, 0.84, boxstyle="round,pad=0,rounding_size=0.12",
                                        fc=color, ec="white", lw=1))  # fmt: skip
            dark = cat in ("rp_drives", "wired", "rp_only", "config")
            ax.text(x + 0.12, y, pad, va="center", fontsize=7, color="white" if dark else "#14213D", fontweight="bold")
            ax.text(x + 0.55, y, label, va="center", fontsize=6.6, color="white" if dark else "#14213D")
    for i, (color, text) in enumerate(CATEGORIES.values()):
        y = -0.6 - i * 0.62
        ax.add_patch(FancyBboxPatch((0, y - 0.22), 0.5, 0.44, boxstyle="round,pad=0,rounding_size=0.08", fc=color))
        ax.text(0.7, y, text, va="center", fontsize=8, color="#14213D")
    ax.set_xlim(-0.2, 12.3)
    ax.set_ylim(-5.2, 21.5)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("pico2-ice headers J2 and J3: what every pad connects to (from the Rev2 board file)", fontsize=10,
                 loc="left", color="#14213D")  # fmt: skip
    fig.tight_layout()
    fig.savefig(path)


def main() -> int:
    """Print the map as a table (and write JSON if asked)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kicad_pcb")
    ap.add_argument("--json", help="write the records here")
    ap.add_argument("--figure", help="draw the two headers, coloured by what each pad connects to, into this PNG")
    a = ap.parse_args()
    fps = parse(a.kicad_pcb)
    pad_to_gpio = rp2350_pad_to_gpio(a.kicad_pcb.replace(".kicad_pcb", ".kicad_sch"))
    rows = build_map(fps, pad_to_gpio)
    grows = gpio_map(fps, pad_to_gpio)
    for r in rows:
        print(f"{r['fpga_pad']:>3}  {r['net']:<22} GPIO {str(r['rp2350_gpio']):<8} hdr {','.join(r['headers']):<14} "
              f"J6 {','.join(r['j6']):<8} {' '.join(r['other'])}")  # fmt: skip
    print()
    for g in grows:
        print(f"GPIO {g['gpio']:>2} (pad {g['rp2350_pad']:>2})  {g['net']:<22} FPGA {','.join(g['fpga_pad']):<4} "
              f"hdr {','.join(g['headers']):<10} J6 {','.join(g['j6']):<6} {' '.join(g['other'][:6])}")  # fmt: skip
    problems = check_names(rows)
    for p in problems:
        print("CHECK:", p, file=sys.stderr)
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"source": "pico2-ice Rev2 kicad_pcb + kicad_sch", "fpga": "U6", "rp2350": "U3",
                       "fpga_pads": rows, "rp2350_gpios": grows}, f, indent=1)  # fmt: skip
    if a.figure:
        draw_headers(header_pads(fps, rows, grows), a.figure)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
