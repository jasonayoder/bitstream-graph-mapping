#!/usr/bin/env python3
"""Build and safety-check (firmware interlock S3, client verifier S4) group knockouts of an evolved twoin circuit for interleaved studies.
  python tools/studies/build_pair_knockouts.py <run dir> <out bits dir> <name>=<u,v;u,v>@<level> ...
e.g.  pair_c0=4,4;5,6@0   -> nodes (4,4) and (5,6) set to constant 0 (inputs disconnected), like the single knockouts.
Each bitstream may differ from the original only in the knocked-out nodes' tiles (asserted)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "studies"))


def main():
    from ablation import load

    from bgm.analysis.ablation import Adapter
    from bgm.analysis.ablation import changed_tiles
    from bgm.chip.interlock import verify_file
    from bgm.phenotype.pack import write_bin

    run, out, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
    cfg, m, task, g = load(run)
    ad = Adapter(m, cfg.clocked)
    tmpl = m.template(log=lambda s: None)
    ic0, _ = m.compile(tmpl, g, clocked=cfg.clocked)
    os.makedirs(out, exist_ok=True)
    orig = write_bin(ic0, os.path.join(out, "original"))
    assert verify_file(orig) == (True, "ok")
    for sp in specs:
        name, rest = sp.split("=")
        nodes, level = rest.split("@")
        units = [tuple(int(x) for x in n.split(",")) for n in nodes.split(";")]
        genome = ad.group(g, units, int(level))
        ic, _ = m.compile(tmpl, genome, clocked=cfg.clocked)
        diff = changed_tiles(ic0, ic)
        allowed = {ad.tile(u) for u in units}
        assert diff and diff <= allowed, (name, diff, allowed)
        p = write_bin(ic, os.path.join(out, name))
        assert verify_file(p) == (True, "ok"), (name, verify_file(p))
        print(name, units, "level", level, "tiles changed", len(diff), "->", p)


if __name__ == "__main__":
    main()
