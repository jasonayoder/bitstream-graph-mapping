#!/usr/bin/env python3
"""Put reservoir networks of several searches into one genomes file, as they are or with matched links.

    .venv312/bin/python pulse_decay/collect_nets.py <out.json> <label>=<genomes.json>:<names>[:<factors>] …

    e.g.  collect_nets.py runs/pulse_decay/check/genomes.json \\
              eq=runs/pulse_decay/evo_C_equal/genomes.json:e0000,e0925:0,0.98,1,1.02 \\
              c48=runs/pulse_decay/evo_C48/genomes.json:e0744

Why (WORKLOG items 32 and 33): every search calls its networks ``e0000, e0001, …`` and keeps them in its own
``genomes.json``, while the transfer test (``measure_res.py``) reads one such file. To measure networks of several
searches turn and turn about, they have to stand in one file under names that differ. This writes that file: network
``e0744`` of the source labelled ``c48`` becomes ``c48_e0744``, and its description remembers where it came from
(key ``"from"``).

``<factors>`` (comma-separated, default 0) makes several copies of each network. 0 is the network as it is. Any other
number is a copy with **matched links** (``design5.py``: every link gets the number of line cells with which it takes
its one or two input bits, wire included) for a chip that is so many times slower than board C: factor 1.02 becomes
``c48_e0744_m102``. Each factor is another bitstream of the same network, so a scan over factors asks a chip how fast
it really is. Networks of a configurable bitstream (``design6``) have fixed links and can only be copied as they are."""

from __future__ import annotations

import json
import os
import sys


def collect(sources: list[str]) -> dict:
    """The combined genomes: new name → network description, from ``<label>=<file>:<names>[:<factors>]`` strings."""
    out = {}
    for text in sources:
        label, _, rest = text.partition("=")
        path, names, *factors = rest.split(":")
        genomes = json.load(open(path))
        for name in names.split(","):
            net = dict(genomes[name])
            net["from"] = f"{path}:{name}"
            for factor in map(float, factors[0].split(",") if factors else ["0"]):
                new = f"{label}_{name}" + (f"_m{100 * factor:.0f}" if factor else "")
                if new in out:
                    raise SystemExit(f"{new}: named twice")
                if factor and "vrc" in net:
                    raise SystemExit(f"{text}: the links of a configurable bitstream are fixed, not to be matched")
                out[new] = dict(net, matched=factor) if factor else net
    return out


def main() -> int:
    """Read the sources named on the command line, write the combined file, print the new names."""
    if len(sys.argv) < 3 or "=" not in " ".join(sys.argv[2:]):
        raise SystemExit(__doc__)
    nets = collect(sys.argv[2:])
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
    with open(sys.argv[1], "w") as f:
        json.dump(nets, f)
    print(",".join(nets))
    return 0


if __name__ == "__main__":
    sys.exit(main())
