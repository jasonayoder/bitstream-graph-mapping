"""The BRAM loader's stream protocol (``bram_loader.v``), as bits per clock cycle (WORKLOG item 15, M3).

Why: the loader writes and reads block RAM while the design runs, one bit per clock cycle on the stream pins (in on
26, out on 27). This module turns writes and reads into the input bits of one stream and finds the read words in the
sampled output — the same encoding for the CXXRTL simulation (``build.sh sim``) and for the board
(``loader_trial.py``, firmware clocked-digital-stream: one input bit per cycle, pin 27 sampled after each edge).

Cycle layout, fixed by the simulation (``test_loader_sim`` in loader_trial.py checks it):
  write: 1, 1, block (5 bits), addr (8 bits), data (16 bits), most significant bit first   = 31 cycles
  read:  1, 0, block (5 bits), addr (8 bits), then 18 idle cycles; the word appears on dout in cycles 16..31 after the
         start bit (most significant bit first)                                                = 33 cycles
Frames may follow each other directly."""

from __future__ import annotations

WRITE_CYCLES = 31
READ_CYCLES = 33
READ_DATA_AT = 16  # cycles after a read frame's start bit at which its first data bit is sampled


def write_bits(block: int, addr: int, data: int) -> str:
    """The 31 input bits of one write of ``data`` (16 bits) to word ``addr`` of block RAM ``block``."""
    return "11" + format(block, "05b") + format(addr, "08b") + format(data & 0xFFFF, "016b")


def read_bits(block: int, addr: int) -> str:
    """The 33 input bits of one read of word ``addr`` of block RAM ``block``."""
    return "10" + format(block, "05b") + format(addr, "08b") + "0" * (READ_CYCLES - 15)


def program(ops, lead: int = 2) -> tuple[str, list[int]]:
    """Input bits for a list of operations ``("w", block, addr, data)`` / ``("r", block, addr)``, after ``lead`` idle
    cycles. Returns the bit string and, per read, the cycle of its start bit."""
    bits, reads = ["0" * lead], []
    t = lead
    for op in ops:
        if op[0] == "w":
            bits.append(write_bits(*op[1:]))
            t += WRITE_CYCLES
        else:
            reads.append(t)
            bits.append(read_bits(*op[1:]))
            t += READ_CYCLES
    bits.append("00")
    return "".join(bits), reads


def read_words(out: str, reads: list[int]) -> list[int]:
    """The words returned by the reads (``out``: one sampled output bit per cycle, as a 0/1 string)."""
    return [int(out[s + READ_DATA_AT : s + READ_DATA_AT + 16], 2) for s in reads]
