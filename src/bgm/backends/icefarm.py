"""The hardware backends: evaluating genomes on real pico2-ice boards through iCEFARM.

Boards are never opened directly; every evaluation goes through iCEFARM (our local board server, lab/yatima/). A
backend reserves its boards in an iCEFARM *state* named like the firmware it needs — the worker flashes that firmware
onto each board — and then, for every batch:

1. extends the reservation (iCEFARM leases expire after an hour);
2. compiles every genome to a bitstream file (in parallel worker processes) and **verifies each one** with the
   firmware interlock (rule S3) and the safety mask or the client verifier (rule S4) (``bgm.chip.interlock``,
   ``bgm.chip.safety_mask``: no design may drive FPGA pins 26 or 35); one refusal raises ``SafetyError`` and nothing
   is sent;
3. sends each bitstream with the state's header line (the stimulus), round robin over the reserved boards (one
   population shared by all boards; ``boards.strategy: per_board`` instead starts one run per board) — as a full
   104,090-byte file, or as a *patch* against a verified base the board keeps (``upload: patch``; the default for
   digital tasks since 2026-12-15, an option for analog ones; WORKLOG item 15);
4. checks every result line and turns it into an ``Evaluation``.

At the end of a run, and after any unexpected error, the reservation is released and every board gets the health
check (tools/hardware_checks/health_check_serial.sh) — the operations rule of docs/guide/operations.md. (Decisions 13
and 14 in docs/decisions/0001-bgm-v1.md: board pool or one population per board; batch-synchronous scheduling.)

Backends: ``clocked-digital-stream`` (digital tasks: the firmware steps the FPGA clock, one input bit per cycle, and
samples the output), ``timed-analog-measurement`` (analog tone, frequency and variance tasks: timed segments) and
``varmax`` (iCEFARM's own ``variance`` state).

DIE TEMPERATURE IS DELIBERATELY NOT RECORDED (journal 25, VarMax replicate, section "CORRECTION"). The RP2350
die-temperature sensor shares its ADC supply/reference with the board the FPGA switches on: with an oscillating
circuit loaded the reading moved by up to 25 C between bitstreams on the same board (constants 27.5 C, a 17 MHz
oscillator ~4 C). Such values are not a temperature and must never be logged or correlated with behaviour. The
firmware still prints ``temp_c=`` (clocked-digital-stream) / ``temp0=``/``temp1=`` (timed-analog-measurement) on the
result line; this module drops those fields. A valid reading needs the sensor sampled while the FPGA is unconfigured
or in reset (a firmware change) or an external sensor. (The one documented exception lives outside this module:
the quiet read of the pulse-ring design, ``pulse_decay/trial2.py``; rule in ``docs/guide/operations.md``.)"""

from __future__ import annotations

import atexit
import concurrent.futures as cf
import functools
import logging
import multiprocessing
import os
import subprocess
import sys
import tempfile
import time

from bgm.backends.base import Evaluation, register_backend
from bgm.chip.interlock import firmware_check, output_cells, verify_file
from bgm.phenotype.pack import write_bin
from bgm.tasks.base import concat_inputs

STREAM_HZ = (125000, 250000, 500000, 1000000)
STREAM_MAX_N = 16384
PATCH_MAX = 49152  # the firmware's patch buffer (firmware/clocked-digital-stream/patch.h, version 4)


_CW: dict = {}


def _compile_init(mode, clocked):
    """Worker set-up for parallel compiling: the mode, its template (from the cache) and the variant."""
    _CW["mode"], _CW["clocked"] = mode, clocked
    _CW["tpl"] = mode.template(log=lambda *a: None)


def _compile_one(task):
    """Worker: compile one genome into the template and write its ``.bin``; returns the path."""
    genome, path = task
    ic, _ = _CW["mode"].compile(_CW["tpl"], genome, clocked=_CW["clocked"])
    return write_bin(ic, path)


class SafetyError(RuntimeError):
    """A bitstream failed the safety checks (firmware interlock S3 or client verifier S4): nothing was sent; the run
    must stop."""


def stream_encode(bits) -> str:
    """Input bits as the hex text the clocked-digital-stream firmware expects: 4 bits per hex digit, first bit in the
    lowest bit of the first digit."""
    out = []
    for d in range((len(bits) + 3) // 4):
        v = sum(1 << b for b in range(4) if 4 * d + b < len(bits) and bits[4 * d + b])
        out.append("0123456789abcdef"[v])
    return "".join(out)


def stream_decode(hexs: str, n: int) -> list[int]:
    """The inverse: ``n`` bits from the firmware's hex text."""
    return [(int(hexs[i // 4], 16) >> (i % 4)) & 1 for i in range(n)]


def stream_header(bits, hz, outs=None) -> str:
    """The header line of a clocked-digital-stream evaluation: clock rate, number of bits, the input bits, and
    optionally ``outs``, the FPGA output pins to sample (multi-output mode; None = pin 27 only)."""
    if hz not in STREAM_HZ or not 1 <= len(bits) <= STREAM_MAX_N:
        raise ValueError(f"stream: hz in {STREAM_HZ}, 1..{STREAM_MAX_N} bits")
    extra = f" outs={','.join(map(str, outs))}" if outs else ""
    return f"S hz={hz} n={len(bits)} bits={stream_encode(bits)}{extra}\n"


USB_PACKET = 64


def usb_payload(header: str, body: bytes) -> bytes:
    """What one evaluation sends: the header line(s) and the file. If that would be a multiple of 64 bytes (the USB
    packet size) without being a multiple of the firmware's 512-byte receive transfers, one space is added before the
    header's final newline. Why: the boards receive in 512-byte USB transfers (TinyUSB ``CFG_TUD_CDC_EP_BUFSIZE``); a
    transfer ends early only on a short packet, and the host sends none after a full one — the last bytes then sit in
    the board's buffer, the firmware times out waiting for them and the worker re-flashes the board (found on
    2026-12-15 with an analog patch of 1,280 bytes; the receive-side twin of the USB hang of journal 28). All header
    parsers skip spaces."""
    data = header.encode() + body
    if header.endswith("\n") and len(data) % USB_PACKET == 0:
        data = header[:-1].encode() + b" \n" + body
    return data


LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1", "0.0.0.0")


def worker_url_for(control_url: str, worker_url: str) -> str:
    """The address at which this client can reach a worker. iCEFARM's control server hands out each worker's address
    as the worker registered it — on yatima ``http://localhost:8081``. A client on the same machine can use that; a
    client elsewhere (e.g. a GLaDOS runner reaching ``http://yatima.csse.rose-hulman.edu:8080``) would try to connect
    to itself. So when the control server is remote and the worker address is local, the worker's host becomes the
    control server's host (the worker's port is kept); otherwise the address is unchanged. Why here and not in
    iCEFARM: no worker configuration change, no re-flash, and local runs are unaffected."""
    from urllib.parse import urlsplit, urlunsplit

    c, w = urlsplit(control_url), urlsplit(worker_url)
    if not w.hostname or w.hostname not in LOCAL_HOSTS or not c.hostname or c.hostname in LOCAL_HOSTS:
        return worker_url
    host = f"[{c.hostname}]" if ":" in c.hostname else c.hostname
    return urlunsplit((w.scheme, f"{host}:{w.port}" if w.port else host, w.path, w.query, w.fragment))


def _make_client(state: str, url: str, name: str, logger):
    """An iCEFARM batch client for ``state``, extended so that each evaluation carries its own header line in front
    of the bitstream (iCEFARM's client sends files only). Imported lazily: simulation runs need no iCEFARM client
    installed."""
    from icefarm.client.lib.BatchClient import BatchClient
    from icefarm.client.lib.BatchClient import Evaluation as IfEval

    class _Eval(IfEval):
        """One iCEFARM evaluation: a bitstream file for one board, with a header line."""

        def __init__(self, serials, filepath, header):
            """Remember the file and the header to send."""
            super().__init__(serials)
            self.filepath, self.header = filepath, header

        def _toJson(self):
            """The request body: header line + bitstream bytes, under the evaluation's id (``usb_payload``: never a
            length that would leave its last bytes stuck in the board's USB buffer)."""
            with open(self.filepath, "rb") as f:
                return {"files": {self.id: usb_payload(self.header, f.read())}}

    class _Client(BatchClient):
        """iCEFARM's batch client with bgm's reservation settings, reaching workers at an address this machine can
        use (``worker_url_for``)."""

        def addSerial(self, serial, worker_url):
            """Remember a board's worker address, rewritten for a remote control server (every later socket and
            request to the board's worker reads it from here)."""
            super().addSerial(serial, worker_url_for(url, worker_url))

        def reserve_serials(self, serials):
            """Reserve exactly these boards in the state (results flushed every 10 s or when 25 bitstreams remain;
            the ``variance`` state is told not to send waveforms)."""
            args = {"flush_interval_seconds": 10, "flush_at_bitstreams_remaining": 25}
            if state == "variance":
                args["send_waveform"] = False
            return self.reserveSpecific(serials, state, args)

        def make_eval(self, serial, path, header):
            """Create one evaluation of ``path`` with ``header`` for board ``serial``."""
            return _Eval({serial}, path, header)

    return _Client(url, name, logger)


class _IcefarmBackend:
    """What all hardware backends share: board reservation, building and verifying bitstreams, sending batches round
    robin, health checks. Subclasses set ``state`` and implement ``evaluate`` (and ``configure`` for their
    options)."""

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
        workers: int | None = None,
        result_timeout: int = 120,
        reserve_tries: int = 20,
        health_check: bool = True,
        safety: str = "fast",
        safety_sample: int = 100,
        workdir=None,
        client_factory=None,
        **state_opts,
    ):
        """Resolve board letters to serials, load the mode's template, and prepare the process pool that compiles and
        verifies bitstreams in parallel (``workers``). ``client_factory`` lets tests use a fake iCEFARM; remaining
        options go to ``configure``."""
        if not serials:
            raise ValueError("hardware backend: no boards (boards.serials)")
        from bgm.config.lab import load_boards, resolve_serial

        # board letters of the lab (lab/<lab>/boards.yaml) become serials;
        # other names pass through (fake clients in tests)
        if workers is None:  # compile and check in parallel: one process per CPU, up to 4 (3.7x on yatima's 4 CPUs)
            workers = min(4, os.cpu_count() or 1)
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
        # forkserver: the iCEFARM client runs threads, and fork() from a threaded process can deadlock. The pool both
        # compiles genomes (each process loads the template once) and runs the full S4 checks.
        ctx = multiprocessing.get_context("forkserver")
        self._pool = (
            cf.ProcessPoolExecutor(workers, mp_context=ctx, initializer=_compile_init, initargs=(mode, clocked))
            if workers > 1
            else None
        )
        self._rr = 0
        self.counts = {"evaluations": 0, "batches": 0}
        self.verify_kw: dict = {}
        if safety not in ("fast", "full"):
            raise ValueError("safety must be 'fast' (use a validated safety mask when one exists) or 'full'")
        # the fast check (docs/guide/safety-checks.md): S3 always; S4 skipped only for bitstreams inside a validated
        # safety mask, except the first and every ``safety_sample``-th bitstream, which also get the full check
        self.safety, self.safety_sample = safety, max(1, int(safety_sample))
        self._mask, self._mask_loaded, self._n_checked = None, False, 0
        self.counts.update({"safety_fast": 0, "safety_full": 0})
        self.extend_tries = 12
        self.configure(**state_opts)

    def configure(self, **opts):
        """Backend-specific options (none in the base class: any option is an error)."""
        if opts:
            raise TypeError(f"unknown options {sorted(opts)}")
        self._patch_setup("full")

    # ---------------------------------------------------------------- reservation
    def start(self):
        """Reserve the boards (once; retried while boards are still busy, e.g. re-flashing after another run). The
        reservation is released at exit in any case."""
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
        """Release the reservation (end the iCEFARM client)."""
        if self.client is not None:
            try:
                self.client.stop()
            finally:
                self.client = None

    def health_checks(self) -> dict:
        """Run the board health check (``bgm.backends.health``) on every serial after close(), each in its own process
        (iCEFARM clients must not share a process) and through this backend's iCEFARM address, so it works on yatima
        and from other machines alike. Returns {serial: passed}."""
        self.close()
        out = {}
        for s in self.serials:
            cmd = [sys.executable, "-m", "bgm.backends.health", s, "--url", self.url]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            out[s] = "1/1 evaluations passed" in r.stdout
        return out

    # ---------------------------------------------------------------- evaluation
    def _build(self, genomes, td):
        """Compile every genome to a ``.bin`` file and verify each; raises ``SafetyError`` if any is refused, so nothing
        unsafe is ever sent. Returns the file paths.

        Compiling runs in the backend's worker processes (``workers``; one process: in this one). Every bitstream gets
        the firmware interlock check (S3). With ``safety="fast"`` and a validated safety mask
        for this template (``bgm.chip.safety_mask``, built with ``bgm safety build``), a bitstream that differs from
        the mask's verified base only inside the mask needs no full decode; every other bitstream, and the first and
        every ``safety_sample``-th one, gets the full client verifier (S4, in parallel). Without a mask, every
        bitstream gets S3 + S4 as before (docs/guide/safety-checks.md)."""
        tasks = [(list(map(int, g)), os.path.join(td, f"c{i:04d}")) for i, g in enumerate(genomes)]
        if self._pool is not None and len(tasks) > 1:  # compile in the worker processes (WORKLOG item 15)
            chunk = max(1, len(tasks) // (4 * self.workers))
            paths = list(self._pool.map(_compile_one, tasks, chunksize=chunk))
        else:
            paths = []
            for g, path in tasks:
                ic, _ = self.mode.compile(self.template, g, clocked=self.clocked)
                paths.append(write_bin(ic, path))
        if self.safety == "fast" and not self._mask_loaded:
            from bgm.chip.safety_mask import load

            self._mask, self._mask_loaded = load(self.mode, self.clocked, self.verify_kw), True
            logging.getLogger("bgm.hw").info(
                "safety: %s", "fast check (validated mask)" if self._mask else "full check"
            )
        full, fast_ok = [], set()
        for p in paths:
            data = open(p, "rb").read()
            ok, why = firmware_check(data)
            if not ok:
                raise SafetyError(f"firmware interlock (S3) refused {p}: {why}")
            sampled = self._n_checked % self.safety_sample == 0
            self._n_checked += 1
            if self._mask is not None and self._mask.check(data):
                fast_ok.add(p)
                if not sampled:
                    self.counts["safety_fast"] += 1
                    continue
            full.append(p)
        check = functools.partial(verify_file, **self.verify_kw)
        ver = list(self._pool.map(check, full)) if self._pool else [check(p) for p in full]
        self.counts["safety_full"] += len(full)
        bad = [(p, v) for p, v in zip(full, ver) if not v[0]]
        if bad:
            agree = [p for p, _ in bad if p in fast_ok]
            if agree:  # the mask accepted a bitstream the full check refuses: the mask is wrong — stop everything
                raise SafetyError(
                    f"safety mask accepted {len(agree)} bitstream(s) the full check refuses, e.g. {bad[0]}"
                )
            raise SafetyError(f"interlock refused {len(bad)} bitstream(s), e.g. {bad[0]}")
        return paths

    # ---------------------------------------------------------------- patch uploads (WORKLOG item 15)
    patch_state = None  # the iCEFARM state for patch uploads (None: the backend's own state already supports them)
    patch_fw = 0  # the lowest firmware version (``fw=`` in the result line) that accepts patches

    def _patch_setup(self, upload: str):
        """Choose full or patch uploads (``upload``); patch uploads may need another iCEFARM state."""
        if upload not in ("full", "patch"):
            raise ValueError("upload must be 'full' or 'patch'")
        self.upload = upload
        if upload == "patch" and self.patch_state:
            self.state, self.old_state = self.patch_state, None
        self._base, self._base_on = None, set()  # the verified base bitstream; the boards known to hold it
        self.counts.update({"uploads_full": 0, "uploads_patch": 0, "patch_bytes": 0, "patch_refused": 0})

    def base_bitstream(self) -> bytes:
        """The base every board keeps for patch uploads: the template with the all-zero genome (the same base the
        safety mask is built on), checked once with the firmware interlock (S3) and the full client verifier (S4)."""
        if self._base is None:
            from bgm.chip.safety_mask import base_bitstream

            with tempfile.TemporaryDirectory(dir=self.workdir) as td:
                data = base_bitstream(self.mode, self.template, self.clocked, td)
                ok, why = firmware_check(data)
                p = os.path.join(td, "base.bin")
                open(p, "wb").write(data)
                ok2, why2 = verify_file(p, **self.verify_kw) if ok else (False, why)
            if not (ok and ok2):
                raise SafetyError(f"patch base refused: {why if not ok else why2}")
            self._base = data
        return self._base

    def _upload(self, paths, header, td) -> list:
        """Send verified files the configured way (full bitstreams, or patches); returns [(serial, result)]."""
        if self.upload == "patch" and os.environ.get("BGM_OLD_STATE_NAMES") != "1":  # rollback images: no patches
            return self.upload_patches(paths, header, td)
        return self._send(paths, header)

    def upload_patches(self, paths, header, td) -> list:
        """Send VERIFIED bitstream files as patches (firmware/common/patch.h): boards that do not hold the base get it
        first (a full upload with the same header; its result is discarded, but it must show a firmware that accepts
        patches — else this run falls back to full uploads), then each file goes as ``P n=.. base=.. crc=..`` + the
        records that turn the base into it. The board rebuilds the file, refuses it unless its CRC-32 matches (so it
        loads exactly the bytes verified here) and runs its interlock again. A refused patch (e.g. a board re-flashed
        by the worker lost its base) is re-sent as a full upload and every board gets the base again before the next
        batch. Returns [(serial, result)] in the order of ``paths``."""
        from bgm.chip import bram

        base = self.base_bitstream()
        need = [s for s in self.serials if s not in self._base_on]
        if need:
            bp = os.path.join(td, "base.bin")
            open(bp, "wb").write(base)
            got = self._send([bp] * len(need), header, targets=need)
            self.counts["uploads_full"] += len(need)
            old = [s for s, v in got if not (isinstance(v, dict) and int(v.get("fw", 0) or 0) >= self.patch_fw)]
            if old:
                logging.getLogger("bgm.hw").warning(
                    "boards %s run firmware without patch support (fw < %d): full uploads from now on", old,
                    self.patch_fw)  # fmt: skip
                self.upload = "full"
                return self._send(paths, header)
            self._base_on.update(need)
        files, heads = [], []
        for p in paths:
            data = open(p, "rb").read()
            patch = bram.make_patch(base, data)
            if len(patch) > PATCH_MAX:  # larger than the firmware's patch buffer: a full upload is cheaper anyway
                files.append(p)
                heads.append(header)
                continue
            pp = p + ".patch"
            open(pp, "wb").write(patch)
            files.append(pp)
            heads.append(header + bram.patch_line(base, data, patch))
            self.counts["patch_bytes"] += len(patch)
        res = self._send(files, header, headers=heads)
        redo = [i for i, (_, v) in enumerate(res) if isinstance(v, dict) and v.get("status") == "rejected"
                and str(v.get("reason", "")).startswith("patch")]  # fmt: skip
        full_now = [i for i, f in enumerate(files) if not f.endswith(".patch")]
        self.counts["uploads_patch"] += len(files) - len(full_now)
        if redo or full_now:  # a full upload replaces that board's base: all boards get the base again next batch
            self._base_on.clear()
        if redo:
            self.counts["patch_refused"] += len(redo)
            again = self._send([paths[i] for i in redo], header)
            for i, r in zip(redo, again):
                res[i] = r
        self.counts["uploads_full"] += len(redo) + len(full_now)
        return res

    def _send(self, paths, header, targets=None, headers=None):
        """Send verified files with ``header``: extend the reservation board by board, distribute the files round
        robin over the boards (or to ``targets``, one serial per file), wait for every result; returns
        [(serial, result)] in the order of ``paths``. ``headers`` (one per file) replaces ``header`` where a file needs
        its own (patch uploads). A missing result raises (it must never be scored)."""
        self.start()
        ext = None
        for _ in range(self.extend_tries):  # a board that is still flashing its state's firmware is not listed yet
            # one call per board: iCEFARM's ControlDatabase.extend returns only the first row (data[0]), so a
            # multi-serial call extends every board but lists just one (upstream bug, noted in journal 20, bgm hardware
            # rollout)
            ext = [x for x in self.serials if x in (self.client.extend([x]) or [])]
            if sorted(ext) == sorted(self.serials):
                break
            time.sleep(5)
        else:
            raise RuntimeError(f"reservation extension failed: {ext!r}")
        evs = []
        for i, p in enumerate(paths):  # the same file may appear several times (repeated measurements): keyed by id
            if targets is not None:
                s = targets[i]
            else:
                s = self.serials[self._rr % len(self.serials)]
                self._rr += 1
            evs.append(self.client.make_eval(s, p, headers[i] if headers is not None else header))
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
    patch_fw = 4  # clocked-digital-stream v4 (since 2026-12-15 in this state) accepts patches

    def configure(self, hz: int = 1_000_000, outs=None, upload: str = "patch"):
        """outs: FPGA pins to sample (multi-output mode of the firmware, formerly stream2); the client verifier (S4)
        then allows exactly these outputs. upload: ``patch`` (default since 2026-12-15, firmware version 4) sends each
        board the template's verified base once and then only the bytes in which a circuit differs from it
        (``upload_patches``: 0.061 instead of 0.231 s per circuit); ``full`` sends every 104,090-byte bitstream."""
        if hz not in STREAM_HZ:
            raise ValueError(f"hz in {STREAM_HZ}")
        self.hz = hz
        self.outs = [str(p) for p in outs] if outs else None
        if self.outs:
            self.verify_kw = {"outputs": output_cells(self.outs)}
        self._patch_setup(upload)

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
        """Evaluate genomes on a digital stimulus: one input bit per clock cycle, the output (and optionally further
        pins) sampled every cycle. Checks that each board returned exactly as many bits as were sent."""
        if need_trace:
            raise ValueError("hardware has no node traces")
        if any(ep.meta.get("reset") for ep in episodes):
            raise ValueError("per-episode register reset is not possible in one stream (use reset=stream)")
        bits = concat_inputs(episodes)
        header = stream_header(bits, self.hz, self.outs)
        with tempfile.TemporaryDirectory(dir=self.workdir) as td:
            out = []
            paths = self._build(genomes, td)
            for serial, v in self._upload(paths, header, td):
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
    """iCEFARM `variance` state: raw bitstream (no header), result = VarMax fitness (mean |Δ| of 500 ADC1 samples). The
    variance firmware has no on-board interlock: the client-side checks (firmware-interlock rule S3 and client
    verifier S4, always run here) are the protection."""

    state = "variance"

    def configure(self):
        """No options (iCEFARM's own variance firmware: full uploads only)."""
        self._patch_setup("full")

    def evaluate(self, genomes, stimulus, need_trace: bool = False) -> list[Evaluation]:
        """Evaluate genomes for the varmax task: the result is the variance fitness computed by iCEFARM's firmware."""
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
    patch_state = "timed-analog-measurement-patch"  # firmware v5 (patch uploads), WORKLOG item 15
    patch_fw = 5

    def configure(self, tonesrc: str = "gpout", report: str = "high", upload: str = "full"):
        """``tonesrc``: how the firmware generates the tone; ``report``: which segment measure is returned (default:
        high time); ``upload``: ``full`` (default) or ``patch`` (the state ``timed-analog-measurement-patch`` with
        firmware v5: the verified base once per board, then only the bytes that differ — ≈ 3.5× faster for short
        measuring windows, ≈ 12% for 1.1 s windows)."""
        self.tonesrc, self.report = tonesrc, report
        self._patch_setup(upload)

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
        """Evaluate genomes for an analog tone, varmax or frequency task: the stimulus's header line tells the
        firmware which timed segments to run; the measured segments go into ``info`` (plus the ADC variance fields
        for varmax). Checks that every expected segment arrived."""
        kind = getattr(stimulus, "kind", None)
        if kind not in ("tone", "varmax", "pulsecount"):
            raise ValueError(
                "timed-analog-measurement backend: analog tone, varmax or pulsecount/oscillation tasks only"
            )
        header = stimulus.header(self.clocked, report=self.report, tonesrc=self.tonesrc)
        with tempfile.TemporaryDirectory(dir=self.workdir) as td:
            out = []
            for serial, v in self._upload(self._build(genomes, td), header, td):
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
