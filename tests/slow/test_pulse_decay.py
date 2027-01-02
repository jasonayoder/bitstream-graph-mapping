"""The pulse-ring design (``pulse_decay/``, WORKLOG item 21) without a board: the build's checks (the loop survives
place-and-route, firmware interlock rules S3, full pin check S4) and the whole design in the event-driven netlist
simulation — command frames, pulse generator, ring, ripple lap counter and readout, with the cycle layout of
``frames.py``. Needs yosys, the repository's nextpnr and IceStorm (skipped otherwise)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PD = os.path.join(ROOT, "pulse_decay")
HAVE = bool(shutil.which("yosys") and shutil.which("icepack")) and os.path.exists(
    os.path.join(ROOT, "ctrnn", "build", "tools", "nextpnr-ice40")
)


@pytest.fixture(scope="module", autouse=True)
def pulse_decay_modules():
    """Make ``import frames`` (and ``design``, ``trial``, ``sim`` …) mean the files of ``pulse_decay/`` while this
    file's tests run. Why: that folder is a set of scripts with plain names, and another slow test loads a different
    module called ``frames`` (``timing/bram/loader``); whichever was imported first would win for the rest of the
    test run (found on 2027-01-01, the first time the whole slow suite ran in one go on a machine that has the
    rebuilt nextpnr — CI skips these tests). Modules of the same names loaded before are put back afterwards."""
    names = [f[:-3] for f in os.listdir(PD) if f.endswith(".py")]
    saved = {n: sys.modules.pop(n) for n in names if n in sys.modules}
    sys.path.insert(0, PD)
    yield
    for n in names:
        sys.modules.pop(n, None)
    sys.modules.update(saved)
    sys.path.remove(PD)


@pytest.fixture(scope="module")
def built():
    """Build the 9-stage compact ring (its checks raise on failure) and return the simulation module."""
    if not HAVE:
        pytest.skip("needs yosys, IceStorm and the rebuilt nextpnr")
    r = subprocess.run([sys.executable, os.path.join(PD, "build.py"), "n9c"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "42 fixed cells in place, S3 ok, S4 ok" in r.stdout
    sys.path.insert(0, PD)
    import sim

    return sim


def test_control_stays_at_zero(built):
    """Without a trigger nothing circulates: 0 laps, ring idle, for both polarities."""
    for pol in (0, 1):
        laps, _, fate, _ = built.trials("n9c", [{"pol": pol, "wsel": 3, "pulse": False}])[0]
        assert (laps, fate) == (0, "none")


def test_pulse_circulates_and_is_counted(built):
    """With equal rise and fall delays a pulse persists: the count rises by one lap per 9 ns (9 stages of 1 ns)."""
    _, _, fate, counts = built.trials("n9c", [{"pol": 0, "wsel": 3}], period=400.0)[0]
    assert fate == "running"
    steps = {b - a for a, b in zip(counts, counts[1:])}
    assert steps == {36 * 400 // 9}


def test_shrinking_pulse_dies_and_growing_pulse_saturates(built):
    """Rise slower than fall: a high pulse shrinks and dies (ring idle again); a low pulse grows until it fills the
    ring (count stopped, ring at the other level). The two are told apart by the level bit."""
    slow_rise = {"ring_rise": 1.03, "ring_fall": 1.0}
    laps, stopped, fate, _ = built.trials("n9c", [{"pol": 0, "wsel": 3}], **slow_rise)[0]
    assert fate == "died" and 3 < laps < 40 and stopped == 0
    laps, _, fate, _ = built.trials("n9c", [{"pol": 1, "wsel": 3}], **slow_rise)[0]
    assert fate == "saturated" and 3 < laps < 60


def test_wider_pulses_live_longer_and_trials_do_not_leak(built):
    """Lifetime grows with the pulse width (2, 4, 6 stages: all shorter than one lap of 9), a pulse as long as a lap
    (9 stages) fills the ring at once, and several trials in one stream do not disturb each other."""
    specs = [{"pol": 0, "wsel": k} for k in (1, 3, 4, 5)] + [{"pol": 0, "wsel": 3, "pulse": False}]
    res = built.trials("n9c", specs, ring_rise=1.03, ring_fall=1.0)
    laps = [r[0] for r in res[:3]]
    assert [r[2] for r in res[:3]] == ["died"] * 3 and laps == sorted(laps) and laps[0] < laps[2]
    assert res[3][2] == "saturated"
    assert res[4][2] == "none"


def test_calibration_counts_the_delay_chain(built):
    """In calibration mode the chain oscillates through the selected tap: longer taps give lower rates."""
    rates = []
    for k in (0, 3, 7):
        _, _, fate, counts = built.trials("n9c", [{"pol": 0, "wsel": k, "cal": True}])[0]
        assert fate == "running"
        rates.append(counts[-1] - counts[0])
    assert rates[0] > rates[1] > rates[2] > 0


def test_lap_mode_measures_the_lap_time(built):
    """In lap mode the cleared ring oscillates with a period of two laps: 9 stages of 1 ns → one count per 18 ns."""
    _, _, fate, counts = built.trials("n9c", [{"pol": 0, "wsel": 7, "lap": True}], period=400.0)[0]
    assert fate == "running"
    assert {b - a for a, b in zip(counts, counts[1:])} == {36 * 400 // 18}


@pytest.fixture(scope="module")
def built2(built):
    """Build the Phase 1 design (its checks raise on failure) and return the simulation module."""
    r = subprocess.run([sys.executable, os.path.join(PD, "build.py"), "p1a"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "fixed cells in place, S3 ok, S4 ok" in r.stdout
    return built


# compact ring stages: rise slower than fall (high pulses shrink); far buffers of the detours: fall slower (they grow)
PHYS = {"ring_rise": 1.06, "ring_fall": 1.0, "delays": [(r"f\d", 1.0, 1.5)]}


def test_phase1_control_and_modes(built2):
    """No pulse: 0 laps, ring idle, width counters 0. The three modes make the lap counter count."""
    r = built2.trials2("p1a", [{"pulse": False}, {"pol": 1, "pulse": False, "mix": 63}])
    assert all(x["fate"] == "none" and not any(x["widths"]) for x in r)
    for mode in ("lap", "cal", "cale"):
        c = built2.trials2("p1a", [{"mode": mode, "wsel": 3, "readings": 3}])[0]["counts"]
        assert c[0] < c[1] < c[2]


def test_phase1_mix_moves_the_ring_from_shrinking_to_growing(built2):
    """All compact: a high pulse dies quickly; one detour: it lives much longer; three: it grows until the ring is
    full. Aggressor enables do not change the logic."""
    res = [built2.trials2("p1a", [{"pol": 0, "wsel": 4, "mix": m}], **PHYS)[0] for m in (0, 1, 7)]
    assert res[0]["fate"] == "died" and res[1]["fate"] == "died" and res[1]["laps"] > 5 * res[0]["laps"]
    assert res[2]["fate"] == "saturated"
    agg = built2.trials2("p1a", [{"pol": 0, "wsel": 4, "mix": 1, "aggn": 1, "aggf": 1}], **PHYS)[0]
    assert agg["fate"] == "died" and agg["laps"] == res[1]["laps"]


def test_phase1_width_counters_follow_the_shrinking_pulse(built2):
    """Comparator k counts the laps in which the pulse was wider than k stage delays: the counts fall with k, the
    first is near the lifetime, and their steps give the width lost per lap."""
    r = built2.trials2("p1a", [{"pol": 0, "wsel": 4, "mix": 1}], **PHYS)[0]
    w = r["widths"][:4]
    assert w == sorted(w, reverse=True) and w[0] <= r["laps"] and w[0] > 0.7 * r["laps"]
    steps = [a - b for a, b in zip(w, w[1:])]
    assert max(steps) - min(steps) <= 2  # a constant loss per lap gives equal steps


def test_phase1_quiet_state_is_static_and_the_others_are_not(built2):
    """The quiet state (in which the board's temperature sensor may be read, WORKLOG item 24) leaves nothing
    toggling, also right after a trial with a circulating pulse; the oscillating states keep toggling."""
    import frames2

    assert built2.settles("p1a", frames2.state_bits("quiet"))
    busy = frames2.stream([{"pol": 0, "wsel": 3, "mix": 0}, {"mode": "lap", "wsel": 7}])[0]
    assert built2.settles("p1a", busy + frames2.state_bits("quiet"))
    assert built2.settles("p1a", busy + frames2.state_bits("park1"))  # ring parked at level 1: static too
    for kind, mix in (("lap", 0), ("lap", 63), ("agg", 0), ("far", 0), ("heavy", 0)):
        assert not built2.settles("p1a", frames2.state_bits(kind, mix))


@pytest.fixture(scope="module")
def built3(built):
    """Build the reservoir probe (its checks raise on failure) and return the simulation module."""
    r = subprocess.run([sys.executable, os.path.join(PD, "build.py"), "r1"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "fixed cells in place, S3 ok, S4 ok" in r.stdout
    return built


def test_reservoir_probe_input_and_feature_timing(built3):
    """A 1 injects one pulse (on either change of the toggle), a 0 nothing; the feature of a step is that step's
    events; without input nothing happens. Fast-shrinking ring: every pulse is gone within its own step."""
    assert set(built3.run3("r1", "0" * 12, features=("alive", "level", "w0"))["alive"]) == {"0"}
    u = "0001000110100000"
    r = built3.run3("r1", u, features=("alive", "w0", "level"), ring_rise=1.06)
    assert r["alive"] == u and r["w0"] == u and set(r["level"]) == {"0"}


def test_reservoir_probe_memory_follows_the_ring(built3):
    """The memory of an input is the pulse's lifetime: a slowly shrinking pulse is seen for more steps than a fast
    one and then forgotten; with a detour that grows it, the ring fills and the level feature reports it."""
    u = "0001" + "0" * 16
    slow = built3.run3("r1", u, ring_rise=1.004)["alive"]
    assert slow.count("1") >= 2 and slow.rstrip("0") == "0001" + "1" * (slow.count("1") - 1)
    full = built3.run3("r1", u, features=("level",), mix=7, **dict(PHYS, ring_rise=1.004))["level"]
    assert full.startswith("000") and full.endswith("1" * 10)


def test_reservoir_probe_does_not_latch_under_a_stream_of_inputs(built3):
    """Many inputs in a row must not leave the ring stuck full (XOR injection: an input onto a full ring cuts a gap,
    and where high pulses shrink the gap grows until the ring is idle again): after the inputs stop, the events stop
    and the level is back at idle."""
    u = "1101110111" * 4 + "0" * 40
    r = built3.run3("r1", u, features=("alive", "level"), ring_rise=1.004)
    assert "1" in r["alive"][:40] and set(r["alive"][-10:]) == {"0"} and set(r["level"][-10:]) == {"0"}


@pytest.fixture(scope="module")
def built4(built):
    """Build the small XOR time-delay reservoirs (their checks raise on failure); returns the simulation module."""
    r = subprocess.run([sys.executable, os.path.join(PD, "build.py"), "x0", "y0"], capture_output=True, text=True,
                       cwd=ROOT)  # fmt: skip
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.count("fixed cells in place, S3 ok, S4 ok") == 2
    return built


def test_xor_delay_reservoir_words_give_repeatable_distinct_transients(built4):
    """Haynes et al.'s circuit in simulation: without a 1 in the word nothing happens (fixed point 0); every word
    starts its own transient; the same word gives the same samples again (the simulation has no noise)."""
    words = ["000", "001", "011", "101", "001"]
    r = built4.run4("x0", words)
    assert all(set(x) == {"0"} for x in r[0])
    assert r[1] == r[4] and len({tuple(x) for x in r[1:4]}) == 3
    assert all("1" in x[0] for x in r[1:])


def test_xor_delay_reservoir_plays_a_long_input_bit_by_bit(built4):
    """The long-word variant: the first input bit is on the node's third sample (0, 0, bit), and an input that
    starts later starts the transient later."""
    r = built4.run4("y0", ["100000000000", "000100000000", "000000000000"], lut=1.7)
    assert r[0][0].startswith("001") and r[1][0].startswith("00000") and "1" in r[1][0]
    assert set(r[2][0]) == {"0"}


def test_network_design_block_ram_shell_matches_the_first_design(built4):
    """``design5`` (block-RAM capture, second clock buffer, direct links): its small variant is the same reservoir
    as ``design4``'s ``y0`` and must return the same node samples; no input, nothing happens."""
    r = subprocess.run([sys.executable, os.path.join(PD, "build.py"), "n0"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0 and "fixed cells in place, S3 ok, S4 ok" in r.stdout, r.stdout + r.stderr
    words = ["100000000000", "110100100011", "000000000000"]
    new, old = built4.run4("n0", words, lut=1.7), built4.run4("y0", words, lut=1.7)
    assert [x[0] for x in new] == [x[0] for x in old]
    assert all(set(sig) == {"0"} for sig in new[2])


def test_network_generators_stay_within_three_sources_and_are_reproducible():
    """Every node of the generated networks has at most three sources (the fourth table input is clear), links
    name existing nodes, and the same seed gives the same network."""
    sys.path.insert(0, PD)
    import design5

    for net in (design5.random_net(2), design5.layered_net(6), design5.systematic_net(), design5.aligned_net()):
        for node in net:
            assert (node["in"] is not None) + len(node["links"]) <= 3
            assert all(0 <= lk[0] < len(net) for lk in node["links"])
    assert design5.random_net(3) == design5.random_net(3) != design5.random_net(4)


def test_reservoir_search_and_transfer_tools_run_end_to_end_in_simulation(tmp_path):
    """``evolve_res.py`` and ``measure_res.py`` without a board (``--sim``: simulated boards, tiny networks): the
    search builds its start networks and children, measures them on two simulated boards, logs a score per
    measurement and releases the boards; the transfer tool rebuilds a network of that search and measures it again.
    A test of the tools' plumbing (build workers, board workers, files), not of reservoirs."""
    if not HAVE:
        pytest.skip("needs yosys, IceStorm and the rebuilt nextpnr")
    import json

    out = str(tmp_path / "search")
    r = subprocess.run([sys.executable, os.path.join(PD, "evolve_res.py"), out, "--sim", "--nodes", "4", "--random",
                        "2", "--trials", "6", "--hours", "0.004", "--boards", "A,B"], capture_output=True, text=True,
                       cwd=ROOT)  # fmt: skip
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "search done" in r.stdout and "health: " in r.stdout and "FAIL" not in r.stdout
    log = [json.loads(x) for x in open(os.path.join(out, "log.jsonl"))]
    assert len(log) >= 2 and all(set(rec["per_board"]) == {"A", "B"} and "score" in rec for rec in log)
    name = log[0]["name"]
    out2 = str(tmp_path / "measure")
    r = subprocess.run([sys.executable, os.path.join(PD, "measure_res.py"), os.path.join(out, "genomes.json"), out2,
                        "--names", name, "--boards", "A", "--repeats", "1", "--trials", "6", "--sim"],
                       capture_output=True, text=True, cwd=ROOT)  # fmt: skip
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert name in open(os.path.join(out2, "measure.md")).read()


def test_reservoir_search_on_a_task_runs_in_simulation(tmp_path):
    """``evolve_res.py --task equal --sim``: networks with four input channels, measured on the channel-equalisation
    task (a symbol error rate per measurement, with the reference equalisers beside it). Plumbing only."""
    if not HAVE:
        pytest.skip("needs yosys, IceStorm and the rebuilt nextpnr")
    import json

    out = str(tmp_path / "equal")
    r = subprocess.run([sys.executable, os.path.join(PD, "evolve_res.py"), out, "--sim", "--nodes", "6", "--random",
                        "2", "--trials", "8", "--hours", "0.004", "--task", "equal"], capture_output=True, text=True,
                       cwd=ROOT)  # fmt: skip
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    log = [json.loads(x) for x in open(os.path.join(out, "log.jsonl"))]
    assert len(log) >= 2 and all(0 <= rec["ser"] <= 1 and "ser_bound" in rec for rec in log)
    nets = json.load(open(os.path.join(out, "genomes.json")))
    assert {n["in"] for n in nets[log[0]["name"]]["nodes"] if n["in"] is not None} <= {0, 1, 2, 3}


def test_mutations_without_the_pass_node_option_draw_what_they_always_drew():
    """``evolve_res.mutate`` without ``--pass-nodes``: 400 mutations in a row from a fixed random state give exactly
    the networks and notes of the version the published searches ran with (fingerprints recorded from it, for one
    and for four input channels and for the configurable bitstream). Why: a search is repeatable only as long as
    the same seed draws the same changes; an option that is off must not shift the draws. Needs no toolchain."""
    sys.path.insert(0, PD)
    import hashlib
    import json
    import random

    import design5
    import design6
    import evolve_res

    def fingerprint(channels, cand, nodes):
        """Hash over the 400 networks and their notes."""
        rnd, h = random.Random(5), hashlib.sha256()
        for _ in range(400):
            nodes, notes = evolve_res.mutate(nodes, rnd, channels, cand)
            h.update(json.dumps([nodes, notes]).encode())
        return h.hexdigest()[:16]

    assert fingerprint(1, None, design5.boolean_net(1)) == "8ed37fed02583862"
    assert fingerprint(4, None, design5.boolean_net(1001, n=48, n_in=8, channels=4)) == "1a997399fba5f25f"
    assert fingerprint(1, design6.candidates("v1"), design6.random_net("v1", 3)) == "9e226a1e28bce08b"


@pytest.mark.parametrize("n,n_in,channels", [(48, 8, 4), (24, 4, 1), (6, 4, 4), (4, 2, 1)])
def test_mutations_with_pass_nodes_keep_every_network_valid(n, n_in, channels):
    """``evolve_res.mutate`` with ``--pass-nodes``: over 1,500 mutations in a row every network stays one the
    generator can build — a plain node has an input channel, no sources and no function; every other node has two
    sources and a function; the number of input nodes stays within its limits — and plain nodes both appear and
    disappear. A plain node's truth table gives its input bit when its other table inputs, which the generator ties
    to 0, are 0. Needs no toolchain."""
    sys.path.insert(0, PD)
    import random

    import design5
    import evolve_res

    nodes, rnd, plain = design5.boolean_net(1, n=n, n_in=n_in, channels=channels), random.Random(7), []
    for _ in range(1500):
        nodes, notes = evolve_res.mutate(nodes, rnd, channels, None, True)
        assert len(nodes) == n and all(x.startswith("node ") for x in notes)
        for q in nodes:
            assert q["in"] is None or 0 <= q["in"] < channels
            if q["links"]:
                assert len(q["links"]) == 2 and q["fn"] in design5.FUNCTIONS
                assert all(0 <= lk[0] < n and lk[1] in (3, 7) for lk in q["links"])
            else:
                assert q["in"] is not None and "fn" not in q
        assert 2 <= sum(q["in"] is not None for q in nodes) <= max(3, n // 3, n_in)
        plain.append(sum(not q["links"] for q in nodes))
    assert max(plain) > 0 and any(a > b for a, b in zip(plain, plain[1:]))
    table = design5.node_table({"in": 0, "links": []})
    assert all(table >> i & 1 == i & 1 for i in (0, 1))


def test_search_with_pass_nodes_runs_in_simulation(tmp_path):
    """``evolve_res.py --pass-nodes --sim``, continued from a genomes file that holds a hand-made network with a
    plain node: the toolchain builds it, the simulation shows the plain node passing its input bit on two samples
    later and its copy one sample after that, and the search analysis (``analyze_evolve.py``) copes with a node
    that has no function."""
    if not HAVE:
        pytest.skip("needs yosys, IceStorm and the rebuilt nextpnr")
    import glob
    import json

    link = lambda source: [source, 3, 0, 0, 1]  # noqa: E731
    net = [
        {"in": 0, "links": []},
        {"in": None, "links": [link(0), link(0)], "fn": "a"},
        {"in": 0, "links": [link(1), link(3)], "fn": "and"},
        {"in": None, "links": [link(2), link(1)], "fn": "or"},
    ]
    genomes, out = str(tmp_path / "start.json"), str(tmp_path / "pass")
    json.dump({"h0": {"nodes": net}}, open(genomes, "w"))
    cmd = [sys.executable, os.path.join(PD, "evolve_res.py"), out, "--sim", "--nodes", "4", "--random", "1"]
    cmd += ["--trials", "6", "--hours", "0.004", "--pass-nodes", "--seed-from", genomes, "--seed-names", "h0"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    trials = glob.glob(os.path.join(out, "board_C", "e0000", "*", "trials.jsonl"))
    for t in (json.loads(x) for x in open(trials[0])):
        assert t["x"][0][2 : 2 + len(t["word"])] == t["word"] and t["x"][1][1:] == t["x"][0][:-1]
    r = subprocess.run([sys.executable, os.path.join(PD, "analyze_evolve.py"), out, str(tmp_path / "res")],
                       capture_output=True, text=True, cwd=ROOT)  # fmt: skip
    assert r.returncode == 0 and "of these plain" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]


@pytest.mark.parametrize("variant", ["v0", "v2s"])
def test_configurable_reservoir_is_the_network_its_configuration_says(built, variant):
    """``design6`` (one bitstream, many networks), the small variants in simulation with one-bit hops: node 0
    passes the input on, node 1 copies it one sample later, node 2 copies node 1 two samples later (the long delay),
    node 3 is the XOR of nodes 1 and 0 a sample earlier; without a configuration every node stays 0; a source that
    is not among a node's candidates is refused. ``v0`` is the first generation of the cell, ``v2s`` the second
    (every stage inverts, the function computed side by side): the same configuration must give the same network."""
    cmd = [sys.executable, os.path.join(PD, "build.py"), variant]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0 and "fixed cells in place, S3 ok, S4 ok" in r.stdout, r.stdout + r.stderr
    import design6

    net = [
        {"in": 0, "fn": "zero", "links": [[3, 3], [3, 3]]},
        {"in": None, "fn": "a", "links": [[0, 3], [0, 3]]},
        {"in": None, "fn": "a", "links": [[1, 7], [1, 3]]},
        {"in": None, "fn": "xor", "links": [[1, 3], [0, 3]]},
    ]
    word = "1101001110001011"
    n0, n1, n2, n3 = built.run4(variant, [word], config=design6.config_bits(variant, net), lut=2.6)[0]
    assert n0[2:18] == word and n1[1:] == n0[:-1] and n2[2:] == n1[:-2]
    assert n3[1:] == "".join(str(int(a) ^ int(b)) for a, b in zip(n1, n0))[:-1]
    assert all(set(x) == {"0"} for x in built.run4(variant, [word], lut=2.6)[0])
    with pytest.raises(ValueError):
        design6.config_bits(variant, [dict(net[0], links=[[0, 3], [3, 3]])] + net[1:])


def test_both_generations_of_the_configurable_cell_compute_the_same_function():
    """The truth tables of the two function cells of ``design6`` agree for every configuration and every input (64
    cases), the inverting multiplexer is the plain one inverted, and the 24-node variants share their candidate
    lists — so a network found on one bitstream can be configured on the other. Needs no toolchain."""
    sys.path.insert(0, PD)
    import itertools

    import design6 as d

    for f10, f01, f11, a, b, ue in itertools.product((0, 1), repeat=6):
        p = d.T_P >> (a + 2 * b + 4 * f10 + 8 * f01) & 1
        first = d.T_X >> ((d.T_Q >> (p + 2 * a + 4 * b + 8 * f11) & 1) + 2 * ue) & 1
        lo, hi = d.T_LO_N >> (a + 2 * f10) & 1, d.T_HI_N >> (a + 2 * f01 + 4 * f11) & 1
        assert first == d.T_XN >> (lo + 2 * hi + 4 * (1 - b) + 8 * ue) & 1
    assert all((d.MUX >> i & 1) != (d.MUX_N >> i & 1) for i in range(8))
    assert d.candidates("v2") == d.candidates("v1") and d.config_len("v2") == d.config_len("v1")
    with pytest.raises(ValueError):  # an even number of multiplexer levels cannot come out the right way up
        d.VARIANTS["bad"] = dict(d.VARIANTS["v2s"], K=4)
        try:
            d.layout("bad")
        finally:
            del d.VARIANTS["bad"]


def test_search_without_the_toolchain_runs_in_simulation(tmp_path):
    """``evolve_res.py --vrc v0 --sim``: the candidates are configurations of one bitstream — built once, then
    only measured; the networks in the genomes file carry the bitstream's name."""
    if not HAVE:
        pytest.skip("needs yosys, IceStorm and the rebuilt nextpnr")
    import json

    out = str(tmp_path / "vrc")
    cmd = [sys.executable, os.path.join(PD, "evolve_res.py"), out, "--sim", "--vrc", "v0", "--random", "2"]
    r = subprocess.run(cmd + ["--trials", "6", "--hours", "0.012"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert r.stdout.count("fixed cells in place") == 1  # one build for the whole search
    log = [json.loads(x) for x in open(os.path.join(out, "log.jsonl"))]
    nets = json.load(open(os.path.join(out, "genomes.json")))
    assert len(log) >= 2 and all(nets[rec["name"]]["vrc"] == "v0" for rec in log)


def test_board_runner_sends_the_configuration_with_every_stream_of_every_batch(tmp_path):
    """Regression test for the board runner (``xres.Board.trials``), with a stand-in for the board: when the trials
    need more than one upload batch, every stream still starts with the configuration frame, and the per-trial
    fields end up on their own trials. Why: on 2027-01-01 the first chain calibration on a chip showed that only
    the first batch (42 of 200 trials) had been configured — one variable was used for both the configuration
    argument and the per-trial fields, so later batches ran the all-zero network (and a run with per-trial fields,
    such as the equalisation task, would have stopped with an error at its second batch). Needs no toolchain."""
    sys.path.insert(0, PD)
    import random

    import design6
    import xres

    from bgm.backends.icefarm import stream_decode

    class Upload:
        """Stands in for the upload module: remembers the input bits of every stream, answers all-zero samples."""

        def __init__(self):
            self.streams = []

        def write(self, td, name, data):
            """No file is needed; the name is enough."""
            return os.path.join(td, name)

        def send(self, be, jobs, log, label):
            """One fake result per stream."""
            res = []
            for _, header in jobs:
                first = header.split("\n")[0]
                n = int(first.split(" n=")[1].split()[0])
                self.streams.append("".join(map(str, stream_decode(first.split("bits=")[1].split()[0], n))))
                res.append({"status": "ok", "out": "0" * ((n + 3) // 4)})
            return res

    b = xres.Board.__new__(xres.Board)  # no reservation: only the stream logic is exercised
    b.pt, b.be, b.td, b.log, b.loaded, b.out, b.board = Upload(), None, str(tmp_path), [], None, str(tmp_path), "X"
    rnd = random.Random(1)
    words = ["".join(rnd.choice("01") for _ in range(design6.word_bits("v1"))) for _ in range(100)]
    config = design6.config_bits("v1", design6.random_net("v1", 3))
    entry = {"data": bytes(range(200)), "variant": "v1", "sha256": "0" * 64}
    recs = b.trials("stream", entry, words, header="", each=[{"number": i} for i in range(100)], config=config)
    streams = b.pt.streams[1:]  # the first upload is the full bitstream with an idle stream
    assert len(streams) > xres.BATCH  # more than one batch, or the test shows nothing
    assert all(s[:7] == "0011001" and s[7 : 7 + len(config)] == config for s in streams)
    assert [r["number"] for r in recs] == list(range(100)) and [r["word"] for r in recs] == words
