#!/usr/bin/env python3
"""Client for the `stream` iCEFARM state (docs/17): cycle-synchronous input bits -> sampled output bits.

    client = StreamClient("http://localhost:8080", "name", logger)
    client.reserveSpecific([serial])
    for r in client.evaluate([(bitstream_path, header), ...]):  r.value -> {"status": "ok", "out": hex, ...}
header(bits, hz) builds the 'S ...' line; decode(hex, n) returns the sampled bits.
Every bitstream passes the S4 client check (inputs: clock 35 + pin 26, output: pin 27) before sending.
"""
import os
import sys

from icefarm.client.lib.BatchClient import Evaluation, BatchClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tone_client import client_check_tone  # noqa: E402

HZ_ALLOWED = (125000, 250000, 500000, 1000000)
MAX_N = 16384


def encode(bits):
    out = []
    for d in range((len(bits) + 3) // 4):
        v = 0
        for b in range(4):
            i = 4 * d + b
            if i < len(bits) and bits[i]:
                v |= 1 << b
        out.append("0123456789abcdef"[v])
    return "".join(out)


def decode(hexs, n):
    return [(int(hexs[i // 4], 16) >> (i % 4)) & 1 for i in range(n)]


def header(bits, hz=1000000):
    assert hz in HZ_ALLOWED and 1 <= len(bits) <= MAX_N
    return f"S hz={hz} n={len(bits)} bits={encode(bits)}\n"


class StreamEvaluation(Evaluation):
    def __init__(self, serials, filepath, header):
        super().__init__(serials)
        self.filepath = filepath
        self.header = header

    def _toJson(self):
        return {"files": {self.id: self.header.encode() + open(self.filepath, "rb").read()}}


class StreamClient(BatchClient):
    def reserveSpecific(self, serials, flush_interval_seconds=10, flush_at_bitstreams_remaining=25):
        return super().reserveSpecific(serials, "stream", {"flush_interval_seconds": flush_interval_seconds,
                                                           "flush_at_bitstreams_remaining": flush_at_bitstreams_remaining})

    def evaluate(self, items, serials=None, verify=True, result_timeout=60):
        if verify:
            for path, _ in items:
                ok, why = client_check_tone(path)
                if not ok:
                    raise ValueError(f"client verifier refused {path}: {why}")
        serials = set(serials or self.getSerials())
        return self.evaluateEvaluations([StreamEvaluation(serials, p, h) for p, h in items],
                                        result_timeout=result_timeout)
