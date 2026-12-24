"""The fast safety check: a bitstream may differ from a fully verified template only in bits a genome can change.

Why: the client verifier (rule S4, ``bgm.chip.interlock.client_check``) decodes every bitstream with IceStorm and
costs about 2.9 s per circuit — the slowest stage of a hardware evaluation (``timing/README.md``). But every circuit of
a mode is the mode's template with a genome's settings written into fixed places. If

1. the *base* bitstream (the template with the all-zero genome) passes the full checks S3 and S4, and
2. every configuration bit a genome can change is a logic or routing bit — never an IO cell's pin configuration,
   an IO bank, PLL, RAM, DSP or configuration-control bit,

then every bitstream that differs from the base only inside that set of bits has the base's pin configuration, so pins
26 and 35 stay inputs whatever the genome does. Since mask version 2 (WORKLOG item 15) the mask also allows the
**block-RAM data bytes** (the 15,360 bytes that hold the contents of the 30 block RAMs, ``bgm.chip.bram``): they are
data the fabric reads, not configuration of any IO cell, so BRAM contents can be changed (by the PC, or by the board's
firmware) without the full check. BRAM *tile configuration* bits stay forbidden; ``build`` confirms with IceStorm that
those bytes are BRAM data in this template's own bitstream before allowing them. That set is computed once per
template (``build``: minutes to an hour, allowed to be slow) and stored as a *safety mask*; checking a bitstream
against it is a byte comparison (~0.1 ms).

The argument, the procedure for new templates, modes and firmware, and what must never change are the binding
guidelines in ``docs/guide/safety-checks.md``. In short:

- the firmware interlock (S3) still runs on every bitstream, on the PC and on the board, unchanged;
- a bitstream with ANY bit outside the mask is not refused by the mask: it goes through the full S4 check;
- a sample of bitstreams (the first, then every ``sample``-th) also goes through the full S4 check, and any
  disagreement stops the run;
- a mask is used only while the template still compiles to the very base bitstream it was built from (fingerprint);
  any template change silently returns every bitstream to the full check until the mask is rebuilt.

``build`` computes the changeable bits by compiling, from the all-zero genome, every value of every group of genome
bits that act together (``Mode.safety_groups``) plus random genomes, names every changed bit with IceStorm's tile
database, refuses to build if any is not on the allowed list, maps each bit to its place in the ``.bin`` file, and
validates the result (random genomes: fast check and full S4 agree; the pins' output-enable bits and random bits
outside the mask are refused). Masks live in ``~/.cache/bgm/safety/`` next to the templates.
"""

from __future__ import annotations

import concurrent.futures as cf
import datetime
import hashlib
import itertools
import json
import multiprocessing
import os
import random
import re
import tempfile

import numpy as np

from bgm.chip.interlock import client_check, firmware_check, interlock_config
from bgm.route.nets import CACHE_DIR

MASK_VERSION = 4  # 2: + block-RAM data bytes (item 15); 3: + routing switches in RAM tiles; 4: + span buffers there
SAFETY_DIR = os.path.join(CACHE_DIR, "safety")
# IceStorm function names a genome may change, per tile type (the first word of the tile database entry). Everything
# else — IO cell pin configuration (PINTYPE, IE/REN), IO bank, PLL, RAM, DSP, IP, global networks, column buffers,
# configuration control — is forbidden: a mode whose genome reaches one gets no mask (docs/guide/safety-checks.md).
# In block-RAM tiles only ROUTING SWITCHES (span wires passing through the RAM column) may change — on the full
# 22 × 30 fabric the output routes of 12 selectable nodes cross RAM column 19 (the user's approval, 2026-12-24, WORKLOG
# item 22); the RAM tiles' own configuration (RamConfig, buffers into the RAM, column buffers, clocks) stays forbidden.
# A buffer in a RAM tile is allowed only between two span wires (SPAN_BUFFER: e.g. "buffer sp12_v_b_3 sp4_v_b_13",
# part of the same crossing routes) — never onto a local track or into the RAM.
ALLOWED = {"logic": ("LC_", "buffer", "routing"), "io": ("buffer", "routing"), "ramb": ("routing",),
           "ramt": ("routing",)}  # fmt: skip
SPAN_BUFFER = re.compile(r"^buffer sp(4|12)_[hv]_[a-z]_\d+ sp(4|12)_[hv]_[a-z]_\d+$")
SPAN_BUFFER_TILES = ("ramb", "ramt")
# Block-RAM CONTENTS (not RAM tile configuration) may differ from the base: the data bytes of bgm.chip.bram's layout.
ALLOW_BRAM_DATA = True


class UnsafeModeError(RuntimeError):
    """A genome of this mode can change a bit that is not a logic or routing bit: no safety mask may be built (the
    mode keeps the full S4 check, and the finding must be investigated)."""


# ------------------------------------------------------------------------------------------------- configuration bits
def tile_maps(ic) -> dict:
    """(kind, x, y) -> the tile's bit rows, for every tile type of the configuration."""
    out = {}
    for kind, d in (("logic", ic.logic_tiles), ("io", ic.io_tiles), ("ramb", ic.ramb_tiles), ("ramt", ic.ramt_tiles),
                    ("ipcon", ic.ipcon_tiles)):  # fmt: skip
        for k, v in d.items():
            out[(kind, *k)] = v
    for i, d in enumerate(ic.dsp_tiles):
        for k, v in d.items():
            out[(f"dsp{i}", *k)] = v
    return out


def diff_bits(base: dict, other: dict) -> set:
    """Every (kind, x, y, row, col) whose bit differs between two configurations (``tile_maps`` of each)."""
    out = set()
    for key, rows in other.items():
        b = base[key]
        for r, (ra, rb) in enumerate(zip(rows, b)):
            if ra != rb:
                out.update((*key, r, c) for c, (x, y) in enumerate(zip(ra, rb)) if x != y)
    return out


def bit_names(ic, bits) -> dict:
    """IceStorm's tile-database entries for each bit: {(kind, x, y, r, c): {"buffer local_g0_1 lutff_0/in_1", ...}}.
    A bit that no entry names gets an empty set (and is forbidden)."""
    by_tile: dict = {}
    for kind, x, y, r, c in bits:
        by_tile.setdefault((kind, x, y), set()).add((r, c))
    out = {b: set() for b in bits}
    for (kind, x, y), rc in by_tile.items():
        for entry in ic.tile_db(x, y):
            for bit in entry[0]:
                m = re.match(r"!?B(\d+)\[(\d+)\]", bit)
                pos = (int(m.group(1)), int(m.group(2)))
                if pos in rc:
                    out[(kind, x, y, *pos)].add(" ".join(map(str, entry[1:])))
    return out


def forbidden(named: dict) -> dict:
    """The bits that are not allowed to change: unnamed, in a tile type without allowed functions, or with any
    function outside ``ALLOWED`` for their tile type."""
    bad = {}
    for b, names in named.items():
        ok = ALLOWED.get(b[0], ())
        span = b[0] in SPAN_BUFFER_TILES
        if not names or any(not (n.startswith(ok) or (span and SPAN_BUFFER.match(n))) for n in names):
            bad[b] = sorted(names)
    return bad


# ---------------------------------------------------------------------------------------------------- the mask
def rules_fingerprint() -> str:
    """A hash of every rule the mask depends on: the firmware interlock data (S3), the client verifier's allowed
    inputs and outputs (S4), the allowed bit functions, whether and where block-RAM data may change (the stored BRAM
    layout) and the mask version. Part of every mask's name, so a change to any safety rule makes every existing mask
    invalid (the full check is used until masks are rebuilt)."""
    from bgm.chip import bram, interlock

    lo = bram.layout()
    bram_rule = {"runs": lo["bram_runs"], "crc": lo["crc_bytes"], "commands": lo["bram_commands"]}
    rules = {"s3": interlock_config(), "s4_in": sorted(interlock.TONE_STREAM_INPUTS),
             "s4_out": sorted(interlock.TONE_STREAM_OUTPUTS), "allowed": ALLOWED,
             "span_buffer": [SPAN_BUFFER.pattern, SPAN_BUFFER_TILES],
             "bram_data": bram_rule if ALLOW_BRAM_DATA else None, "v": MASK_VERSION}  # fmt: skip
    return hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest()[:8]


def mask_key(mode, clocked: bool, verify_kw: dict) -> str:
    """The mask's name: template key + clocked + the S4 options (allowed outputs) it was verified with + the safety
    rules' fingerprint."""
    extra = json.dumps({"clocked": bool(clocked), "verify": sorted((k, sorted(v)) for k, v in verify_kw.items())})
    return f"{mode.name}_{mode.template_key()}_{hashlib.sha256(extra.encode()).hexdigest()[:8]}_{rules_fingerprint()}"


class SafetyMask:
    """A verified base bitstream and the bits of the ``.bin`` file a genome may change (``mask``, one byte per byte
    of the file, set bits = may differ). ``check`` is the fast test; ``meta`` records how it was built."""

    def __init__(self, base: bytes, mask: np.ndarray, meta: dict):
        """Keep the base bitstream, the byte mask and the build record."""
        self.base = np.frombuffer(base, dtype=np.uint8)
        self.mask = mask.astype(np.uint8)
        self.notmask = np.bitwise_not(self.mask)
        self.meta = meta

    def check(self, data: bytes) -> bool:
        """True if ``data`` differs from the base only inside the mask (same length). False never means unsafe —
        only that this bitstream needs the full check."""
        if len(data) != len(self.base):
            return False
        x = np.bitwise_xor(np.frombuffer(data, dtype=np.uint8), self.base)
        return not np.any(np.bitwise_and(x, self.notmask))

    def save(self, key: str) -> str:
        """Write ``<key>.npz`` (base + mask) and ``<key>.json`` (meta) to the safety cache; returns the json path."""
        os.makedirs(SAFETY_DIR, exist_ok=True)
        p = os.path.join(SAFETY_DIR, key)
        np.savez_compressed(p + ".tmp.npz", base=self.base, mask=self.mask)
        os.replace(p + ".tmp.npz", p + ".npz")
        with open(p + ".json", "w") as f:
            json.dump(self.meta, f, indent=1)
        return p + ".json"


def base_bitstream(mode, template, clocked: bool, workdir: str) -> bytes:
    """The base bitstream: the template with the all-zero genome."""
    from bgm.phenotype.pack import write_bin

    ic, _ = mode.compile(template, [0] * mode.genome_length, clocked=clocked)
    return open(write_bin(ic, os.path.join(workdir, "base")), "rb").read()


def load(mode, clocked: bool, verify_kw: dict | None = None) -> SafetyMask | None:
    """The stored mask for this template, variant and S4 options — or None if there is none, it is from another mask
    version, or the template no longer compiles to the base it was built from (then the full check is used)."""
    verify_kw = verify_kw or {}
    p = os.path.join(SAFETY_DIR, mask_key(mode, clocked, verify_kw))
    if not (os.path.exists(p + ".npz") and os.path.exists(p + ".json")):
        return None
    meta = json.load(open(p + ".json"))
    if meta.get("mask_version") != MASK_VERSION or not meta.get("validated"):
        return None
    z = np.load(p + ".npz")
    with tempfile.TemporaryDirectory() as td:
        base = base_bitstream(mode, mode.template(), clocked, td)
    if hashlib.sha256(base).hexdigest() != meta["base_sha256"] or base != z["base"].tobytes():
        return None
    return SafetyMask(base, z["mask"], meta)


# ---------------------------------------------------------------------------------------------------- building
_W: dict = {}


def _init(mode, clocked):
    """Worker set-up: the mode, its template and the base configuration."""
    _W["mode"], _W["clocked"] = mode, clocked
    _W["tpl"] = mode.template(log=lambda *a: None)
    _W["base"] = tile_maps(mode.compile(_W["tpl"], [0] * mode.genome_length, clocked=clocked)[0])


def _changed(genomes) -> set:
    """Worker: the union of configuration bits the given genomes change from the base."""
    out = set()
    for g in genomes:
        out |= diff_bits(_W["base"], tile_maps(_W["mode"].compile(_W["tpl"], g, clocked=_W["clocked"])[0]))
    return out


def _s4(path, verify_kw) -> bool:
    """Worker: the full client verifier (S4) on one file."""
    return client_check(path, **verify_kw)[0]


def _group_genomes(mode):
    """Every genome that sets one group of genome bits to one non-zero value (all other bits 0)."""
    n = mode.genome_length
    for group in mode.safety_groups():
        for value in range(1, 2 ** len(group)):
            g = [0] * n
            for k, i in enumerate(group):
                g[i] = (value >> (len(group) - 1 - k)) & 1
            yield g


def build(mode, clocked: bool, verify_kw: dict | None = None, n_random: int = 2000, n_validate: int = 200,
          n_bram: int = 24, workers: int = 4, seed: int = 20261214, log=print) -> SafetyMask:  # fmt: skip
    """Build, validate and store the safety mask of ``mode`` (its template, ``clocked``, S4 options ``verify_kw``).
    Raises ``UnsafeModeError`` if a genome can change a forbidden bit, or ``RuntimeError`` if validation fails —
    in both cases nothing is stored and the full check stays in force. ``n_bram`` random circuits with random
    block-RAM contents also go through both checks (they must agree)."""
    from bgm.chip import bram
    from bgm.phenotype.pack import write_bin

    verify_kw = verify_kw or {}
    t_start = datetime.datetime.now()
    tpl = mode.template(log=log)
    rnd = random.Random(seed)
    with tempfile.TemporaryDirectory() as td:
        # 1. the base bitstream must pass the full checks
        base = base_bitstream(mode, tpl, clocked, td)
        ok3, why3 = firmware_check(base)
        bp = os.path.join(td, "base.bin")
        open(bp, "wb").write(base)
        ok4, why4 = client_check(bp, **verify_kw)
        if not (ok3 and ok4):
            raise RuntimeError(f"the base bitstream fails the full check: S3 {why3}; S4 {why4}")
        # 2. every bit a genome can change: all values of every group, plus random genomes
        jobs = list(_group_genomes(mode))
        n_enum = len(jobs)
        jobs += [mode.random_genome(rnd) for _ in range(n_random)]
        chunks = [jobs[i : i + 64] for i in range(0, len(jobs), 64)]
        log(f"safety mask {mode.name} clocked={clocked}: {n_enum} group values + {n_random} random genomes")
        ctx = multiprocessing.get_context("forkserver")
        bits = set()
        with cf.ProcessPoolExecutor(workers, mp_context=ctx, initializer=_init, initargs=(mode, clocked)) as ex:
            for part in ex.map(_changed, chunks):
                bits |= part
        # 3. every changeable bit must be a logic or routing bit
        base_ic = mode.compile(tpl, [0] * mode.genome_length, clocked=clocked)[0]
        named = bit_names(base_ic, bits)
        bad = forbidden(named)
        if bad:
            raise UnsafeModeError(
                f"{len(bad)} changeable bit(s) are not logic/routing bits, e.g. {list(bad.items())[:5]}"
            )
        # 4. place every bit in the .bin file (one flip at a time; the 2-byte checksum near the end also changes)
        b0 = np.frombuffer(base, dtype=np.uint8)
        mask = np.zeros_like(b0)
        crc: set = set()
        for kind, x, y, r, c in sorted(bits):
            ic = mode.compile(tpl, [0] * mode.genome_length, clocked=clocked)[0]
            tiles = {"logic": ic.logic_tiles, "io": ic.io_tiles, "ramb": ic.ramb_tiles, "ramt": ic.ramt_tiles}[kind]
            row = list(tiles[(x, y)][r])
            row[c] = "1" if row[c] == "0" else "0"
            tiles[(x, y)][r] = "".join(row)
            d = np.frombuffer(open(write_bin(ic, os.path.join(td, "flip")), "rb").read(), dtype=np.uint8) ^ b0
            idx = np.flatnonzero(d)
            body = [i for i in idx if i < len(b0) - 8]
            tail = [i for i in idx if i >= len(b0) - 8]
            if len(body) != 1 or bin(int(d[body[0]])).count("1") != 1:
                raise RuntimeError(f"bit {(kind, x, y, r, c)} maps to {len(body)} bytes of the .bin, expected one bit")
            mask[body[0]] |= d[body[0]]
            crc.update(tail)
        for i in crc:  # the configuration checksum: a wrong one makes the FPGA reject the whole bitstream
            mask[i] = 0xFF
        # 4b. block-RAM contents: only where IceStorm confirms, in THIS bitstream, that the bytes are BRAM data
        n_bram_bytes = 0
        if ALLOW_BRAM_DATA:
            lo = bram.derive_layout(bp)
            stored = bram.layout()
            if not bram.structure_ok(base) or any(lo[k] != stored[k] for k in ("size", "bram_runs", "crc_bytes")):
                raise RuntimeError("the base's block-RAM section is not the stored layout: no BRAM data allowed")
            bm = bram.bram_data_mask()
            if np.any(np.bitwise_and(mask, bm)):
                raise RuntimeError("genome-changeable bits overlap the block-RAM data bytes")
            mask |= bm
            for i in stored["crc_bytes"]:
                mask[i] = 0xFF
            n_bram_bytes = int(np.count_nonzero(bm))
        sm = SafetyMask(base, mask, {})
        # 5. validation: fast check and full S4 agree on random genomes; unsafe changes are refused
        cfg = interlock_config()
        refused_pins = 0
        for byte, bit in cfg["bits"].values():  # the output-enable bits of pins 26 and 35
            bad_bs = bytearray(base)
            bad_bs[byte] |= 1 << bit
            refused_pins += not sm.check(bytes(bad_bs))
        if refused_pins != len(cfg["bits"]):
            raise RuntimeError("the mask accepts setting an output-enable bit of pin 26 or 35")
        outside = [i for i in range(8 * len(b0)) if not (mask[i // 8] >> (i % 8)) & 1]
        refused_random = 0
        probes = rnd.sample(outside, 500)
        for i in probes:  # random single bits outside the mask
            bad_bs = bytearray(base)
            bad_bs[i // 8] ^= 1 << (i % 8)
            refused_random += not sm.check(bytes(bad_bs))
        if refused_random != len(probes):
            raise RuntimeError("the mask accepts a change outside itself")
        paths = []
        for k in range(n_validate):
            ic, _ = mode.compile(tpl, mode.random_genome(rnd), clocked=clocked)
            paths.append(write_bin(ic, os.path.join(td, f"v{k}")))
        n_val = len(paths)
        for k in range(n_bram if ALLOW_BRAM_DATA else 0):  # random circuits with random BRAM contents (some or all)
            ic, _ = mode.compile(tpl, mode.random_genome(rnd), clocked=clocked)
            data = open(write_bin(ic, os.path.join(td, f"m{k}")), "rb").read()
            data = bram.random_bram(data, rnd, fraction=(1.0, 0.1, 0.001)[k % 3])
            paths.append(os.path.join(td, f"m{k}.bin"))
            open(paths[-1], "wb").write(data)
        with cf.ProcessPoolExecutor(workers, mp_context=ctx) as ex:  # the full S4 check is the slow part
            full4 = list(ex.map(_s4, paths, itertools.repeat(verify_kw)))
        agree = agree_bram = 0
        for k, p in enumerate(paths):
            data = open(p, "rb").read()
            fast = firmware_check(data)[0] and sm.check(data)
            full = firmware_check(data)[0] and full4[k]
            if fast and not full:
                raise RuntimeError(f"validation bitstream {k}: the mask accepts a bitstream the full check refuses")
            if k < n_val:
                agree += fast == full
            else:
                agree_bram += fast and full
        if agree_bram != len(paths) - n_val:
            raise RuntimeError("a circuit with random block-RAM contents was not accepted by both checks")
    import bgm

    sm.meta = {
        "mask_version": MASK_VERSION,
        "mode": mode.name,
        "options": mode.options(),
        "template_key": mode.template_key(),
        "clocked": bool(clocked),
        "verify_kw": {k: sorted(v) for k, v in verify_kw.items()},
        "base_sha256": hashlib.sha256(base).hexdigest(),
        "rules_fingerprint": rules_fingerprint(),
        "changeable_bits": len(bits),
        "changeable_by_tile_type": {k: sum(1 for b in bits if b[0] == k) for k in sorted({b[0] for b in bits})},
        "io_tiles_touched": sorted({b[1:3] for b in bits if b[0] == "io"}),
        "mask_bits": int(np.unpackbits(mask).sum()),
        "checksum_bytes": sorted(int(i) for i in crc),
        "bram_data_bytes": n_bram_bytes,
        "group_values_compiled": n_enum,
        "random_genomes_compiled": n_random,
        "validation": {"pin_enable_bits_refused": refused_pins, "outside_bits_refused": refused_random,
                       "random_genomes_fast_and_full_agree": f"{agree}/{n_validate}",
                       "random_bram_contents_accepted_by_both": f"{agree_bram}/{len(paths) - n_val}"},
        "validated": True,
        "bgm_version": bgm.__version__,
        "built": t_start.isoformat(timespec="seconds"),
        "build_seconds": round((datetime.datetime.now() - t_start).total_seconds()),
    }  # fmt: skip
    path = sm.save(mask_key(mode, clocked, verify_kw))
    log(f"safety mask stored: {path}")
    return sm
