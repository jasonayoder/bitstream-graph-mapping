"""The fast safety check end to end on a small fabric (needs IceStorm): a mask is built and validated, compiled genomes
pass it, unsafe changes do not, a changed template invalidates it, and the hardware backends use it — S3 always, the
full check (S4) on samples and on anything outside the mask, and a stop if the two ever disagree
(docs/guide/safety-checks.md)."""

from __future__ import annotations

import os
import random
import tempfile

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
pytest.importorskip("icebox")


def _small_mode():
    """A 3x3 twoin grid next to the pins (input clamped at one corner, output fixed at the other)."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", cols=[17, 16, 15], rows=[30, 29, 28], in_node=(0, 0), out_node=(2, 2), clamp_input=True,
                    inputs="news_own_zero")  # fmt: skip


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Build the small mode's clocked mask into a temporary safety cache."""
    from bgm.chip import safety_mask as S

    old = S.SAFETY_DIR
    S.SAFETY_DIR = str(tmp_path_factory.mktemp("safety"))
    m = _small_mode()
    sm = S.build(m, True, n_random=100, n_validate=10, n_bram=3, workers=2, log=lambda *a: None)
    yield m, sm
    S.SAFETY_DIR = old


def test_build_is_validated(built):
    """The build validated itself: pins' output-enable bits and random outside bits refused, fast and full agree."""
    _, sm = built
    v = sm.meta["validation"]
    assert sm.meta["validated"] and v["pin_enable_bits_refused"] == 4 and v["outside_bits_refused"] == 500
    assert v["random_genomes_fast_and_full_agree"] == "10/10"
    assert set(sm.meta["changeable_by_tile_type"]) <= {"logic", "io"}
    assert sm.meta["bram_data_bytes"] == 15360 and v["random_bram_contents_accepted_by_both"] == "3/3"


def test_compiled_genomes_pass_and_unsafe_bits_do_not(built):
    """Fresh random genomes fall inside the mask; setting an output-enable bit of pin 26 or 35 does not."""
    from bgm.chip.interlock import interlock_config
    from bgm.phenotype.pack import write_bin

    m, sm = built
    tpl, rnd = m.template(), random.Random(5)
    with tempfile.TemporaryDirectory() as td:
        for i in range(20):
            ic, _ = m.compile(tpl, m.random_genome(rnd), clocked=True)
            assert sm.check(open(write_bin(ic, os.path.join(td, f"g{i}")), "rb").read())
    for byte, bit in interlock_config()["bits"].values():
        bad = bytearray(sm.base.tobytes())
        bad[byte] |= 1 << bit
        assert not sm.check(bytes(bad))


def test_bram_contents_pass_but_bram_tile_bits_do_not(built):
    """Circuits with new block-RAM contents pass the fast check (mask version 2); a bit of a RAM tile's
    configuration, outside the BRAM data bytes, does not."""
    from bgm.chip import bram
    from bgm.phenotype.pack import write_bin

    m, sm = built
    tpl, rnd = m.template(), random.Random(8)
    with tempfile.TemporaryDirectory() as td:
        for i in range(5):
            data = open(write_bin(m.compile(tpl, m.random_genome(rnd), clocked=True)[0], os.path.join(td, f"g{i}")),
                        "rb").read()  # fmt: skip
            assert sm.check(bram.random_bram(data, rnd, fraction=(1.0, 0.01)[i % 2]))
    ic = m.compile(tpl, [0] * m.genome_length, clocked=True)[0]
    (x, y), rows = next(iter(ic.ramb_tiles.items()))
    rows[0] = ("1" if rows[0][0] == "0" else "0") + rows[0][1:]  # one RAM tile configuration bit
    with tempfile.TemporaryDirectory() as td:
        data = open(write_bin(ic, os.path.join(td, "ramcfg")), "rb").read()
    assert data != sm.base.tobytes() and not sm.check(data)


def test_load_and_changed_template(built, monkeypatch):
    """The stored mask loads for the same template; if the template compiled to a different base it does not."""
    from bgm.chip import safety_mask as S

    m, _ = built
    assert S.load(m, True) is not None
    assert S.load(m, False) is None  # no clockless mask built
    monkeypatch.setattr(S, "base_bitstream", lambda *a, **k: b"\x00" * 104090)
    assert S.load(m, True) is None


def test_backend_uses_mask_samples_and_stops_on_disagreement(built, monkeypatch):
    """The backend: S3 on all; the first bitstream (sample) gets the full check, the rest are cleared by the mask; if
    the full check refuses a bitstream the mask accepted, SafetyError stops everything."""
    import bgm.backends.icefarm as I

    m, _ = built
    be = I.ClockedDigitalStreamBackend(m, serials=["X"], workers=1, health_check=False,
                                       client_factory=lambda *a: None, safety_sample=1000)  # fmt: skip
    rnd = random.Random(9)
    with tempfile.TemporaryDirectory() as td:
        be._build([m.random_genome(rnd) for _ in range(6)], td)
    assert be.counts["safety_full"] == 1 and be.counts["safety_fast"] == 5
    be._n_checked = 0  # next batch starts with a sampled bitstream again
    monkeypatch.setattr(I, "verify_file", lambda p, **kw: (False, "test: pretend S4 refuses"))
    with tempfile.TemporaryDirectory() as td, pytest.raises(I.SafetyError, match="safety mask accepted"):
        be._build([m.random_genome(rnd) for _ in range(3)], td)


def test_backend_full_mode_checks_everything(built):
    """``safety="full"``: every bitstream gets the full check (the behaviour before the fast check)."""
    import bgm.backends.icefarm as I

    m, _ = built
    be = I.ClockedDigitalStreamBackend(m, serials=["X"], workers=1, health_check=False,
                                       client_factory=lambda *a: None, safety="full")  # fmt: skip
    with tempfile.TemporaryDirectory() as td:
        be._build([m.random_genome(random.Random(3)) for _ in range(3)], td)
    assert be.counts["safety_full"] == 3 and be.counts["safety_fast"] == 0
