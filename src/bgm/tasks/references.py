"""Hand-built reference circuits: genomes known to solve a task in a mode (controls).

A reference shows that a task *can* be solved in a given layout — if evolution fails, the reason is the search, not
the representation — and with ``seed_references: true`` it can start a population. Each builder writes a simple,
understandable circuit (buffer chains, shift registers, an AND accumulator, a ripple counter ...) node by node; the
tests check that every reference solves its task in the model, and hardware stage H7 (reference circuits on a board,
tests/hw) checks them on boards."""

from __future__ import annotations


def far_corner_gene(mode) -> list[int] | None:
    """Pin gene selecting node (W-1, H-1): Gray(15) = 1000 for both fields."""
    return [1, 0, 0, 0, 1, 0, 0, 0] if getattr(mode, "output", "fixed") == "pin_gene" else None


def delay_line(mode, d: int = 8) -> list[int]:
    """Path along row 0 and the last column from the input node (0, 0); the first d + 1 nodes after the input are
    registered (output = x(t - d) with sampling after the edge)."""
    if mode.name not in ("twoin", "onein", "zigzag", "alt4") or mode.in_node != (0, 0):
        raise NotImplementedError("delay-line reference: grid modes with the input at (0, 0)")
    path = [(u, 0) for u in range(mode.W)] + [(mode.W - 1, v) for v in range(1, mode.H)]
    if len(path) - 1 < d + 1:
        raise ValueError("grid too small for this delay")
    return mode.path_genome(path, regs=range(1, d + 2), pin_gene=far_corner_gene(mode))


class _Fabric:
    """Node editor for ``twoin`` genomes: unset nodes are constant 0; directions by name."""

    def __init__(self, mode):
        """Start with every node of the grid set to constant 0 (needs ``twoin`` with the clamped input at (0, 0))."""
        if mode.name != "twoin" or mode.in_node != (0, 0) or not mode.clamp_input:
            raise NotImplementedError("reference: twoin with the clamped input at (0, 0)")
        self.m = mode
        zero = mode.code("0") if "0" in mode.codes else 0
        self.nodes = {(u, v): {"A": zero, "B": zero, "f": 0, "reg": 0} for u in range(mode.W) for v in range(mode.H)}

    def set(self, p, a, b, f, reg=0):
        """Set node ``p``: inputs ``a`` and ``b`` by name (N, S, E, W, own, 0), truth table ``f``, register flag."""
        if not (0 <= p[0] < self.m.W and 0 <= p[1] < self.m.H):
            raise ValueError("reference does not fit the grid")
        self.nodes[p] = {"A": self.m.code(a), "B": self.m.code(b), "f": f, "reg": reg}

    def route(self, start, path):
        """Buffer chain: each node of ``path`` copies the previous one (``start`` first)."""
        inv = {(0, 1): "N", (0, -1): "S", (1, 0): "E", (-1, 0): "W"}
        prev = start
        for p in path:
            d = inv[(prev[0] - p[0], prev[1] - p[1])]
            self.set(p, d, d, 0b1010)
            prev = p

    def to_far_corner(self, start):
        """From ``start`` east along its row to the last column, then north to the far corner."""
        W, H = self.m.W, self.m.H
        path = [(u, start[1]) for u in range(start[0] + 1, W)] + [(W - 1, v) for v in range(start[1] + 1, H)]
        if start[0] == W - 1:
            path = [(W - 1, v) for v in range(start[1] + 1, H)]
        self.route(start, path)

    def genome(self):
        """The genome of the edited grid (with the output-pin gene pointing at the far corner)."""
        return self.m.encode_nodes(self.nodes, far_corner_gene(self.m))


def seq_detect(mode, pattern: str = "101") -> list[int]:
    """Shift register on row 0 ((k, 0) holds x(t - k + 1) after edge t, k = 1..L) and an AND accumulator on row 1:
    (1, 1) = [x(t) == P[L-1]], (k, 1) = (k-1, 1) AND [x(t-k+1) == P[L-k]]; then buffers to the far corner."""
    P = [int(c) for c in str(pattern)]
    L = len(P)
    fb = _Fabric(mode)
    for k in range(1, L + 1):
        fb.set((k, 0), "W", "W", 0b1010, reg=1)  # register chain from the input node (0, 0)
    # (1, 1): reads S = x(t), polarity of the newest bit P[L-1]
    fb.set((1, 1), "S", "S", 0b1010 if P[L - 1] else 0b0101)
    for k in range(2, L + 1):
        want = P[L - k]
        # f index = a + 2 b with A = W (accumulator), B = S (tap x(t-k+1)): output 1 iff a == 1 and b == want
        fb.set((k, 1), "W", "S", 0b1000 if want else 0b0010)
    fb.to_far_corner((L, 1))
    return fb.genome()


def pulse_counter(mode, k: int = 2, scoring: str = "auto", reset: str = "stream") -> list[int]:
    """Synchronous counter (needs the own input, ``inputs=news_own_zero``): stage j = Q_j at (j+1, j), Q_j' = Q_j XOR
    c_j (c_0 = x); carry c_{j+1} = c_j AND Q_j at (j+1, j+1), with c_j brought up by a buffer at (j, j+1); Q_k to the
    far corner."""
    if "own" not in mode.codes:
        raise NotImplementedError("pulse-counter reference needs the own input (news_own_zero)")
    fb = _Fabric(mode)
    fb.set((1, 0), "W", "own", 0b0110, reg=1)  # Q0 = parity of x
    for j in range(k):
        fb.set((j, j + 1), "S", "S", 0b1010)  # buffer: carry c_j (x for j = 0) moved up one row
        fb.set((j + 1, j + 1), "S", "W", 0b1000)  # c_{j+1} = Q_j AND c_j
        fb.set((j + 2, j + 1), "W", "own", 0b0110, reg=1)  # Q_{j+1}
    fb.to_far_corner((k + 1, k))
    return fb.genome()


def debounce(mode, m: int = 2) -> list[int]:
    """Debouncer references (output = y, invariant y = z XOR x(t) after edge t).

    m = 2 (own input): y' = maj(x, x1, y) with z' = NOT z AND (x XOR x1), y = z XOR x1-register.
    m = 3 (any input set): d1 = x XOR x1, d2 = x1 XOR x2, z' = (d1 OR d2) AND (z XOR d1), y = z XOR x."""
    fb = _Fabric(mode)
    if m == 2:
        if "own" not in mode.codes:
            raise NotImplementedError("debounce m = 2 reference needs the own input (news_own_zero)")
        fb.set((1, 0), "W", "W", 0b1010, reg=1)  # b = x(t) after edge t
        fb.set((0, 1), "S", "S", 0b1010)  # copy of x
        fb.set((1, 1), "S", "W", 0b0110)  # d = b XOR x
        fb.set((2, 1), "W", "own", 0b0010, reg=1)  # z' = d AND NOT z
        fb.set((2, 0), "N", "W", 0b0110)  # y = z XOR b
        fb.to_far_corner((2, 0))
        return fb.genome()
    if m != 3:
        raise NotImplementedError("debounce reference: m = 2 or 3")
    BUF, XOR, OR, AND = 0b1010, 0b0110, 0b1110, 0b1000
    fb.set((1, 0), "W", "W", BUF, reg=1)  # x1 (pre-edge x(t-1))
    fb.set((2, 0), "W", "W", BUF)  # x1 copy
    fb.set((3, 0), "W", "W", BUF, reg=1)  # x2 (pre-edge x(t-2))
    fb.set((2, 1), "S", "S", BUF)  # x1 copy up
    fb.set((0, 1), "S", "S", BUF)  # x copy
    fb.set((1, 1), "S", "W", XOR)  # d1 = x1 XOR x
    fb.set((3, 1), "S", "W", XOR)  # d2 = x2 XOR x1
    fb.set((1, 2), "S", "S", BUF)  # d1 up
    fb.set((3, 2), "S", "S", BUF)  # d2 up
    fb.set((2, 2), "W", "E", OR)  # o = d1 OR d2
    fb.set((1, 3), "S", "E", XOR)  # w = d1 XOR z
    fb.set((2, 3), "W", "S", AND, reg=1)  # z' = w AND o
    for v in (2, 3, 4):
        fb.set((0, v), "S", "S", BUF)  # x up the first column
    fb.set((2, 4), "S", "S", BUF)  # z up
    fb.set((1, 4), "W", "E", XOR)  # y = x XOR z
    W, H = mode.W, mode.H
    fb.route((1, 4), [(1, v) for v in range(5, H)] + [(u, H - 1) for u in range(2, W)])
    return fb.genome()


def tone_discrim(mode, target: int = 8) -> list[int]:
    """Period detector for target T (D = T/2 <= 5): c = x(t) XOR x(t-D) is always 1 for period T, always 0 for periods
    dividing D, and 1 only in runs of D for longer periods; output = AND of c over the last D + 1 cycles.
    Register chain R1..R(D+1) on row 0 (R1 = x(t) after edge t), copies of R1 on row 1, c at (D+1, 1), copies of c on
    row 2, AND accumulator Q1..QD on row 3 (Qk = c(t-1) & ... & c(t-k)), y = c AND QD at (D+2, 3)."""
    D = int(target) // 2
    if D < 1 or D > 5 or 2 * D != int(target) or mode.W < D + 3 or mode.H < 4:
        raise NotImplementedError("tone-discrim reference: target period 2, 4 or 8 (16 does not fit 8x8)")
    BUF, XOR, AND = 0b1010, 0b0110, 0b1000
    fb = _Fabric(mode)
    for u in range(1, D + 2):
        fb.set((u, 0), "W", "W", BUF, reg=1)  # R_u = x(t - u + 1) after edge t
    fb.set((1, 1), "S", "S", BUF)  # copy of R1
    for u in range(2, D + 1):
        fb.set((u, 1), "W", "W", BUF)
    fb.set((D + 1, 1), "S", "W", XOR)  # c = R(D+1) XOR R1
    fb.set((D + 1, 2), "S", "S", BUF)  # copies of c
    for u in range(D, 1, -1):
        fb.set((u, 2), "E", "E", BUF)
    fb.set((D + 2, 2), "W", "W", BUF)
    fb.set((2, 3), "S", "S", BUF, reg=1)  # Q1 = c(t-1)
    for u in range(3, D + 2):
        fb.set((u, 3), "S", "W", AND, reg=1)  # Q_k = c(t-1) & Q_(k-1) delayed
    fb.set((D + 2, 3), "S", "W", AND)  # y = c AND QD
    fb.to_far_corner((D + 2, 3))
    return fb.genome()


REFERENCES = {
    "tone-discrim": tone_discrim,
    "delay-line": delay_line,
    "seq-detect": seq_detect,
    "pulse-counter": pulse_counter,
    "debounce": debounce,
}


def reference(task, mode) -> list[int] | None:
    """The reference genome for this task and mode, or None if there is none (or it does not fit the mode's options)."""
    fn = REFERENCES.get(task.name)
    if fn is None:
        return None
    try:
        return fn(mode, **task.params())
    except (NotImplementedError, ValueError):
        return None
