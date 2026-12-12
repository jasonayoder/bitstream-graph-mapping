# bgm 2026-12-12 (WORKLOG item 2): the former `stream` state, renamed to match its firmware clocked-digital-stream.
from __future__ import annotations
import re

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable

# Added by the bitstream-mapping-claude patch (docs/17). Same flow as ToneState, but flashes the
# cycle-synchronous stream firmware (firmware/stream_fw) and returns its result line as a dict:
#   "pulses: N stream: ok n=2048 hz=1000000 armed=1 out=<hex>"  -> {"status": "ok", "pulses": N, "n": 2048,
#       "hz": 1000000, "armed": 1, "out": "<hex, LSB-first nibbles: bit i = pin 27 after edge i>"}
# Error lines ("stream: rejected ...", "stream: error ...", "stream: none") -> {"status": ..., "pulses": N, "reason": ...}
# stream2 (bgm M7): ok lines also carry temp_c=<RP2350 deg C> (float) and, with the header key outs=, one
# o<pin>=<hex> per sampled FPGA output; hex values are kept as strings (an all-digit hex must not become an int).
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
            if k == "out" or re.fullmatch(r"o[0-9]+", k):
                out[k] = v
            elif k == "temp_c":
                try:
                    out[k] = float(v)
                except ValueError:
                    out[k] = v
            else:
                out[k] = int(v) if v.isdigit() else v
    return out


@reservable("clocked-digital-stream", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class ClockedDigitalStreamStateFlasher(AbstractState):
    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = self.config.clocked_digital_stream_firmware_path
        if not path:
            raise Exception("ICEFARM_CLOCKED_DIGITAL_STREAM is not configured")
        fac = lambda: UploadState(self.device, parse_stream_line, path, logger_postfix="(ClockedDigitalStream)",
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))
