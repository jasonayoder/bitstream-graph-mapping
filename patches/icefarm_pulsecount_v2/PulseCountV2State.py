from __future__ import annotations
import re

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable

# Added by the bitstream-mapping-claude patch. Same flow as PulseCountState, but flashes the
# pulse_count_v2 firmware (hardware-timed window, window length header, 10 channels, watchdog
# recovery) and returns all fields of its result line:
#   "pulses: N window_us: W ch: 20=N 22=N ..."  ->  {"pulses": N, "window_us": W, "ch": {"20": N, ...}}
RESULT = re.compile(r"pulses: ([0-9]+)(?: window_us: ([0-9]+))?(?: ch:((?: [0-9]+=[0-9]+)+))?")


@reservable("pulsecount_v2", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class PulseCountV2StateFlasher(AbstractState):
    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = self.config.pulse_v2_firmware_path
        if not path:
            raise Exception("ICEFARM_PULSE_COUNT_V2 is not configured")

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

        fac = lambda: UploadState(self.device, parser, path, logger_postfix="(PulseCountV2)",
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))
