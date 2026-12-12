"""Client for the edge-counter-10ch iCEFARM state (formerly pulsecount_v2; route B).

    client = PulseCountV2Client("http://localhost:8080", "name", logger)
    client.reserve(1)
    for r in client.evaluateBitstreams(["a.bin"], window_us=100_000):
        r.value -> {"pulses": N, "window_us": W, "ch": {"20": N, ...}}
"""

import os
from icefarm.client.lib.BatchClient import Evaluation, BatchClient


class PulseCountV2Evaluation(Evaluation):
    def __init__(self, serials, filepath, window_us=None):
        super().__init__(serials)
        self.filepath = filepath
        self.window_us = window_us

    def _toJson(self):
        data = open(self.filepath, "rb").read()
        if self.window_us:
            data = f"W{int(self.window_us)}\n".encode() + data     # optional window header
        return {"files": {self.id: data}}

    def __str__(self):
        return f"<Serials: {self.serials}, filepath: {self.filepath}, window_us: {self.window_us}>"


class PulseCountV2Client(BatchClient):
    def reserve(self, amount, wait_for_available=False, available_timeout=60,
                flush_interval_seconds=10, flush_at_bitstreams_remaining=25):
        args = {"flush_interval_seconds": flush_interval_seconds,
                "flush_at_bitstreams_remaining": flush_at_bitstreams_remaining}
        return super().reserve(amount, "pulsecount_v2", args, wait_for_available=wait_for_available,
                               available_timeout=available_timeout)

    def reserveSpecific(self, serials, flush_interval_seconds=10, flush_at_bitstreams_remaining=25):
        args = {"flush_interval_seconds": flush_interval_seconds,
                "flush_at_bitstreams_remaining": flush_at_bitstreams_remaining}
        old = os.environ.get("BGM_OLD_STATE_NAMES") == "1"  # worker image from before the 2026-12-12 rename
        state = "pulsecount_v2" if old else "edge-counter-10ch"
        return super().reserveSpecific(serials, state, args)

    def evaluateBitstreams(self, bitstreams, window_us=None, serials=None):
        serials = set(serials or self.getSerials())
        return self.evaluateEvaluations([PulseCountV2Evaluation(serials, b, window_us) for b in bitstreams])
