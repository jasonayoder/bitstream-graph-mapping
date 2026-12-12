"""The reference cycle model of a phenotype: what the circuit does, clock cycle by clock cycle.

Used by the ``sim`` backend and as the prediction hardware results are checked against. Per cycle t (the fabric
contract's ``Step()``, the same order as the clocked-digital-stream firmware): the input is applied, the
combinational (unregistered) nodes **settle**, every registered node loads its next value from that same snapshot
(rising clock edge t), the nodes settle again, and the outputs are sampled (``sample="after_edge"``).
``sample="before_edge"`` reads the outputs after the first settle instead (the legacy tone model). Registers start
at the given start state (default all zero).

Without combinational loops the nodes settle in topological order: one pass gives the unique stable state, as real
logic settles. With loops, the model sweeps the nodes in phenotype order (Gauss-Seidel iteration) at most
``settle_iters`` times; a circuit that never settles (an oscillating loop) reports ``converged=False`` — its
sampled value then depends on the sweep order, as in the legacy models, and does not predict hardware."""

from __future__ import annotations

from dataclasses import dataclass

from bgm.phenotype.model import Phenotype


@dataclass
class SimResult:
    """The result of a simulation: the sampled bits per output, whether every settle converged, and (if requested)
    every node's value in every cycle."""

    outputs: dict  # output name -> list of sampled bits
    converged: bool
    trace: list | None = None  # per cycle: list of node values (phenotype order), if requested


def comb_order(ph: Phenotype) -> tuple[list, bool]:
    """Combinational nodes in evaluation order: topological if they form no loop (then one sweep settles to the
    unique fixed point), else phenotype order (Gauss-Seidel). Returns (keys, acyclic)."""
    comb = [k for k, n in ph.nodes.items() if not n.reg]
    cs = set(comb)
    deps = {k: [s[1] for s in ph.nodes[k].inputs if s[0] == "node" and s[1] in cs] for k in comb}
    order, state = [], {}

    def visit(k):
        """Depth-first visit of node ``k`` that appends it after all nodes it depends on; returns False on finding a
        loop."""
        state[k] = 1
        for d in deps[k]:
            st = state.get(d)
            if st == 1 or (st is None and not visit(d)):
                return False
        state[k] = 2
        order.append(k)
        return True

    for k in comb:
        if state.get(k) is None and not visit(k):
            return comb, False
    return order, True


class Compiled:
    """Phenotype flattened to integer arrays (fast repeated simulation)."""

    def __init__(self, ph: Phenotype):
        """Flatten the phenotype: node keys → indices, each node's sources as integer codes, truth tables, registered
        nodes, settle order, output sources."""
        self.keys = list(ph.nodes)
        idx = {k: i for i, k in enumerate(self.keys)}
        self.inputs = list(ph.inputs)
        nin = len(self.inputs)

        # source code: >= 0 node index; -1 - j: input j; const c: encoded as ("c", c) -> -1000 - c
        def enc(s):
            """Encode a source as an integer: a node index (≥ 0), an input (-1 - j) or a constant (-1000 - value)."""
            if s[0] == "node":
                return idx[s[1]]
            if s[0] == "input":
                return -1 - self.inputs.index(s[1])
            return -1000 - int(s[1])

        self.srcs = [tuple(enc(s) for s in ph.nodes[k].inputs) for k in self.keys]
        self.func = [ph.nodes[k].func for k in self.keys]
        self.reg = [i for i, k in enumerate(self.keys) if ph.nodes[k].reg]
        order, self.acyclic = comb_order(ph)
        self.comb = [idx[k] for k in order]
        self.out_names = list(ph.outputs)
        self.outs = [enc(ph.outputs[o]) for o in self.out_names]
        self.nin = nin


def _get(c, val, x):
    """The current value of an encoded source (node value, input bit or constant)."""
    if c >= 0:
        return val[c]
    if c > -1000:
        return x[-1 - c]
    return -1000 - c


def simulate(
    ph: Phenotype | Compiled,
    inputs,
    *,
    start=None,
    settle_iters: int = 400,
    sample: str = "after_edge",
    trace: bool = False,
    episodes=None,
) -> SimResult:
    """Simulate the circuit for one input value per cycle; returns the sampled outputs, convergence and trace.

    inputs: sequence of per-cycle input values (an int for a single input, else a tuple in ph.inputs order).
    start: {node key: bit} initial register state (missing = 0). episodes: optional list of episode lengths; the
    register state is reset to ``start`` at each episode boundary (if None, state carries over, as on hardware)."""
    c = ph if isinstance(ph, Compiled) else Compiled(ph)
    n = len(c.keys)
    val = [0] * n
    st0 = [0] * n
    if start:
        for k, b in start.items():
            st0[c.keys.index(k)] = b & 1
    regval = {i: st0[i] for i in c.reg}
    for i in c.reg:
        val[i] = regval[i]
    srcs, func, comb, regs = c.srcs, c.func, c.comb, c.reg
    conv = True
    outs = {o: [] for o in c.out_names}
    tr = [] if trace else None
    bounds = set()
    if episodes:
        t = 0
        for L in episodes:
            bounds.add(t)
            t += L

    def node_next(i, x):
        """Node ``i``'s combinational output for the current values and input ``x``."""
        k = 0
        for j, s in enumerate(srcs[i]):
            k |= (val[s] if s >= 0 else (x[-1 - s] if s > -1000 else -1000 - s)) << j
        return (func[i] >> k) & 1

    def settle(x):
        """Re-evaluate the combinational nodes until nothing changes (one pass if loop-free); marks the run as not
        converged if the sweep limit is reached."""
        nonlocal conv
        for _ in range(settle_iters if not c.acyclic else 2):
            ch = False
            for i in comb:
                nv = node_next(i, x)
                if nv != val[i]:
                    val[i] = nv
                    ch = True
            if not ch:
                return
        conv = False

    # one iteration per clock cycle: settle -> (sample) -> clock edge -> settle -> (sample)
    for t, xin in enumerate(inputs):
        x = (xin,) if isinstance(xin, int) else tuple(xin)
        if t in bounds and t > 0:
            for i in regs:
                val[i] = st0[i]
        settle(x)
        if sample == "before_edge":
            for o, s in zip(c.out_names, c.outs):
                outs[o].append(_get(s, val, x))
        nxt = [node_next(i, x) for i in regs]  # all registers load from the same snapshot (one clock edge)
        for i, b in zip(regs, nxt):
            val[i] = b
        settle(x)
        if sample == "after_edge":
            for o, s in zip(c.out_names, c.outs):
                outs[o].append(_get(s, val, x))
        if tr is not None:
            tr.append(list(val))
    return SimResult(outs, conv, tr)
