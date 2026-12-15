# bgm 2026-12-15 (WORKLOG item 15): the worker states added with patch uploads. Each works exactly like the state whose
# result-line parser it reuses; only the firmware file differs.
#   clocked-digital-stream-t0          clocked-digital-stream v4, DISARMED build (t0: never drives the FPGA input), for
#                                      the interlock test that every new firmware must pass (rule S8)
#   timed-analog-measurement-patch     timed-analog-measurement v5 (patch uploads), armed with diagnostic codes (t1d):
#                                      bgm's analog backend with `upload: patch`
#   timed-analog-measurement-patch-t0  the same, DISARMED (t0d), for the interlock test S8
# The production states `clocked-digital-stream` (now v4, by the ICEFARM_CLOCKED_DIGITAL_STREAM setting) and
# `timed-analog-measurement` (v4, unchanged) are the existing ones.
from __future__ import annotations

from icefarm.worker.device.state.core import AbstractState, FlashState, UploadState
from icefarm.worker.device.state.reservable import reservable
from icefarm.worker.device.state.reservable.ClockedDigitalStreamState import parse_stream_line
from icefarm.worker.device.state.reservable.TimedAnalogMeasurementState import parse_tone_line


class _Flasher(AbstractState):
    setting, attr, postfix, parser = "", "", "", None

    def __init__(self, device, flush_interval_seconds, flush_at_bitstreams_remaining):
        super().__init__(device)
        self.flush_interval_seconds = int(flush_interval_seconds)
        self.flush_at_bitstreams_remaining = int(flush_at_bitstreams_remaining)

    def start(self):
        path = getattr(self.config, self.attr)
        if not path:
            raise Exception(f"{self.setting} is not configured")
        parser = type(self).parser
        fac = lambda: UploadState(self.device, parser, path, logger_postfix=self.postfix,
                                  flush_at_bitstreams_remaining=self.flush_at_bitstreams_remaining,
                                  flush_interval_seconds=self.flush_interval_seconds)
        self.switch(lambda: FlashState(self.device, path, fac))


@reservable("clocked-digital-stream-t0", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class ClockedDigitalStreamT0StateFlasher(_Flasher):
    setting, attr = "ICEFARM_CLOCKED_DIGITAL_STREAM_T0", "clocked_digital_stream_t0_firmware_path"
    postfix, parser = "(ClockedDigitalStreamT0)", staticmethod(parse_stream_line)


@reservable("timed-analog-measurement-patch", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class TimedAnalogMeasurementPatchStateFlasher(_Flasher):
    setting, attr = "ICEFARM_TIMED_ANALOG_MEASUREMENT_PATCH", "timed_analog_measurement_patch_firmware_path"
    postfix, parser = "(TimedAnalogMeasurementPatch)", staticmethod(parse_tone_line)


@reservable("timed-analog-measurement-patch-t0", "flush_interval_seconds", "flush_at_bitstreams_remaining")
class TimedAnalogMeasurementPatchT0StateFlasher(_Flasher):
    setting, attr = "ICEFARM_TIMED_ANALOG_MEASUREMENT_PATCH_T0", "timed_analog_measurement_patch_t0_firmware_path"
    postfix, parser = "(TimedAnalogMeasurementPatchT0)", staticmethod(parse_tone_line)
