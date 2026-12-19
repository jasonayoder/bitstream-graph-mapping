"""bgm as a remote iCEFARM client (e.g. from a GLaDOS runner): iCEFARM hands out worker addresses as the worker
registered them (``http://localhost:8081`` on yatima), which only works on the same machine; ``worker_url_for``
rewrites them to the control server's host when that server is remote, and leaves local runs untouched."""

from __future__ import annotations

from bgm.backends.icefarm import worker_url_for

YATIMA = "http://yatima.csse.rose-hulman.edu:8080"


def test_remote_control_rewrites_a_local_worker():
    """A local worker address becomes the control server's host with the worker's own port."""
    assert worker_url_for(YATIMA, "http://localhost:8081") == "http://yatima.csse.rose-hulman.edu:8081"
    assert worker_url_for("http://137.112.40.205:8080", "http://127.0.0.1:8081") == "http://137.112.40.205:8081"


def test_local_control_and_remote_workers_unchanged():
    """On yatima itself (local control) and for workers that registered a real address nothing changes."""
    assert worker_url_for("http://localhost:8080", "http://localhost:8081") == "http://localhost:8081"
    assert worker_url_for(YATIMA, "http://other-host:8081") == "http://other-host:8081"


def test_ipv6_control_host():
    """An IPv6 control host is bracketed in the rewritten address."""
    assert worker_url_for("http://[2620:e7:0:1128::10df]:8080", "http://localhost:8081") == (
        "http://[2620:e7:0:1128::10df]:8081"
    )
