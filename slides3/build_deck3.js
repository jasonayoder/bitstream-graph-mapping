// Builds fabric_structure.pptx: how tiles, LCs, pins, tracks, nodes and edges relate, and how they are encoded.
// Run:  python3 deck3_data.py && NODE_PATH=$PWD/node_modules node build_deck3.js
const path = require("path");
const fs = require("fs");
const { execSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/home/yoder1/.claude/skills/synced/2eb7aaf2-16c1-4de4-bbae-d84ecb8eed39_edaf7de5-4bef-4e54-ab08-0d6acf141870/pptx/scripts/apply_theme.js");

const HERE = __dirname;
const FIG = (f) => path.join(HERE, "fig", f);
const D = JSON.parse(fs.readFileSync(path.join(HERE, "deck3.json")));

const THEME = {
  name: "iCE40 Fabric", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "15181D", lt1: "FFFFFF", dk2: "1F2A37", lt2: "EEF2F6", accent1: "1BAF7A", accent2: "2A78D6",
            accent3: "EB6834", accent4: "EDA100", accent5: "6250D6", accent6: "E34948", hlink: "2A78D6", folHlink: "6250D6" },
};
// one colour per physical element, as in the earlier decks
const K = { lut: "2A78D6", dff: "6250D6", pin: "1BAF7A", track: "EDA100", trackDark: "C98500", clock: "E87BA4",
            colbuf: "5F6368", span: "E34948", node: "2A78D6" };
const T = { pin: "14855D", track: "A86F00", clock: "C4507E", lut: "2A78D6", dff: "6250D6", muted: "5B6670", bad: "B3261E" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Tiles, LCs, pins and tracks";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.5, w: 11.7, h: 1.5, fontSize: 46, bold: true,
        color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.15, w: 11.0, h: 1.0, fontSize: 20,
        color: "C9D3DE", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.75, fontSize: 30, bold: true,
        color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "iCE40UP5K · fabric structure", options: { x: 0.6, y: 6.98, w: 6, h: 0.28, fontSize: 10, color: "7A8794", margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 6.98, w: 0.6, h: 0.28, fontSize: 10, color: "7A8794", align: "right" },
});

let objN = 0;
const name = (s) => `${s}-${++objN}`;
function text(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 15, color: C.text1, valign: "top",
    objectName: name("text") }, o));
}
function box(slide, x, y, w, h, fill, line, o = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, Object.assign({ x, y, w, h, rectRadius: 0.07, fill: { color: fill },
    line: { color: line || fill, width: line ? 1.25 : 0 }, objectName: name("box") }, o));
}
function rect(slide, x, y, w, h, fill, line) {
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: line || fill, width: line ? 1 : 0 },
    objectName: name("rect") });
}
function arrow(slide, x1, y1, x2, y2, color = "5B6670", width = 1.75, dash) {
  const o = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
    line: { color, width, endArrowType: "triangle" }, objectName: name("arrow") };
  if (dash) o.line.dashType = dash;
  if (x2 < x1) o.flipH = true;
  if (y2 < y1) o.flipV = true;
  slide.addShape(pres.shapes.LINE, o);
}
function line(slide, x1, y1, x2, y2, color, width = 1.25, dash) {
  const o = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
    line: { color, width }, objectName: name("line") };
  if (dash) o.line.dashType = dash;
  if ((x2 < x1) !== (y2 < y1)) o.flipV = true;
  slide.addShape(pres.shapes.LINE, o);
}
function chip(slide, x, y, color, s = 0.22) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: s, h: s, rectRadius: 0.03, fill: { color },
    line: { color, width: 0 }, objectName: name("chip") });
}
function card(slide, x, y, w, h, fill = "F3F6F9") { box(slide, x, y, w, h, fill); }
function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
function img(slide, file, x, y, w, alt, hmax) {
  const [pw, ph] = execSync(`python3 -c "from PIL import Image;i=Image.open('${FIG(file)}');print(*i.size)"`)
    .toString().trim().split(" ").map(Number);
  let h = w * ph / pw;
  if (hmax && h > hmax) { h = hmax; w = h * pw / ph; }
  slide.addImage({ path: FIG(file), x, y, w, h, altText: alt, objectName: name("figure") });
  return { w, h };
}
function labelled(slide, t, sub, x, y, w, color) {
  text(slide, [{ text: t, options: { bold: true, color: color || C.text2, breakLine: true } },
    { text: sub, options: { fontSize: 13, color: T.muted } }], { x, y, w, h: 1.0, fontSize: 16 });
}

// ================================================================== 1. Title
pres.addSection({ title: "Structure" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Structure" });
  s.addText("Tiles, LCs, pins and tracks", { placeholder: "title" });
  s.addText("How the physical parts of an iCE40UP5K logic tile carry a graph, and where each one lives in the .asc",
    { placeholder: "body" });
  const items = [["LC / node", K.lut], ["register", K.dff], ["input pin", K.pin], ["local track", K.track], ["clock", K.clock]];
  items.forEach(([t, c], i) => { chip(s, 0.8 + i * 2.3, 5.0, c, 0.3); text(s, t, { x: 1.25 + i * 2.3, y: 5.0, w: 1.9, h: 0.35, fontSize: 15, color: "DCE3EA" }); });
  s.addNotes("This deck explains the physical structure behind the graph compiler: what a tile, a logic cell, an input pin and a local track are, how a graph's nodes and edges map onto them, why some candidate edges cannot be routed, and how the clock column buffers fit in.");
}

// ================================================================== 2. Nesting
{
  const s = content("From chip to logic cell", "Structure");
  const fp = img(s, "floorplan.png", 0.55, 1.3, 2.75, "UP5K floorplan: 660 logic tiles between RAM columns", 3.5);
  text(s, [{ text: "Chip", options: { bold: true, breakLine: true } }, { text: "660 logic tiles in a 26 × 32 grid", options: { fontSize: 12, color: T.muted } }],
    { x: 0.6, y: 1.3 + fp.h + 0.1, w: 2.8, h: 0.6, fontSize: 15 });
  arrow(s, 3.45, 2.9, 3.85, 2.9);
  // tile
  const tx = 3.95, ty = 1.3, tw = 3.95, th = 3.65;
  box(s, tx, ty, tw, th, "F3F6F9", "D5DCE3");
  text(s, "logic tile", { x: tx + 0.15, y: ty + 0.1, w: 2, h: 0.3, fontSize: 13, bold: true, color: C.text2 });
  [K.track, K.trackDark, "F2BD4D", T.track].forEach((c, g) => {
    rect(s, tx + 0.25 + g * 0.22, ty + 0.55, 0.13, 2.65, c);
  });
  text(s, "32 local\ntracks", { x: tx + 0.1, y: ty + 3.22, w: 1.2, h: 0.4, fontSize: 11, color: T.track, align: "center" });
  for (let j = 0; j < 8; j++) {
    box(s, tx + 1.45, ty + 0.5 + j * 0.34, 1.6, 0.27, j === 0 ? K.lut : "FFFFFF", j === 0 ? K.lut : "D5DCE3");
    text(s, `LC${j}`, { x: tx + 1.45, y: ty + 0.53 + j * 0.34, w: 1.6, h: 0.22, fontSize: 11, align: "center", bold: j === 0,
      color: j === 0 ? C.background1 : T.muted });
  }
  text(s, "8 logic\ncells", { x: tx + 3.1, y: ty + 1.5, w: 0.8, h: 0.5, fontSize: 11, color: T.lut });
  arrow(s, 8.0, 1.85, 8.4, 1.85);
  // LC detail
  const lx = 8.5, ly = 1.3;
  box(s, lx, ly, 4.25, 2.15, "F3F6F9", "D5DCE3");
  text(s, "logic cell (LC)", { x: lx + 0.15, y: ly + 0.1, w: 2.5, h: 0.3, fontSize: 13, bold: true, color: C.text2 });
  for (let k = 0; k < 4; k++) {
    chip(s, lx + 0.25, ly + 0.55 + k * 0.36, K.pin, 0.24);
    text(s, `in_${k}`, { x: lx + 0.55, y: ly + 0.56 + k * 0.36, w: 0.6, h: 0.24, fontSize: 11, color: T.pin, fontFace: "Courier New" });
    arrow(s, lx + 1.12, ly + 0.67 + k * 0.36, lx + 1.42, ly + 1.12, "9AA4AE", 1);
  }
  box(s, lx + 1.45, ly + 0.75, 1.0, 0.8, K.lut);
  text(s, "LUT4\n16 bits", { x: lx + 1.45, y: ly + 0.85, w: 1.0, h: 0.6, fontSize: 12, bold: true, color: C.background1, align: "center" });
  arrow(s, lx + 2.48, ly + 1.15, lx + 2.75, ly + 1.15, "9AA4AE", 1.25);
  box(s, lx + 2.78, ly + 0.85, 0.75, 0.6, K.dff);
  text(s, "DFF", { x: lx + 2.78, y: ly + 1.0, w: 0.75, h: 0.3, fontSize: 12, bold: true, color: C.background1, align: "center" });
  arrow(s, lx + 3.55, ly + 1.15, lx + 4.05, ly + 1.15, "5B6670", 1.5);
  text(s, "out", { x: lx + 3.6, y: ly + 0.82, w: 0.5, h: 0.3, fontSize: 11, color: T.muted });
  text(s, "The output goes to this tile's tracks and, hard-wired, to all 8 neighbouring tiles.",
    { x: lx, y: ly + 2.25, w: 4.25, h: 0.6, fontSize: 12, color: T.muted });
  // mapping cards
  const maps = [[K.lut, "Node", "one LC: LUT4 + optional DFF"], [K.dff, "Function", "16 LUT bits + 1 register bit"],
                [K.pin, "Edge", "source LC output → a track → an input pin"], [K.track, "Tile", "8 nodes sharing 32 tracks and 32 pins"]];
  maps.forEach(([c, t, d], i) => {
    const x = 0.6 + i * 3.05;
    card(s, x, 5.45, 2.85, 1.3);
    chip(s, x + 0.2, 5.65, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: T.muted } }],
      { x: x + 0.55, y: 5.58, w: 2.2, h: 1.1, fontSize: 17 });
  });
  s.addNotes("The chip is a grid of tiles; each logic tile has eight logic cells and a shared pool of 32 local tracks. Each logic cell is a 4-input LUT, an optional flip-flop, and four input pins. A graph node occupies one logic cell; an edge is the path from a source cell's output, onto a track in the destination tile, into one of the destination cell's input pins.");
}

// ================================================================== 3. Edge end to end
{
  const s = content("One edge, end to end", "Structure");
  text(s, "Edge A → C from the step-by-step deck: A is LC0 of tile (10,12); C is LC0 of tile (11,12), one tile to the right.",
    { x: 0.6, y: 1.25, w: 12.1, h: 0.35, fontSize: 15, color: T.muted });
  const steps = [
    { t: "Source output", sub: "A = LC0 of tile (10,12)", bits: "no bits: hard-wired", c: K.lut, tc: T.lut },
    { t: "Neighbour wire", sub: "seen in (11,12) as neigh_op_lft_0", bits: "no bits: hard-wired", c: "9AA4AE", tc: T.muted },
    { t: "Track mux", sub: "local_g1_0 selects lft LC0", bits: "B4[14] B5[14–17] = 10101", c: K.track, tc: T.track },
    { t: "Local track", sub: "wire local_g1_0 in (11,12)", bits: "shared: any pin may tap it", c: K.trackDark, tc: T.track },
    { t: "Pin mux", sub: "C.in_3 selects local_g1_0", bits: "B0[31–34] B1[31] = 01010", c: K.pin, tc: T.pin },
    { t: "Destination LUT", sub: "C = LC0 of (11,12)", bits: "B0,B1[36–43] = 0xCC00", c: K.lut, tc: T.lut },
  ];
  steps.forEach((st, i) => {
    const x = 0.6 + i * 2.05, y = 1.95;
    box(s, x, y, 1.8, 1.55, st.c);
    text(s, st.t, { x: x + 0.08, y: y + 0.1, w: 1.64, h: 0.6, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
    text(s, st.sub, { x: x + 0.08, y: y + 0.75, w: 1.64, h: 0.75, fontSize: 11.5, color: C.background1, align: "center" });
    text(s, st.bits, { x: x, y: y + 1.65, w: 1.8, h: 0.55, fontSize: 11, color: st.tc, align: "center", fontFace: "Courier New", bold: true });
    if (i < steps.length - 1) arrow(s, x + 1.82, y + 0.78, x + 2.03, y + 0.78, "5B6670", 1.75);
  });
  const notes = [
    [K.track, "10 configuration bits make the edge", "5 in the track mux (put A on a track) + 5 in the pin mux (connect that track to C). Both live in the destination tile."],
    [K.lut, "The LUT is told where A arrived", "A arrived on pin in_3 and B on in_1, so C's AND is stored as 0xCC00 (in3 AND in1), not 0x8888 (in0 AND in1)."],
    [K.trackDark, "A track has one origin, many destinations", "If another LC in (11,12) also reads A, it taps the same track: only its own 5 pin bits are new."],
  ];
  notes.forEach(([c, t, d], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 4.45, 3.85, 2.3);
    chip(s, x + 0.25, 4.7, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: T.muted } }],
      { x: x + 0.6, y: 4.62, w: 3.1, h: 2.0, fontSize: 16 });
  });
  s.addNotes("Every value on this slide is from the compiled .asc of step 4 in the previous deck. The source side of the edge costs nothing: LC outputs are wired permanently to the tile's own tracks and to all eight neighbours. The configurable part is entirely in the destination tile: one track-mux value and one pin-mux value.");
}

// ================================================================== 4. .asc regions
{
  const s = content("Where each part lives in the .asc", "Structure");
  const im = img(s, "asc_regions.png", 0.6, 1.2, 12.1, "Logic tile bit map with labelled regions: clock, column buffer, track muxes, pin muxes, LUTs, DFF, span wires");
  const y = 1.2 + im.h + 0.2;
  const items = [
    [K.track, "Tracks", "cols 14–25: 32 muxes × 5 bits"],
    [K.pin, "Pins", "cols 26–35 (+ cascade bits in col 50)"],
    [K.lut, "LUTs", "cols 36–43, two rows per LC"],
    [K.dff, "LC config", "cols 44–45 (DFF enable = col 45)"],
    [K.clock, "Clock select", "cols 0–2, rows B2–B15"],
    [K.span, "Span wires", "kept at 0 by the compiler"],
  ];
  items.forEach(([c, t, d], i) => {
    const x = 0.6 + i * 2.03;
    chip(s, x, y + 0.04, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 11.5, color: T.muted } }],
      { x: x + 0.3, y, w: 1.7, h: 0.75, fontSize: 14 });
  });
  s.addNotes("Every logic tile in the .asc is 16 rows by 54 columns, and every position has a fixed meaning. The graph only ever uses the track muxes, pin muxes, LUTs, the DFF bit and the clock select. The grey column-buffer bits in column 7 belong to the clock network, not to the graph.");
}

// ================================================================== 5. Track rules
pres.addSection({ title: "Tracks and pins" });
{
  const s = content("Tracks: two rules decide what can ride where", "Tracks and pins");
  // index rule grid
  labelled(s, "Rule 1 · index", "Output of LC i (in any tile) can only enter on the 4 tracks ending in _i", 0.6, 1.25, 5.6, T.track);
  const gx = 1.15, gy = 2.35, cw = 0.58, ch = 0.5;
  for (let g = 0; g < 4; g++) {
    text(s, `group ${g}`, { x: 0.25, y: gy + g * ch + 0.13, w: 0.85, h: 0.25, fontSize: 11, color: T.track, align: "right" });
    for (let i = 0; i < 8; i++) {
      const hit = i === 6;
      rect(s, gx + i * cw, gy + g * ch, cw - 0.06, ch - 0.06, hit ? (g < 2 ? K.track : K.trackDark) : "F1F1EF");
      text(s, `${g}.${i}`, { x: gx + i * cw, y: gy + g * ch + 0.13, w: cw - 0.06, h: 0.25, fontSize: 10, align: "center",
        color: hit ? (g < 2 ? C.text1 : C.background1) : "9AA4AE", bold: hit });
    }
  }
  for (let i = 0; i < 8; i++) text(s, `_${i}`, { x: gx + i * cw, y: gy - 0.3, w: cw, h: 0.25, fontSize: 11, align: "center", color: T.muted });
  text(s, "Example: an LC6 output can only use local_g0_6, g1_6, g2_6 or g3_6 (highlighted).",
    { x: 0.6, y: 4.5, w: 5.6, h: 0.6, fontSize: 13, color: T.muted });
  // direction compass
  labelled(s, "Rule 2 · direction", "From a neighbour, only 2 of those 4 tracks: which 2 depends on the direction", 6.9, 1.25, 5.8, T.track);
  const dirs = [["tnl", 2], ["top", 0], ["tnr", 2], ["lft", 0], ["own", -1], ["rgt", 2], ["bnl", 2], ["bot", 0], ["bnr", 0]];
  const cx = 7.0, cy = 2.2, cs = 0.9;
  dirs.forEach(([d, g], k) => {
    const r = Math.floor(k / 3), c = k % 3;
    const fill = g === 0 ? K.track : (g === 2 ? K.trackDark : "FFFFFF");
    box(s, cx + c * (cs + 0.08), cy + r * (cs + 0.08), cs, cs, fill, g < 0 ? K.lut : undefined);
    text(s, [{ text: d === "own" ? "own LC" : d, options: { bold: true, breakLine: true } },
      { text: g === 0 ? "groups 0, 1" : (g === 2 ? "groups 2, 3" : "all 4"), options: { fontSize: 10 } }],
      { x: cx + c * (cs + 0.08), y: cy + r * (cs + 0.08) + 0.27, w: cs, h: 0.5, fontSize: 13, align: "center",
        color: g === 2 ? C.background1 : C.text1 });
  });
  text(s, "So in one tile, at most 4 different LC-i outputs can arrive, and at most 2 of them from the amber directions (top, bottom, left, bottom-right) or 2 from the dark ones.",
    { x: 10.05, y: 2.2, w: 2.65, h: 2.9, fontSize: 13, color: T.muted });
  card(s, 0.6, 5.4, 12.1, 1.3, "FFF6E0");
  text(s, [{ text: "A track is one physical wire inside the tile. ", options: { bold: true } },
    { text: "Its 5-bit mux holds one value, so it carries one origin. Any number of pins in the tile can read it, so it can have many destinations." }],
    { x: 0.85, y: 5.58, w: 11.6, h: 0.95, fontSize: 16 });
  s.addNotes("These two rules come straight from the chip database. Track local_gG_i can only select output i of the own LC or of a neighbour; groups 0 and 1 see the bottom, bottom-right, left and top neighbours, groups 2 and 3 see the right, top-left, top-right and bottom-left neighbours. They are the reason some edges cannot be routed.");
}

// ================================================================== 6. Pins
{
  const s = content("Pins: each input sees half of the tracks", "Tracks and pins");
  const im = img(s, "pin_reach.png", 0.6, 1.3, 12.1, "Matrix of which of the 32 tracks each input pin of LC0 can select");
  text(s, "Green = the pin's 5-bit mux has a value that selects that track (LC0 shown; every LC is the same).",
    { x: 0.6, y: 1.3 + im.h + 0.1, w: 12.1, h: 0.35, fontSize: 13, color: T.muted });
  const pts = [
    [K.pin, "in_0 and in_2 see one half", "even track indices in groups 0 and 2, odd in groups 1 and 3"],
    [K.pin, "in_1 and in_3 see the other half", "in_3 also gives up local_g0_1 to the carry chain"],
    [K.lut, "Consequence for a 4-input node", "its four sources must sit two in each half; the LUT is re-indexed to match the pins used"],
  ];
  pts.forEach(([c, t, d], i) => {
    const x = 0.6 + i * 4.1, y = 4.3;
    card(s, x, y, 3.85, 1.85);
    chip(s, x + 0.25, y + 0.25, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: T.muted } }],
      { x: x + 0.6, y: y + 0.18, w: 3.1, h: 1.55, fontSize: 16 });
  });
  text(s, "Input 2 can also be driven by the previous LUT's output (cascade bit, column 50). The compiler keeps it off, so each pin has exactly one driver.",
    { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 13, color: T.muted });
  s.addNotes("A pin mux is 5 bits: one enable bit and four bits choosing one of 16 tracks. Two pins of each LC share one half of the tracks and the other two share the other half. That is the second constraint the router has to satisfy, after the track rules.");
}

// ================================================================== 7. Router
pres.addSection({ title: "Routing" });
{
  const s = content("The router: an assignment puzzle per tile", "Routing");
  // columns
  const colX = [0.7, 3.6, 6.5], top = 1.85;
  ["Sources needed", "Local tracks", "Input pins of C"].forEach((h, i) =>
    text(s, h, { x: colX[i], y: 1.3, w: 2.3, h: 0.35, fontSize: 15, bold: true, color: [T.lut, T.track, T.pin][i] }));
  const src = [["A", "lft LC0"], ["B", "lft LC1"]];
  const trk = ["local_g0_0", "local_g1_0", "local_g0_1", "local_g1_1"];
  const pins = ["in_0", "in_1", "in_2", "in_3"];
  src.forEach(([n, d], i) => { box(s, colX[0], top + 0.35 + i * 1.6, 2.1, 0.7, K.lut);
    text(s, [{ text: n + "  ", options: { bold: true, fontSize: 16 } }, { text: d, options: { fontSize: 12 } }],
      { x: colX[0] + 0.15, y: top + 0.55 + i * 1.6, w: 1.9, h: 0.35, color: C.background1 }); });
  trk.forEach((t, i) => { const used = t === "local_g1_0" || t === "local_g0_1";
    box(s, colX[1], top + i * 0.85, 2.1, 0.6, used ? K.track : "FFFFFF", used ? undefined : "E0C78F");
    text(s, t, { x: colX[1], y: top + 0.17 + i * 0.85, w: 2.1, h: 0.3, fontSize: 12, align: "center", fontFace: "Courier New", bold: used,
      color: used ? C.text1 : T.track }); });
  pins.forEach((p, i) => { const used = p === "in_3" || p === "in_1";
    box(s, colX[2], top + i * 0.85, 1.6, 0.6, used ? K.pin : "FFFFFF", used ? undefined : "A9DCC6");
    text(s, p, { x: colX[2], y: top + 0.17 + i * 0.85, w: 1.6, h: 0.3, fontSize: 12, align: "center", fontFace: "Courier New", bold: used,
      color: used ? C.background1 : T.pin }); });
  // options (grey dashed) and chosen (solid)
  const sy = (i) => top + 0.7 + i * 1.6, ty = (i) => top + 0.3 + i * 0.85;
  line(s, colX[0] + 2.1, sy(0), colX[1], ty(0), "B4BCC4", 1, "dash");
  line(s, colX[0] + 2.1, sy(1), colX[1], ty(3), "B4BCC4", 1, "dash");
  line(s, colX[0] + 2.1, sy(0), colX[1], ty(1), "15181D", 2.25);
  line(s, colX[0] + 2.1, sy(1), colX[1], ty(2), "15181D", 2.25);
  line(s, colX[1] + 2.1, ty(1), colX[2], ty(3), "15181D", 2.25);
  line(s, colX[1] + 2.1, ty(2), colX[2], ty(1), "15181D", 2.25);
  line(s, colX[1] + 2.1, ty(0), colX[2], ty(0), "B4BCC4", 1, "dash");
  text(s, "solid = chosen in step 4 · dashed = other legal options", { x: 0.7, y: 5.4, w: 7.4, h: 0.3, fontSize: 12, color: T.muted });
  const steps = [
    ["1", "Put each needed source on its own track", "only tracks allowed by the index and direction rules"],
    ["2", "Give each input of each node its own pin", "the pin must see the track its source is on"],
    ["3", "Search with backtracking", "the whole tile is re-solved, so existing edges may move to make room"],
    ["4", "Write the answer as bits", "track-mux values, pin-mux values, re-indexed LUTs"],
  ];
  steps.forEach(([n, t, d], i) => {
    const y = 1.3 + i * 1.1;
    s.addShape(pres.shapes.OVAL, { x: 8.75, y, w: 0.45, h: 0.45, fill: { color: "1F2A37" }, line: { color: "1F2A37", width: 0 }, objectName: name("num") });
    text(s, n, { x: 8.75, y: y + 0.07, w: 0.45, h: 0.3, fontSize: 15, bold: true, align: "center", color: C.background1 });
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: T.muted } }],
      { x: 9.35, y: y - 0.03, w: 3.4, h: 1.2, fontSize: 15 });
  });
  card(s, 0.6, 5.85, 12.1, 0.9, "EEF2F6");
  text(s, [{ text: "The router is software (route_tile in graph_asc.py), ", options: { bold: true } },
    { text: "not a part of the chip. Tiles are independent puzzles because edges only cross tile borders on hard-wired neighbour wires." }],
    { x: 0.85, y: 6.03, w: 11.6, h: 0.6, fontSize: 15 });
  s.addNotes("For tile (11,12): A arrives from the left neighbour's LC0, so it may use local_g0_0 or local_g1_0; B from the left neighbour's LC1 may use local_g0_1 or local_g1_1. The router picked local_g1_0 and local_g0_1, then pins in_3 and in_1 that can see them. Pin in_0 could also have taken A if A had been put on local_g0_0.");
}

// ================================================================== 8. Neutral variant
{
  const s = content("Same graph, different bits", "Routing");
  const V = D.variant;
  const cols = [["Option 1 (compiled)", V.a, "local_g1_0", "B4[14] B5[14–17]", "in_3", "B0[31–34] B1[31]"],
                ["Option 2 (forced)", V.b, "local_g0_0", "B0[14] B1[14–17]", "in_0", "B0[26] B1[26–29]"]];
  cols.forEach(([title, v, tr, tbits, pin, pbits], i) => {
    const x = 0.6 + i * 6.15;
    card(s, x, 1.3, 5.95, 3.55);
    text(s, title, { x: x + 0.3, y: 1.45, w: 5.4, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
    const chain = [["A", K.lut, "lft LC0"], [tr, K.track, tbits], [pin, K.pin, pbits], ["C", K.lut, `LUT ${v.lut}`]];
    chain.forEach(([t, c, sub], k) => {
      const bx = x + 0.3 + k * 1.42;
      box(s, bx, 2.1, 1.22, 0.75, c);
      text(s, t, { x: bx, y: 2.3, w: 1.22, h: 0.35, fontSize: k === 1 ? 11 : 15, bold: true, align: "center",
        color: c === K.track ? C.text1 : C.background1, fontFace: k === 1 || k === 2 ? "Courier New" : undefined });
      text(s, sub, { x: bx - 0.05, y: 2.95, w: 1.32, h: 0.6, fontSize: 10.5, align: "center", color: T.muted, fontFace: "Courier New" });
      if (k < 3) arrow(s, bx + 1.23, 2.47, bx + 1.4, 2.47, "5B6670", 1.5);
    });
    text(s, i === 0 ? "A on track g1_0, which pin in_3 can see. C stores AND as 0xCC00 (in3 AND in1)."
                    : "A on track g0_0. Pin in_3 cannot see g0_0, so A moves to in_0 and C stores AND as 0x8888.",
      { x: x + 0.3, y: 3.75, w: 5.4, h: 0.9, fontSize: 14 });
  });
  const stats = [[String(V.bits_changed), "bits differ between the two .asc files (all in tile (11,12))"],
                 [`${V.sim_mismatch[0]} / ${V.sim_mismatch[1]}`, "simulation mismatches: both behave exactly like the graph"]];
  stats.forEach(([big, d], i) => {
    const x = 0.6 + i * 6.15;
    text(s, big, { x, y: 5.1, w: 1.8, h: 0.8, fontSize: 40, bold: true, color: i ? "14855D" : T.bad, fontFace: "Cambria" });
    text(s, d, { x: x + 1.9, y: 5.25, w: 4.0, h: 0.7, fontSize: 15 });
  });
  text(s, "These are neutral variants: the endpoints (A's output wire, C's LUT) are the same; the track wire inside the tile, the pin and the LUT order change. The router uses this freedom when it re-solves a tile.",
    { x: 0.6, y: 6.1, w: 12.1, h: 0.65, fontSize: 13, color: T.muted });
  s.addNotes("Both versions were compiled, simulated against the graph, and decompiled. The logical graph is identical; only the physical encoding differs. For evolution, these variants are mutations that change bits without changing behaviour.");
}

// ================================================================== 9. Rejection example
{
  const s = content("Why some candidate edges were rejected", "Routing");
  text(s, "Tile (1,2) in the maximum-density run. LC5 wants a 3rd input from the top tile's LC6.",
    { x: 0.6, y: 1.25, w: 7.4, h: 0.35, fontSize: 15, color: T.muted });
  const occ = [["local_g0_6", "bot LC6", 0], ["local_g1_6", "bnr LC6", 0], ["local_g2_6", "rgt LC6", 2], ["local_g3_6", "own LC6", 2]];
  occ.forEach(([t, who, g], i) => {
    const y = 1.85 + i * 0.78;
    box(s, 0.6, y, 2.4, 0.6, g === 0 ? K.track : K.trackDark);
    text(s, t, { x: 0.6, y: y + 0.17, w: 2.4, h: 0.3, fontSize: 13, bold: true, align: "center", fontFace: "Courier New",
      color: g === 0 ? C.text1 : C.background1 });
    arrow(s, 4.6, y + 0.3, 3.05, y + 0.3, "5B6670", 1.5);
    box(s, 4.65, y, 2.2, 0.6, "FFFFFF", "D5DCE3");
    text(s, who, { x: 4.65, y: y + 0.17, w: 2.2, h: 0.3, fontSize: 13, align: "center" });
  });
  box(s, 4.65, 5.05, 2.2, 0.6, "FCE4E4", "E34948");
  text(s, "top LC6 (new)", { x: 4.65, y: 5.22, w: 2.2, h: 0.3, fontSize: 13, bold: true, align: "center", color: T.bad });
  arrow(s, 4.6, 5.35, 3.05, 5.35, "E34948", 1.75, "dash");
  box(s, 0.6, 5.05, 2.4, 0.6, "FFFFFF", "E34948");
  text(s, "no free track", { x: 0.6, y: 5.22, w: 2.4, h: 0.3, fontSize: 13, bold: true, align: "center", color: T.bad });
  text(s, "All 4 index-6 tracks already carry other sources. Top must use group 0 or 1, and bottom and bottom-right hold both.",
    { x: 0.6, y: 5.85, w: 6.4, h: 0.85, fontSize: 13, color: T.muted });
  const R = D.rejections;
  s.addChart(pres.charts.BAR, [{ name: "Rejections", labels: ["Track capacity", "Pin reach", "Router search limit"],
    values: [R.track_capacity, R.pin_reach, R.search_limit] }], {
    x: 7.4, y: 1.3, w: 5.3, h: 3.4, barDir: "bar", catAxisOrientation: "maxMin", chartColors: ["E34948"],
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: "15181D", dataLabelFontSize: 13, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: "15181D", catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 50,
    showTitle: true, title: `Causes of ${R.tried - R.kept} rejections (${R.tiles} tiles replayed)`, titleFontSize: 13,
    titleColor: "15181D", titleFontFace: "+mn-lt" });
  card(s, 7.4, 4.95, 5.3, 1.75, "FCE4E4");
  text(s, [{ text: "Not a collision. ", options: { bold: true } },
    { text: `The router never puts two sources on one track; it rejects instead. ${Math.round(100 * (R.tried - R.kept) / R.tried)}% of candidates were rejected at maximum density, about 3% at normal density.` }],
    { x: 7.65, y: 5.12, w: 4.85, h: 1.45, fontSize: 14 });
  s.addNotes("The assignment shown is forced: bottom and bottom-right can only use groups 0 and 1, so they take local_g0_6 and local_g1_6 in some order; right and the own LC6 then use groups 2 and 3. The top neighbour also needs group 0 or 1, so there is no legal track. 308 of the 309 replayed rejections were this kind of track-capacity limit; one was a pin-reach limit; none were caused by the search giving up.");
}

// ================================================================== 10. What happened next
{
  const s = content("What happens to a rejected edge", "Routing");
  const cols = [
    [K.span, "In the full-fabric test", ["The test generator dropped that edge", "and tried a different source node for the same input", "so the final graph is the proposal minus edges that do not fit", "every node still reached 4 inputs (~70 neighbours to choose from)"]],
    [K.lut, "In evolution (target graph fixed)", ["Move a node to another LC index or tile: it then needs different tracks", "or reject the mutation and try another", "or (future) carry the edge on span wires, with a contention-aware router"]],
  ];
  cols.forEach(([c, t, pts], i) => {
    const x = 0.6 + i * 6.15;
    card(s, x, 1.3, 5.95, 4.0);
    chip(s, x + 0.3, 1.58, c, 0.3);
    text(s, t, { x: x + 0.8, y: 1.5, w: 4.9, h: 0.45, fontSize: 19, bold: true, color: C.text2 });
    text(s, pts.map((p, k) => ({ text: p, options: { bullet: true, breakLine: k < pts.length - 1 } })),
      { x: x + 0.4, y: 2.2, w: 5.3, h: 3.0, fontSize: 16, paraSpaceAfter: 8 });
  });
  card(s, 0.6, 5.55, 12.1, 1.15, "EEF2F6");
  text(s, [{ text: "“Alternative” never meant a different wire for the same edge. ", options: { bold: true } },
    { text: "Different wires for the same edge do exist (previous slide), but a rejected edge had no legal wire at all at that placement." }],
    { x: 0.85, y: 5.72, w: 11.6, h: 0.85, fontSize: 15 });
  s.addNotes("This corrects an earlier phrase. The full-fabric generator only kept edges that routed, so when a candidate was rejected it simply picked another neighbour as the source. When evolving a fixed graph, a rejected edge means that placement does not work and something about the placement or the graph has to change.");
}

// ================================================================== 11. Column buffers
pres.addSection({ title: "Clock" });
{
  const s = content("Column buffers: getting the clock to every tile", "Clock");
  const fp = img(s, "floorplan.png", 0.55, 1.25, 3.4, "Floorplan with column-buffer tiles marked in rows 4/5, 14/15, 26/27", 5.4);
  text(s, "black squares = tiles holding column-buffer enables", { x: 0.6, y: 1.25 + fp.h + 0.05, w: 3.6, h: 0.3, fontSize: 11, color: T.muted });
  const chain = [
    ["Pin 35", "clock input", "9AA4AE", "IO tile config"],
    ["Global buffer", "drives glb_netwk_4", "9AA4AE", "IO tile config"],
    ["Column buffer", "one per column segment", K.colbuf, "ColBufCtrl: B13[7]"],
    ["Tile clock mux", "picks glb_netwk_4", K.clock, "B2[0–2] B3[0,2] = 01100"],
    ["Flip-flops", "of the tile's LCs", K.dff, "DFF bit per LC: B(2j)[45]"],
  ];
  chain.forEach(([t, d, c, bits], i) => {
    const y = 1.3 + i * 0.98;
    box(s, 4.5, y, 2.6, 0.75, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 11 } }],
      { x: 4.6, y: y + 0.08, w: 2.4, h: 0.6, fontSize: 14, color: C.background1, align: "center" });
    text(s, bits, { x: 7.25, y: y + 0.22, w: 2.4, h: 0.35, fontSize: 11.5, fontFace: "Courier New", color: c === "9AA4AE" ? T.muted : (c === K.clock ? T.clock : C.text1) });
    if (i < chain.length - 1) arrow(s, 5.8, y + 0.77, 5.8, y + 0.96, "5B6670", 1.5);
  });
  const facts = [
    ["131", "enable bits the repair set", "22 logic columns × 6 segments = 132; the template already had 1"],
    ["0", "graph bits touched", "the enables live in column 7, rows B8–B15, outside every graph subset"],
    ["!", "invisible in simulation", "icebox_vlog does not model column buffers; only hardware would fail"],
  ];
  facts.forEach(([big, t, d], i) => {
    const y = 1.25 + i * 1.82;
    card(s, 9.75, y, 2.95, 1.7);
    text(s, big, { x: 9.95, y: y + 0.12, w: 0.85, h: 0.55, fontSize: 28, bold: true, color: i === 2 ? T.bad : T.lut, fontFace: "Cambria" });
    text(s, t, { x: 10.8, y: y + 0.2, w: 1.85, h: 0.5, fontSize: 13, bold: true });
    text(s, d, { x: 9.95, y: y + 0.75, w: 2.6, h: 0.9, fontSize: 11.5, color: T.muted });
  });
  s.addNotes("The clock pin drives global network 4. The network runs down each column in segments, and each segment's buffer is switched on by one ColBufCtrl bit (B13[7] for network 4) in a logic tile in rows 4/5, 14/15 or 26/27. The template came from a design that used one segment, so icebox_colbuf -f had to switch on the other 131 for a graph that fills the chip.");
}

// ================================================================== 12. Comparison
{
  const s = content("Rejections vs column buffers", "Clock");
  const rows = [
    ["", "Rejected edges", "Column-buffer repair"],
    ["Resource", "local tracks and pins inside a tile", "the global clock network between tiles"],
    ["What goes wrong", "not enough tracks of the right index and direction", "a switch that is simply off"],
    ["Is it a collision?", "no: the router refuses rather than share a track", "no: nothing is driven twice, the clock is just missing"],
    ["Bits involved", "track-mux and pin-mux fields (graph subsets)", "ColBufCtrl, column 7 rows B8–B15 (not graph bits)"],
    ["Fix", "choose another source, move a node, or reject the mutation", "icebox_colbuf -f before packing (automatic)"],
    ["Seen in simulation?", "yes, as a routing failure before any bits are written", "no: only on hardware"],
  ];
  const tbl = rows.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: 15, bold: i === 0 || j === 0,
    color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? "1F2A37" : (j === 0 ? "E3E8ED" : (i % 2 ? "F3F6F9" : "FFFFFF")) } } })));
  s.addTable(tbl, { x: 0.6, y: 1.35, w: 12.1, colW: [2.6, 4.75, 4.75], rowH: 0.7, valign: "middle", margin: [0, 0.12, 0, 0.12],
    border: { type: "none" }, objectName: name("table") });
  s.addNotes("The only thing the two have in common is that both involve bits the compiler has to manage beyond the node and edge bits themselves.");
}

// ================================================================== 13. Full fabric
pres.addSection({ title: "Results" });
{
  const s = content("Full fabric: 5,280 nodes, no collisions", "Results");
  const F = D.fabric;
  const runs = [["Normal density", F.normal, "inputs per node 1–4"], ["Maximum density", F.max, "4 inputs per node, every pin in use"]];
  runs.forEach(([t, f, d], i) => {
    const x = 0.6 + i * 3.1;
    card(s, x, 1.3, 2.9, 3.1);
    text(s, t, { x: x + 0.25, y: 1.45, w: 2.5, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
    text(s, f.edges.toLocaleString("en-US"), { x: x + 0.25, y: 1.9, w: 2.5, h: 0.7, fontSize: 36, bold: true, color: T.lut, fontFace: "Cambria" });
    text(s, [{ text: "edges", options: { breakLine: true } }, { text: `${f.cross.toLocaleString("en-US")} between tiles`, options: { breakLine: true } },
      { text: `tracks used per tile: ${f.tracks}`, options: { breakLine: true } }, { text: d, options: { color: T.muted } }],
      { x: x + 0.25, y: 2.65, w: 2.5, h: 1.7, fontSize: 13 });
  });
  const checks = ["Every LC used exactly once", "No bit set outside the graph subsets", "No span wire or routing switch on",
    "No net with two drivers, whole fabric", "Column-buffer repair touched only ColBufCtrl", "icepack deterministic, .bin round trip identical",
    "Decompiled graph = compiled graph", "Every node output matches the reference in simulation"];
  text(s, "8 checks, both runs", { x: 6.95, y: 1.3, w: 5.7, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  checks.forEach((c, i) => {
    const y = 1.8 + i * 0.4;
    chip(s, 6.95, y + 0.05, "1BAF7A", 0.22);
    text(s, "✓", { x: 6.95, y: y + 0.03, w: 0.22, h: 0.22, fontSize: 11, bold: true, color: C.background1, align: "center" });
    text(s, c, { x: 7.3, y, w: 5.4, h: 0.35, fontSize: 15 });
  });
  card(s, 0.6, 5.3, 12.1, 1.4, "EAF7F1");
  text(s, [{ text: "Three islands. ", options: { bold: true } },
    { text: "The RAM columns at x = 6 and 19 split the logic tiles into x 1–5, 7–18 and 20–24. Neighbour wires do not cross them, so the chain through all nodes is one chain per island. Joining the islands would need span wires." }],
    { x: 0.85, y: 5.45, w: 11.6, h: 1.15, fontSize: 16 });
  s.addNotes("Both runs filled every logic cell. The maximum-density run used every LC input pin in the fabric. All checks were automated in full_fabric_test.py; nothing has been tested on a board yet.");
}

// ================================================================== 14. Summary table
{
  const s = content("How it all fits", "Results");
  const rows = [
    ["Element", "What it is", "Per tile", "Graph role", "Bits in the .asc"],
    ["Tile", "16 × 54 block of the .asc", "—", "a neighbourhood of 8 nodes", "its own 864 bits"],
    ["Logic cell (LC)", "LUT4 + DFF + 4 pins", "8", "one node", "rows B(2j), B(2j+1)"],
    ["LUT", "16-entry truth table", "8", "node function", "cols 36–43, 16 bits"],
    ["DFF bit", "register on/off", "8", "registered or not", "B(2j)[45]"],
    ["Input pin", "5-bit mux over 16 tracks", "32", "edge, destination end", "cols 26–35, 5 bits"],
    ["Local track", "wire + 5-bit mux over own/neighbour outputs", "32", "edge, middle (shared by fan-out)", "cols 14–25, 5 bits"],
    ["Neighbour wire", "hard-wired LC output to 8 neighbours", "—", "edge, source end", "no bits"],
    ["Clock select", "picks the global clock", "1", "makes registers tick", "B2[0–2] B3[0,2]"],
    ["Column buffer", "enables the clock in a column segment", "0 or 1", "none (chip plumbing)", "col 7, B8–B15"],
  ];
  const kc = [null, null, K.lut, K.lut, K.dff, K.pin, K.track, "9AA4AE", K.clock, K.colbuf];
  const tbl = rows.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: 13.5, bold: i === 0 || j === 0,
    color: i === 0 ? C.background1 : C.text1, fontFace: j === 4 && i > 0 ? "Courier New" : undefined,
    fill: { color: i === 0 ? "1F2A37" : (j === 0 && kc[i] ? "FFFFFF" : (i % 2 ? "F3F6F9" : "FFFFFF")) } } })));
  s.addTable(tbl, { x: 0.85, y: 1.3, w: 11.85, colW: [1.95, 3.6, 1.0, 2.75, 2.55], rowH: 0.52, valign: "middle",
    margin: [0, 0.1, 0, 0.1], border: { type: "none" }, objectName: name("table") });
  kc.forEach((c, i) => { if (c) chip(s, 0.55, 1.3 + i * 0.52 + 0.15, c, 0.22); });
  s.addNotes("Summary of every physical element, how many each tile has, what it means for the graph, and where its bits are. Everything except the neighbour wires is set by fixed-position bits in the tile's 16 by 54 block.");
}

pres.writeFile({ fileName: path.join(HERE, "fabric_structure.pptx") })
  .then(async (f) => { await applyTheme(f, THEME); console.log("wrote", f); });
