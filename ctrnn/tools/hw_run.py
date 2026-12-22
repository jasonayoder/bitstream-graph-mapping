#!/usr/bin/env python3
"""Run the CTRNN bitstream on a pico2-ice board through iCEFARM and compare every bit with the fixed-point model.

What it does: reserves ONE allowed board in the worker state `clocked-digital-stream` (the stream firmware: stepped
clock on FPGA pin 35, one input bit per cycle on pin 26, pins 27 and 18 sampled after every edge), sends the
bitstream with its input bits, decodes the serial read-out and compares it with the expected values.
Why it is stand-alone: this folder may move to its own repository, so it talks to iCEFARM with the `icefarm`
client package only (no bgm import). The header format, the USB padding rule and the result fields are those of
bgm's clocked-digital-stream backend (src/bgm/backends/icefarm.py), copied here.

Safety: the board must be in ALLOWED (boards the user released for this work); the file must pass
tools/check_bitstream.py; the reservation is always released.

    hw_run.py DIR [--load NET.ns DT Y0...] [--hz 1000000] [--cycles 16384] [--url http://localhost:8080]
        DIR = folder of tools/build_net.py + tools/build_bitstream.sh (ctrnn.bin, expected.json)
        --load: after 300 idle cycles, load this other network at run time and check its values instead
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))

import check_bitstream  # noqa: E402
from ctrnn_fp.beer import load_ns  # noqa: E402
from ctrnn_fp.fixed import FixedCTRNN  # noqa: E402
from ctrnn_fp.image import expected, load_stream  # noqa: E402

ALLOWED = {"G": "B6E59229BFBEB098"}  # user, 2026-12-22: "use only board G"
STATE = "clocked-digital-stream"
HZ = (125000, 250000, 500000, 1000000)
MAX_N = 16384
OUTS = "27,18"  # dout, sync


def encode(bits: str) -> str:
    """Input bits as the firmware's hex text: 4 bits per digit, first bit in the lowest bit of the first digit."""
    return "".join(f"{sum(int(c) << k for k, c in enumerate(bits[i : i + 4])):x}" for i in range(0, len(bits), 4))


def decode_hex(hexs: str, n: int) -> str:
    return "".join(str(int(hexs[i // 4], 16) >> (i % 4) & 1) for i in range(n))


def payload(header: str, body: bytes) -> bytes:
    """Header line + file; never a multiple of 64 bytes (a full last USB packet would stall the board's receive)."""
    data = header.encode() + body
    return header[:-1].encode() + b" \n" + body if len(data) % 64 == 0 else data


def values(dout: str, sync: str) -> list[tuple[int, int]]:
    """(state, output) pairs: 48 bits after each sync pulse, least significant first."""
    out = []
    for t, s in enumerate(sync):
        if s == "1" and t + 48 <= len(dout):
            v = sum(int(dout[t + k]) << k for k in range(48))
            out.append((v & 0xFFFFFFFF, v >> 32))
    return out


class Board:
    """One reserved board in the stream state, for any number of evaluations. Use as a context manager: the
    reservation is released on exit, also after an error."""

    def __init__(self, letter: str = "G", hz: int = 1000000, url: str = "http://localhost:8080"):
        if letter not in ALLOWED:
            raise ValueError(f"board {letter} is not released for this work (allowed: {sorted(ALLOWED)})")
        if hz not in HZ:
            raise ValueError(f"hz must be one of {HZ}")
        self.letter, self.serial, self.hz, self.url, self.client = letter, ALLOWED[letter], hz, url, None

    def __enter__(self):
        from icefarm.client.lib.BatchClient import BatchClient

        self.client = BatchClient(self.url, f"ctrnn-{os.getpid()}", logging.getLogger("ctrnn.hw"))
        try:
            got = None
            for _ in range(12):
                args = {"flush_interval_seconds": 10, "flush_at_bitstreams_remaining": 25}
                got = self.client.reserveSpecific([self.serial], STATE, args)
                if got and list(got) == [self.serial]:
                    break
                time.sleep(10)
            else:
                raise RuntimeError(f"could not reserve {self.serial}: {got!r}")
        except BaseException:
            self.client.stop()
            raise
        return self

    def __exit__(self, *exc):
        self.client.stop()

    def stream(self, bin_path: str, bits: str) -> tuple[str, str]:
        """One evaluation: load the (checked) bitstream, clock in `bits`; returns the sampled dout and sync bits."""
        from icefarm.client.lib.BatchClient import Evaluation

        data = open(bin_path, "rb").read()
        bad = check_bitstream.firmware_check(data) or check_bitstream.decode_check_cached(bin_path, data)
        if bad:
            raise RuntimeError(f"REFUSED by the safety check: {bad}")
        if not 1 <= len(bits) <= MAX_N:
            raise ValueError(f"a stream has 1..{MAX_N} cycles")
        header = f"S hz={self.hz} n={len(bits)} bits={encode(bits)} outs={OUTS}\n"

        class Ev(Evaluation):
            """One evaluation: the bitstream file for one board, sent with the header line in front."""

            def __init__(self, serials, filepath):
                super().__init__(serials)
                self.filepath = filepath

            def _toJson(self):
                return {"files": {self.id: payload(header, data)}}

        for _ in range(12):  # the board is listed once its state's firmware is flashed; also renews the 1 h lease
            if self.serial in (self.client.extend([self.serial]) or []):
                break
            time.sleep(5)
        else:
            raise RuntimeError("reservation extension failed")
        res = [r.value for r in self.client.evaluateEvaluations([Ev({self.serial}, bin_path)], result_timeout=120)]
        ok = (
            len(res) == 1 and isinstance(res[0], dict) and res[0].get("status") == "ok" and res[0].get("n") == len(bits)
        )
        if not ok:
            raise RuntimeError(f"bad result: {str(res)[:300]}")
        return decode_hex(str(res[0]["o27"]), len(bits)), decode_hex(str(res[0]["o18"]), len(bits))


def run_stream(serial: str, bin_path: str, bits: str, hz: int, url: str) -> tuple[str, str]:
    """One evaluation on a board given by serial (kept for the command line below)."""
    letter = next(k for k, v in ALLOWED.items() if v == serial)
    with Board(letter, hz, url) as b:
        return b.stream(bin_path, bits)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--board", default="G")
    ap.add_argument("--hz", type=int, default=1000000, choices=HZ)
    ap.add_argument("--cycles", type=int, default=MAX_N)
    ap.add_argument("--url", default="http://localhost:8080")
    ap.add_argument("--load", nargs="+", metavar="NET_DT_Y0")
    a = ap.parse_args()
    if a.board not in ALLOWED:
        print(f"board {a.board} is not released for this work (allowed: {sorted(ALLOWED)})")
        return 2
    bin_path = os.path.join(a.dir, "ctrnn.bin")
    r1, r2 = check_bitstream.firmware_check(open(bin_path, "rb").read()), check_bitstream.decode_check(bin_path)
    if r1 or r2:
        print(f"REFUSED by the safety check: {r1 or r2}")
        return 2
    if a.load:
        m = FixedCTRNN(load_ns(a.load[0]), float(a.load[1]), [float(v) for v in a.load[2:]])
        bits = "0" * 300 + load_stream(m)
        start = len(bits)
        bits = (bits + "0" * MAX_N)[: a.cycles]
        want = expected(m, 400)
    else:
        bits, start = "0" * a.cycles, 0
        want = [tuple(v) for v in json.load(open(os.path.join(a.dir, "expected.json")))["values"]]
    t0 = time.time()
    dout, sync = run_stream(ALLOWED[a.board], bin_path, bits, a.hz, a.url)
    got = values(dout[start:], sync[start:])
    n = min(len(got), len(want))
    bad = [k for k in range(n) if got[k] != tuple(want[k])]
    ok = n > 0 and not bad
    print(f"board {a.board} hz={a.hz} cycles={len(bits)} values compared={n} mismatches={len(bad)} "
          f"({time.time() - t0:.1f} s) -> {'PASS' if ok else 'FAIL'}")  # fmt: skip
    if bad:
        k = bad[0]
        print(f"first mismatch at value {k}: got {got[k]}, want {tuple(want[k])}")
    with open(os.path.join(a.dir, f"hw_{a.board}_{a.hz}{'_load' if a.load else ''}.json"), "w") as fh:
        json.dump({"board": a.board, "hz": a.hz, "start": start, "dout": dout, "sync": sync, "pass": ok}, fh)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
