"""Phenotype layer and cycle models (no IceStorm needed)."""

import random

import pytest

from bgm.models.fast import simulate_fast
from bgm.models.step import comb_order, simulate
from bgm.modes import get_mode
from bgm.phenotype.model import Node, Phenotype

BUF, XOR = 0b10, 0b0110


def chain(n, regs):
    """input -> n buffers (registered where i in regs) -> out."""
    nodes, prev = {}, ("input", "in")
    for i in range(n):
        nodes[i] = Node((prev,), BUF, reg=i in regs)
        prev = ("node", i)
    return Phenotype(nodes, {"out": prev})


@pytest.mark.parametrize("d", [0, 1, 3, 8])
def test_delay_needs_d_plus_one_registers(d):
    """Sampling after the edge: x(t - d) at the output needs d + 1 register stages."""
    ph = chain(d + 3, regs=set(range(d + 1)))
    rnd = random.Random(d)
    x = [rnd.randint(0, 1) for _ in range(200)]
    for out in (simulate(ph, x).outputs["out"], simulate_fast(ph, x)[0]):
        assert all(out[t] == x[t - d] for t in range(d, 200))


def test_before_edge_sampling():
    ph = chain(2, regs={0})
    x = [1, 0, 1, 1, 0, 0, 1]
    out = simulate(ph, x, sample="before_edge").outputs["out"]
    assert out == [0] + x[:-1]


def test_comb_loop_detection_and_order():
    # ring oscillator of one inverter (own input): combinational loop, never converges
    osc = Phenotype({0: Node((("node", 0),), 0b01)}, {"out": ("node", 0)})
    assert osc.combinational_loops()
    r = simulate(osc, [0] * 5, settle_iters=7)
    assert not r.converged and not simulate_fast(osc, [0] * 5, 7)[1]
    # registered toggle flip-flop: no combinational loop, period 2
    tff = Phenotype({0: Node((("node", 0),), 0b01, reg=True)}, {"out": ("node", 0)})
    assert not tff.combinational_loops()
    assert simulate(tff, [0] * 6).outputs["out"] == [1, 0, 1, 0, 1, 0]
    # reverse-ordered chain: topological order settles in one pass whatever the phenotype order
    nodes = {i: Node((("node", i + 1),) if i < 9 else (("input", "in"),), BUF) for i in range(10)}
    ph = Phenotype(nodes, {"out": ("node", 0)})
    order, acyclic = comb_order(ph)
    assert acyclic and order[0] == 9
    assert simulate(ph, [1, 0, 1], settle_iters=2).outputs["out"] == [1, 0, 1]


def test_structure_queries():
    nodes = {
        "a": Node((("input", "in"), ("node", "b")), XOR),
        "b": Node((("const", 0),), BUF),
        "c": Node((("node", "a"),), BUF),
    }
    ph = Phenotype(nodes, {"out": ("node", "a")})
    assert ph.reachable_from_outputs() == {"a", "b"}
    assert ph.depends_on_input()
    assert not Phenotype({"b": nodes["b"]}, {"out": ("node", "b")}).depends_on_input()


def test_fast_equals_step_on_random_fabric_genomes():
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    rnd = random.Random(4)
    x = [rnd.randint(0, 1) for _ in range(300)]
    nonconv = 0
    for _ in range(25):
        ph = m.decode(m.random_genome(rnd))
        a = simulate(ph, x, settle_iters=100)
        o, c = simulate_fast(ph, x, settle_iters=100)
        # same relative sweep order inside the output's cone: equal outputs even when loops oscillate
        assert o == a.outputs["out"]
        assert c or not a.converged  # fast = cone only: may converge where the whole fabric does not
        nonconv += not c
    assert nonconv > 0  # the case is exercised


def test_twoin_codec_and_semantics():
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    rnd = random.Random(1)
    g = m.random_genome(rnd)
    nodes, out = m.decode_nodes(g)
    assert m.encode_nodes(nodes, g[-8:])[:-8] != [] and len(g) == m.genome_length == 64 * 11 + 8
    # round trip on a non-clamped layout
    m2 = get_mode("twoin", cols=list(range(7, 12)), rows=list(range(10, 14)), inputs="news_own_zero", output="pin_gene")
    g2 = m2.random_genome(rnd)
    n2, _ = m2.decode_nodes(g2)
    assert m2.encode_nodes(n2, g2[-8:]) == g2
    # clamped input node is a buffer of the input
    ph = m.decode(g)
    assert ph.nodes[(0, 0)].inputs[0] == ("input", "in") and ph.nodes[(0, 0)].func == 0b1010
    # own and zero codes
    nodes = {k: {"A": m.code("own"), "B": m.code("0"), "f": 0b0110, "reg": 0} for k in nodes}
    ph = m.decode(m.encode_nodes(nodes))
    assert ph.nodes[(3, 3)].inputs == (("node", (3, 3)), ("const", 0))


def test_pin_gene_mapping():
    m = get_mode("twoin", preset="fabric8", output="pin_gene")
    assert m.pin_node([1, 0, 0, 0, 1, 0, 0, 0]) == (7, 7)  # Gray 1000 = 15 -> floor(15 * 8 / 16) = 7
    assert m.pin_node([0, 0, 0, 1, 0, 0, 1, 1]) == (1, 0)  # row Gray 0001 = 1 -> 0; col Gray 0011 = 2 -> 1
    assert m.pin_node([0] * 8) == (1, 0)  # lands on the input node (0, 0): next node in row-major order
    assert len(m.output_candidates()) == 63  # every node except the input node


@pytest.mark.parametrize("name", ["onein", "zigzag", "alt4"])
def test_lutgrid_codecs(name):
    from bgm.modes import get_mode

    m = get_mode(name, clamp_input=False, output="pin_gene")
    rnd = random.Random(2)
    g = m.random_genome(rnd)
    nodes, _ = m.decode_nodes(g)
    assert m.encode_nodes(nodes, g[-8:]) == g
    ph = m.decode(g)
    assert len(ph.nodes) == 64 and all(len(n.inputs) == (1 if name == "onein" else 4) for n in ph.nodes.values())
    # dead ends read the edge constant; corner (0, 0) of a 4-input grid: S and W missing, input on the S face
    if name != "onein":
        ins = ph.nodes[(0, 0)].inputs
        assert ins[2] == ("input", "in") and ins[3] == ("const", 0)


def test_zigzag_geometry():
    from bgm.modes import get_mode

    m = get_mode("zigzag")
    # N step cycles top / tnl / tnr: dx of the north neighbour by row type
    dx = [m.tile(3, v + 1)[0] - m.tile(3, v)[0] for v in range(6)]
    assert dx == [0, -1, 1, 0, -1, 1]
    with pytest.raises(ValueError):
        get_mode("zigzag", x0=7)  # row type 2 would step into the RAM column


def test_thompson_decode_semantics():
    from bgm.modes import get_mode

    m = get_mode("thompson")
    ph = m.decode(m.wire_genome())
    rnd = random.Random(0)
    x = [rnd.randint(0, 1) for _ in range(50)]
    out = simulate(ph, x, sample="before_edge").outputs["out"]
    # wire: input cell (u=6) E-out, cells 7 and 8 E-out, output cell (u=9) N-out: 4 inverting multiplexers
    assert out == x
    ph_inv = m.decode(m.wire_genome(invert_func=True))
    assert simulate(ph_inv, x, sample="before_edge").outputs["out"] == [1 - b for b in x]
