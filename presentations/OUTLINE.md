# One presentation: outline for review (WORKLOG item 9)

**What this is.** The proposed outline of a single deck that replaces the four existing ones (`slides/`, `slides2/`,
`slides3/`, `slides_combined/`). One line per slide: its title and the one thing it should achieve; in brackets
where its content can be harvested from (old deck and page, a journal figure, a results figure) or *new*. Please edit
freely — reorder, cut, add — and then give the go-ahead to build the slides. After that the old decks move to
`legacy/` (with the legacy archive plan of item 4).

**Audience and length (confirmed 2026-12-13):** researchers and students who know what an FPGA is but not the
iCE40's bitstream; about 45 slides (longer than first planned: a hardware part, a results part and a future-directions
part were added); every number on a slide comes from a journal entry or a results folder (cited in small print).
**Format (proposed, see the end):** a web deck (the Slides artifact), exportable to PowerPoint and PDF.

## Part 1 — Motivation and history (5 slides)
1. **Evolving circuits directly in an FPGA's bitstream** — title slide: what the project does in one sentence and
   one picture (an evolved circuit drawn on the fabric). [*new*, figure from `results/2026-12-05_hw_varmax_noinput_clockless/varmax_best_circuit.png`]
2. **Why evolve hardware at the bit level?** — Thompson (1996) let evolution set raw FPGA bits and got a tone
   discriminator that used physics no designer would; synthesis and place-and-route tools hide exactly that.
   [*new*; journal 09 background]
3. **The platform: pico2-ice boards served by iCEFARM** — the RP2350 + iCE40UP5K board, the nine boards A–I, the
   worker that flashes firmware and runs evaluations; why everything goes through it. [*new*; `docs/reference/analog-wiring.md` board figure, journal 04]
4. **From raw bits to graphs: how the project evolved** — a timeline: bit-level .asc evolution → graph-to-.asc
   compiler → grid modes and the Thompson cell → the `bgm` package (2 Dec) → hardware results → the firmware-hang fix
   (12 Dec). [*new*, from the journal index (glossary)]
5. **The questions this deck answers** — how a graph becomes bits; how we know it is right; what that makes possible.
   [*new*]

## Part 2 — The iCE40 fabric, from the bits up (6 slides)
6. **The UP5K is a grid of typed tiles** — 660 logic tiles, RAM columns at x = 6 and 19, IO around the edge; only
   logic tiles are written by a genome. [slides p4]
7. **Anatomy of a logic tile: 864 bits** — 8 logic cells (LUT4 + flip-flop), local tracks, input multiplexers,
   clock select; what each bit group does. [slides p5–p6, slides3 p2]
8. **A truth table is 16 bits** — a node's function is the LUT's 16 bits; how the truth-table index maps to inputs.
   [slides2 p3–p4]
9. **An edge is two multiplexers** — source side: the local-track multiplexer; destination side: the LC input
   multiplexer; one edge end to end. [slides2 p5–p6, slides3 p3]
10. **Two rules decide what can ride where** — track index and direction rules; each input pin sees half of the
    tracks; routing a tile is an assignment puzzle. [slides3 p5–p7]
11. **Raw bits are dangerous; genes are safe** — random raw bits pick span wires 11 times in 16 and can short
    outputs; encoding multiplexers as genes keeps genomes local and legal. [slides p12–p14]

## Part 3 — The graph-to-fabric mapping and how it works (8 slides)
12. **The idea: a graph layer between genome and bits** — genome → phenotype (a graph of nodes with truth tables,
    inputs, registers) → configuration bits; the graph is the contract every part shares. [*new*; `docs/reference/architecture.md` §3 diagram]
13. **Building a graph one change at a time** — six small edits (node, self-edge, second node, next tile, function
    change, edge removal) and exactly which bits each flips. [slides2 p7–p14, condensed to 2 slides → counts as 13–14]
14. *(continued)* **Graph change → bits that change** — the summary table. [slides2 p14]
15. **Fabric modes: fixed layouts that evolution fills in** — `twoin` (2-input nodes, N/S/E/W/own/0), `onein`,
    `zigzag`, `alt4`, `thompson` (XC6200-style cell); genome bits per node; side-by-side pictures. [figures/ skewed/zigzag grids, Thompson cell; journal 13]
16. **The standard fabric: `twoin` 8×8** — the layout on the chip (tiles x 17..10, y 30..23), input clamped at (0,0),
    the 8-bit Gray-coded output-pin gene and its 63 routes. [*new*; journal 15]
17. **Templates: route once, compile in milliseconds** — the fixed parts (IO routes, RAM-column crossings found by
    PathFinder, per-node wiring tables) are computed once and cached; a genome flips a few hundred bits. [*new*; architecture §3]
18. **Clock and column buffers** — how the clock reaches every tile, why the repair is done once in the template and
    checked never to change. [slides p10, slides3 p11–p12]
19. **Full fabric: 5,280 nodes, no collisions** — the stress test of the mapping at normal and maximum density, and
    why some candidate edges are rejected. [slides3 p9, p13]

## Part 4 — What is solidly verified, and how (7 slides)
20. **Three independent checks of every circuit** — read-back (decode the bits again and compare with the graph),
    the model (cycle simulation of the graph), the board (hardware) — and what each catches. [slides2 p15, new diagram]
21. **Safety first: no design may drive pins 26 or 35** — the firmware interlock and the client verifier, the eight
    safety rules, disarmed builds for failure tests. [*new*; operations guide table]
22. **Bit-for-bit equal to the hardware-proven research code** — bgm reproduces the legacy compiler's tables,
    routes, templates and simulated outputs exactly (frozen reference, slow tests nightly). [*new*; tests/slow README]
23. **Hardware = model, wherever the model settles** — all 11 reference circuits score 1.0 on boards; 718 of 718
    sampled settling genomes score identically on hardware; the hardware test stages H0–H14. [*new*; journal 20, `results/hw_references.jsonl`]
24. **Where hardware and model part ways** — circuits with oscillating loops: the model cannot predict them, the
    chip does something real (and repeatable across boards). [*new*; journal 20 re-test]
25. **Evolution works on real chips** — the falling-edge detector seeds (0.837 / 0.490 / 0.942) and the task suite
    on hardware. [`results/2026-12-03_hw_seq10_*` fitness plots, `results/2026-12-04_hw_suite/suite_heldout.png`]
26. **Physics shows up: parts that "should not matter"** — ablation of the evolved oscillator: dead nodes change its
    speed by 8–12 %, replicated on all nine boards; the digital control shows nothing. [`results/2026-12-06_ablation_varmax_auto/figure.png`, `results/2026-12-07_cross_board/cross_board_knockouts.png`]

## Part 5 — The graph layer opens up indirect encodings (5 slides)
27. **Direct vs indirect encodings** — today each genome bit sets one node setting (direct); an indirect encoding
    generates the graph from a smaller description (rules, development, CPPN-style patterns, cellular automata).
    [*new*]
28. **Why the graph layer makes this cheap** — anything that outputs a phenotype graph gets routing, bits, safety
    checks, the model and hardware evaluation for free; only `decode` is new. [*new*; architecture §1–3]
29. **What a new encoding has to provide** — the `Mode` interface in five methods, with `twoin` as the worked example;
    templates fix what evolution cannot break. [*new*; `src/bgm/modes/README.md`]
30. **Work in progress: indirect encodings on the simulated fabric** — Eduardo is testing indirect encodings with
    bgm's simulated fabric: tiling (one evolved tile repeated), CPPNs (a small network paints node settings over the
    grid), cellular automata and neural cellular automata (local rules grow the circuit). Kept general; status and
    first results from Eduardo. [*new*; content from Eduardo]
31. **Search beyond one best circuit** — quality diversity maps behaviours (the oscillation archive: 591 of 736 cells;
    reliable above ~3 MHz) — a natural partner for indirect encodings. [`results/2026-12-10_qd_oscillation_boardI/archive_validated.png`]

## Part 6 — Results so far (6 slides)
32. **Input-free variance maximisation** — an autonomous oscillator found with no input and no clock (run 1: a 2-node
    ring, fitness 0.19; the replicate: 8 nodes, 0.47); why the VarMax fitness is partly an aliasing artefact.
    [`results/2026-12-05_*`, `2026-12-08_*`, `2026-12-06_proxy_varmax/calib.png`]
33. **Ablation: what matters on silicon** — dead nodes wired to the core change the oscillator by 8–12 % on every
    board; unconnected nodes matter on some boards, with board-specific sign; the interleaved design that proves it.
    [`results/2026-12-07_cross_board`, `2026-12-10_rep2_pair_maps`]
34. **Boards differ** — the same bitstream runs 4× slower on board C; frequencies vary by a third between boards, but
    their ranking holds. [`results/2026-12-07_cross_board`]
35. **Pulse count: a chosen frequency** — 10 MHz solved in 40 generations from an evolved seed; 1 MHz out of reach so
    far. [`results/2026-12-10_pulsecount/pulsecount_runs.png`]
36. **A map of oscillators** — oscillation MAP-Elites: 591 of 736 cells; reliable above ~3 MHz, erratic below.
    [`results/2026-12-10_qd_oscillation_boardI`]
37. **When the measurement itself fails: the firmware hang** — a missing USB zero-length packet after result lines of
    628/756/884 bytes; found by exact-length tests, fixed in all firmwares, reported upstream.
    [`results/2026-12-11_hang_rootcause/hang_by_length.png`, `2026-12-12_usb_fix_all_firmwares`]

## Part 7 — Hardware work: more analog readouts and the tone-discrimination replication (4–5 slides)
38. **Why the boards need modifying** — the ADC inputs reach only unfitted header pads; today only board I has one raw
    analog channel; replicating Thompson's tone discrimination needs an integrating (RC) readout on more boards.
    [`docs/reference/analog-wiring.md`]
39. **The board with the wiring overlaid** — the pico2-ice pinout with the J2/J3 links drawn on it: raw channel and RC
    integrator (layout A), up to 7 channels (layout B). [`docs/figures/pico2ice_J3_wiring.png`, `pico2ice_analog_channels.png`]
40. **Parts list** — headers, resistors, film capacitors, spare time constants, leads, tools (and the solderless
    options). [`docs/reference/analog-wiring.md` "Parts"]
41. **The plan for angled male-to-female headers** — so boards can stay plugged into yatima's hub while their
    signals are brought out and rewired. [*new*: the plan is part of WORKLOG item 13]
42. **How many signals can we wire? (pin map)** — every RP2350 ↔ iCE40 connection, wired or possible; the theoretical
    limits on inputs and outputs per board. [*new*: from WORKLOG item 13]

## Part 8 — Future directions (2 slides)
43. **Several circuits, several signals per board** — what the pin map makes possible: parallel evolution of several
    circuits on one board (each with its own inputs and outputs), multi-output readout of one circuit, multi-input
    circuits, and combinations — and the software needed. [*new*: WORKLOG item 13]
44. **Next experiments** — indirect encodings on hardware, the tone-discrimination replication with the RC readout,
    stepping-stone runs toward 1 MHz, the 0.94 plateau, board-to-board transfer. [*new*; STATUS.md roadmap]

## Closing (1 slide)
45. **Summary** — what is solid, what is open, where to find everything (repository, docs site, results). [*new*]

## Not included from the old decks (proposed to drop)
- Deck 1's per-bit evolution loop and raw-bit statistics beyond slide 11 (superseded by genes and modes).
- Deck 2's six full `.asc` text dumps (one condensed example instead).
- Deck 3's rejection-cause details (kept as one sentence on slide 19).
- The combined deck (it is the three decks concatenated).

## Answers (2026-12-13)
1. Audience and length: yes; can be longer — add the hardware-modification part (parts list, board diagram with
   wiring overlaid, plan for angled male-to-female headers) → Part 7.
2. Part 5 stays general, but mentions Eduardo's work in progress on indirect encodings on the simulated fabric
   (tiling, CPPNs, CAs, NCAs) → slide 30.
3. Results get their own part, plus future results and directions → Parts 6 and 8.
4. Format: a web deck exportable to PowerPoint/PDF — what it looks like is described in the reply of 2026-12-13;
   building starts after the user's go-ahead.
