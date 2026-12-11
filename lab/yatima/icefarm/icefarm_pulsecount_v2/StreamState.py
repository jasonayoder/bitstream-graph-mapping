from __future__ import annotations
import re

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable

# Added by the bitstream-mapping-claude patch (docs/17). Same flow as ToneState, but flashes the
# cycle-synchronous stream firmware (firmware/stream_fw) and returns its result line as a dict:
#   "pulses: N stream: ok n=2048 hz=1000000 armed=1 out=<hex>"  -> {"status": "ok", "pulses": N, "n": 2048,
#       "hz": 1000000, "armed": 1, "out": "<hex, LSB-first nibbles: bit i = pin 27 after edge i>"}
# Error lines ("stream: rejected ...", "stream: error ...", "stream: none") -> {"status": ..., "pulses": N, "reason": ...}
LINE = re.compile(r"pulses: ([0-9]+) stream: (ok|rejected|error|none)(.*)")


def parse_stream_line(result: str):
    m = LINE.search(result)
    if not m:
        return None
    out = {"pulses": int(m.group(1)), "status": m.group(2)}
    rest = m.group(3).strip()
    if out["status"] != "ok":
        out["reason"] = rest
        return out
    for kv in rest.split():
        if "=" in kv:
            k, v = kv.split("=", 1)
            out[k] = int(v) if v.isdigit() and k != "out" else v
    return out


@reservable("stream", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class StreamStateFlasher(AbstractState):
    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = self.config.stream_firmware_path
        if not path:
            raise Exception("ICEFARM_STREAM is not configured")
        fac = lambda: UploadState(self.device, parse_stream_line, path, logger_postfix="(Stream)",
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))
