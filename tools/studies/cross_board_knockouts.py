"""Cross-board study, part 2 (journal 24 section C; no hardware): the run-1 VarMax circuit and its knockouts measured
on every board — baseline frequency, spread and duty per board, and the change each knockout causes on each board.
Reads runs/cross/abl_*/analysis.json (ablation runs per board), prints the board x knockout table and writes
runs/cross/knockouts.json. One-off analysis: hard-coded paths, run from the repository root:
python tools/studies/cross_board_knockouts.py"""
import json, glob

names = {
    "C47D0549D1C3DCA2": "A",
    "EFB54F1CAC02552B": "B",
    "0DD72323B12CBB01": "C",
    "776AD2A4E188A95A": "D",
    "34F650D6EEA51406": "E",
    "800CE6BD9F87C6F5": "F",
    "B6E59229BFBEB098": "G",
    "BD034A15C6F8EA5C": "H",
    "28D025075881B72E": "I",
}
tab, base, shams = {}, {}, {}
for d in sorted(glob.glob("runs/cross/abl_*")):
    b = names[d.split("abl_")[1]]
    an = json.load(open(d + "/analysis.json"))
    base[b] = (
        an["baseline"]["edges_per_ms"]["mean"],
        an["baseline"]["edges_per_ms"]["sd"],
        an["baseline"]["duty"]["mean"],
    )
    for it in an["items"]:
        (shams if it["item"].startswith("sham") else tab).setdefault(it["item"], {})[b] = (
            100 * it["edges_per_ms"]["rel"]
        )
B = sorted(base)
print("board       " + "  ".join(f"{b:>7s}" for b in B))
print("MHz         " + "  ".join(f"{base[b][0] / 1000:7.2f}" for b in B))
print("sd %        " + "  ".join(f"{100 * base[b][1] / base[b][0]:7.2f}" for b in B))
print("duty        " + "  ".join(f"{base[b][2]:7.3f}" for b in B))
order = [
    "node_7_0_c0",
    "node_6_1_c0",
    "conn_6_1_A",
    "node_5_1_c1",
    "node_6_1_c1",
    "conn_6_0_B",
    "node_5_0_c0",
    "node_5_0_c1",
    "conn_5_0_A",
    "conn_6_1_B",
    "node_5_1_c0",
    "node_5_3_c0",
    "node_6_3_c1",
    "conn_5_1_B",
    "node_0_0_c1",
    "node_3_3_c0",
    "node_7_7_c1",
    "node_2_5_c0",
]
for k in order + sorted(shams):
    src = tab.get(k) or shams.get(k)
    print(f"{k:12s}" + "  ".join(f"{src.get(b, float('nan')):+7.2f}" for b in B))
json.dump(
    {"base": base, "rel_edges_pct": tab, "shams": shams, "order": order},
    open("runs/cross/knockouts.json", "w"),
    indent=1,
)
