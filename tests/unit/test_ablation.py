"""Ablation: knockout construction, classification, statistics."""

import numpy as np

from bgm.analysis.ablation import analyze, bh, classify, knockouts, perm_test
from bgm.modes import get_mode


def ring_genome(m):
    """2-node ring oscillator at (6,0)/(7,0) + a dead reader (5,0); output (6,0)."""
    z = m.code("0")
    nodes = {(u, v): {"A": z, "B": z, "f": 0, "reg": 0} for u in range(8) for v in range(8)}
    nodes[(6, 0)] = {"A": m.code("E"), "B": m.code("N"), "f": 0b1010, "reg": 0}  # = A; B wired (to (6,1)) but ignored
    nodes[(7, 0)] = {"A": m.code("W"), "B": z, "f": 0b0101, "reg": 0}  # NOT A
    nodes[(5, 0)] = {"A": m.code("E"), "B": z, "f": 0b1010, "reg": 0}  # reads the core, feeds nothing
    gene = [0, 0, 0, 0, 1, 0, 0, 1]  # row Gray 0000 -> 0; col Gray 1001 = 14 -> 7 ... adjusted below
    for code in range(256):
        g = [(code >> (7 - i)) & 1 for i in range(8)]
        if m.pin_node(g) == (6, 0):
            gene = g
            break
    return m.encode_nodes(nodes, gene)


def test_classify_and_knockouts():
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    g = ring_genome(m)
    cls, out = classify(m, g)
    assert out == (6, 0) and cls[(6, 0)] == cls[(7, 0)] == "core"
    assert cls[(6, 1)] == "dead" and cls[(5, 0)] == "unconnected" and cls[(0, 0)] == "unconnected"
    cone = knockouts(m, g, scope="cone")
    ids = {it["id"] for it in cone}
    # const-0 knockout of an already constant-0 node changes nothing and is dropped; const-1 stays
    assert "node_6_1_c0" not in ids and "node_6_1_c1" in ids
    assert {"node_6_0_c0", "node_6_0_c1", "node_7_0_c0", "conn_6_0_A", "conn_6_0_B", "conn_7_0_A"} <= ids
    assert "conn_7_0_B" not in ids  # already the constant 0
    assert all(it["cls"] != "unconnected" for it in cone)
    full = knockouts(m, g, scope="all", levels=(1,), what=("nodes",))
    assert len(full) == 64 and all(len(it["genome"]) == m.genome_length for it in full)
    # every knockout differs from the original in the knocked-out node only
    n0, _ = m.decode_nodes(g)
    for it in cone:
        n1, _ = m.decode_nodes(it["genome"])
        assert [k for k in n0 if n0[k] != n1[k]] == [tuple(it["node"])]


def test_statistics():
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, 1, 10), rng.normal(0, 1, 20)
    assert perm_test(a, b) > 0.01
    assert perm_test(a + 5, b) < 0.001
    q = bh([0.001, 0.02, 0.5, 0.9])
    assert q[0] <= q[1] <= q[2] <= q[3] and abs(q[0] - 0.004) < 1e-9


def test_analyze_detects_effect_and_ignores_sham():
    rng = np.random.default_rng(2)
    rows, seq = [], 0

    def block(item, kind, mean, n=10, bidx=0):
        nonlocal seq
        for _ in range(n):
            v = float(rng.normal(mean, 5))
            rows.append(
                {
                    "seq": seq,
                    "item": item,
                    "block": kind,
                    "bidx": bidx,
                    "var10k": v,
                    "var250k": v,
                    "adc1_mv": 1700.0,
                    "edges_per_ms": v * 10,
                    "duty": 0.5,
                }
            )
            seq += 1

    for bi in range(10):
        block("baseline", "base", 770, bidx=bi)
    for name, mean in (("node_7_0_c0", 0.5), ("sham_0", 770), ("node_0_0_c0", 770), ("node_1_1_c1", 740)):
        block(name, "ko", mean)
        block(name, "post", 770)
    res = analyze(rows)
    by = {it["item"]: it for it in res["items"]}
    assert res["baseline"]["var10k"]["n"] == 100 and abs(res["baseline"]["var10k"]["mean"] - 770) < 3
    assert by["node_7_0_c0"]["var10k"]["q"] < 0.01 and by["node_7_0_c0"]["var10k"]["rel"] < -0.99
    assert by["node_0_0_c0"]["var10k"]["q"] > 0.05
    assert by["node_1_1_c1"]["var10k"]["q"] < 0.01  # a 4 % drop with sd 5 is detected
    assert "q" not in by["sham_0"]["var10k"] and by["sham_0"]["var10k"]["p"] > 0.01


def test_group_knockout():
    from bgm.analysis.ablation import group_knockout, nodes_of_class

    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    g = ring_genome(m)
    unc = nodes_of_class(m, g, "unconnected")
    assert len(unc) == 61 and (5, 0) in unc and (6, 0) not in unc
    g1 = group_knockout(m, g, unc, 1)
    n0, o0 = m.decode_nodes(g)
    n1, o1 = m.decode_nodes(g1)
    assert o0 == o1 and all(n1[k]["f"] == 0b1111 for k in unc)
    assert all(n0[k] == n1[k] for k in n0 if k not in unc)  # core and dead nodes untouched
    cls0, cls1 = classify(m, g)[0], classify(m, g1)[0]
    assert [k for k in cls0 if cls0[k] == "core"] == [k for k in cls1 if cls1[k] == "core"]


def test_thompson_adapter_and_generic_classify():
    import random

    from bgm.analysis.ablation import Adapter

    m = get_mode("thompson")
    g = m.wire_genome()
    ad = Adapter(m, clocked=False)
    cls, out = classify(m, g)
    assert out == m.out_cell and cls[m.in_cell] == "core" and cls[m.out_cell] == "core"
    assert cls[(7, 9)] == "core" and cls[(0, 0)] == "unconnected"  # the wire runs along the top row
    cone = ad.individual(g, "cone", (0, 1), ("nodes", "functions"))
    assert cone and all(it["cls"] != "unconnected" for it in cone)
    assert {it["kind"] for it in cone} <= {"node", "function"} and all(
        len(it["genome"]) == m.genome_length for it in cone
    )
    # a cell knockout changes exactly that cell
    c0 = m.decode_cells(g)
    for it in cone[:6]:
        c1 = m.decode_cells(it["genome"])
        assert [k for k in c0 if c0[k] != c1[k]] == [tuple(it["node"])]
    unc = ad.units(g, "unconnected")
    gk = ad.group(g, unc, 1)
    c1 = m.decode_cells(gk)
    assert all(c1[k]["y2"] == 3 and c1[k]["y3"] == 3 for k in unc) and all(c0[k] == c1[k] for k in c0 if k not in unc)
    assert ad.tile((0, 0)) == m.tile(0, 0)
    rnd = random.Random(1)
    assert set(classify(m, m.random_genome(rnd))[0].values()) <= {"core", "dead", "unconnected"}


def test_twoin_without_zero_code_and_same_source_inputs():
    m = get_mode("twoin", preset="fabric8")  # plain N/E/S/W inputs: no constant-0 code
    g = m.constant_genome(0)
    items = knockouts(m, g, scope="all", levels=(1,))
    assert items and all(it["kind"] == "node" for it in items)  # no connection knockouts possible
    # XOR of the same source twice is constant: the source is not core
    m2 = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    z = m2.code("0")
    nodes = {(u, v): {"A": z, "B": z, "f": 0, "reg": 0} for u in range(8) for v in range(8)}
    nodes[(7, 7)] = {"A": m2.code("W"), "B": m2.code("W"), "f": 0b0110, "reg": 0}
    cls, out = classify(m2, m2.encode_nodes(nodes, [1, 0, 0, 0, 1, 0, 0, 0]))
    assert out == (7, 7) and cls[(7, 7)] == "core" and cls[(6, 7)] == "dead"


def test_measurer_selection_and_analyze_generic_metrics():
    from bgm.analysis.ablation import StreamMeasurer, ToneMeasurer, VarmaxMeasurer, get_measurer
    from bgm.tasks import get_task

    m = get_mode("twoin", preset="fabric8")
    for task, cls_ in (("varmax", VarmaxMeasurer), ("tone-analog", ToneMeasurer), ("delay-line", StreamMeasurer)):
        assert isinstance(get_measurer(None, m, get_task(task), "S", "/tmp"), cls_)
    rows = []
    for item, block, score, mm in (
        ("baseline", "base", 1.0, 0.0),
        ("node_1_1_c0", "ko", 0.5, 0.4),
        ("node_1_1_c0", "post", 1.0, 0.0),
    ):
        rows += [
            {"seq": len(rows) + i, "item": item, "block": block, "bidx": 0, "score": score, "mismatch": mm}
            for i in range(10)
        ]
    res = analyze(rows)
    it = res["items"][0]
    assert res["metrics"] == ["score", "mismatch"] and it["score"]["rel"] == -0.5
    assert it["mismatch"]["rel"] == 0.4 and it["mismatch"]["p"] < 0.001  # absolute, the reference is 0
