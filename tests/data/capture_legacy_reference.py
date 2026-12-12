#!/usr/bin/env python3
"""Run the legacy side of the slow equivalence tests ONCE and freeze its outputs in legacy_reference.json.gz.

Why: the slow tests used to import the retired research code (`legacy/`) on every run to prove that bgm reproduces it
bit for bit. This script ran that legacy code one last time (2026-12-12, with `legacy/`, arachne-pnr and the legacy
template files in `build/` present) and stored every legacy result the tests compare against — so the tests keep their
full strength without `legacy/` (WORKLOG item 4). It cannot run once `legacy/` is gone; it is kept to document exactly
how each reference value was produced (it mirrors the legacy half of each original test).

  python tests/data/capture_legacy_reference.py        # from the repository root; needs legacy/, arachne-pnr, build/
"""

import gzip
import importlib
import json
import os
import pickle
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tests", "slow"))
sys.path.insert(0, os.path.join(ROOT, "src"))

from _legacy_reference import REFERENCE, canon, canonical_graph, digest, tables_components, tiles  # noqa: E402

import bgm.chip.env  # noqa: E402,F401  (puts icebox on sys.path)


def legacy_modules():
    """Import the legacy modules the original tests used (they chdir on import: restore the cwd)."""
    cwd = os.getcwd()
    for p in (os.path.join(ROOT, "legacy", "tone"), os.path.join(ROOT, "legacy")):
        if p not in sys.path:
            sys.path.insert(0, p)
    try:
        names = ("graph_asc", "span_route", "designs", "tone_client", "twoin_check", "fabric", "twoin", "thompson")
        return {n: importlib.import_module(n) for n in names}
    finally:
        os.chdir(cwd)


def retry(fn, tries=4):
    """arachne-pnr (used by the legacy IO learners) segfaults intermittently: retry."""
    for i in range(tries):
        try:
            return fn()
        except RuntimeError:
            if i == tries - 1:
                raise


def lcs(n, seed):
    """The random logic cells the original route tests used (same generator, same seeds)."""
    rnd = random.Random(seed)
    xs = [x for x in range(1, 25) if x not in (6, 19)]
    return [(rnd.choice(xs), rnd.randint(1, 30), rnd.randrange(8)) for _ in range(n)]


def main():
    """Compute every legacy reference value and write the gzipped JSON file."""
    L = legacy_modules()
    G, S, D = L["graph_asc"], L["span_route"], L["designs"]
    ref = {"captured": "2026-12-12", "note": "legacy side of tests/slow equivalence tests; see _legacy_reference.py"}

    # tables (test_tables_identical)
    comps = tables_components(G.DIRS, G.TRACK_SRC, G.LCIN, G.MUX_BITS, G.CLK_PAT, G.SIG_TRACKS, G.LUT_PERM,
                              G.lut_pos, G.dff_pos)  # fmt: skip
    ref["tables"] = {k: digest(v) for k, v in comps.items()}

    # IO template learned with arachne-pnr (test_io_template_identical)
    def legacy_template():
        return retry(lambda: D.tone_template(D.learn_input_io_bits()))

    ref["io_template"] = digest(tiles(legacy_template()))

    # routing graph (test_routing_graph_identical)
    ref["routing_graph"] = digest(canonical_graph(S.SEG2NET, S.EDGES))

    # routes to / from the pins (test_route_to_pin_identical, test_route_from_pin_identical)
    ref["pin27"] = canon(S.PIN_LOC["27"])
    ref["pin26"] = canon(D.IN_LOC)
    ref["route_to_pin"] = []
    for lc in lcs(6, 1):
        b = legacy_template()
        pb = S.route_to_pin(b, lc, S.PIN_LOC["27"])
        ref["route_to_pin"].append({"lc": list(lc), "path": canon(pb), "tiles": digest(tiles(b))})
    ref["route_from_pin"] = []
    for lc in lcs(6, 2):
        b = legacy_template()
        r = D.route_from_pin(b, D.IN_LOC, lc)
        ref["route_from_pin"].append({"lc": list(lc), "path": canon(r), "tiles": digest(tiles(b))})

    # tracer and interlock on bgm-built wire designs (test_tracer_identical, test_interlock_identical)
    import copy

    from test_chip_equivalence import _wire_design

    from bgm.chip.env import pin_locations
    from bgm.phenotype.pack import read_bin

    tmp = tempfile.mkdtemp()
    from pathlib import Path

    _, binf = _wire_design(Path(tmp))
    rt = read_bin(binf, tmp)
    px, py, z = pin_locations()["27"]
    wires = [(px, py, f"io_{z}/D_OUT_0")] + [(12, 20, f"lutff_3/in_{k}") for k in range(4)]
    old = L["twoin_check"].Tracer(copy.deepcopy(rt))
    ref["tracer"] = [canon(old.driver(*w)) for w in wires]
    io_bits = retry(lambda: S.learn_output_io_bits(["26", "18"]))
    ref["output_io_bits"] = repr(io_bits)  # read back with ast.literal_eval
    check = L["tone_client"].client_check_tone
    _, good = _wire_design(Path(tmp), "27")
    ref["interlock"] = {"good": bool(check(good)[0])}
    for pin in ("26", "18"):
        _, bad = _wire_design(Path(tmp), pin, io_bits)
        ref["interlock"][pin] = bool(check(bad)[0])

    # mode twoin fabric8 vs the legacy pilot (test_fabric8_equals_legacy)
    FB, T2 = L["fabric"], L["twoin"]
    leg = pickle.load(open(os.path.join(ROOT, "build", "fabric", "template.pkl"), "rb"))["tmpl"]
    cfg = FB.config()
    rnd = random.Random(3)
    bits = [rnd.randint(0, 1) for _ in range(256)]
    fab = {"tiles": digest(tiles(leg["ic"])), "combos": digest(leg["combos"]), "in_k": canon(leg["in_k"]),
           "delay_reference": list(FB.delay_reference(cfg, 8)), "bits": bits, "genomes": []}  # fmt: skip
    for _ in range(10):
        g = T2.random_genome(cfg, rnd)
        lo, lc = FB.simulate_stream(cfg, g, bits, settle_iters=400)
        compiled = T2.apply_genome(leg, cfg, g, clocked=True)[0]
        fab["genomes"].append(
            {
                "genome": list(g),
                "tiles": digest(tiles(compiled)),
                "out": list(lo) if lc else None,
                "converged": bool(lc),
            }
        )
    ref["fabric8"] = fab

    # mode thompson vs the legacy stage-7 template (test_thompson_equals_legacy)
    T = L["thompson"]
    tcfg = T.Config()
    tleg = pickle.load(open(os.path.join(ROOT, "build", "thompson", "template.pkl"), "rb"))["tmpl"]
    rnd = random.Random(5)
    tone = [(t // 5) % 2 for t in range(200)]
    th = {
        "tiles": digest(tiles(tleg["ic"])),
        "routing": digest(tleg["routing"]),
        "wire_genome": list(T.wire_genome(tcfg)),
        "const0_genome": list(T.const_genome(tcfg, 0)),
        "genomes": [],
    }
    for i in range(6):
        g, clocked = T.random_genome(tcfg, rnd), i % 2 == 0
        lt, lc = T.simulate_cells(tcfg, g, tone, clocked, settle_iters=200)
        th["genomes"].append({"genome": list(g), "clocked": clocked,
                              "tiles": digest(tiles(T.apply_genome(tleg, tcfg, g, clocked)[0])),
                              "out": list(lt) if lc else None, "converged": bool(lc)})  # fmt: skip
    ref["thompson"] = th

    with gzip.open(REFERENCE, "wt", encoding="utf-8") as f:
        json.dump(ref, f, indent=0, sort_keys=True)
    print("wrote", REFERENCE, os.path.getsize(REFERENCE), "bytes")


if __name__ == "__main__":
    main()
