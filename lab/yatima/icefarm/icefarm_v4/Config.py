from __future__ import annotations
from configparser import ConfigParser
import os

from icefarm.utils import config_else_env
from icefarm.utils import get_ip

class Config:
    # TODO do logging here
    def __init__(self, path=None):
        if path:
            if not os.path.exists(path):
                raise Exception("Config file does not exist")

            parser = ConfigParser()
            parser.read(path)
        else:
            parser = None

        self.worker_name: str= config_else_env("ICEFARM_WORKER_NAME", "Connection", parser, error=False)
        if not self.worker_name:
            self.worker_name = os.environ.get("HOSTNAME")
            print(f"WARNING: using {self.worker_name}")

        if not self.worker_name:
            raise Exception("ICEFARM_WORKER_NAME not set, no HOSTNAME")

        self.worker_url: str = config_else_env("ICEFARM_WORKER_URL", "Connection", parser)
        self.control_server_url: str = config_else_env("ICEFARM_CONTROL_SERVER", "Connection", parser, error=False)
        if not self.worker_url:
            self.worker_url = "http://localhost:8081"
            print(f"WARNING: using {self.worker_url}")

        self.libpg_string= os.environ.get("ICEFARM_DATABASE")
        if not self.libpg_string:
            raise Exception("Environment variable ICEFARM_DATABASE not configured. Set this to a libpg \
            connection string to the database. If using sudo .venv/bin/worker, you may have to use the ENV= sudo arguments.")

        self.default_firmware_path = config_else_env("ICEFARM_DEFAULT", "Firmware", parser)
        self.pulse_firmware_path = config_else_env("ICEFARM_PULSE_COUNT", "Firmware", parser)
        self.variance_firmware_path = config_else_env("ICEFARM_VARIANCE", "Firmware", parser, error=False)
        # bgm patch: firmware of the edge-counter-10ch state (formerly pulsecount_v2)
        self.edge_counter_10ch_firmware_path = config_else_env("ICEFARM_EDGE_COUNTER_10CH", "Firmware", parser, error=False)
        # bgm patch: firmware of the timed-analog-measurement state (formerly tone)
        self.timed_analog_measurement_firmware_path = config_else_env("ICEFARM_TIMED_ANALOG_MEASUREMENT", "Firmware", parser, error=False)
        # bgm patch: firmware of the clocked-digital-stream state (formerly stream)
        self.clocked_digital_stream_firmware_path = config_else_env("ICEFARM_CLOCKED_DIGITAL_STREAM", "Firmware", parser, error=False)
        # bgm patch (WORKLOG item 15): the disarmed build of clocked-digital-stream (t0), for the interlock test S8
        self.clocked_digital_stream_t0_firmware_path = config_else_env("ICEFARM_CLOCKED_DIGITAL_STREAM_T0", "Firmware", parser, error=False)
        # bgm patch (WORKLOG item 15): timed-analog-measurement v5 (patch uploads), armed (t1d) and disarmed (t0d)
        self.timed_analog_measurement_patch_firmware_path = config_else_env("ICEFARM_TIMED_ANALOG_MEASUREMENT_PATCH", "Firmware", parser, error=False)
        self.timed_analog_measurement_patch_t0_firmware_path = config_else_env("ICEFARM_TIMED_ANALOG_MEASUREMENT_PATCH_T0", "Firmware", parser, error=False)

        # TODO removed when changing to url scheme? not sure why, make this configurable again?
        self.server_port = 8081
