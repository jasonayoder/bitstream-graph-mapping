"""Hand-built reference circuits (controls): genomes that solve a task on a given mode, if known."""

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
        if mode.name != "twoin" or mode.in_node != (0, 0) or not mode.clamp_input:
            raise NotImplementedError("reference: twoin with the clamped input at (0, 0)")
        self.m = mode
        zero = mode.code("0") if "0" in mode.codes else 0
        self.nodes = {(u, v): {"A": zero, "B": zero, "f": 0, "reg": 0} for u in range(mode.W) for v in range(mode.H)}

    def set(self, p, a, b, f, reg=0):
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
    """m = 2 (needs the own input): y' = majority(x(t), x(t-1), y). With b = register of x and the state register
    z = y XOR b: z' = NOT z AND (x XOR b), y = z XOR b. Nodes: b (1,0), x copy (0,1), d = x XOR b (1,1),
    z (2,1) with its own input, y = z XOR b (2,0), buffers to the far corner."""
    if m != 2:
        raise NotImplementedError("debounce reference: m = 2 only")
    if "own" not in mode.codes:
        raise NotImplementedError("debounce reference needs the own input (news_own_zero)")
    fb = _Fabric(mode)
    fb.set((1, 0), "W", "W", 0b1010, reg=1)  # b = x(t) after edge t
    fb.set((0, 1), "S", "S", 0b1010)  # copy of x
    fb.set((1, 1), "S", "W", 0b0110)  # d = b XOR x
    fb.set((2, 1), "W", "own", 0b0010, reg=1)  # z' = d AND NOT z
    fb.set((2, 0), "N", "W", 0b0110)  # y = z XOR b
    fb.to_far_corner((2, 0))
    return fb.genome()


REFERENCES = {"delay-line": delay_line, "seq-detect": seq_detect, "pulse-counter": pulse_counter, "debounce": debounce}


def reference(task, mode) -> list[int] | None:
    fn = REFERENCES.get(task.name)
    if fn is None:
        return None
    try:
        return fn(mode, **task.params())
    except (NotImplementedError, ValueError):
        return None
