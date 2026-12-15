"""Hardware backends against a fake iCEFARM client (no boards): build -> S3/S4 -> send -> parse; round robin over
boards; refusal stops before anything is sent; reservation-extension failure stops; runner health checks."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
pytest.importorskip("icebox")


@dataclass
class _Res:
    serial: str
    evaluation: object
    value: object


class FakeClient:
    """Answers with the Step() model output (stream) or fixed segments (tone)."""

    instances: list = []

    def __init__(self, state, url, name, logger, mode=None, extend_ok=True):
        self.state, self.sent, self.extend_ok, self.stopped = state, [], extend_ok, False
        self.mode = mode
        FakeClient.instances.append(self)

    def reserve_serials(self, serials):
        self.serials = list(serials)
        return list(serials)

    def extend(self, serials):
        return list(serials) if self.extend_ok else []

    def make_eval(self, serial, path, header):
        import uuid

        return type("E", (), {"id": str(uuid.uuid4()), "serial": serial, "path": path, "header": header})()

    def evaluateEvaluations(self, evs, result_timeout=60):
        from bgm.backends.icefarm import stream_encode
        from bgm.models.step import simulate
        from bgm.phenotype.pack import read_bin

        for e in evs:
            self.sent.append((e.serial, e.path))
            assert open(e.path, "rb").read()  # a real bitstream was written
            if self.state in ("stream", "clocked-digital-stream"):  # current name, or the former one (rollback)
                hdr = dict(kv.split("=") for kv in e.header.split()[1:])
                n = int(hdr["n"])
                bits = [(int(hdr["bits"][i // 4], 16) >> (i % 4)) & 1 for i in range(n)]
                assert read_bin(e.path, "/tmp") is not None
                out = simulate(self.mode.decode(self.mode._last_genomes[e.path.split("/")[-1]]), bits).outputs["out"]
                yield _Res(e.serial, e, {"status": "ok", "n": n, "hz": 1000000, "out": stream_encode(out)})
            else:
                segs = [
                    {"tone": t[0], "dur_us": 1000, "high_us": 500, "edges": 3}
                    for t in e.header.split("seq=")[1].strip().split(",")
                ]
                yield _Res(e.serial, e, {"status": "ok", "segments": segs})

    def stop(self):
        self.stopped = True


def _backend(name, mode, serials=("S1", "S2"), extend_ok=True, **kw):
    from bgm.backends import get_backend

    def factory(state, url, nm, lg):
        return FakeClient(state, url, nm, lg, mode=mode, extend_ok=extend_ok)

    if name in ("stream", "clocked-digital-stream"):
        kw.setdefault("upload", "full")  # this fake board answers full uploads only (patches: test_firmware_patch.py)
    return get_backend(
        name, mode=mode, serials=list(serials), client_factory=factory, workers=1, health_check=False, **kw
    )


def _track(mode):
    """Record genome by bitstream file name (the fake client simulates the genome it received)."""
    orig = mode.compile
    mode._last_genomes = {}
    counter = {"i": 0}

    def compile(t, g, clocked=True):
        mode._last_genomes[f"c{counter['i'] % 10000:04d}.bin"] = list(g)
        counter["i"] += 1
        return orig(t, g, clocked)

    mode.compile = compile
    return counter


def test_stream_backend_round_robin_and_model_equal():
    import random

    from bgm.modes import get_mode
    from bgm.tasks import get_task

    m = get_mode("twoin", preset="fabric8")
    t = get_task("delay-line", d=2, train_episodes=2, cycles=32)
    be = _backend("stream", m)
    eps = t.stimulus("train", 1)
    rnd = random.Random(1)
    gs = [m.random_genome(rnd) for _ in range(4)]
    counter = _track(m)
    counter["i"] = 0
    evs = be.evaluate(gs, eps)
    cl = FakeClient.instances[-1]
    assert [s for s, _ in cl.sent] == ["S1", "S2", "S1", "S2"]
    assert [e.info["serial"] for e in evs] == ["S1", "S2", "S1", "S2"]
    from bgm.models.step import simulate
    from bgm.tasks.base import concat_inputs

    for g, e in zip(gs, evs):
        assert e.outs == simulate(m.decode(g), concat_inputs(eps)).outputs["out"]
    be.close()
    assert cl.stopped


def test_refusal_sends_nothing(monkeypatch):
    import bgm.backends.icefarm as H
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    m = get_mode("twoin", preset="fabric8")
    be = _backend("stream", m)
    monkeypatch.setattr(H, "verify_file", lambda p: (False, "S4: unexpected outputs ['io_18_31_0']"))
    with pytest.raises(H.SafetyError):
        be.evaluate([m.constant_genome(0)], get_task("delay-line").stimulus("train", 1))
    assert be.client is None or not be.client.sent


def test_extend_failure_stops():
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    m = get_mode("twoin", preset="fabric8")
    be = _backend("stream", m, extend_ok=False)
    be.extend_tries = 1
    with pytest.raises(RuntimeError, match="extension"):
        be.evaluate([m.constant_genome(0)], get_task("delay-line", cycles=16, train_episodes=1).stimulus("train", 1))
    assert not FakeClient.instances[-1].sent


def test_tone_backend_parses_segments():
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    m = get_mode("thompson")
    t = get_task("tone-analog")
    be = _backend("tone", m, serials=("S1",))
    stim = t.stimulus("train", 1, 0)
    (e,) = be.evaluate([m.wire_genome()], stim)
    assert len(e.info["segments"]) == len(stim.seq)
    assert t.score_evaluation(stim, e).metrics["diff"] == 0
