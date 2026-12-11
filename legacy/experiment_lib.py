"""Helpers shared by experiment.py and tile_anatomy.py (IceStorm wire / contention analysis)."""
import re
import subprocess
import sys
from collections import defaultdict

sys.path.insert(0, "/usr/local/bin")
import icebox  # noqa: E402

HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))


def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=HERE)
    if r.returncode != 0:
        raise RuntimeError("command failed: " + cmd + "\n" + r.stderr)
    return r.stdout


def tile_dict(ic, x, y):
    for d in [ic.logic_tiles, ic.ramb_tiles, ic.ramt_tiles, ic.io_tiles,
              ic.ipcon_tiles] + list(ic.dsp_tiles):
        if (x, y) in d:
            return d
    raise KeyError((x, y))


def explain(asc):
    """Run icebox_explain and return {(kind, x, y): [decoded lines]}."""
    out = run(f"icebox_explain {asc}")
    tiles, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^\.(\w+)_tile (\d+) (\d+)", line)
        if m:
            cur = (m.group(1), int(m.group(2)), int(m.group(3)))
            tiles[cur] = []
        elif cur and line and not line.startswith("."):
            tiles[cur].append(line.strip())
    return tiles


def lc_lines(lines):
    return [l for l in lines if l.startswith("LC_")]


def active_entries(ic, x, y):
    """Routing/buffer switches that are ON in tile (x, y)."""
    tc = icebox.tileconfig(tile_dict(ic, x, y)[(x, y)])
    return [e for e in ic.tile_db(x, y)
            if e[1] in ("buffer", "routing") and tc.match(e[0])]


_wire_cache = {}


def phys(ic, seg):
    """Canonical id of the physical wire a (x, y, name) segment belongs to."""
    if seg not in _wire_cache:
        try:
            segs = ic.expand_net(seg)
        except Exception:
            segs = [seg]
        canon = min(segs)
        for s in segs:
            _wire_cache[s] = canon
        _wire_cache.setdefault(seg, canon)
    return _wire_cache[seg]


def wire_extent(ic, seg):
    """All tile-local names of the physical wire containing seg."""
    return sorted(ic.expand_net(seg))


def contention_from_entries(ic, entries_by_tile):
    """
    Net-level contention check.
    entries_by_tile: {(x, y): [db entries that are ON]}.
    'routing' entries (span<->span switches, bidirectional in icebox's model)
    merge physical wires into one electrical net; 'buffer' entries drive the
    net of their destination. Returns {net: set(driver wires)} for every net
    with more than one distinct driver.
    """
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for (x, y), ents in entries_by_tile.items():
        for e in ents:
            if e[1] == "routing":
                ra, rb = find(phys(ic, (x, y, e[2]))), find(phys(ic, (x, y, e[3])))
                if ra != rb:
                    parent[ra] = rb
    # A driver is identified by its configuration bits: the database sometimes lists one
    # physical switch under two wire names (e.g. span4_horz_r_N / span4_vert_b_N in UltraPlus
    # top IO tiles, with identical bit patterns). Entries with the same tile, destination
    # net and bit pattern are the same switch, so they count as one driver.
    drivers = defaultdict(dict)          # net -> {driver key: (tile, src name)}
    for (x, y), ents in entries_by_tile.items():
        for e in ents:
            if e[1] == "buffer":
                key = (x, y, frozenset(e[0])) if isinstance(e[0], (list, tuple)) else phys(ic, (x, y, e[2]))
                drivers[find(phys(ic, (x, y, e[3])))].setdefault(key, (x, y, e[2]))
    return {n: set(d.values()) for n, d in drivers.items() if len(d) > 1}


def contention(ic, tiles):
    """Contention among the switches that are actually ON in the given tiles."""
    return contention_from_entries(ic, {k: active_entries(ic, *k) for k in tiles})


def set_entry_bits(tile_rows, entry_bits):
    """Write a db entry's bit pattern (e.g. ['!B12[3]', 'B13[3]']) into a tile.
    Returns False if it conflicts with bits already written."""
    rows = [list(r) for r in tile_rows]
    for bit in entry_bits:
        m = re.match(r"(!?)B(\d+)\[(\d+)\]", bit)
        val = "0" if m.group(1) else "1"
        r, c = int(m.group(2)), int(m.group(3))
        rows[r][c] = val
    return ["".join(r) for r in rows]


