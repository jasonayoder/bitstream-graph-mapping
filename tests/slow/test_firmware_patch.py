"""Firmware version 4 (patch uploads and the on-board BRAM bench) against bgm, on real compiled bitstreams (needs
IceStorm and gcc): the firmware's patch.h, compiled on the PC by host_test.c, must rebuild exactly the bytes bgm
verified and refuse everything else; its bench may change only BRAM data and the checksum; the stored BRAM layout must
match what IceStorm derives; and the digital backend's patch upload must deliver exactly the verified bitstreams,
falling back to full uploads when a board lost its base (WORKLOG item 15, docs/guide/safety-checks.md)."""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import uuid
from dataclasses import dataclass

import numpy as np
import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
pytest.importorskip("icebox")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FW = os.path.join(ROOT, "firmware", "clocked-digital-stream")


def _small_mode():
    """A 3x3 twoin grid next to the pins (as in the safety-mask tests)."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", cols=[17, 16, 15], rows=[30, 29, 28], in_node=(0, 0), out_node=(2, 2), clamp_input=True,
                    inputs="news_own_zero")  # fmt: skip


@pytest.fixture(scope="module")
def bins(tmp_path_factory):
    """The base (all-zero genome) and 6 random circuits of the small mode, as .bin files."""
    from bgm.phenotype.pack import write_bin

    td = tmp_path_factory.mktemp("bins")
    m = _small_mode()
    tpl, rnd = m.template(), random.Random(7)
    gs = [[0] * m.genome_length] + [m.random_genome(rnd) for _ in range(6)]
    return [write_bin(m.compile(tpl, g, clocked=True)[0], str(td / f"g{i}")) for i, g in enumerate(gs)]


@pytest.fixture(scope="module")
def host(tmp_path_factory):
    """host_test.c compiled with the firmware's headers."""
    if not shutil.which("gcc"):
        pytest.skip("gcc missing")
    exe = tmp_path_factory.mktemp("host") / "host_test"
    subprocess.run(["gcc", "-O2", "-I", FW, "-o", str(exe), os.path.join(FW, "host_test.c")], check=True)
    return str(exe)


def _run(*args) -> str:
    return subprocess.run(list(args), capture_output=True, text=True, check=True).stdout.strip()


def test_layout_matches_icestorm(bins):
    """The stored layout (and so the firmware's bram_layout.h) is what IceStorm derives from a compiled circuit, and
    every compiled circuit has a valid checksum and the expected BRAM section."""
    from bgm.chip import bram

    lo = bram.derive_layout(bins[1])
    stored = bram.layout()
    for k in ("size", "crc_start", "crc_bytes", "bram_runs", "bram_bytes", "bram_commands"):
        assert lo[k] == stored[k], k
    for b in bins:
        data = open(b, "rb").read()
        assert bram.crc_ok(data) and bram.structure_ok(data)


def test_firmware_patch_rebuilds_exactly(bins, host, tmp_path):
    """For every circuit, the firmware's patch path rebuilds the exact bytes from base + patch; a wrong base CRC, a
    wrong result CRC, and a patch that sets a protected pin's output-enable bit are refused."""
    from bgm.chip import bram
    from bgm.chip.interlock import interlock_config

    base = open(bins[0], "rb").read()
    for b in bins[1:]:
        new = open(b, "rb").read()
        p = bram.make_patch(base, new)
        (tmp_path / "p.bin").write_bytes(p)
        line = bram.patch_line(base, new, p).strip()
        out = str(tmp_path / "o.bin")
        assert _run(host, "patch", bins[0], str(tmp_path / "p.bin"), line, out) == "PATCH OK"
        assert open(out, "rb").read() == new
        wrong_base = line.replace(f"base={bram.crc32(base):08x}", "base=00000000")
        assert _run(host, "patch", bins[0], str(tmp_path / "p.bin"), wrong_base, out) == "PATCH REJECT base"
        wrong_crc = line.replace(f"crc={bram.crc32(new):08x}", "crc=00000000")
        assert _run(host, "patch", bins[0], str(tmp_path / "p.bin"), wrong_crc, out) == "PATCH REJECT crc"
    byte, bit = next(iter(interlock_config()["bits"].values()))
    bad = bytearray(base)
    bad[byte] |= 1 << bit
    bram.fix_crc(bad)
    p = bram.make_patch(base, bytes(bad))
    (tmp_path / "p.bin").write_bytes(p)
    line = bram.patch_line(base, bytes(bad), p).strip()
    assert _run(host, "patch", bins[0], str(tmp_path / "p.bin"), line, str(tmp_path / "o.bin")).startswith(
        "PATCH REJECT interlock"
    )


def test_firmware_bench_touches_only_bram(bins, host, tmp_path):
    """The bench's BRAM change: only BRAM data bytes and the checksum differ, the checksum is valid, and the result
    passes the interlock; a base whose BRAM section is not as expected is refused."""
    from bgm.chip import bram
    from bgm.chip.interlock import firmware_check

    base = open(bins[1], "rb").read()
    m, crc = bram.bram_data_mask(), set(bram.layout()["crc_bytes"])
    for nbytes in (2, 512, 15360):
        out = str(tmp_path / f"b{nbytes}.bin")
        assert _run(host, "bench", bins[1], "11", str(nbytes), out).startswith("BENCH OK")
        new = open(out, "rb").read()
        d = np.flatnonzero(np.frombuffer(new, np.uint8) != np.frombuffer(base, np.uint8))
        assert all(m[k] or k in crc for k in d) and len(d) >= 0.97 * nbytes  # ~1/256 random bytes equal
        assert bram.crc_ok(new) and firmware_check(new)[0]
    broken = bytearray(base)
    broken[bram.layout()["bram_commands"][1][0]] ^= 0xFF
    (tmp_path / "broken.bin").write_bytes(bytes(broken))
    got = _run(host, "bench", str(tmp_path / "broken.bin"), "1", "2", str(tmp_path / "x.bin"))
    assert got == "BENCH REJECT structure"


def test_firmware_line_parsers(host):
    """P and R lines: valid ones parse, out-of-range or malformed ones are refused."""
    lines = "P n=100 base=0123abcd crc=ffffffff\nP n=3 base=0123abcd crc=ffffffff\nP n=9 base=xyz crc=ffffffff\n"
    lines += "R k=10 seed=1 bytes=512\nR k=0 seed=1 bytes=5\nR k=1 seed=1 bytes=15361\n"
    out = subprocess.run([host, "pline"], input=lines, capture_output=True, text=True, check=True).stdout.splitlines()
    assert out[0] == "OK n=100 base=0123abcd crc=ffffffff" and out[1].startswith("INVALID")
    assert out[2].startswith("INVALID") and out[3] == "OK k=10 seed=1 bytes=512"
    assert out[4].startswith("INVALID") and out[5].startswith("INVALID")


# ---------------------------------------------------------------- the backend's patch upload, with a fake board
@dataclass
class _Res:
    serial: str
    evaluation: object
    value: object


class FirmwareV4Client:
    """A fake iCEFARM client whose boards behave like firmware version 4: a full upload becomes the base, a patch is
    rebuilt and checked against both CRC-32s. Records every bitstream a board would have loaded."""

    def __init__(self, state, *a, lose_base_on=None, fw=4):
        self.state, self.bases, self.loaded, self.lose, self.fw = state, {}, [], lose_base_on, fw
        self.n_patch = self.n_full = 0

    def reserve_serials(self, serials):
        return list(serials)

    def extend(self, serials):
        return list(serials)

    def make_eval(self, serial, path, header):
        return type("E", (), {"id": str(uuid.uuid4()), "serial": serial, "path": path, "header": header})()

    def evaluateEvaluations(self, evs, result_timeout=60):
        from bgm.chip import bram

        for e in evs:
            lines = e.header.strip().split("\n")
            n = int(dict(kv.split("=") for kv in lines[0].split()[1:])["n"])
            body = open(e.path, "rb").read()
            if len(lines) > 1:  # S line + P line + patch
                self.n_patch += 1
                kv = dict(x.split("=") for x in lines[1].split()[1:])
                if self.lose == e.serial:  # this board was re-flashed: base lost
                    self.bases.pop(e.serial, None)
                    self.lose = None
                base = self.bases.get(e.serial)
                if base is None or f"{bram.crc32(base):08x}" != kv["base"]:
                    yield _Res(e.serial, e, {"status": "rejected", "pulses": 0, "reason": "patch base"})
                    continue
                data = bram.apply_patch(base, body)
                assert f"{bram.crc32(data):08x}" == kv["crc"]
            else:
                self.n_full += 1
                data = body
                self.bases[e.serial] = data
            self.loaded.append(data)
            ok = {"status": "ok", "n": n, "hz": 1000000, "out": "0" * ((n + 3) // 4)}
            if self.fw:
                ok["fw"] = self.fw
            yield _Res(e.serial, e, ok)

    def stop(self):
        pass


def test_backend_patch_upload_delivers_verified_bitstreams(tmp_path):
    """Patch mode: each board gets the base once, then patches; every circuit a board loads is exactly a verified
    bitstream; a board that lost its base gets the circuit as a full upload, and all boards get the base again."""
    from bgm.backends.icefarm import ClockedDigitalStreamBackend
    from bgm.tasks import get_task

    m = _small_mode()
    clients = []

    def factory(state, *a):
        clients.append(FirmwareV4Client(state, lose_base_on="S2" if not clients else None))
        return clients[-1]

    be = ClockedDigitalStreamBackend(m, serials=["S1", "S2"], workers=1, health_check=False, client_factory=factory,
                                     workdir=str(tmp_path))  # fmt: skip
    assert be.upload == "patch" and be.icefarm_state() == "clocked-digital-stream"  # the default since 2026-12-15
    eps = get_task("delay-line", d=1, train_episodes=1, cycles=16).stimulus("train", 1)
    rnd = random.Random(4)
    built = []
    orig = be._build

    def spy(genomes, td):
        paths = orig(genomes, td)
        built.extend(open(p, "rb").read() for p in paths)
        return paths

    be._build = spy
    evs = be.evaluate([m.random_genome(rnd) for _ in range(4)], eps)
    assert len(evs) == 4
    c = clients[-1]
    loaded_circuits = [d for d in c.loaded if d != be.base_bitstream()]
    assert sorted(loaded_circuits) == sorted(built)  # every circuit loaded = a verified bitstream, nothing else
    assert be.counts["patch_refused"] == 2 and be.counts["uploads_patch"] == 4  # both of board S2's patches
    evs = be.evaluate([m.random_genome(rnd) for _ in range(4)], eps)  # next batch: bases re-sent, all patches accepted
    assert be.counts["patch_refused"] == 2 and be.counts["uploads_patch"] == 8
    be.close()


def test_backend_falls_back_to_full_uploads_on_old_firmware(tmp_path):
    """A board whose firmware does not report ``fw=`` >= 4 (e.g. after a rollback to version 3) never gets a patch:
    after the base upload the run switches to full uploads."""
    from bgm.backends.icefarm import ClockedDigitalStreamBackend
    from bgm.tasks import get_task

    m = _small_mode()
    clients = []

    def factory(state, *a):
        clients.append(FirmwareV4Client(state, fw=0))
        return clients[-1]

    be = ClockedDigitalStreamBackend(m, serials=["S1"], workers=1, health_check=False, client_factory=factory,
                                     workdir=str(tmp_path))  # fmt: skip
    eps = get_task("delay-line", d=1, train_episodes=1, cycles=16).stimulus("train", 1)
    evs = be.evaluate([m.random_genome(random.Random(2)) for _ in range(3)], eps)
    assert len(evs) == 3 and be.upload == "full" and clients[-1].n_patch == 0
    be.close()


def test_analog_patch_option_uses_the_v5_state():
    """Analog backends upload in full by default; ``upload: patch`` reserves the state with firmware v5."""
    from bgm.backends.icefarm import TimedAnalogMeasurementBackend

    m = _small_mode()
    full = TimedAnalogMeasurementBackend(m, serials=["S1"], workers=1, health_check=False, client_factory=None)
    patch = TimedAnalogMeasurementBackend(m, serials=["S1"], workers=1, health_check=False, client_factory=None,
                                          upload="patch")  # fmt: skip
    assert full.icefarm_state() == "timed-analog-measurement" and full.upload == "full"
    assert patch.icefarm_state() == "timed-analog-measurement-patch" and patch.patch_fw == 5
    with pytest.raises(ValueError):
        TimedAnalogMeasurementBackend(m, serials=["S1"], workers=1, health_check=False, upload="zip")


def test_firmware_copies_of_patch_code_are_current():
    """Each firmware family's patch.h equals firmware/common/patch.h (copied by gen_patch_files.py, never edited)."""
    src = open(os.path.join(ROOT, "firmware", "common", "patch.h")).read()
    for fam in ("clocked-digital-stream", "timed-analog-measurement"):
        assert open(os.path.join(ROOT, "firmware", fam, "patch.h")).read() == src, fam
