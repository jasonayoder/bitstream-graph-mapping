"""Hardware backends on iCEFARM (decision 13/14; docs/guide/operations.md rules apply).

``stream`` (digital tasks; firmware state ``stream``: stepped clock, one input bit per cycle, sampled output) and
``tone`` (analog tone task; firmware state ``tone``). Per batch: extend the reservation (1 h leases), compile every
genome, **verify every bitstream with S3 + S4** (``bgm.chip.interlock.verify_file``; any refusal stops the run),
send them with the state's header line, check every result. Boards: ``strategy="pool"`` assigns evaluations round
robin over the reserved boards (one population); ``per_board`` = one run per board (``bgm run --per-board``).
Boards are never opened directly; the health check (tools/hardware_checks/health_check_serial.sh) runs at the end of a
run and after any anomaly, after the reservation has been released.

DIE TEMPERATURE IS DELIBERATELY NOT RECORDED (docs/history/25 "CORRECTION"). The RP2350 die-temperature sensor
shares its ADC supply/reference with the board the FPGA switches on: with an oscillating circuit loaded the reading
moved by up to 25 C between bitstreams on the same board (constants 27.5 C, a 17 MHz oscillator ~4 C). Such values are
not a temperature and must never be logged or correlated with behaviour. The firmware still prints ``temp_c=``
(stream2) / ``temp0=``/``temp1=``
(tone3) on the result line; this module drops those fields. A valid reading needs the sensor sampled while the FPGA is
unconfigured or in reset (a firmware change) or an external sensor.
"""

from __future__ import annotations

import atexit
import concurrent.futures as cf
import functools
import logging
import multiprocessing
import os
import subprocess
import tempfile
import time

from bgm.backends.base import Evaluation, register_backend
from bgm.chip.interlock import output_cells, verify_file
from bgm.phenotype.pack import write_bin
from bgm.tasks.base import concat_inputs

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HEALTH = os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh")
STREAM_HZ = (125000, 250000, 500000, 1000000)
STREAM_MAX_N = 16384


class SafetyError(RuntimeError):
    """A bitstream failed the S3/S4 interlock: nothing was sent; the run must stop."""


def stream_encode(bits) -> str:
    out = []
    for d in range((len(bits) + 3) // 4):
        v = sum(1 << b for b in range(4) if 4 * d + b < len(bits) and bits[4 * d + b])
        out.append("0123456789abcdef"[v])
    return "".join(out)


def stream_decode(hexs: str, n: int) -> list[int]:
    return [(int(hexs[i // 4], 16) >> (i % 4)) & 1 for i in range(n)]


def stream_header(bits, hz, outs=None) -> str:
    """``outs``: FPGA output pins to sample (stream2 firmware); None = pin 27 only (stream and stream2)."""
    if hz not in STREAM_HZ or not 1 <= len(bits) <= STREAM_MAX_N:
        raise ValueError(f"stream: hz in {STREAM_HZ}, 1..{STREAM_MAX_N} bits")
    extra = f" outs={','.join(map(str, outs))}" if outs else ""
    return f"S hz={hz} n={len(bits)} bits={stream_encode(bits)}{extra}\n"


def _make_client(state: str, url: str, name: str, logger):
    from icefarm.client.lib.BatchClient import BatchClient
    from icefarm.client.lib.BatchClient import Evaluation as IfEval

    class _Eval(IfEval):
        def __init__(self, serials, filepath, header):
            super().__init__(serials)
            self.filepath, self.header = filepath, header

        def _toJson(self):
            with open(self.filepath, "rb") as f:
                return {"files": {self.id: self.header.encode() + f.read()}}

    class _Client(BatchClient):
        def reserve_serials(self, serials):
            args = {"flush_interval_seconds": 10, "flush_at_bitstreams_remaining": 25}
            if state == "variance":
                args["send_waveform"] = False
            return self.reserveSpecific(serials, state, args)

        def make_eval(self, serial, path, header):
            return _Eval({serial}, path, header)

    return _Client(url, name, logger)


class _IcefarmBackend:
    state = "?"
    old_state = None  # the state's name before the 2026-12-12 rename (for rollback worker images)

    def icefarm_state(self) -> str:
        """The iCEFARM state to reserve boards in. Why: worker images before the rename only know the old names
        (`tone`, `stream`); with BGM_OLD_STATE_NAMES=1 bgm uses those, so a rollback image still works."""
        if os.environ.get("BGM_OLD_STATE_NAMES") == "1" and self.old_state:
            return self.old_state
        return self.state

    def __init__(
        self,
        mode,
        serials=(),
        clocked: bool = True,
        url: str = "http://localhost:8080",
        workers: int = 3,
        result_timeout: int = 120,
        reserve_tries: int = 20,
        health_check: bool = True,
        workdir=None,
        client_factory=None,
        **state_opts,
    ):
        if not serials:
            raise ValueError("hardware backend: no boards (boards.serials)")
        from bgm.config.lab import load_boards, resolve_serial

        # board letters of the lab (lab/<lab>/boards.yaml) become serials;
        # other names pass through (fake clients in tests)
        letters = load_boards()
        serials = [resolve_serial(s, letters) if s in letters else s for s in serials]
        self.mode, self.serials, self.clocked, self.url = mode, list(serials), clocked, url
        self.workers, self.result_timeout, self.reserve_tries, self.do_health = (
            workers,
            result_timeout,
            reserve_tries,
            health_check,
        )
        self.workdir = workdir or tempfile.mkdtemp(prefix="bgm_hw_")
        self.template = mode.template()
        self.client = None
        self._factory = client_factory or _make_client
        # forkserver: the iCEFARM client runs threads, and fork() from a threaded process can deadlock
        ctx = multiprocessing.get_context("forkserver")
        self._pool = cf.ProcessPoolExecutor(workers, mp_context=ctx) if workers > 1 else None
        self._rr = 0
        self.counts = {"evaluations": 0, "batches": 0}
        self.verify_kw: dict = {}
        self.extend_tries = 12
        self.configure(**state_opts)

    def configure(self, **opts):
        if opts:
            raise TypeError(f"unknown options {sorted(opts)}")

    # ---------------------------------------------------------------- reservation
    def start(self):
        if self.client is not None:
            return
        lg = logging.getLogger("bgm.hw")
        st = self.icefarm_state()
        self.client = self._factory(st, self.url, f"bgm-{st}-{os.getpid()}", lg)
        atexit.register(self.close)
        got = None
        for _ in range(self.reserve_tries):
            got = self.client.reserve_serials(self.serials)
            if got and sorted(got) == sorted(self.serials):
                return
            time.sleep(10)
        self.close()
        raise RuntimeError(f"could not reserve {self.serials}: {got!r}")

    def close(self):
        if self.client is not None:
            try:
                self.client.stop()
            finally:
                self.client = None

    def health_checks(self) -> dict:
        """Run the board health check on every serial (after close()). Returns {serial: passed}."""
        self.close()
        out = {}
        for s in self.serials:
            r = subprocess.run([HEALTH, s], capture_output=True, text=True, cwd=ROOT)
            out[s] = "1/1 evaluations passed" in r.stdout
        return out

    # ---------------------------------------------------------------- evaluation
    def _build(self, genomes, td):
        paths = []
        for i, g in enumerate(genomes):
            ic, _ = self.mode.compile(self.template, list(map(int, g)), clocked=self.clocked)
            paths.append(write_bin(ic, os.path.join(td, f"c{i:04d}")))
        check = functools.partial(verify_file, **self.verify_kw)
        ver = list(self._pool.map(check, paths)) if self._pool else [check(p) for p in paths]
        bad = [(p, v) for p, v in zip(paths, ver) if not v[0]]
        if bad:
            raise SafetyError(f"interlock refused {len(bad)} bitstream(s), e.g. {bad[0]}")
        return paths

    def _send(self, paths, header):
        self.start()
        ext = None
        for _ in range(self.extend_tries):  # a board that is still flashing its state's firmware is not listed yet
            # one call per board: iCEFARM's ControlDatabase.extend returns only the first row (data[0]), so a
            # multi-serial call extends every board but lists just one (upstream bug, noted in docs/history/20)
            ext = [x for x in self.serials if x in (self.client.extend([x]) or [])]
            if sorted(ext) == sorted(self.serials):
                break
            time.sleep(5)
        else:
            raise RuntimeError(f"reservation extension failed: {ext!r}")
        evs = []
        for p in paths:  # the same file may appear several times (repeated measurements): results keyed by id
            s = self.serials[self._rr % len(self.serials)]
            self._rr += 1
            evs.append(self.client.make_eval(s, p, header))
        res = {}
        for r in self.client.evaluateEvaluations(evs, result_timeout=self.result_timeout):
            res[r.evaluation.id] = (r.serial, r.value)
        missing = [e for e in evs if e.id not in res]
        if missing:
            raise RuntimeError(f"{len(missing)} evaluation(s) without result")
        self.counts["evaluations"] += len(paths)
        self.counts["batches"] += 1
        return [res[e.id] for e in evs]


@register_backend("clocked-digital-stream")
class ClockedDigitalStreamBackend(_IcefarmBackend):
    """Digital tasks on hardware: the iCEFARM state `clocked-digital-stream` (firmware of the same name, formerly
    `stream`) steps the FPGA clock, feeds one input bit per cycle and samples the output(s) after each cycle."""

    state = "clocked-digital-stream"
    old_state = "stream"

    def configure(self, hz: int = 1_000_000, outs=None):
        """outs: FPGA pins to sample (needs the stream2 firmware); the S4 check then allows exactly these outputs."""
        if hz not in STREAM_HZ:
            raise ValueError(f"hz in {STREAM_HZ}")
        self.hz = hz
        self.outs = [str(p) for p in outs] if outs else None
        if self.outs:
            self.verify_kw = {"outputs": output_cells(self.outs)}

    def measure_files(self, paths, episodes) -> list[tuple[str, list]]:
        """Send already built AND VERIFIED bitstream files (repeats allowed); -> [(serial, sampled output bits)]."""
        if any(ep.meta.get("reset") for ep in episodes):
            raise ValueError("per-episode register reset is not possible in one stream (use reset=stream)")
        bits = concat_inputs(episodes)
        out = []
        for serial, v in self._send(list(paths), stream_header(bits, self.hz, None)):
            if not isinstance(v, dict) or v.get("status") != "ok" or v.get("n") != len(bits):
                raise RuntimeError(f"bad stream result from {serial}: {str(v)[:200]}")
            out.append((serial, stream_decode(str(v["out"]), len(bits))))
        return out

    def evaluate(self, genomes, episodes, need_trace: bool = False) -> list[Evaluation]:
        if need_trace:
            raise ValueError("hardware has no node traces")
        if any(ep.meta.get("reset") for ep in episodes):
            raise ValueError("per-episode register reset is not possible in one stream (use reset=stream)")
        bits = concat_inputs(episodes)
        header = stream_header(bits, self.hz, self.outs)
        with tempfile.TemporaryDirectory(dir=self.workdir) as td:
            out = []
            for serial, v in self._send(self._build(genomes, td), header):
                if not isinstance(v, dict) or v.get("status") != "ok" or v.get("n") != len(bits):
                    raise RuntimeError(f"bad stream result from {serial}: {str(v)[:200]}")
                info = {"serial": serial}
                # (stream2 prints temp_c=: not recorded, see the module docstring)
                if self.outs:
                    missing = [p for p in self.outs if f"o{p}" not in v]
                    if missing:
                        raise RuntimeError(f"stream result from {serial} lacks outputs {missing} (stream2 firmware?)")
                    info["outs"] = {p: stream_decode(str(v[f"o{p}"]), len(bits)) for p in self.outs}
                out.append(Evaluation(stream_decode(str(v["out"]), len(bits)), None, True, info))
            return out


@register_backend("varmax")
class VarMaxBackend(_IcefarmBackend):
    """iCEFARM `variance` state: raw bitstream (no header), result = VarMax fitness (mean |Δ| of 500 ADC1 samples).
    The variance firmware has no on-board interlock: the client S3 + S4 check (always run here) is the protection."""

    state = "variance"

    def configure(self):
        pass

    def evaluate(self, genomes, stimulus, need_trace: bool = False) -> list[Evaluation]:
        if getattr(stimulus, "kind", None) != "varmax":
            raise ValueError("varmax backend: varmax task only")
        with tempfile.TemporaryDirectory(dir=self.workdir) as td:
            out = []
            for serial, v in self._send(self._build(genomes, td), ""):
                val = v[0] if isinstance(v, (tuple, list)) else v
                if not isinstance(val, (int, float)):
                    raise RuntimeError(f"bad varmax result from {serial}: {str(v)[:200]}")
                out.append(Evaluation(None, None, True, {"serial": serial, "variance": float(val)}))
            return out


@register_backend("timed-analog-measurement")
class TimedAnalogMeasurementBackend(_IcefarmBackend):
    """Analog tone, frequency (pulse count, oscillation) and variance tasks on hardware: the iCEFARM state
    `timed-analog-measurement` (firmware of the same name, formerly `tone`) measures timed segments of the output."""

    state = "timed-analog-measurement"
    old_state = "tone"

    def configure(self, tonesrc: str = "gpout", report: str = "high"):
        self.tonesrc, self.report = tonesrc, report

    def measure_files(self, paths, stimulus) -> list[tuple[str, list]]:
        """Send already built AND VERIFIED bitstream files (repeats allowed); -> [(serial, segments)] in order.
        The caller must have passed every file through bgm.chip.interlock.verify_file (ablation studies)."""
        header = stimulus.header(self.clocked, report=self.report, tonesrc=self.tonesrc)
        out = []
        for serial, v in self._send(list(paths), header):
            if not isinstance(v, dict) or v.get("status") != "ok" or not v.get("segments"):
                raise RuntimeError(f"bad tone result from {serial}: {str(v)[:200]}")
            # (tone3 prints temp0=/temp1=: not recorded, see the module docstring)
            out.append((serial, v["segments"]))
        return out

    def evaluate(self, genomes, stimulus, need_trace: bool = False) -> list[Evaluation]:
        kind = getattr(stimulus, "kind", None)
        if kind not in ("tone", "varmax", "pulsecount"):
            raise ValueError(
                "timed-analog-measurement backend: analog tone, varmax or pulsecount/oscillation tasks only"
            )
        header = stimulus.header(self.clocked, report=self.report, tonesrc=self.tonesrc)
        with tempfile.TemporaryDirectory(dir=self.workdir) as td:
            out = []
            for serial, v in self._send(self._build(genomes, td), header):
                if not isinstance(v, dict) or v.get("status") != "ok" or not v.get("segments"):
                    raise RuntimeError(f"bad tone result from {serial}: {str(v)[:200]}")
                info = {"serial": serial, "segments": v["segments"]}
                if kind == "varmax":  # tone2 firmware: per-segment ADC1 mean |delta| x 100 (decimated, raw)
                    seg = v["segments"][0]
                    if "var1_dec_x100" not in seg:
                        raise RuntimeError(f"no variance field from {serial}: tone2 firmware/parser not deployed?")
                    info["variance"] = seg["var1_dec_x100"] / 100.0
                    info["variance_raw"] = seg.get("var1_raw_x100", 0) / 100.0
                    info["adc1_mv"] = seg.get("adc1_01mv", 0) / 10.0
                if kind == "pulsecount":  # needs the hardware-timed edge counter fields only (any tone firmware)
                    if len(v["segments"]) != 1 + stimulus.windows:
                        raise RuntimeError(
                            f"pulsecount: {len(v['segments'])} segments from {serial}, expected {1 + stimulus.windows}"
                        )
                out.append(Evaluation(None, None, True, info))
            return out


# former class names (before 2026-12-12)
StreamBackend = ClockedDigitalStreamBackend
ToneBackend = TimedAnalogMeasurementBackend
