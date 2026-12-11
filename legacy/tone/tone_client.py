#!/usr/bin/env python3
"""Client for the `tone` iCEFARM state (docs/09 stage 5). Prepends the T header to each bitstream.

    client = ToneClient("http://localhost:8080", "name", logger)
    client.reserveSpecific([serial])
    for r in client.evaluate([(bitstream_path, header_line), ...]):
        r.value -> {"status": "ok", "segments": [...], ...}   (see patches/.../ToneState.py)
"""
import os
import sys

from icefarm.client.lib.BatchClient import Evaluation, BatchClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import interlock as IL  # noqa: E402


class ToneEvaluation(Evaluation):
    def __init__(self, serials, filepath, header):
        super().__init__(serials)
        self.filepath = filepath
        self.header = header

    def _toJson(self):
        data = open(self.filepath, "rb").read()
        return {"files": {self.id: self.header.encode() + data}}

    def __str__(self):
        return f"<Serials: {self.serials}, filepath: {self.filepath}>"


class ToneClient(BatchClient):
    def reserveSpecific(self, serials, flush_interval_seconds=10, flush_at_bitstreams_remaining=25):
        args = {"flush_interval_seconds": flush_interval_seconds,
                "flush_at_bitstreams_remaining": flush_at_bitstreams_remaining}
        return super().reserveSpecific(serials, "tone", args)

    def evaluate(self, items, serials=None, verify=True, result_timeout=60):
        """items: list of (bitstream path, header line). verify=True runs the S4 client check first
        (only clock in, tone in, pin 27 out) and refuses unsafe files. Pass verify=False only for an
        interlock test whose file is expected to be rejected by the firmware."""
        if verify:
            for path, _ in items:
                ok, why = client_check_tone(path)
                if not ok:
                    raise ValueError(f"client verifier refused {path}: {why}")
        serials = set(serials or self.getSerials())
        return self.evaluateEvaluations([ToneEvaluation(serials, p, h) for p, h in items],
                                        result_timeout=result_timeout)


def client_check_tone(path):
    saved = IL.ALLOWED_INPUTS
    IL.ALLOWED_INPUTS = {"io_12_31_1", "io_18_31_0"}
    try:
        return IL.client_check(path)
    finally:
        IL.ALLOWED_INPUTS = saved
