# bgm 2026-12-14 (WORKLOG item 15): two trial states for clocked-digital-stream VERSION 4 (patch uploads and the
# on-board BRAM bench, firmware/clocked-digital-stream/patch.h). Both work exactly like the `clocked-digital-stream`
# state (same result-line parser); production runs keep using that state (version 3) until the user decides.
#   clocked-digital-stream-patch     the armed build (t1)
#   clocked-digital-stream-patch-t0  the DISARMED build (t0: never drives the FPGA input), for the interlock test that
#                                    every new firmware must pass with deliberately bad bitstreams (rule S8)
from __future__ import annotations

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable
from icefarm.worker.device.state.reservable.ClockedDigitalStreamState import parse_stream_line


class _PatchBase(AbstractState):
    setting, attr, postfix = "", "", ""

    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = getattr(self.config, self.attr)
        if not path:
            raise Exception(f"{self.setting} is not configured")
        fac = lambda: UploadState(self.device, parse_stream_line, path, logger_postfix=self.postfix,
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))


@reservable("clocked-digital-stream-patch", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class ClockedDigitalStreamPatchStateFlasher(_PatchBase):
    setting, attr = "ICEFARM_CLOCKED_DIGITAL_STREAM_PATCH", "clocked_digital_stream_patch_firmware_path"
    postfix = "(ClockedDigitalStreamPatch)"


@reservable("clocked-digital-stream-patch-t0", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class ClockedDigitalStreamPatchT0StateFlasher(_PatchBase):
    setting, attr = "ICEFARM_CLOCKED_DIGITAL_STREAM_PATCH_T0", "clocked_digital_stream_patch_t0_firmware_path"
    postfix = "(ClockedDigitalStreamPatchT0)"
