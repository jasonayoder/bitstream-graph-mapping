// Builds ice40_bit_evolution.pptx from the experiment outputs.
// Run:  python3 make_figures.py && node build_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL_DIR
  ? path.join(process.env.PPTX_SKILL_DIR, "scripts/apply_theme.js")
  : "/home/yoder1/.claude/skills/synced/2eb7aaf2-16c1-4de4-bbae-d84ecb8eed39_edaf7de5-4bef-4e54-ab08-0d6acf141870/pptx/scripts/apply_theme.js");

const HERE = __dirname;
const FIG = (f) => path.join(HERE, "fig", f);
const A = JSON.parse(fs.readFileSync(path.join(HERE, "..", "build", "anatomy.json")));
const COL = JSON.parse(fs.readFileSync(FIG("colors.json")));
const CNT = JSON.parse(fs.readFileSync(FIG("counts.json")));
const MCOL = JSON.parse(fs.readFileSync(FIG("mask_colors.json")));
const MCNT = JSON.parse(fs.readFileSync(FIG("mask_counts.json")));
const hex = (c) => c.replace("#", "").toUpperCase();

const THEME = {
  name: "iCE40 Bits",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "15181D", lt1: "FFFFFF", dk2: "1F2A37", lt2: "EEF2F6",
    accent1: "1BAF7A", accent2: "2A78D6", accent3: "EB6834",
    accent4: "EDA100", accent5: "6250D6", accent6: "E34948",
    hlink: "2A78D6", folHlink: "6250D6",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Evolving iCE40 tiles bit by bit";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.5, w: 11.7, h: 1.5,
        fontSize: 48, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.15, w: 11.0, h: 0.9,
        fontSize: 20, color: "C9D3DE", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.4, w: 11.7, h: 1.3,
        fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.85, w: 10.5, h: 1.0,
        fontSize: 20, color: "C9D3DE", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: "9AA7B5", align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.8,
        fontSize: 32, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "iCE40UP5K bitstream mapping", options: { x: 0.6, y: 6.95, w: 6, h: 0.3,
        fontSize: 10, color: "7A8794", margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: "7A8794", align: "right" },
});

// ------------------------------------------------------------------ helpers
let objN = 0;
const name = (s) => `${s}-${++objN}`;
function text(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 15, color: C.text1,
    valign: "top", objectName: name("text") }, o));
}
// bit-cell chip: the deck's motif (a single config bit)
function chip(slide, x, y, color, s = 0.22) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: s, h: s, rectRadius: 0.03,
    fill: { color }, line: { color, width: 0 }, objectName: name("chip") });
}
function legendRow(slide, x, y, color, label, sub, w = 3.6) {
  chip(slide, x, y + 0.04, color);
  text(slide, [
    { text: label, options: { bold: true, breakLine: !!sub } },
    ...(sub ? [{ text: sub, options: { color: "5B6670", fontSize: 12 } }] : []),
  ], { x: x + 0.34, y, w: w - 0.34, h: sub ? 0.55 : 0.3, fontSize: 14 });
}
function card(slide, x, y, w, h, fill = "F3F6F9") {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08,
    fill: { color: fill }, line: { color: fill, width: 0 }, objectName: name("card") });
}
function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
function img(slide, file, x, y, w, alt) {
  // keep the image's aspect ratio
  const { execSync } = require("child_process");
  const dims = execSync(`python3 -c "from PIL import Image;i=Image.open('${FIG(file)}');print(i.size[0],i.size[1])"`)
    .toString().trim().split(" ").map(Number);
  const h = w * dims[1] / dims[0];
  slide.addImage({ path: FIG(file), x, y, w, h, altText: alt, objectName: name("figure") });
  return h;
}

// ================================================================== 1. Title
pres.addSection({ title: "Introduction" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("Evolving iCE40 tiles bit by bit", { placeholder: "title" });
  s.addText("How .asc bits map to logic, local wiring and placement on the iCE40UP5K",
    { placeholder: "body" });
  // the seed tile, drawn as 864 bit cells
  const seed = A.seed_tile, grid = A.grid;
  const cs = 0.135, x0 = 0.8, y0 = 4.55;
  const catColor = (c) => hex(COL[c] || COL.other);
  for (let r = 0; r < 16; r++) {
    for (let c = 0; c < 54; c++) {
      let cat = grid[r][c];
      if (cat === "colbuf" || cat === "carry") cat = "other";
      const on = seed[r][c] === "1";
      s.addShape(pres.shapes.RECTANGLE, { x: x0 + c * cs, y: y0 + r * cs, w: cs - 0.025, h: cs - 0.025,
        fill: { color: on ? catColor(cat) : "2C3A4A" }, line: { color: "2C3A4A", width: 0 },
        objectName: `seed-bit-${r}-${c}` });
    }
  }
  text(s, "Logic tile (5,30) from a real .asc: the 87 one-bits of a 5-bit counter, colored by function",
    { x: x0, y: y0 + 16 * cs + 0.1, w: 8, h: 0.3, fontSize: 12, color: "9AA7B5" });
  s.addNotes("This deck explains how the configuration bits in an iCE40UP5K .asc file turn into logic and wiring, what happens when the same bits are written into many tiles, and how to restrict an evolutionary search to the bits that only change logic function and local connectivity. The pattern at the bottom is the actual seed tile used in the experiments.");
}

// ================================================================== 2. Short answer
{
  const s = content("Same bits give the same local circuit", "Introduction");
  const stats = [
    ["660/660", "logic tiles decode to the identical LUT, flip-flop and local-routing setup"],
    ["660/660", "copies run the identical state sequence in simulation"],
    ["0", "wires with two drivers after filling every logic tile"],
    ["132", "tiles lose a clock column-buffer bit, the one real-hardware catch"],
  ];
  stats.forEach(([big, small], i) => {
    const x = 0.6 + i * 3.08, y = 1.55;
    card(s, x, y, 2.85, 3.0);
    text(s, big, { x: x + 0.25, y: y + 0.35, w: 2.5, h: 1.0, fontSize: 34, bold: true,
      color: i === 3 ? C.accent3 : C.accent1, fontFace: "Cambria" });
    text(s, small, { x: x + 0.25, y: y + 1.45, w: 2.4, h: 1.4, fontSize: 15, color: C.text1 });
  });
  card(s, 0.6, 4.85, 12.1, 1.6, "EAF7F1");
  chip(s, 0.95, 5.2, hex(COL.lcin), 0.3);
  text(s, [
    { text: "Wiring is relative. ", options: { bold: true } },
    { text: "Tile bits name connections like “my left neighbour’s output 0” or “span wire 46 here”. The same bits give the same local wiring in every logic tile, but attach to different physical wires. That is what makes local-only evolution and predictable placement possible." },
  ], { x: 1.45, y: 5.12, w: 10.9, h: 1.2, fontSize: 16 });
  s.addNotes("Experiment: a 5-bit counter fits in one logic tile. Its 864 bits were copied into all 660 logic tiles of the UP5K. Every tile decoded identically (icebox_explain), the regenerated netlist had 660 counters, yosys simulation showed all 660 in lock-step, and no wire had two drivers. The catch: some logic tiles also store column-buffer enables for the global clock, and overwriting them breaks clock distribution on real hardware.");
}

// ================================================================== 3. Pipeline
{
  const s = content("From design to .asc to bitstream", "Introduction");
  const steps = [["design.v", "Verilog"], ["yosys", "synthesis"], ["arachne-pnr", "place & route"],
                 ["design.asc", "text, tile by tile"], ["design.bin", "104,086 bytes"]];
  steps.forEach(([t, sub], i) => {
    const x = 0.6 + i * 1.42, y = 1.55;
    const key = t === "design.asc";
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 1.25, h: 1.0, rectRadius: 0.08,
      fill: { color: key ? hex(COL.lcin) : "F3F6F9" }, line: { color: key ? hex(COL.lcin) : "D5DCE3", width: 1 },
      objectName: name("step") });
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: sub, options: { fontSize: 11 } }],
      { x: x + 0.03, y: y + 0.15, w: 1.19, h: 0.75, fontSize: 13, align: "center",
        color: key ? C.background1 : C.text1 });
    if (i < steps.length - 1) {
      s.addShape(pres.shapes.LINE, { x: x + 1.26, y: y + 0.5, w: 0.14, h: 0,
        line: { color: "7A8794", width: 1.5, endArrowType: "triangle" }, objectName: name("arrow") });
    }
  });
  text(s, "icepack / iceunpack convert between .asc and .bin, losslessly", { x: 4.85, y: 2.65, w: 2.8, h: 0.6, fontSize: 12, color: "5B6670" });
  text(s, "Decode tools", { x: 0.6, y: 3.35, w: 6, h: 0.35, fontSize: 18, bold: true, color: C.text2 });
  const tools = [["icebox_explain", "every set bit as a named function: LUT init, buffer src → dst"],
                 ["icebox_vlog", "the whole configuration back to a Verilog netlist"],
                 ["icebox.py chipdb", "what each bit does, and which tile-local names are one physical wire"]];
  tools.forEach(([t, d], i) => {
    chip(s, 0.6, 3.88 + i * 0.75, hex(COL.lcin));
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { color: "5B6670", fontSize: 13 } }],
      { x: 0.95, y: 3.82 + i * 0.75, w: 6.3, h: 0.7, fontSize: 15 });
  });
  // .asc excerpt
  card(s, 7.75, 1.55, 4.95, 5.1, "1F2A37");
  const rows = A.seed_tile.slice(0, 9).map((r) => r);
  const lines = [".device 5k", "...", ".logic_tile 5 30"].concat(rows).concat(["... (16 rows)", ".ramb_tile 6 30"]);
  text(s, lines.map((l, i) => ({ text: l, options: { breakLine: i < lines.length - 1,
    color: l.startsWith(".") ? "7FE0B8" : "DCE3EA" } })),
    { x: 7.95, y: 1.75, w: 4.6, h: 4.2, fontSize: 9, fontFace: "Courier New" });
  text(s, "An .asc file: a header line per tile, then 16 rows of 0/1. Logic tiles are 54 characters wide.",
    { x: 7.95, y: 5.95, w: 4.6, h: 0.6, fontSize: 12, color: "C9D3DE" });
  s.addNotes("The .asc file is the human-readable form of the bitstream: for every tile, a header line with its coordinates followed by 16 rows of bits. icepack and iceunpack convert losslessly between .asc and .bin, so all editing can happen at the .asc level. icebox_explain and icebox_vlog decode what the bits mean.");
}

// ================================================================== 4. Floorplan
{
  const s = content("The UP5K is a grid of typed tiles", "Introduction");
  img(s, "floorplan.png", 0.6, 1.3, 4.6, "Tile map of the UP5K: 26 by 32 tiles colored by type");
  const FPC = JSON.parse(fs.readFileSync(FIG("floorplan_colors.json")));
  const rows = [
    ["B4D1F2", "Logic (PLB) · 660 tiles", "8 LUT4 + DFF cells each; the only tiles a genome is written to"],
    [hex(FPC.RAMB), "Block RAM · columns x = 6, 19", "pairs of RAMB/RAMT tiles, 42 bits wide"],
    [hex(FPC.DSP0), "DSP · edge columns x = 0, 25", "MAC16 blocks"],
    [hex(FPC.IPCON), "IPCON · edge columns", "SPRAM, I²C/SPI, oscillators"],
    [hex(FPC.IO), "IO · top and bottom rows only", "no IO on the left/right edges of the UP5K"],
  ];
  rows.forEach(([c, t, d], i) => legendRow(s, 5.9, 1.45 + i * 0.78, c, t, d, 6.8));
  chip(s, 5.9, 5.48, "15181D", 0.16);
  text(s, "Logic tile that also stores a clock column-buffer enable (rows 4/5, 14/15, 26/27)",
    { x: 6.24, y: 5.4, w: 6.4, h: 0.5, fontSize: 13 });
  s.addShape(pres.shapes.RECTANGLE, { x: 5.9, y: 6.02, w: 0.2, h: 0.2, fill: { type: "none" },
    line: { color: "E34948", width: 2 }, objectName: name("seedmark") });
  text(s, "Seed tile (5,30), where the 5-bit counter was placed", { x: 6.24, y: 5.98, w: 6.4, h: 0.3, fontSize: 13 });
  s.addNotes("26 x 32 tiles. 660 logic tiles, two RAM columns, DSP and IPCON hard blocks on the left and right edges, IO only at top and bottom. Logic tiles in rows 4, 5, 14, 15, 26 and 27 also hold the column-buffer enables that pass global clocks along each column.");
}

// ================================================================== 5. Anatomy
pres.addSection({ title: "Inside a logic tile" });
{
  const s = content("Anatomy of a logic tile: 864 bits", "Inside a logic tile");
  const h = img(s, "anatomy.png", 0.6, 1.3, 12.1, "16 by 54 bit map of a logic tile colored by function");
  const items = [
    ["lut", "LUT truth table"], ["lccfg", "LC config"], ["lcin", "LC input mux"], ["cascade", "LUT cascade enable"],
    ["track", "Local track mux"], ["global", "Clock/CE/SR select"], ["spandrv", "Span driver"],
    ["routing", "Span ↔ span switch"], ["other", "Col. buffer, carry"], ["unused", "No function"],
  ];
  const y0 = 1.3 + h + 0.3;
  items.forEach(([k, label], i) => {
    const col = i % 5, row = Math.floor(i / 5);
    const x = 0.6 + col * 2.45, y = y0 + row * 0.62;
    chip(s, x, y + 0.03, hex(COL[k]));
    text(s, [{ text: label, options: { bold: true, breakLine: true } }, { text: `${CNT[k]} bits`, options: { color: "5B6670", fontSize: 12 } }],
      { x: x + 0.32, y, w: 2.1, h: 0.55, fontSize: 13 });
  });
  s.addNotes("Every bit position in a logic tile has a fixed meaning taken from the IceStorm database, and each bit belongs to at most one function. Columns 36 to 45 hold the eight logic cells, two rows each: 16 LUT bits plus 4 config bits (carry enable, DFF enable, set/no-reset, async). Columns 26 to 35 select each LC's 4 inputs from the 32 local tracks. Columns 14 to 25 choose what feeds each local track. The red and orange regions connect the tile to long span wires.");
}

// ================================================================== 6. Bit budget chart
{
  const s = content("Only 160 bits set the logic itself", "Inside a logic tile");
  const labels = ["Logic function (LUT + LC config)", "Local wiring (input + track muxes)",
                  "Span wiring (drivers + switches)", "Clock select + column buffer", "Carry-in", "No function"];
  const vals = [CNT.lut + CNT.lccfg, CNT.lcin + CNT.cascade + CNT.track, CNT.spandrv + CNT.routing,
                CNT.global + 8, 2, CNT.unused];
  s.addChart(pres.charts.BAR, [{ name: "Bits", labels, values: vals }], {
    x: 0.6, y: 1.35, w: 7.6, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin",
    chartColors: ["1BAF7A"], showValue: true, dataLabelPosition: "outEnd",
    dataLabelColor: "15181D", dataLabelFontSize: 13, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: "15181D", catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLineShow: false, showLegend: false, barGapWidthPct: 45,
    showTitle: true, title: "Bits per function in one logic tile (864 total)", titleFontSize: 14,
    titleColor: "15181D", titleFontFace: "+mn-lt",
  });
  const notes = [
    ["1BAF7A", "487 bits are local", "160 logic + 327 local wiring: everything a tile needs to be a self-contained circuit"],
    ["E34948", "280 bits reach outside", "span drivers and switches connect the tile to long wires; a local genome keeps them 0"],
    ["8A8A86", "40 bits are shared plumbing", "clock select, column buffers, carry-in: copy from a template or keep 0"],
  ];
  notes.forEach(([c, t, d], i) => {
    card(s, 8.6, 1.45 + i * 1.75, 4.1, 1.55);
    chip(s, 8.85, 1.7 + i * 1.75, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: "5B6670" } }],
      { x: 9.2, y: 1.63 + i * 1.75, w: 3.35, h: 1.3, fontSize: 16 });
  });
  s.addNotes("Grouping the 864 bits by what they control. The logic itself is only 160 bits. Local wiring - choosing which local signals feed the LUTs - is another 327. 280 bits connect to span wires that leave the tile; those are what make tiles interact in hard-to-predict ways.");
}

// ================================================================== 7. Seed tile
{
  const s = content("The seed tile, read straight from the .asc", "Inside a logic tile");
  const h = img(s, "seed_overlay.png", 0.6, 1.3, 12.1, "Seed tile bit map: one-bits in full color, zero-bits faint");
  const y = 1.3 + h + 0.3;
  const cols = [
    [hex(COL.lut), "Logic", "LC2–LC7 hold 0110100110010110, the sum (XOR) of a counter bit; LC5 holds an inverter"],
    [hex(COL.lcin), "Local wiring", "LC outputs → local tracks → LC inputs, plus the carry chain LC1→LC7"],
    [hex(COL.global), "Clock", "glb_netwk_4 → lutff_global/clk. No span-wire bit is set: the circuit is self-contained"],
  ];
  cols.forEach(([c, t, d], i) => {
    const x = 0.6 + i * 4.1;
    chip(s, x, y + 0.04, c);
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: "5B6670" } }],
      { x: x + 0.34, y, w: 3.55, h: 1.2, fontSize: 16 });
  });
  s.addNotes("The 87 one-bits of tile (5,30), drawn over the function map. Full-color squares are ones. The LUT block shows the counter's XOR truth tables; the green and yellow blocks are the local routing that feeds LC outputs back into LC inputs; the pink bits in columns 0-2 select global network 4 as the clock. There is nothing in the red or orange span regions, which is why this tile behaves identically wherever it is copied.");
}

// ================================================================== 8. Relative wiring
{
  const s = content("Wiring is named relative to the tile", "Inside a logic tile");
  // neighbour diagram
  const names = [["tnl", "top"," tnr"], ["lft", "THIS TILE", "rgt"], ["bnl", "bot", "bnr"]];
  const cx = 0.9, cy = 1.55, cs = 1.25;
  for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
    const center = r === 1 && c === 1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx + c * (cs + 0.12), y: cy + r * (cs + 0.12), w: cs, h: cs,
      rectRadius: 0.08, fill: { color: center ? hex(COL.lcin) : "F3F6F9" },
      line: { color: center ? hex(COL.lcin) : "D5DCE3", width: 1 }, objectName: name("nb") });
    text(s, center ? "this tile" : `neigh_op_\n${names[r][c].trim()}`,
      { x: cx + c * (cs + 0.12), y: cy + r * (cs + 0.12) + 0.4, w: cs, h: 0.5, align: "center",
        fontSize: center ? 15 : 12, bold: center, color: center ? C.background1 : C.text1, fontFace: center ? undefined : "Courier New" });
  }
  text(s, "Each tile reads the 8 outputs of its 8 neighbours under the same names. Copy a tile and “neigh_op_bot” still means the tile below.",
    { x: 0.6, y: 5.75, w: 4.6, h: 0.9, fontSize: 13, color: "5B6670" });

  // span wire shift
  text(s, "Same name, different wire", { x: 5.7, y: 1.45, w: 7, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  const tx = 5.7, tw = 0.95, ty = 2.05;
  for (let x = 0; x < 7; x++) {
    s.addShape(pres.shapes.RECTANGLE, { x: tx + x * tw, y: ty, w: tw - 0.08, h: 0.55, fill: { color: "F3F6F9" },
      line: { color: "D5DCE3", width: 1 }, objectName: name("tile") });
    text(s, `x=${x}`, { x: tx + x * tw, y: ty + 0.15, w: tw - 0.08, h: 0.3, fontSize: 12, align: "center", color: "5B6670" });
  }
  [[3, 0, 4], [4, 1, 5], [5, 2, 6]].forEach(([copy, a, b], i) => {
    const y = ty + 0.85 + i * 0.55;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: tx + a * tw + 0.05, y, w: (b - a + 1) * tw - 0.18, h: 0.26,
      rectRadius: 0.06, fill: { color: hex(COL.spandrv) }, line: { color: hex(COL.spandrv), width: 0 }, objectName: name("wire") });
    s.addShape(pres.shapes.OVAL, { x: tx + copy * tw + tw / 2 - 0.13, y: y + 0.0, w: 0.26, h: 0.26,
      fill: { color: "15181D" }, line: { color: "FFFFFF", width: 1.5 }, objectName: name("drv") });
  });
  text(s, "The copy at x = 3, 4 and 5 each drives its own sp4_h_r_46 (black dot). Each is a different physical wire, shifted one tile, so the copies never collide.",
    { x: 5.7, y: 4.5, w: 6.8, h: 0.8, fontSize: 13, color: "5B6670" });
  card(s, 5.7, 5.45, 7.0, 1.2, "FDF0EA");
  text(s, [{ text: "Exceptions at the edges: ", options: { bold: true } },
    { text: "at x = 1 and x = 24 the outer neighbour inputs connect to nothing; next to the RAM columns they read RAM data outputs (ram/RDATA); in the top and bottom rows they read IO pins." }],
    { x: 5.95, y: 5.58, w: 6.55, h: 1.0, fontSize: 14 });
  s.addNotes("Bits never name absolute wires. A local track mux can select neigh_op_lft_0 - whatever the left neighbour's LC0 outputs. Span wire names are also relative and shift by one tile per tile, so the same span name in two tiles is always a different wire: replicating a span driver alone never shorts. At the array edges and next to RAM columns the neighbour inputs connect to different things, so those tiles behave differently.");
}

// ================================================================== 9. E1 results
pres.addSection({ title: "Replication experiment" });
{
  const s = content("Copying one tile into all 660 logic tiles", "Replication experiment");
  const rows = [
    ["Check", "Tool", "Result"],
    ["Decoded configuration", "icebox_explain", "660 / 660 identical to the seed"],
    ["Pack → unpack round trip", "icepack / iceunpack", "identical bits"],
    ["Regenerated netlist", "icebox_vlog", "660 counters × 5 FFs = 3,300 FFs"],
    ["Behaviour, 40 clock cycles", "yosys sim", "660 / 660 same state sequence"],
    ["Wires with two drivers", "icebox chipdb", "0"],
    ["Clock column buffers", "icebox_colbuf -c", "132 tiles missing an enable"],
  ];
  const tbl = rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
    bold: i === 0 || j === 2, color: i === 0 ? C.background1 : (i === 6 && j === 2 ? C.accent3 : C.text1),
    fill: { color: i === 0 ? "1F2A37" : (i % 2 ? "F3F6F9" : "FFFFFF") }, fontSize: 15,
    fontFace: j === 1 && i > 0 ? "Courier New" : undefined } })));
  s.addTable(tbl, { x: 0.6, y: 1.45, w: 8.3, colW: [2.9, 2.3, 3.1], rowH: 0.62, valign: "middle",
    margin: [0, 0.12, 0, 0.12], border: { type: "none" }, objectName: name("table") });
  card(s, 9.3, 1.45, 3.4, 4.34);
  text(s, "1 → 660", { x: 9.55, y: 1.75, w: 3.0, h: 0.9, fontSize: 40, bold: true, color: C.accent1, fontFace: "Cambria" });
  text(s, "The 864-bit matrix of tile (5,30) was written unchanged into every logic tile of a copy of the seed .asc.",
    { x: 9.55, y: 2.75, w: 2.95, h: 1.5, fontSize: 15 });
  text(s, "Only the clock column buffers needed repair: icebox_colbuf -f restores them.",
    { x: 9.55, y: 4.3, w: 2.95, h: 1.3, fontSize: 15, color: C.accent3, bold: true });
  s.addNotes("All checks are automated in experiment.py (section E1). The only failure was the column-buffer check: tiles in rows 4/5, 14/15 and 26/27 hold ColBufCtrl bits, and the seed tile had zeros there, so copying it cleared them. icebox_colbuf -f sets them again.");
}

// ================================================================== 10. Where it breaks
{
  const s = content("Four places where “same bits” stops working", "Replication experiment");
  const cards = [
    ["5F6368", "Clock column buffers", "ColBufCtrl lives in column 7, rows B8–B15, of logic tiles in rows 4/5, 14/15, 26/27. Overwriting those tiles cuts the global clock to part of the column."],
    [hex(COL.lccfg), "Other tile types", "In RAM, DSP, IPCON and IO tiles the same positions mean RAM address/data/mask pins, IO pin types, a PLL setting, or nothing at all."],
    [hex(COL.routing), "Span-to-span switches", "Drivers alone never collide, but the switch sp4_h_l_37 ↔ sp4_h_r_0 joins each copy’s wire to its neighbour’s: 2 of 360 switch entries (one switch, listed both ways) short when replicated."],
    [hex(COL.lut), "The raw .bin layout", "Each tile row is a separate CRAM row, 692 bits apart, and right-hand banks store columns in reverse. Copying bytes in the .bin does not copy a tile."],
  ];
  cards.forEach(([c, t, d], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 2.65;
    card(s, x, y, 5.95, 2.4);
    chip(s, x + 0.3, y + 0.33, c, 0.3);
    text(s, t, { x: x + 0.8, y: y + 0.28, w: 4.9, h: 0.45, fontSize: 19, bold: true, color: C.text2 });
    text(s, d, { x: x + 0.8, y: y + 0.85, w: 4.9, h: 1.45, fontSize: 15 });
  });
  s.addNotes("These are the exceptions found by the experiments. For evolution, the practical rules are: never write genomes into non-logic tiles; keep span-to-span switches off; preserve or repair column-buffer bits; and always edit .asc files, letting icepack handle the physical bit order.");
}

// ================================================================== 11. Section
pres.addSection({ title: "Local-only evolution" });
{
  const s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: "Local-only evolution" });
  s.addText("Evolving only local bits", { placeholder: "title" });
  s.addText("Let logic function and local connectivity vary; freeze everything that reaches outside the tile",
    { placeholder: "body" });
  s.addNotes("The rest of the deck turns these observations into a genome definition and checks it.");
}

// ================================================================== 12. Genome mask
{
  const s = content("Which bits a genome may touch", "Local-only evolution");
  const h = img(s, "genome_mask.png", 0.6, 1.3, 12.1, "Logic tile bit map colored by how a genome treats each bit");
  const y = 1.3 + h + 0.3;
  const items = [
    ["raw", "Evolve as raw bits", "LUT truth tables + LC config"],
    ["gene", "Evolve as genes", "32 LC-input + 32 local-track genes"],
    ["tmpl", "Copy from template", "clock select, column buffer"],
    ["zero", "Force to 0", "span drivers, span switches, carry-in"],
    ["none", "No function", "leave 0"],
  ];
  items.forEach(([k, t, d], i) => {
    const x = 0.6 + i * 2.45;
    chip(s, x, y + 0.04, hex(MCOL[k]));
    text(s, [{ text: t, options: { bold: true, breakLine: true } },
      { text: `${MCNT[k]} bits: ${d}`, options: { fontSize: 12, color: "5B6670" } }],
      { x: x + 0.32, y, w: 2.1, h: 0.95, fontSize: 13 });
  });
  s.addNotes("The genome mask. Blue bits (LUT truth tables and LC config) can be mutated freely. Green bits are mux selections and are mutated as whole genes, one source at a time (next slide). Gray bits are copied from a template tile so every candidate uses the same clock. Red bits are held at zero so nothing leaves the tile through span wires.");
}

// ================================================================== 13. Mux genes
{
  const s = content("Muxes must be genes, not raw bits", "Local-only evolution");
  const ih = img(s, "track_mux.png", 1.0, 1.3, 2.85, "The 16 bit patterns of the local_g0_0 track mux: 5 local sources, 11 span wires");
  text(s, "local_g0_0 track mux: green = local source, orange = span wire", { x: 0.6, y: 1.3 + ih + 0.08, w: 4.3, h: 0.3, fontSize: 11, color: "5B6670" });
  const pts = [
    [hex(COL.track), "Local track mux = 1 enable + 4 select bits",
      "Only 5 of the 16 choices are local (own LC output, 4 neighbours). Random bits pick a span wire 11 times in 16."],
    [hex(COL.lcin), "LC input mux: all choices are local tracks",
      "Safe in itself, but input 2 also has a separate LUT-cascade bit (column 50). Setting both drives one input twice."],
    [hex(COL.lut), "Gene = pick exactly one source",
      "Clear the mux’s bits, then write that source’s pattern. Track genes: 6 alleles (none + 5 local). LC-input genes: 17–18 alleles."],
  ];
  pts.forEach(([c, t, d], i) => {
    const y = 1.45 + i * 1.7;
    card(s, 5.1, y, 7.6, 1.5);
    chip(s, 5.35, y + 0.3, c, 0.3);
    text(s, t, { x: 5.85, y: y + 0.22, w: 6.7, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
    text(s, d, { x: 5.85, y: y + 0.7, w: 6.7, h: 0.75, fontSize: 15 });
  });
  s.addNotes("Every mux is 5 bits: an enable bit and 4 select bits. For local track muxes, 11 of the 16 patterns read span wires, so flipping raw bits mostly connects the tile to the outside world. For LC input muxes every pattern is a local track, but LC inputs 1-7 input 2 can also be driven by the previous LUT's output through a cascade bit. Encoding each mux as a gene - one chosen source, all other bits cleared - removes both problems.");
}

// ================================================================== 14. Genome test
{
  const s = content("Constrained genomes stay local and safe", "Local-only evolution");
  const T = A.genome_tests;
  const pct = (t) => `${Math.round(100 * t.tracks_reading_span / Math.max(1, t.tracks_used))}%`;
  const frac = (v, t) => `${v} / ${t.n}`;
  const head = ["", "Gene-encoded genome", "Raw bits: logic + local wiring", "Raw bits: everything but clock"];
  const body = [
    ["Uses span wires or switches", ...T.map((t) => frac(t.uses_span_or_routing, t))],
    ["Local tracks fed from span wires", ...T.map(pct)],
    ["Short inside one tile", ...T.map((t) => frac(t.single_tile_contention, t))],
    ["Short when tiled 6 × 6", ...T.map((t) => frac(t.contention, t))],
    ["Decode differs between placements", ...T.map((t) => frac(t.placement_mismatch, t))],
  ];
  const tbl = [head.map((c, j) => ({ text: c, options: { bold: true, color: j === 1 ? C.background1 : C.text1,
    fill: { color: j === 1 ? "1BAF7A" : "E3E8ED" }, fontSize: 14, align: j ? "center" : "left" } }))]
    .concat(body.map((r) => r.map((c, j) => ({ text: c, options: { fontSize: 15, bold: j === 1,
      align: j ? "center" : "left", color: C.text1, fill: { color: j === 1 ? "EAF7F1" : "FFFFFF" } } }))));
  s.addTable(tbl, { x: 0.6, y: 1.45, w: 12.1, colW: [3.7, 2.8, 2.8, 2.8], rowH: [0.75, 0.6, 0.6, 0.6, 0.6, 0.6],
    valign: "middle", margin: [0, 0.12, 0, 0.12], border: { type: "solid", pt: 0.75, color: "D5DCE3" }, objectName: name("table") });
  text(s, `${T[0].n} random genomes per column, each placed in random interior logic tiles of an empty UP5K and checked against the IceStorm chip database (tile_anatomy.py).`,
    { x: 0.6, y: 5.3, w: 12.1, h: 0.4, fontSize: 13, color: "5B6670" });
  card(s, 0.6, 5.8, 12.1, 0.85, "EAF7F1");
  text(s, [{ text: "Result: ", options: { bold: true } }, { text: "with LUT/LC bits as raw bits and every mux as a one-source gene, nothing leaves the tile, nothing shorts, and the same genome behaves the same in any interior tile." }],
    { x: 0.85, y: 5.95, w: 11.6, h: 0.6, fontSize: 15 });
  s.addNotes("Three ways of generating random tiles. The gene-encoded genome never touched a span wire, never shorted inside a tile or when tiled across a 6x6 block, and decoded identically wherever it was placed. Raw-bit mutation of the same regions connected roughly two thirds of the used local tracks to span wires and shorted in most samples, mainly through the LUT-cascade bit. Placement consistency holds for all three because tile bits are always relative.");
}

// ================================================================== 15. Placement
pres.addSection({ title: "Placement and workflow" });
{
  const s = content("Placing tiles predictably by editing the .asc", "Placement and workflow");
  const rules = [
    ["Use interior logic tiles", "x 2–4, 8–17, 21–23 and y 2–29 have logic tiles on every side, so all 8 neighbour inputs mean the same thing."],
    ["Choose neighbours on purpose", "neigh_op inputs read the adjacent copy. Leave a gap tile for independent copies, or abut them to chain copies together."],
    ["Protect the clock", "Don’t write column 7 rows B8–B15 in rows 4/5, 14/15, 26/27, or run icebox_colbuf -f before packing."],
    ["Let icepack lay out bits", "Bit address = tile base + 692 × row ± column (− in right-hand banks). Never patch the .bin by hand."],
  ];
  rules.forEach(([t, d], i) => {
    const y = 1.45 + i * 1.3;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.5, h: 0.5, fill: { color: "1F2A37" },
      line: { color: "1F2A37", width: 0 }, objectName: name("num") });
    text(s, String(i + 1), { x: 0.6, y: y + 0.08, w: 0.5, h: 0.35, fontSize: 16, bold: true, align: "center", color: C.background1 });
    text(s, [{ text: t, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 14, color: "5B6670" } }],
      { x: 1.3, y: y - 0.04, w: 5.5, h: 1.2, fontSize: 17 });
  });
  card(s, 7.2, 1.45, 5.5, 5.2, "1F2A37");
  const code = [
    "# write a genome into a chosen tile",
    "ic = icebox.iceconfig()",
    "ic.read_file(\"template.asc\")",
    "ic.logic_tiles[(10, 12)] = genome_to_tile(g)",
    "ic.logic_tiles[(12, 12)] = genome_to_tile(g)",
    "ic.write_file(\"cand.asc\")",
    "",
    "# repair clock buffers, then pack",
    "$ icebox_colbuf -f cand.asc fixed.asc",
    "$ icepack fixed.asc cand.bin",
    "",
    "# check: no span entries, no shorts",
    "$ icebox_explain fixed.asc | grep sp4",
  ];
  text(s, code.map((l, i) => ({ text: l || " ", options: { breakLine: i < code.length - 1,
    color: l.startsWith("#") ? "7FE0B8" : "DCE3EA" } })),
    { x: 7.45, y: 1.7, w: 5.1, h: 4.8, fontSize: 12, fontFace: "Courier New" });
  s.addNotes("Placement is predictable because bits are relative: a genome written into tile (x, y) is the same circuit at any interior position. The only things that vary with position are the neighbours, the edge/RAM exceptions, and the column-buffer tiles. The code shows the full edit path: load a template .asc, write genome tiles, repair column buffers, pack.");
}

// ================================================================== 16. Loop + next steps
{
  const s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: "Placement and workflow" });
  text(s, "An evolution loop on .asc files", { x: 0.8, y: 0.6, w: 11.7, h: 0.8, fontSize: 36, bold: true,
    color: C.background1, fontFace: "Cambria" });
  const steps = [["Genome", "160 raw bits + 64 mux genes"], ["Write tiles", "into a template .asc at chosen (x, y)"],
                 ["Check", "no span entries, colbuf -f"], ["Pack", "icepack → .bin"], ["Evaluate", "program the board, measure fitness"]];
  steps.forEach(([t, d], i) => {
    const x = 0.8 + i * 2.42, y = 1.9;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.1, h: 1.55, rectRadius: 0.1,
      fill: { color: "2C3A4A" }, line: { color: i === 0 ? "1BAF7A" : "3D4E61", width: 1.5 }, objectName: name("loop") });
    chip(s, x + 0.2, y + 0.22, ["2A78D6", "1BAF7A", "EDA100", "6250D6", "EB6834"][i]);
    text(s, t, { x: x + 0.55, y: y + 0.15, w: 1.5, h: 0.4, fontSize: 18, bold: true, color: C.background1 });
    text(s, d, { x: x + 0.2, y: y + 0.65, w: 1.75, h: 0.8, fontSize: 13, color: "C9D3DE" });
    if (i < steps.length - 1) s.addShape(pres.shapes.LINE, { x: x + 2.12, y: y + 0.78, w: 0.28, h: 0,
      line: { color: "9AA7B5", width: 1.5, endArrowType: "triangle" }, objectName: name("arrow") });
  });
  text(s, "Mutate and repeat", { x: 0.8, y: 3.6, w: 11.7, h: 0.4, fontSize: 14, color: "9AA7B5", italic: true });
  text(s, "Next steps", { x: 0.8, y: 4.35, w: 6, h: 0.45, fontSize: 22, bold: true, color: C.background1, fontFace: "Cambria" });
  const nxt = [
    "Load replicated and evolved .bin files on hardware to confirm the column-buffer finding",
    "Add neighbour-link genes so copies can communicate only through neigh_op inputs",
    "Characterise edge and RAM-adjacent tiles before using them as I/O for evolved circuits",
  ];
  text(s, nxt.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < nxt.length - 1 } })),
    { x: 0.8, y: 4.9, w: 11.5, h: 1.6, fontSize: 17, color: "DCE3EA", paraSpaceAfter: 8 });
  s.addNotes("A complete loop works entirely on .asc files: generate a genome, write it into the chosen tiles of a template, verify that no span-wire entries are present and repair column buffers, pack, and evaluate on hardware. Nothing here has been tested on a board yet - that is the first next step.");
}

pres.writeFile({ fileName: path.join(HERE, "ice40_bit_evolution.pptx") })
  .then(async (f) => { await applyTheme(f, THEME); console.log("wrote", f); });
