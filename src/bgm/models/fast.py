"""The fast cycle model: the same results as ``models/step.py``, about an order of magnitude faster.

Each phenotype is compiled into a small straight-line Python function (one local variable per node, no lookups),
and only the output's *cone* is simulated — nodes that cannot influence the output are skipped. Combinational
nodes are evaluated in topological order when the cone has no combinational loop (one pass settles, as the
hardware does); with loops, Gauss-Seidel sweeps in phenotype order up to ``settle_iters`` (as
:func:`bgm.models.step.simulate`). Results equal ``simulate`` (tested); it gives no per-node traces (use
``simulate`` for those). Why: evaluating thousands of genomes per generation in simulation is what makes algorithm
development possible without boards."""

from __future__ import annotations

from bgm.models.step import comb_order
from bgm.phenotype.model import Phenotype


def _expr(node, name_of):
    """Python source text for one node's output: shift its truth table right by the index formed from its input
    values, keep the lowest bit."""
    terms = []
    for j, s in enumerate(node.inputs):
        if s[0] == "node":
            v = name_of[s[1]]
        elif s[0] == "input":
            v = "x"
        else:
            v = str(int(s[1]))
        terms.append(v if j == 0 else f"({v} << {j})")
    idx = " | ".join(terms) if terms else "0"
    return f"(({node.func} >> ({idx})) & 1)"


def compile_fast(ph: Phenotype, settle_iters: int = 20):
    """-> function(bits) -> (list of sampled 'out' bits, converged)."""
    if list(ph.inputs) != ["in"] or list(ph.outputs) != ["out"]:
        raise NotImplementedError("fast model: one input 'in', one output 'out'")
    cone = ph.reachable_from_outputs()
    keys = [k for k in ph.nodes if k in cone]
    name_of = {k: f"v{i}" for i, k in enumerate(keys)}
    sub = Phenotype({k: ph.nodes[k] for k in keys}, ph.outputs, ph.inputs)
    order, acyclic = comb_order(sub)
    regs = [k for k in keys if ph.nodes[k].reg]
    out = ph.outputs["out"]
    out_expr = name_of[out[1]] if out[0] == "node" else ("x" if out[0] == "input" else str(int(out[1])))
    L = ["def _run(X):"]
    L += [f"    {name_of[k]} = 0" for k in keys]
    L += ["    outs = []", "    ap = outs.append", "    conv = True", "    for x in X:"]

    def settle(ind):
        """Source lines that settle the combinational nodes (one pass if loop-free, else a bounded sweep loop that
        records non-convergence)."""
        if not order:
            return [ind + "pass"]
        if acyclic:
            return [f"{ind}{name_of[k]} = {_expr(ph.nodes[k], name_of)}" for k in order]
        s = [f"{ind}for _ in range({settle_iters}):", f"{ind}    ch = False"]
        for k in order:
            s += [
                f"{ind}    t = {_expr(ph.nodes[k], name_of)}",
                f"{ind}    if t != {name_of[k]}:",
                f"{ind}        {name_of[k]} = t",
                f"{ind}        ch = True",
            ]
        s += [f"{ind}    if not ch:", f"{ind}        break", f"{ind}else:", f"{ind}    conv = False"]
        return s

    L += settle("        ")
    if regs:
        L += [f"        n{i} = {_expr(ph.nodes[k], name_of)}" for i, k in enumerate(regs)]
        L += [f"        {name_of[k]} = n{i}" for i, k in enumerate(regs)]
        L += settle("        ")
    L += [f"        ap({out_expr})", "    return outs, conv"]
    ns: dict = {}
    exec(compile("\n".join(L), "<bgm.fast>", "exec"), ns)
    return ns["_run"]


def simulate_fast(ph: Phenotype, bits, settle_iters: int = 20):
    """Compile the phenotype and run it on ``bits`` (one input bit per cycle); returns (sampled output bits,
    converged)."""
    return compile_fast(ph, settle_iters)(bits)
