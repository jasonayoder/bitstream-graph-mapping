"""The multi-output probe (milestone M7) for the clocked-digital-stream firmware's multi-output mode (formerly stream2):
read-back netlist, the safety checks (firmware interlock S3, client verifier S4) with the multi-output pin set (and
refusal by the single-output client verifier), the stream header/parser, and the logic in a yosys simulation of the
bitstream."""

from __future__ import annotations

import os
import shutil
import subprocess

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
pytest.importorskip("icebox")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_probe_verifies(tmp_path):
    from bgm.chip.interlock import output_cells, verify_file
    from bgm.phenotype.pack import read_bin, write_bin
    from bgm.phenotype.probe import PROBE_OUTPUTS, build_probe
    from bgm.phenotype.verify import verify_netlist
    from bgm.route.nets import contention

    ic, net = build_probe()
    b = write_bin(ic, str(tmp_path / "probe"))
    rt = read_bin(b, str(tmp_path))
    assert verify_netlist(rt, net) == [] and not contention(rt)
    assert verify_file(b, outputs=output_cells(list(PROBE_OUTPUTS))) == (True, "ok")
    assert not verify_file(b)[0]


def test_stream2_parser_and_firmware_host_test(tmp_path):
    src = os.path.join(ROOT, "firmware", "clocked-digital-stream", "host_test.c")
    if not shutil.which("gcc"):
        pytest.skip("gcc missing")
    exe = tmp_path / "host"
    subprocess.run(["gcc", "-O2", "-o", str(exe), src], check=True)
    lines = "S hz=1000000 n=4 bits=5 outs=27,18\nS hz=1000000 n=4 bits=5 outs=26\nS hz=1000000 n=4 bits=5 outs=35\n"
    out = subprocess.run(
        [str(exe), "parse"], input=lines, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    assert out[0].startswith("OK") and out[0].endswith("outs=27:20,18:27")
    assert out[1] == "INVALID outs" and out[2] == "INVALID outs"


@pytest.mark.skipif(not shutil.which("yosys"), reason="yosys missing")
def test_probe_logic_in_yosys(tmp_path):
    from bgm.phenotype.pack import write_asc
    from bgm.phenotype.probe import build_probe

    ic, _ = build_probe()
    asc = write_asc(ic, str(tmp_path / "probe.asc"))
    (tmp_path / "p.pcf").write_text(
        "set_io clk 35\nset_io i26 26\nset_io q27 27\nset_io q18 18\nset_io q9 9\nset_io q19 19\n"
    )
    chip = subprocess.run(
        [os.path.join(bgm.chip.env.ICEBOX_PATH, "icebox_vlog"), "-p", str(tmp_path / "p.pcf"), asc],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    (tmp_path / "chip.v").write_text(chip)
    (tmp_path / "tb.v").write_text("""module tb(input clk);
  reg [31:0] pat = 32'b1011_0011_1000_1110_0101_1100_0110_1001;
  reg [5:0] t = 0;
  always @(negedge clk) t <= t + 1;
  wire i26 = pat[t[4:0]];
  wire q27, q18, q9, q19;
  chip u(.clk(clk), .i26(i26), .q27(q27), .q18(q18), .q9(q9), .q19(q19));
endmodule
""")
    vcd = tmp_path / "p.vcd"
    subprocess.run(
        [
            "yosys",
            "-q",
            "-p",
            f"read_verilog {tmp_path}/chip.v {tmp_path}/tb.v; hierarchy -top tb; proc; "
            f"flatten; sim -clock clk -n 60 -vcd {vcd}",
        ],
        check=True,
    )
    tr = vcd_traces(str(vcd))
    keys = set().union(*[set(s) for s in tr])

    def k(n):
        return next(x for x in keys if x.split(".")[-1] == n)

    cur, rows = {}, []
    for s in tr:
        cur.update(s)
        rows.append(dict(cur))
    names = ["i26", "q27", "q18", "q9", "q19"]
    samples = [
        [int(r[k(n)] == "1") for n in names] for i, r in enumerate(rows) if i >= 2 and i % 2 == 0
    ]  # rising edges
    prev9 = None
    for x, q27, q18, q9, q19 in samples:
        assert q27 == x and q18 == 1 - x and q9 == x and (prev9 is None or q19 == prev9)
        prev9 = q9
    assert len(samples) >= 50


def vcd_traces(path):
    """Read a VCD waveform file (yosys `sim -vcd`) into a list of {signal name: value} snapshots, one per time step.
    Copied from the legacy research code (graph_asc.vcd_traces, 2026-12-12) so this test no longer imports legacy/."""
    from collections import defaultdict

    ids, vals, seq = defaultdict(list), {}, []
    with open(path) as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == "$var":
                ids[p[3]].append(p[4])
            elif p[0].startswith("#"):
                if vals:
                    seq.append(dict(vals))
            elif p[0][0] == "b" and len(p) == 2:
                for n in ids.get(p[1], []):
                    vals[n] = p[0][1:]
            elif p[0][0] in "01xz" and len(p) == 1:
                for n in ids.get(p[0][1:], []):
                    vals[n] = p[0][0]
    seq.append(dict(vals))
    return seq
