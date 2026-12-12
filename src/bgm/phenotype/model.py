"""Common phenotype: what a genome means, independent of how it is laid out on the chip.

A phenotype is a set of nodes. Each node computes a truth table over its logical inputs (input i is bit i of the
table index) and is optionally registered on the global clock. Sources of node inputs:

- ``("node", key)``: another node's output (or the node itself: a feedback/own input),
- ``("input", name)``: an external input pin (e.g. ``"in"`` = FPGA pin 26),
- ``("const", 0 | 1)``: a constant (dead-end edge, the "0" input option).

The models (simulation), descriptors, reports and the hardware verifier all work on this structure; modes only
decode genomes into it and compile it into bitstreams.
"""

from __future__ import annotations

from dataclasses import dataclass, field

Source = tuple  # ("node", key) | ("input", name) | ("const", value)
ZERO: Source = ("const", 0)
ONE: Source = ("const", 1)


@dataclass
class Node:
    """One logic node: its input sources, its truth table ``func`` (bit ``k`` is the output for input pattern ``k``,
    input i being bit i of ``k``), whether its output is registered (passes through a flip-flop on the clock),
    and, if known, where it sits on the chip (tile and logic cell)."""

    inputs: tuple  # tuple[Source, ...]
    func: int  # truth table over len(inputs) inputs
    reg: bool = False
    tile: tuple[int, int] | None = None  # physical placement (x, y), if known
    lc: int | None = None

    def value(self, bits) -> int:
        """The node's combinational output for the given input bits (looks up the truth table)."""
        k = 0
        for i, b in enumerate(bits):
            k |= (b & 1) << i
        return (self.func >> k) & 1


@dataclass
class Phenotype:
    """A whole circuit: its nodes (in the order the simulator sweeps them), which source drives each output, the
    names of its external inputs, and free-form ``meta`` from the mode."""

    nodes: dict  # key -> Node, in evaluation (sweep) order
    outputs: dict  # output name -> Source
    inputs: tuple[str, ...] = ("in",)
    meta: dict = field(default_factory=dict)

    def registered(self) -> list:
        """Keys of the registered nodes."""
        return [k for k, n in self.nodes.items() if n.reg]

    def reachable_from_outputs(self) -> set:
        """Nodes the outputs depend on (through any path, registers included)."""
        seen, todo = set(), [s[1] for s in self.outputs.values() if s[0] == "node"]
        while todo:
            k = todo.pop()
            if k in seen:
                continue
            seen.add(k)
            todo += [s[1] for s in self.nodes[k].inputs if s[0] == "node"]
        return seen

    def depends_on_input(self, name: str = "in") -> bool:
        """True if some output is (structurally) connected to the input."""
        active = self.reachable_from_outputs()
        if any(s == ("input", name) for s in self.outputs.values()):
            return True
        return any(("input", name) in self.nodes[k].inputs for k in active)

    def combinational_loops(self) -> bool:
        """True if there is a cycle through unregistered nodes only."""
        comb = {k for k, n in self.nodes.items() if not n.reg}
        state: dict = {}

        def dfs(k):
            """Depth-first search from node ``k`` through unregistered nodes; True as soon as it returns to a node
            still on the current path (a loop)."""
            state[k] = 1
            for s in self.nodes[k].inputs:
                if s[0] == "node" and s[1] in comb:
                    st = state.get(s[1])
                    if st == 1 or (st is None and dfs(s[1])):
                        return True
            state[k] = 2
            return False

        return any(state.get(k) is None and dfs(k) for k in comb)
