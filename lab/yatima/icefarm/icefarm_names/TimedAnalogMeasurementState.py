# bgm 2026-12-12 (WORKLOG item 2): the former `tone` state, renamed to match its firmware timed-analog-measurement.
from __future__ import annotations
import re

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable

# Added by the bitstream-mapping-claude patch (docs/09, stage 5). Same flow as PulseCountState, but flashes
# the tone-discrimination firmware (firmware/tone_fw) and returns its whole result line as a dict:
#   "pulses: N tone: ok n=10 fa=1000.000 fb=10000.000 clk=1 div=1 settle_us=0 armed=1 adc_overrun=0
#    seg: A,500000,250000,500,500,1650,1650;B,..."
#   -> {"status": "ok", "pulses": N, "n": 10, "fa": 1000.0, ..., "segments": [
#        {"tone": "A", "dur_us": .., "high_us": .., "edges": .., "tone_edges": .., "adc1_01mv": .., "adc3_01mv": ..}, ...]}
# Error lines ("tone: rejected ...", "tone: error ...", "tone: none ...") -> {"status": ..., "pulses": N, "reason": ...}
LINE = re.compile(r"pulses: ([0-9]+) tone: (ok|rejected|error|none)(.*)")
SEG_FIELDS = ("dur_us", "high_us", "edges", "tone_edges", "adc1_01mv", "adc3_01mv", "high_ns",
              "var1_dec_x100", "var1_raw_x100")   # high_ns: 2026-11-28; var1_*: tone2 (bgm, 2026-12-05) ADC1 variance


def parse_tone_line(result: str):
    m = LINE.search(result)
    if not m:
        return None
    out = {"pulses": int(m.group(1)), "status": m.group(2)}
    rest = m.group(3).strip()
    if out["status"] != "ok":
        out["reason"] = rest
        return out
    head, _, segs = rest.partition("seg:")
    for kv in head.split():
        if "=" in kv:
            k, v = kv.split("=", 1)
            try:
                out[k] = float(v) if "." in v else int(v)
            except ValueError:
                out[k] = v
    out["segments"] = []
    for s in segs.strip().split(";"):
        p = s.strip().split(",")
        if len(p) < 7 or p[0] not in ("A", "B"):          # 6 required fields; high_ns, var1_* optional (older firmware)
            continue
        seg = {"tone": p[0]}
        for name, val in zip(SEG_FIELDS, p[1:]):
            seg[name] = int(val)
        out["segments"].append(seg)
    return out


@reservable("timed-analog-measurement", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class TimedAnalogMeasurementStateFlasher(AbstractState):
    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = self.config.timed_analog_measurement_firmware_path
        if not path:
            raise Exception("ICEFARM_TIMED_ANALOG_MEASUREMENT is not configured")
        fac = lambda: UploadState(self.device, parse_tone_line, path, logger_postfix="(TimedAnalogMeasurement)",
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))
