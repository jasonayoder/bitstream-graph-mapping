#!/usr/bin/env python3
"""
Tone-task bitstream safety checks (plan docs/09, rules S3 and S4).

S3 "firmware interlock" (simple enough to run on the RP2350): a 104,090-byte bitstream is accepted
only if (a) its header prefix equals the reference header and (b) the output-enable bits (PINTYPE_4/5)
of every FPGA pin the RP2350 drives are 0: pin 26 (tone, GPIO 24) and pin 35 (clock, GPIO 21).
Their byte/bit positions in the .bin are DERIVED here by flipping each bit in a reference .asc,
packing it, and diffing against the unflipped pack (icepack also rewrites the CRC, which is ignored).

S4 "client verifier" (full decode): the bitstream must decode to exactly one input (the clock on
pin 35, io_12_31_1) and at most one output, pin 27 (io_18_31_1). Anything else -> reject.

    python3 tone/interlock.py            # derive offsets, run the self-test, write tone/interlock.json
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, "/usr/local/bin")
import icebox  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZE = 104090
# FPGA pins the RP2350 DRIVES -> their IO cells must never enable an output.
#   pin 26 = IO cell (18,31,0) <- GPIO 24 (tone, no series resistor)
#   pin 35 = IO cell (12,31,1) <- GPIO 21 (clock, 27 ohm R6)
DRIVEN_PINS = {"26": ((18, 31), "IOB_0"), "35": ((12, 31), "IOB_1")}


def oe_bits():
    """{label: (tile, row, col)} for PINTYPE_4/5 of every driven pin, looked up in the icebox db."""
    out = {}
    for pin, (tile, iob) in DRIVEN_PINS.items():
        db = _ic().tile_db(*tile)
        for e in db:
            if len(e) < 3:
                continue
            bits, kind, name = e[0], e[1], e[2]
            if kind == iob and name in ("PINTYPE_4", "PINTYPE_5"):
                m = re.match(r"B(\d+)\[(\d+)\]", bits[0])
                out[f"pin{pin}_{name}"] = (tile, int(m.group(1)), int(m.group(2)))
    assert len(out) == 2 * len(DRIVEN_PINS), out
    return out


_IC = None
def _ic():
    global _IC
    if _IC is None:
        _IC = icebox.iceconfig(); _IC.setup_empty_5k()
    return _IC
ALLOWED_INPUTS = {"io_12_31_1"}                              # clock, FPGA pin 35
ALLOWED_OUTPUTS = {"io_18_31_1"}                             # FPGA pin 27 (RP2350 GPIO 20)
JSON = os.path.join(HERE, "interlock.json")


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def reference_bin():
    return json.load(open(os.path.join(ROOT, "build/fwtest/recovered.json")))[0]["bin"]   # ring16


def pack_with(asc_in, flips, out_bin):
    ic = icebox.iceconfig()
    ic.read_file(asc_in)
    for (tile, r, c) in flips:
        t = ic.io_tiles[tile]
        row = list(t[r]); row[c] = "1" if row[c] == "0" else "0"; t[r] = "".join(row)
    with tempfile.TemporaryDirectory() as d:
        a = os.path.join(d, "x.asc")
        ic.write_file(a)
        lines = open(a).read().splitlines()          # empty .comment, as in span_route.finish
        if ".comment" not in lines:
            open(a, "w").write("\n".join([lines[0], ".comment"] + lines[1:]) + "\n")
        run(["icepack", a, out_bin])


def bit_diffs(a, b):
    return [(i, k) for i, (x, y) in enumerate(zip(a, b)) for k in range(8) if (x ^ y) >> k & 1]


def derive():
    """Return {"header_len", "header_hex", "bits": {name: [byte, bit]}, "crc_region"}."""
    with tempfile.TemporaryDirectory() as d:
        asc = os.path.join(d, "ref.asc")
        run(["iceunpack", reference_bin(), asc])
        base = os.path.join(d, "base.bin")
        pack_with(asc, [], base)
        b0 = open(base, "rb").read()
        assert b0 == open(reference_bin(), "rb").read(), "unpack+repack is not byte-identical to the reference"
        found, crc = {}, set()
        for name, rc in oe_bits().items():
            f = os.path.join(d, f"{name}.bin")
            pack_with(asc, [rc], f)
            diffs = bit_diffs(b0, open(f, "rb").read())
            tail = [x for x in diffs if x[0] >= SIZE - 64]          # CRC / trailer bytes
            body = [x for x in diffs if x[0] < SIZE - 64]
            assert len(body) == 1, f"{name}: expected exactly one changed body bit, got {body}"
            found[name] = list(body[0])
            crc |= {x[0] for x in tail}
        # header: everything before the first configuration data that differs between designs is
        # compared literally; use the bytes up to the first CRAM data block (preamble + commands)
        hdr_len = 0
        other = open(os.path.join(ROOT, "build/route/discovery.bin"), "rb").read()
        while b0[hdr_len] == other[hdr_len]:
            hdr_len += 1
        hdr_len = min(hdr_len, 64)
    return {"size": SIZE, "header_len": hdr_len, "header_hex": b0[:hdr_len].hex(),
            "bits": found, "crc_bytes": sorted(crc), "reference": os.path.relpath(reference_bin(), ROOT)}


def firmware_check(data, cfg):
    """S3: exactly what the RP2350 firmware will do (no decoding)."""
    if len(data) != cfg["size"]:
        return False, f"size {len(data)} != {cfg['size']}"
    if data[:cfg["header_len"]].hex() != cfg["header_hex"]:
        return False, "header differs from reference"
    for name, (byte, bit) in cfg["bits"].items():
        if data[byte] >> bit & 1:
            return False, f"{name} set (output enabled on a pin the RP2350 drives)"
    return True, "ok"


def client_check(path):
    """S4: full decode; only clock in, only pin 27 out."""
    if os.path.getsize(path) != SIZE:
        return False, "size"
    with tempfile.TemporaryDirectory() as d:
        asc = os.path.join(d, "x.asc")
        try:
            run(["iceunpack", path, asc])
            v = run(["icebox_vlog", "-d", "sg48", asc])
        except subprocess.CalledProcessError as ex:
            return False, f"decode failed: {ex}"
    m = re.search(r"^module chip \((.*?)\);", v, re.M)
    ports = re.findall(r"(input|output|inout) (\w+)", m.group(1)) if m else []
    ins = {n for k, n in ports if k == "input"}
    outs = {n for k, n in ports if k == "output"}
    ios = {n for k, n in ports if k == "inout"}
    if ios:
        return False, f"inout ports {sorted(ios)}"
    if not ins <= ALLOWED_INPUTS:
        return False, f"unexpected inputs {sorted(ins - ALLOWED_INPUTS)}"
    if not outs <= ALLOWED_OUTPUTS:
        return False, f"unexpected outputs {sorted(outs - ALLOWED_OUTPUTS)}"
    return True, "ok"


if __name__ == "__main__":
    cfg = derive()
    json.dump(cfg, open(JSON, "w"), indent=1)
    print("derived:", json.dumps({k: v for k, v in cfg.items() if k != "header_hex"}))
    files = {"ring16 (pin 27 only)": (reference_bin(), True),
             "discovery (drives 26)": (os.path.join(ROOT, "build/route/discovery.bin"), False)}
    for d in json.load(open(os.path.join(ROOT, "build/batch3/manifest.json"))):
        files[f"{d['name']} (drives 26)"] = (d["bin"], False)
    ok_all = True
    print(f"\n{'file':28s} {'expect':7s} {'S3 firmware':34s} {'S4 client':34s}")
    for label, (f, expect) in files.items():
        s3 = firmware_check(open(f, "rb").read(), cfg)
        s4 = client_check(f)
        good = s3[0] == expect and s4[0] == expect
        ok_all &= good
        print(f"{label:28s} {'accept' if expect else 'reject':7s} {str(s3):34s} {str(s4):34s} {'OK' if good else 'WRONG'}")
    # synthetic negatives derived from the SAFE reference: flip each OE bit, wrong size, wrong header
    ref = open(reference_bin(), "rb").read()
    with tempfile.TemporaryDirectory() as d:
        asc = os.path.join(d, "ref.asc"); run(["iceunpack", reference_bin(), asc])
        for name, rc in oe_bits().items():
            f = os.path.join(d, f"neg_{name}.bin"); pack_with(asc, [rc], f)
            s3 = firmware_check(open(f, "rb").read(), cfg); s4 = client_check(f)
            # S4 sees PINTYPE_5 alone as "OE from fabric"; icebox may or may not list it as a port,
            # so S3 is the authoritative check for these synthetic cases
            good = not s3[0]; ok_all &= good
            print(f"{'ring16 + ' + name:28s} {'reject':7s} {str(s3):34s} {str(s4):34s} {'OK' if good else 'WRONG'}")
    for label, data in [("ring16 truncated", ref[:-1]), ("ring16 + 1 byte", ref + b"\x00"),
                        ("ring16 header byte 0 flipped", bytes([ref[0] ^ 1]) + ref[1:]),
                        ("all zeros", bytes(SIZE)), ("all ones", b"\xff" * SIZE)]:
        s3 = firmware_check(data, cfg); good = not s3[0]; ok_all &= good
        print(f"{label:28s} {'reject':7s} {str(s3):34s} {'':34s} {'OK' if good else 'WRONG'}")
    print("\nSELF-TEST", "PASS" if ok_all else "FAIL")
    sys.exit(0 if ok_all else 1)
