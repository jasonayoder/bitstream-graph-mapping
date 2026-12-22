"""Memory images for the hardware core: the 'compiler' step that turns a network into block RAM contents.

The core (rtl/core/ctrnn_core.v) has no network-specific logic. Everything about one network is in four 256-word
memories, laid out here exactly as the core reads them:

    P parameters : weight from j to i at i*N + j;  bias of i at N*N + i;  rate word of i at N*N + N + i
    S state      : y_i low word at i, high word at 16 + i;  initial outputs at 32 + i
    T, D sigmoid : table of (sigma - 1/2) and the differences between neighbouring entries
"""

from __future__ import annotations

from ctrnn_fp.fixed import FixedCTRNN

MAX_N = 14  # N*N + 2N parameter words must fit 256, and the state layout allows 16


def images(m: FixedCTRNN) -> dict[str, list[int]]:
    """The four memories as lists of 256 unsigned 16-bit words, for a model in its initial state."""
    n, f = m.n, m.f
    if n > MAX_N:
        raise ValueError(f"this core holds at most {MAX_N} neurons")
    if (f.fw, f.fb, f.fo, f.fy, f.ybits, f.acc_bits, f.range_bits, f.ft, f.fi, f.interp, f.diff_bits) != (
        11, 11, 12, 20, 32, 32, 4, 16, 8, True, 0,
    ) or not f.round_dy or f.tab_bits not in (8, 9, 10):  # fmt: skip
        raise ValueError("the core implements the default formats only (table of 256, 512 or 1,024 entries)")
    if not 16 <= m.q.ks <= 31:
        raise ValueError("rate scale outside 16..31: dt/tau is too large or too small for the core")
    if any(m.q.inp):
        raise ValueError("external inputs are not in the core yet")
    p, s = [0] * 256, [0] * 256
    for i in range(n):
        for j in range(n):
            p[i * n + j] = m.q.w[j][i] & 0xFFFF
        p[n * n + i] = m.q.theta[i] & 0xFFFF
        p[n * n + n + i] = m.q.k[i]
        s[i] = m.y[i] & 0xFFFF
        s[16 + i] = (m.y[i] >> 16) & 0xFFFF
        s[32 + i] = m.o[i]
    return {"p": p, "s": s, "t": list(m.sig.tab), "d": list(m.sig.dtab)}


def expected(m: FixedCTRNN, steps: int, dec: int = 0) -> list[tuple[int, int]]:
    """(state as unsigned 32 bits, output) of every neuron, in the order the core emits them, for `steps` model
    steps. With read-out interval exponent `dec` only steps 1, 1 + 2^dec, 1 + 2*2^dec, ... are included."""
    out = []
    for k in range(steps):
        m.step()
        if k % (1 << dec) == 0:
            out += [(m.y[i] & 0xFFFFFFFF, m.o[i]) for i in range(m.n)]
    return out


def frame(op: int, addr: int, data: int) -> str:
    """One loader frame as a string of input bits: a 1, then op (2), address (8), data (16), each LSB first."""
    v = op | addr << 2 | data << 10
    return "1" + "".join(str(v >> k & 1) for k in range(26))


def load_stream(m: FixedCTRNN, dec: int = 0) -> str:
    """Input bits that load a network into a running core: halt, wait, parameters, state, configure and run.
    `dec` is the read-out interval exponent (0 = every step)."""
    img, n = images(m), m.n
    cfg = n | (m.q.ks - 16) << 4 | dec << 8
    bits = frame(2, 0, cfg) + "0" * 128
    for a in range(n * n + 2 * n):
        bits += frame(0, a, img["p"][a])
    for a in [*range(n), *range(16, 16 + n), *range(32, 32 + n)]:
        bits += frame(1, a, img["s"][a])
    return bits + frame(2, 0, cfg | 0x8000)
