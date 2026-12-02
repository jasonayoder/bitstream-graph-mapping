// Builds graph_to_asc.pptx: which bits implement which graph component, step by step.
// Run:  python3 graph_story.py && NODE_PATH=$PWD/node_modules node build_deck2.js
const path = require("path");
const fs = require("fs");
const { execSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/home/yoder1/.claude/skills/synced/2eb7aaf2-16c1-4de4-bbae-d84ecb8eed39_edaf7de5-4bef-4e54-ab08-0d6acf141870/pptx/scripts/apply_theme.js");

const HERE = __dirname;
const FIG = (f) => path.join(HERE, "fig", f);
const S = JSON.parse(fs.readFileSync(path.join(HERE, "story.json")));

const THEME = {
  name: "iCE40 Graph Bits", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "15181D", lt1: "FFFFFF", dk2: "1F2A37", lt2: "EEF2F6", accent1: "1BAF7A", accent2: "2A78D6",
            accent3: "EB6834", accent4: "EDA100", accent5: "6250D6", accent6: "E34948", hlink: "2A78D6", folHlink: "6250D6" },
};
// component colours (same as the first deck); TXT = darker steps for text on light panels
const COL = { lut: "2A78D6", dff: "6250D6", lcin: "1BAF7A", track: "EDA100", clock: "E87BA4" };
const TXT = { lut: "2A78D6", dff: "6250D6", lcin: "14855D", track: "A86F00", clock: "C4507E", other: "5F6368" };
const CHANGED = "F7C1C1";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "From graph to .asc";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.6, w: 11.7, h: 1.5, fontSize: 46, bold: true,
        color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.25, w: 11.0, h: 1.0, fontSize: 20,
        color: "C9D3DE", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.75, fontSize: 30, bold: true,
        color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "iCE40UP5K · graph ↔ .asc", options: { x: 0.6, y: 6.98, w: 6, h: 0.28, fontSize: 10, color: "7A8794", margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 6.98, w: 0.6, h: 0.28, fontSize: 10, color: "7A8794", align: "right" },
});

let objN = 0;
const name = (s) => `${s}-${++objN}`;
function text(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 15, color: C.text1, valign: "top",
    objectName: name("text") }, o));
}
function chip(slide, x, y, color, s = 0.22) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: s, h: s, rectRadius: 0.03, fill: { color },
    line: { color, width: 0 }, objectName: name("chip") });
}
function card(slide, x, y, w, h, fill = "F3F6F9") {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: { color: fill, width: 0 }, objectName: name("card") });
}
function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
function img(slide, file, x, y, w, alt) {
  const [pw, ph] = execSync(`python3 -c "from PIL import Image;i=Image.open('${FIG(file)}');print(*i.size)"`)
    .toString().trim().split(" ").map(Number);
  const h = w * ph / pw;
  slide.addImage({ path: FIG(file), x, y, w, h, altText: alt, objectName: name("figure") });
  return h;
}
function kindOf(subset) {
  if (subset.endsWith("LUT")) return "lut";
  if (subset.endsWith("DffEnable")) return "dff";
  if (subset.startsWith("local_g")) return "track";
  if (subset.startsWith("lutff_")) return "lcin";
  return "clock";
}
function compressBits(bits) {
  const rows = {};
  bits.forEach((b) => { const m = b.match(/B(\d+)\[(\d+)\]/); (rows[+m[1]] = rows[+m[1]] || []).push(+m[2]); });
  return Object.keys(rows).map(Number).sort((a, b) => a - b).map((r) => {
    const cs = [...new Set(rows[r])].sort((a, b) => a - b);
    const parts = []; let st = cs[0], pv = cs[0];
    for (const c of cs.slice(1).concat([null])) {
      if (c === pv + 1) { pv = c; continue; }
      parts.push(st === pv ? `${st}` : `${st}–${pv}`); st = c; pv = c;
    }
    return `B${r}[${parts.join(",")}]`;
  }).join(" ");
}

// ------------------------------------------------------------------ .asc panel (native monospace text)
function ascPanel(slide, x, y, tileKey, rows, kinds, changed, opts = {}) {
  const fs_ = opts.fontSize || 8, ls = opts.lineSpacing || 9.6;
  const [tx, ty] = tileKey.replace(/[()\s]/g, "").split(",");
  const lines = [];
  lines.push([{ t: `.logic_tile ${tx} ${ty}`, o: { color: "14855D", bold: true } }]);
  let tens = "    ", units = "    ";
  for (let c = 0; c < 54; c++) { tens += c % 10 === 0 ? String(Math.floor(c / 10)) : " "; units += String(c % 10); }
  lines.push([{ t: tens, o: { color: "9AA4AE" } }]);
  lines.push([{ t: units, o: { color: "9AA4AE" } }]);
  for (let r = 0; r < 16; r++) {
    const runs = [{ t: (`B${r}`).padEnd(4, " "), o: { color: "9AA4AE" } }];
    for (let c = 0; c < 54; c++) {
      const ch = rows[r][c];
      const k = kinds[r][c];
      const isCh = changed.has(`${r},${c}`);
      const o = ch === "1" ? { color: TXT[k] || TXT.other, bold: true } : { color: isCh ? "B3261E" : "B4BCC4", bold: isCh };
      if (isCh) o.highlight = CHANGED;
      const last = runs[runs.length - 1];
      if (JSON.stringify(last.o) === JSON.stringify(o)) last.t += ch; else runs.push({ t: ch, o });
    }
    if (r % 2 === 0) runs.push({ t: `  LC${r / 2}`, o: { color: "9AA4AE" } });
    lines.push(runs);
  }
  const arr = [];
  lines.forEach((ln, i) => ln.forEach((run, j) => arr.push({ text: run.t, options: Object.assign({}, run.o,
    j === ln.length - 1 && i < lines.length - 1 ? { breakLine: true } : {}) })));
  const h = lines.length * ls / 72 + 0.1;
  text(slide, arr, { x, y, w: opts.w || 4.75, h, fontSize: fs_, fontFace: "Courier New", lineSpacing: ls });
  return h;
}

// ================================================================== 1. Title
pres.addSection({ title: "Introduction" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("From graph to .asc, bit by bit", { placeholder: "title" });
  s.addText("Exactly which iCE40UP5K configuration bits implement each node, edge and function",
    { placeholder: "body" });
  const items = [["lut", "Node function"], ["dff", "Register"], ["lcin", "LC input mux"], ["track", "Local track mux"], ["clock", "Tile clock"]];
  items.forEach(([k, t], i) => {
    chip(s, 0.8 + i * 2.3, 5.0, COL[k], 0.3);
    text(s, t, { x: 1.25 + i * 2.3, y: 5.0, w: 1.9, h: 0.35, fontSize: 15, color: "DCE3EA" });
  });
  s.addNotes("This deck defines the exact mapping between a graph of logic nodes and the configuration bits of an iCE40UP5K .asc file, then builds a small graph one change at a time and shows the bits that change at every step. Every step was compiled with graph_asc.py, packed with icepack, unpacked, decompiled back to a graph, and simulated.");
}

// ================================================================== 2. Overview of subsets
{
  const s = content("Five bit subsets carry the whole graph", "Introduction");
  const rows = [
    ["", "Graph element", "Bits (LC j, tile-local)", "Size", "Value means"],
    ["lut", "Node function", "rows B(2j), B(2j+1), columns 36–43", "16", "truth table: bit k = f(in0..in3 = bits of k)"],
    ["dff", "Node register", `B(2j)[45]`, "1", "1 = output through the flip-flop, 0 = combinational"],
    ["lcin", "Edge, destination side", "lutff_j/in_k: 5 bits per input (32 inputs)", "5", "1 enable bit + 4 bits choosing 1 of 16 local tracks"],
    ["track", "Edge, source side", "local_gG_i: 5 bits per track (32 tracks)", "5", "1 enable bit + 4 bits choosing LC i of this tile or a neighbour"],
    ["clock", "Tile clock (once per tile)", "B2[0–2] B3[0,2]", "5", "01100 = global network 4 (the clk pin)"],
  ];
  const tbl = rows.map((r, i) => r.map((c, j) => {
    if (j === 0) return { text: "", options: { fill: { color: i === 0 ? "1F2A37" : (COL[c] || "FFFFFF") } } };
    return { text: c, options: { bold: i === 0 || j === 1, fontSize: 14, color: i === 0 ? C.background1 : C.text1,
      fill: { color: i === 0 ? "1F2A37" : (i % 2 ? "F3F6F9" : "FFFFFF") }, fontFace: j === 2 && i > 0 ? "Courier New" : undefined } };
  }));
  s.addTable(tbl, { x: 0.6, y: 1.4, w: 12.1, colW: [0.18, 2.45, 3.9, 0.7, 4.87], rowH: 0.62, valign: "middle",
    margin: [0, 0.1, 0, 0.1], border: { type: "none" }, objectName: name("table") });
  card(s, 0.6, 5.4, 12.1, 1.3, "EAF7F1");
  text(s, [{ text: "A node = 17 bits in one logic cell. An edge = 10 bits in the destination tile ", options: { bold: true } },
    { text: "(5 to put the source on a track, 5 to connect that track to an LC input; a source already on a track only costs the 5 input bits). Everything else in the tile stays 0." }],
    { x: 0.85, y: 5.58, w: 11.6, h: 1.0, fontSize: 16 });
  s.addNotes("These five subsets are all that a local graph needs. The positions are fixed by the chip database and are the same in every logic tile; only the LC index j and the track index change the row offset.");
}

// ================================================================== 3. LC bit map
pres.addSection({ title: "Bit dictionary" });
{
  const s = content("Where one node's bits live: LC0", "Bit dictionary");
  const h = img(s, "lc0_map.png", 0.6, 1.25, 12.1, "Logic tile bit map with LC0's LUT, register, input-mux and clock bits labelled");
  const y = 1.25 + h + 0.25;
  const items = [
    ["lut", "LUT bit k (0–15)", "number = truth-table index k"],
    ["dff", "D = DffEnable", "B0[45] for LC0"],
    ["lcin", "i0–i3 = LC input muxes", "5 bits each, same columns for every LC"],
    ["clock", "clk = clock select", "once per tile, rows B2–B3"],
  ];
  items.forEach(([k, t, d], i) => {
    const x = 0.6 + i * 3.05;
    chip(s, x, y + 0.04, COL[k]);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 12, color: "5B6670" } }],
      { x: x + 0.32, y, w: 2.7, h: 0.6, fontSize: 14 });
  });
  card(s, 0.6, y + 0.8, 12.1, 0.62, "EEF2F6");
  text(s, [{ text: "LC j: ", options: { bold: true } }, { text: "same columns, rows shifted down by 2j. LC3's LUT bit 0 is B6[40]; its register bit is B6[45]; its input muxes sit in B6–B7, columns 26–35." }],
    { x: 0.85, y: y + 0.93, w: 11.6, h: 0.4, fontSize: 15 });
  s.addNotes("Faint colours show the same structures for the other seven logic cells. Each LC owns two rows: 16 LUT bits in columns 36 to 43, the register bit in column 45 of its first row, and its four input-mux fields in columns 26 to 35.");
}

// ================================================================== 4. LUT table
{
  const s = content("Node function: 16 LUT bits = the truth table", "Bit dictionary");
  const L = S.lut_table;
  const head = ["k"].concat(L.map((d) => String(d.k)));
  const ins = [3, 2, 1, 0].map((b) => [`in${b}`].concat(L.map((d) => String(d.in[b]))));
  const pos = ["bit (LC0)"].concat(L.map((d) => `B${d.row_off}[${d.col}]`));
  const tbl = [head, ...ins, pos].map((r, i) => r.map((c, j) => ({ text: c, options: {
    bold: i === 0 || j === 0, fontSize: i === 5 ? 9.5 : 13, align: "center",
    fontFace: i === 5 && j ? "Courier New" : undefined,
    color: i === 0 ? C.background1 : (i === 5 && j ? "2A78D6" : C.text1),
    fill: { color: i === 0 ? "1F2A37" : (j === 0 ? "E3E8ED" : (i === 5 ? "EAF1FB" : "FFFFFF")) } } })));
  s.addTable(tbl, { x: 0.6, y: 1.35, w: 12.1, colW: [1.06].concat(Array(16).fill(0.69)), rowH: 0.4,
    valign: "middle", margin: [0, 0.02, 0, 0.02], border: { type: "solid", pt: 0.5, color: "D5DCE3" }, objectName: name("table") });
  text(s, "Bit k of the LUT is the output when (in3 in2 in1 in0) = k in binary. For LC j add 2j to the row.",
    { x: 0.6, y: 4.0, w: 12.1, h: 0.4, fontSize: 14, color: "5B6670" });
  const ex = [["NOT in0", "0x5555"], ["in0 AND in1", "0x8888"], ["in0 OR in1", "0xEEEE"], ["in0 XOR in1", "0x6666"], ["in1 (buffer)", "0xCCCC"], ["constant 1", "0xFFFF"]];
  ex.forEach(([f, v], i) => {
    const x = 0.6 + i * 2.05;
    card(s, x, 4.6, 1.85, 1.35);
    text(s, v, { x: x + 0.15, y: 4.75, w: 1.6, h: 0.5, fontSize: 22, bold: true, color: "2A78D6", fontFace: "Courier New" });
    text(s, f, { x: x + 0.15, y: 5.35, w: 1.6, h: 0.4, fontSize: 14 });
  });
  text(s, "Unused inputs must not affect the output, so a 2-input function repeats over in2 and in3. The compiler also re-orders the table when it puts a source on a different physical pin.",
    { x: 0.6, y: 6.15, w: 12.1, h: 0.6, fontSize: 13, color: "5B6670" });
  s.addNotes("The truth table is stored bit-for-bit, but scattered over two rows in a fixed order. The table gives the exact position of every truth-table entry for LC0. When the router connects logical input A to physical pin in3, the stored table is the logical table with its inputs permuted - which is why the step slides show values like 0x33CC for A XOR B.");
}

// ================================================================== 5. Track mux
{
  const s = content("Edge, source side: the local track mux", "Bit dictionary");
  const h = img(s, "track_map.png", 0.6, 1.25, 7.4, "Bit map of the 32 local track muxes, labelled group.index");
  text(s, "Each label G.i marks the 5 bits of track local_gG_i. Track i can only carry output i of some LC.",
    { x: 0.6, y: 1.25 + h + 0.12, w: 7.4, h: 0.5, fontSize: 13, color: "5B6670" });
  // value table for local_g0_0
  const T = S.track_example;
  const rows = [["value " + T.bits.join(" "), "selects"]];
  T.rows.filter((r) => r.local).forEach((r) => rows.push([r.value.split("").join("  "), r.src]));
  rows.push(["11 other values", "span wires (never used)"]);
  const tbl = rows.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: i === 0 ? 11 : 13, bold: i === 0,
    fontFace: j === 0 && i > 0 && i < rows.length - 1 ? "Courier New" : undefined,
    color: i === 0 ? C.background1 : (i === rows.length - 1 ? "B3261E" : C.text1),
    fill: { color: i === 0 ? "1F2A37" : (i % 2 ? "FFF6E0" : "FFFFFF") } } })));
  text(s, "local_g0_0", { x: 8.35, y: 1.3, w: 4.3, h: 0.35, fontSize: 16, bold: true, color: "A86F00", fontFace: "Courier New" });
  s.addTable(tbl, { x: 8.35, y: 1.7, w: 4.35, colW: [2.3, 2.05], rowH: 0.36, valign: "middle", margin: [0, 0.08, 0, 0.08],
    border: { type: "solid", pt: 0.5, color: "E6D2A3" }, objectName: name("table") });
  const D = S.dirs_by_group;
  card(s, 8.35, 4.75, 4.35, 1.95, "FFF6E0");
  text(s, [
    { text: "What each track group can reach", options: { bold: true, breakLine: true } },
    { text: `groups 0, 1: ${D["0"][0].join(", ")}`, options: { breakLine: true } },
    { text: `groups 2, 3: ${D["2"][0].join(", ")}`, options: { breakLine: true } },
    { text: "Last bit = enable; all 0 = track unused.", options: { color: "5B6670", fontSize: 13 } },
  ], { x: 8.55, y: 4.9, w: 4.0, h: 1.7, fontSize: 14, paraSpaceAfter: 4 });
  s.addNotes("A track mux puts one signal onto a local track. Track local_gG_i can carry output i of the tile's own LC i or of LC i in a neighbouring tile; which neighbours depends on the group. So a source at LC i always lands on a track ending in _i, and there are only four such tracks per tile - two for each neighbour direction.");
}

// ================================================================== 6. LC input mux
{
  const s = content("Edge, destination side: the LC input mux", "Bit dictionary");
  const E = S.lcin_example;
  const rows = [["value " + E.bits.join(" "), "connects lutff_0/in_0 to"]];
  E.rows.forEach((r) => rows.push([r.value.split("").join("  "), r.src]));
  const half = (arr) => arr.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: i === 0 ? 10.5 : 12.5, bold: i === 0,
    fontFace: i > 0 ? "Courier New" : undefined, color: i === 0 ? C.background1 : (j === 1 ? "14855D" : C.text1),
    fill: { color: i === 0 ? "1F2A37" : (i % 2 ? "EAF7F1" : "FFFFFF") } } })));
  s.addTable(half([rows[0]].concat(rows.slice(1, 9))), { x: 0.6, y: 1.4, w: 4.1, colW: [2.35, 1.75], rowH: 0.38,
    valign: "middle", margin: [0, 0.08, 0, 0.08], border: { type: "solid", pt: 0.5, color: "BFE6D6" }, objectName: name("table") });
  s.addTable(half([rows[0]].concat(rows.slice(9))), { x: 4.9, y: 1.4, w: 4.1, colW: [2.35, 1.75], rowH: 0.38,
    valign: "middle", margin: [0, 0.08, 0, 0.08], border: { type: "solid", pt: 0.5, color: "BFE6D6" }, objectName: name("table") });
  text(s, "All 16 values with the enable bit (last) set pick a local track; 00000 = unconnected. in_0 and in_2 reach the same 16 tracks (even indices in groups 0 and 2, odd in 1 and 3); in_1 and in_3 reach the other 16. Every track is reachable from two of the four inputs.",
    { x: 0.6, y: 5.0, w: 8.4, h: 0.9, fontSize: 14, color: "5B6670" });
  const pts = [
    ["Regular code", "for value b1 b2 b3 b4 b5: track index = 4·b1 + 2·b2 + b3, group = b3 + 2·b4, b5 = enable"],
    ["Same in every LC", "lutff_j/in_k uses the same columns in rows B(2j), B(2j+1)"],
    ["Extra source on in_2 / in_3", "LUT cascade (lout) and carry-out share these inputs; the compiler keeps them 0"],
  ];
  pts.forEach(([t, d], i) => {
    const y = 1.4 + i * 1.6;
    card(s, 9.3, y, 3.4, 1.4);
    chip(s, 9.5, y + 0.22, COL.lcin);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: "5B6670" } }],
      { x: 9.85, y: y + 0.15, w: 2.75, h: 1.2, fontSize: 15 });
  });
  s.addNotes("Each LC input picks one of 16 local tracks. The table shows the complete code for LC0 input 0. Bits B0[26] and B1[26] choose the index pair, B1[27] and B1[28] the group and parity, B1[29] is the enable. The same code, at the same columns, applies to every LC.");
}

// ================================================================== 7. Story overview
pres.addSection({ title: "Building a graph" });
{
  const s = content("Building a graph one change at a time", "Building a graph");
  S.steps.forEach((st, i) => {
    const x = 0.6 + (i % 3) * 4.1, y = 1.4 + Math.floor(i / 3) * 2.75;
    card(s, x, y, 3.85, 2.5);
    text(s, String(i + 1), { x: x + 0.25, y: y + 0.2, w: 0.6, h: 0.6, fontSize: 30, bold: true, color: "2A78D6", fontFace: "Cambria" });
    text(s, st.title, { x: x + 0.85, y: y + 0.28, w: 2.85, h: 0.6, fontSize: 17, bold: true, color: C.text2 });
    text(s, st.desc, { x: x + 0.25, y: y + 0.95, w: 3.4, h: 0.95, fontSize: 13, color: "5B6670" });
    text(s, `${st.changes.length} bits change`, { x: x + 0.25, y: y + 1.95, w: 3.4, h: 0.35, fontSize: 14, bold: true, color: "B3261E" });
  });
  s.addNotes("The six steps use two tiles: (10,12) and its right-hand neighbour (11,12). Node A sits in LC0 of the left tile, B in LC1, C in LC0 of the right tile. Placement is fixed so that each step only shows the bits caused by the graph change.");
}

// ================================================================== 8-13. Steps
S.steps.forEach((st, si) => {
  const s = content(`Step ${si + 1} · ${st.title}`, "Building a graph");
  // ---- left: graph, then description + count
  img(s, `graph_step${si}.png`, 0.45, 1.15, 5.15, `Graph after step ${si + 1}`);
  card(s, 0.6, 5.45, 4.95, 1.35);
  text(s, String(st.changes.length), { x: 0.8, y: 5.55, w: 1.2, h: 0.75, fontSize: 40, bold: true, color: "B3261E", fontFace: "Cambria" });
  text(s, "bits changed", { x: 0.8, y: 6.3, w: 1.3, h: 0.3, fontSize: 12, color: "5B6670" });
  const v = st.verify;
  text(s, [{ text: st.desc, options: { breakLine: true } },
    { text: "✓ ", options: { color: "14855D", bold: true } },
    { text: v.unobserved ? "decompiles to this graph" : `decompiles to this graph; ${v.sim_mismatch} sim mismatches`, options: { color: "5B6670", fontSize: 11.5 } }],
    { x: 2.15, y: 5.58, w: 3.3, h: 1.15, fontSize: 13 });
  // ---- right: the tile that changed, large
  const changedTiles = [...new Set(st.changes.map((c) => `(${c.tile[0]}, ${c.tile[1]})`))];
  const key = changedTiles[0];
  const other = Object.keys(st.tiles).find((k) => k !== key);
  const otherHasNodes = Object.values(st.pos).some((p) => `(${p[0]}, ${p[1]})` === other);
  card(s, 5.85, 1.15, 6.9, 3.72, "F7F9FB");
  const changed = new Set(st.changes.filter((c) => `(${c.tile[0]}, ${c.tile[1]})` === key).map((c) => `${c.r},${c.c}`));
  ascPanel(s, 6.0, 1.25, key, st.tiles[key], S.kinds, changed, { fontSize: 10, lineSpacing: 12, w: 6.7 });
  text(s, [{ text: `tile ${other}: `, options: { bold: true, fontFace: "Courier New" } },
    { text: otherHasNodes ? "unchanged in this step (same bits as the previous step)" : "all zeros (no nodes yet)", options: { color: "5B6670" } }],
    { x: 6.0, y: 4.95, w: 6.7, h: 0.28, fontSize: 11 });
  // ---- change table
  const head = ["Subset", "Bits", "Before → after", "Meaning"];
  const body = st.subsets.map((sb) => {
    const k = kindOf(sb.subset);
    let label = sb.subset, val, mean;
    const hx = (b) => "0x" + parseInt(b, 2).toString(16).toUpperCase().padStart(4, "0");
    if (k === "lut") { label = `${sb.node} · LUT (LC${sb.subset[2]})`; val = `${hx(sb.before)} → ${hx(sb.after)}`; mean = st.labels[sb.node].split("= ")[1]; }
    else if (k === "dff") { label = `${sb.node} · register`; val = `${sb.before} → ${sb.after}`; mean = sb.meaning_after; }
    else if (k === "clock") { label = "tile clock"; val = `${sb.before} → ${sb.after}`; mean = sb.meaning_after; }
    else if (k === "lcin") { label = `${sb.node} · ${sb.subset.split("/")[1]}`; val = `${sb.before} → ${sb.after}`;
      mean = sb.meaning_after === "off" ? `off (was ${sb.carries})` : `${sb.meaning_after} = ${sb.carries}`; }
    else { label = sb.subset; val = `${sb.before} → ${sb.after}`;
      mean = sb.meaning_after === "off" ? `off (was ${sb.carries})` : `${sb.meaning_after.replace("neigh_op_", "nbr ")} = ${sb.carries}`; }
    return [k, label, compressBits(sb.bits), val, mean];
  });
  const rowsT = [head.map((c) => ({ text: c, options: { bold: true, color: C.background1, fill: { color: "1F2A37" }, fontSize: 11 } }))]
    .concat(body.map((r, i) => r.slice(1).map((c, j) => ({ text: c, options: {
      fontSize: 10.5, color: j === 0 ? TXT[r[0]] : C.text1, bold: j === 0,
      fontFace: j === 1 || j === 2 ? "Courier New" : undefined,
      fill: { color: i % 2 ? "F3F6F9" : "FFFFFF" } } }))));
  s.addTable(rowsT, { x: 5.85, y: 5.3, w: 6.9, colW: [1.55, 2.15, 1.65, 1.55], rowH: 0.2, valign: "middle",
    margin: [0, 0.06, 0, 0.06], border: { type: "none" }, objectName: name("table") });
  const notes = st.subsets.map((sb) => `${sb.subset} (${compressBits(sb.bits)}): ${sb.before} -> ${sb.after}, ${sb.meaning_before} -> ${sb.meaning_after}`).join("\n");
  s.addNotes(`${st.desc}\n\nHighlighted characters in the .asc are the bits that changed in this step; coloured 1s are set bits, coloured by component (blue LUT, violet register, green LC input mux, amber track mux, pink clock).\n\nEvery changed subset:\n${notes}`);
});

// ================================================================== 14. Summary
pres.addSection({ title: "Summary" });
{
  const s = content("Graph change → bits that change", "Summary");
  const rows = [
    ["Graph change", "Subsets written", "Bits flipped here", "Where"],
    ["Add a node", "LUT (16) + register (1) + tile clock if first node in tile (5)", `${S.steps[0].changes.length}`, "the node's LC"],
    ["Add an edge, source not yet on a track", "track mux (5) + LC input mux (5) + LUT re-index", `${S.steps[1].changes.length}`, "destination tile"],
    ["Add a node with 2 edges, same tile", "LUT + register + 1 new track + 2 input muxes", `${S.steps[2].changes.length}`, "one tile"],
    ["Add a node with 2 edges from the next tile", "LUT + register + clock + 2 neighbour tracks + 2 input muxes", `${S.steps[3].changes.length}`, "only the new tile"],
    ["Change a node's function", "LUT only", `${S.steps[4].changes.length}`, "the node's LC"],
    ["Remove an edge", "clear track + clear input mux + LUT re-index", `${S.steps[5].changes.length}`, "destination tile"],
  ];
  const tbl = rows.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: 14, bold: i === 0 || j === 2,
    align: j === 2 ? "center" : "left", color: i === 0 ? C.background1 : (j === 2 ? "B3261E" : C.text1),
    fill: { color: i === 0 ? "1F2A37" : (i % 2 ? "F3F6F9" : "FFFFFF") } } })));
  s.addTable(tbl, { x: 0.6, y: 1.4, w: 12.1, colW: [3.6, 5.2, 1.5, 1.8], rowH: 0.55, valign: "middle",
    margin: [0, 0.12, 0, 0.12], border: { type: "none" }, objectName: name("table") });
  card(s, 0.6, 5.55, 12.1, 1.15, "EAF7F1");
  text(s, [{ text: "Every graph mutation is a write to a known, fixed set of bits in one tile. ", options: { bold: true } },
    { text: "Tiles the change does not touch keep identical bits, because routing keeps existing track and pin choices." }],
    { x: 0.85, y: 5.72, w: 11.6, h: 0.85, fontSize: 16 });
  s.addNotes("Counts are the actual number of bits that flipped in each step of the example, not just the size of the subsets: writing a 5-bit mux value only flips the bits that differ from 00000.");
}

// ================================================================== 15. Verification
{
  const s = content("How the mapping was verified", "Summary");
  const steps = [["Compile", "graph_asc.py writes the bits"], ["Pack", "icepack → .bin (identical on every run)"],
                 ["Unpack", "iceunpack → .asc"], ["Decompile", "IceStorm database + wire tracing → graph"],
                 ["Simulate", "yosys: reference model vs icebox_vlog netlist"]];
  steps.forEach(([t, d], i) => {
    const x = 0.6 + i * 2.45;
    card(s, x, 1.4, 2.2, 1.6);
    chip(s, x + 0.2, 1.62, ["2A78D6", "6250D6", "6250D6", "1BAF7A", "EDA100"][i]);
    text(s, t, { x: x + 0.55, y: 1.55, w: 1.6, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
    text(s, d, { x: x + 0.2, y: 2.05, w: 1.85, h: 0.9, fontSize: 13, color: "5B6670" });
  });
  const rows = [["", "Decompiled graph = compiled graph", "Simulation mismatches"]]
    .concat(S.steps.map((st, i) => [`Step ${i + 1}: ${st.title}`, st.verify.decompile_equal ? "yes" : "NO",
      st.verify.unobserved ? "n/a (A has no inputs or consumers, so icebox_vlog drops it)" : String(st.verify.sim_mismatch)]));
  const tbl = rows.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: 13, bold: i === 0,
    color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? "1F2A37" : (i % 2 ? "F3F6F9" : "FFFFFF") } } })));
  s.addTable(tbl, { x: 0.6, y: 3.35, w: 12.1, colW: [4.2, 3.4, 4.5], rowH: 0.4, valign: "middle",
    margin: [0, 0.12, 0, 0.12], border: { type: "none" }, objectName: name("table") });
  text(s, "The same pipeline passed on 10 random graphs of 6–96 nodes (graph_asc.py self-test). Not yet tested on a board.",
    { x: 0.6, y: 6.3, w: 12.1, h: 0.4, fontSize: 13, color: "5B6670" });
  s.addNotes("Decompilation uses the generic IceStorm database rather than the compiler's tables, so it is an independent check of the mapping. The simulation compares every node output every half clock cycle.");
}

pres.writeFile({ fileName: path.join(HERE, "graph_to_asc.pptx") })
  .then(async (f) => { await applyTheme(f, THEME); console.log("wrote", f); });
