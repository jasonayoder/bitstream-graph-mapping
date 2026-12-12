# bgm 2026-12-12 (WORKLOG item 2): the former `pulsecount_v2` state, renamed to match its firmware edge-counter-10ch.
from __future__ import annotations
import re

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable

# Added by the bitstream-mapping-claude patch. Same flow as PulseCountState, but flashes the
# pulse_count_v2 firmware (hardware-timed window, window length header, 10 channels, watchdog
# recovery) and returns all fields of its result line:
#   "pulses: N window_us: W ch: 20=N 22=N ..."  ->  {"pulses": N, "window_us": W, "ch": {"20": N, ...}}
RESULT = re.compile(r"pulses: ([0-9]+)(?: window_us: ([0-9]+))?(?: ch:((?: [0-9]+=[0-9]+)+))?")


@reservable("edge-counter-10ch", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class EdgeCounter10chStateFlasher(AbstractState):
    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = self.config.edge_counter_10ch_firmware_path
        if not path:
            raise Exception("ICEFARM_EDGE_COUNTER_10CH is not configured")

        def parser(result: str):
            m = RESULT.search(result)
            if not m:
                return None
            out = {"pulses": int(m.group(1))}
            if m.group(2):
                out["window_us"] = int(m.group(2))
            if m.group(3):
                out["ch"] = {k: int(v) for k, v in (p.split("=") for p in m.group(3).split())}
            return out

        fac = lambda: UploadState(self.device, parser, path, logger_postfix="(EdgeCounter10ch)",
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))
