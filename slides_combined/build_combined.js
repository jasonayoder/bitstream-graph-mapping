// Builds bitstream_mapping_combined.pptx by running the three part builders
// (slides/build_deck.js, slides2/build_deck2.js, slides3/build_deck3.js) against ONE
// shared presentation, then adding a cover, part kickers, bridge slides and fade transitions.
// The original scripts are not modified.
// Run:  node build_combined.js
const path = require("path");
const fs = require("fs");
const ROOT = path.join(__dirname, "..");
const pptxgen = require(path.join(ROOT, "slides/node_modules/pptxgenjs"));
const SKILL = process.env.PPTX_SKILL_DIR ||
  "/home/yoder1/.config/Claude/local-agent-mode-sessions/skills-plugin/2eb7aaf2-16c1-4de4-bbae-d84ecb8eed39/edaf7de5-4bef-4e54-ab08-0d6acf141870/skills/pptx";
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const THEME = {
  name: "iCE40 Bitstream Mapping", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "15181D", lt1: "FFFFFF", dk2: "1F2A37", lt2: "EEF2F6", accent1: "1BAF7A", accent2: "2A78D6",
            accent3: "EB6834", accent4: "EDA100", accent5: "6250D6", accent6: "E34948", hlink: "2A78D6", folHlink: "6250D6" },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "iCE40UP5K bitstream mapping";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const PARTS = [
  { n: 1, dir: "slides", file: "build_deck.js", title: "Evolving iCE40 tiles bit by bit",
    blurb: "What the .asc bits mean, what happens when one tile is copied 660 times, and which bits a genome may touch",
    color: "1BAF7A" },
  { n: 2, dir: "slides2", file: "build_deck2.js", title: "From graph to .asc, bit by bit",
    blurb: "The exact bits behind every node, edge and function, built up one graph change at a time",
    color: "2A78D6" },
  { n: 3, dir: "slides3", file: "build_deck3.js", title: "Tiles, LCs, pins and tracks",
    blurb: "The physical fabric that carries the graph, why some edges cannot be routed, and the clock",
    color: "EDA100" },
];

// ------------------------------------------------------------------ combined-only layouts
pres.defineSlideMaster({
  title: "X_COVER", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.9, w: 11.7, h: 1.3, fontSize: 48, bold: true,
        color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 2.35, w: 11.0, h: 0.9, fontSize: 20,
        color: "C9D3DE", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "X_BRIDGE", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.2, w: 11.7, h: 1.2, fontSize: 40, bold: true,
        color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: "9AA7B5", align: "right" },
});

let objN = 0;
const name = (s) => `combined-${s}-${++objN}`;
function text(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 15, color: C.text1,
    valign: "top", objectName: name("text") }, o));
}
function chip(slide, x, y, color, s = 0.22) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: s, h: s, rectRadius: 0.03,
    fill: { color }, line: { color, width: 0 }, objectName: name("chip") });
}

// ------------------------------------------------------------------ cover
pres.addSection({ title: "Overview" });
{
  const s = pres.addSlide({ masterName: "X_COVER", sectionTitle: "Overview" });
  s.addText("iCE40UP5K bitstream mapping", { placeholder: "title" });
  s.addText("From raw .asc bits to evolvable tiles, compiled graphs and the routing fabric underneath", { placeholder: "body" });
  PARTS.forEach((p, i) => {
    const x = 0.8 + i * 3.97, y = 3.75, w = 3.67, h = 2.75;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1,
      fill: { color: "2C3A4A" }, line: { color: "3D4E61", width: 1 }, objectName: name("part-card") });
    chip(s, x + 0.3, y + 0.33, p.color);
    text(s, `PART ${p.n}`, { x: x + 0.65, y: y + 0.28, w: 2.5, h: 0.32, fontSize: 13, bold: true, color: "9AA7B5", charSpacing: 2 });
    text(s, p.title, { x: x + 0.3, y: y + 0.8, w: w - 0.6, h: 0.85, fontSize: 20, bold: true, color: C.background1, fontFace: "Cambria" });
    text(s, p.blurb, { x: x + 0.3, y: y + 1.7, w: w - 0.6, h: 0.95, fontSize: 13, color: "C9D3DE" });
  });
  s.addNotes("Three connected parts. Part 1 establishes what the configuration bits mean and that tile bits are position-relative, which is what makes local-only evolution possible. Part 2 uses that to define an exact compiler from a graph of logic nodes to .asc bits. Part 3 explains the physical fabric behind that compiler: tiles, logic cells, pins and tracks, and why some edges cannot be routed.");
}

// ------------------------------------------------------------------ bridge slides
function bridge(next, title, sofar, ahead, notes) {
  const sec = `Bridge to Part ${next.n}`;
  pres.addSection({ title: sec });
  const s = pres.addSlide({ masterName: "X_BRIDGE", sectionTitle: sec });
  s.addText(title, { placeholder: "title" });
  const cols = [["So far", "9AA7B5", sofar], [`Next · Part ${next.n}`, next.color, ahead]];
  cols.forEach(([h, col, items], i) => {
    const x = 0.8 + i * 6.0, y = 2.9, w = 5.6, hh = 3.4;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: hh, rectRadius: 0.1,
      fill: { color: "2C3A4A" }, line: { color: i ? col : "3D4E61", width: i ? 1.5 : 1 }, objectName: name("bridge-card") });
    chip(s, x + 0.3, y + 0.36, col);
    text(s, h, { x: x + 0.65, y: y + 0.28, w: w - 1, h: 0.4, fontSize: 18, bold: true, color: C.background1 });
    text(s, items.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < items.length - 1 } })),
      { x: x + 0.3, y: y + 0.95, w: w - 0.6, h: hh - 1.15, fontSize: 15, color: "DCE3EA", paraSpaceAfter: 8 });
  });
  s.addShape(pres.shapes.LINE, { x: 6.42, y: 4.6, w: 0.36, h: 0,
    line: { color: "9AA7B5", width: 1.5, endArrowType: "triangle" }, objectName: name("bridge-arrow") });
  s.addNotes(notes);
}

// ------------------------------------------------------------------ run one part builder
// Each original script is evaluated with a fake pptxgenjs whose instance is a proxy onto the
// shared `pres`: layout names get a per-part prefix, section titles get a "Part N" prefix,
// deck-level settings and writeFile are ignored.
function runPart(p) {
  const dir = path.join(ROOT, p.dir);
  const pfx = `P${p.n}_`;
  const secName = (t) => `Part ${p.n} · ${t}`;
  let first = true;
  const proxy = new Proxy(pres, {
    get(target, prop) {
      if (prop === "defineSlideMaster") return (o) => target.defineSlideMaster({ ...o, title: pfx + o.title });
      if (prop === "addSection") return (o) => target.addSection({ ...o, title: secName(o.title) });
      if (prop === "addSlide") return (o = {}) => {
        const s = target.addSlide({ ...o, masterName: o.masterName && pfx + o.masterName,
          sectionTitle: o.sectionTitle && secName(o.sectionTitle) });
        if (first) {   // the part's own title slide: add a "PART N OF 3" kicker above the title
          first = false;
          chip(s, 0.8, 0.83, p.color);
          text(s, `PART ${p.n} OF 3`, { x: 1.15, y: 0.78, w: 4, h: 0.34, fontSize: 14, bold: true, color: "9AA7B5", charSpacing: 2 });
        }
        return s;
      };
      if (prop === "writeFile") return () => new Promise(() => {});
      const v = target[prop];
      return typeof v === "function" ? v.bind(target) : v;
    },
    set(target, prop, value) {
      if (["layout", "title", "theme", "author", "company", "subject"].includes(prop)) return true;
      target[prop] = value; return true;
    },
  });
  function FakePptx() { return proxy; }
  let src = fs.readFileSync(path.join(dir, p.file), "utf8");
  // wording that referred to "decks" now refers to parts of one deck
  src = src.replace(/This deck (explains|defines)/g, "This part $1")
           .replace(/The rest of the deck/g, "The rest of this part")
           .replace(/from the step-by-step deck/g, "from the step-by-step build in Part 2")
           .replace(/in the previous deck/g, "in Part 2");
  const localRequire = (m) => {
    if (m === "pptxgenjs") return FakePptx;
    if (m.endsWith("apply_theme.js")) return { applyTheme: async () => {} };
    return require(m.startsWith(".") ? path.join(dir, m) : m);
  };
  const fn = new Function("require", "__dirname", "__filename", "module", "exports", "process", src);
  fn(localRequire, dir, path.join(dir, p.file), { exports: {} }, {}, process);
}

// ------------------------------------------------------------------ assemble
runPart(PARTS[0]);

bridge(PARTS[1], "From copying tiles to compiling graphs",
  ["Tile bits are relative: the same 864 bits give the same local circuit in any logic tile",
   "Only 487 bits are local: 160 for logic function, 327 for local wiring",
   "Muxes must be genes, not raw bits, or genomes leak onto span wires"],
  ["Pin down exactly which local bits implement one node, one edge, one function",
   "Build a small graph one change at a time and watch which bits flip",
   "Check every step: compile, pack, unpack, decompile, simulate"],
  "Part 1 showed that tile-local bits behave the same everywhere and that a genome should only touch logic and local-wiring bits, encoded as mux genes. Part 2 turns that into an exact dictionary: which bits implement a graph node, an edge and a function, and what changes when the graph changes.");
runPart(PARTS[1]);

bridge(PARTS[2], "From the bit dictionary to the fabric beneath it",
  ["A node is 17 bits in one logic cell; an edge is 10 bits in the destination tile",
   "Every graph change writes a known, fixed set of bits in one tile",
   "All six steps decompile to the same graph with zero simulation mismatches"],
  ["What tiles, logic cells, input pins and local tracks physically are",
   "The two track rules and the pin halves that limit what can be routed",
   "Why some candidate edges are rejected, and how the clock reaches every tile"],
  "Part 2 gave the bit-level recipe for nodes and edges. Part 3 explains the physical structure behind it: why tracks and pins impose the routing constraints the compiler has to satisfy, what happens when an edge cannot be routed, and how clock column buffers fit in.");
runPart(PARTS[2]);

// ------------------------------------------------------------------ write, theme, transitions
const OUT = path.join(__dirname, "bitstream_mapping_combined.pptx");
pres.writeFile({ fileName: OUT }).then(async (f) => {
  await applyTheme(f, THEME);
  console.log("wrote", f);
});
