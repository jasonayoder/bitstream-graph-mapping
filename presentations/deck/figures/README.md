# presentations/deck/figures — figures drawn for the deck

**What lives here.** One script per figure that was drawn specially for a slide (existing figures from `results/`,
`docs/figures/` and `docs/learn/figures/` are reused directly). Each script's docstring says what it draws and from
which data; the PNG next to it is what was uploaded to the deck (`../assets.json` maps uploaded figures back to these
files). Run a script with the repository's Python environment from the repository root, e.g.
`.venv312/bin/python presentations/deck/figures/graph_steps.py`. A few read files that are not in git (the board's
KiCad files in `refs/`, a run checkpoint in `runs/`); their docstrings say so.

`data/story.json`: the six graph edits and their bit changes, written by the retired `slides2/graph_story.py`
(archived, tag `legacy-final`), read by `graph_steps.py` and `graph_bit_kinds.py`.

| Script (→ PNG) | Slide | What it draws |
|---|---|---|
| `chip_floorplan_slide.py` | up5k-floorplan | the iCE40UP5K's tile types, RAM columns, IO rows and the 8×8 grid |
| `tile_anatomy_slide.py` | tile-anatomy | the 864 configuration bits of one logic tile, coloured by function |
| `truth_table_slide.py` | lut-truth-table | a node's 16 truth-table bits and where they sit in the tile |
| `edge_two_muxes_slide.py` | edge-two-muxes | one graph edge as two multiplexer settings (10 bits) |
| `track_rules_slide.py` | track-rules | the two track rules and which tracks each LUT input sees |
| `track_mux_settings_slide.py` | raw-bits-vs-genes | the 16 settings of a local-track multiplexer: local vs span-wire sources |
| `graph_steps.py` | graph-edits | six graph edits and the bits each flips (from `presentations/slides2/story.json`) |
| `graph_bit_kinds.py` | graph-edit-bits | the kinds of bits each edit flips |
| `fabric8_layout.py` | fabric8-standard | the standard 8×8 fabric on the chip and the pin gene |
| `clock_path.py` | clock-colbuf | the clock path and the column buffers |
| `encodings_direct_indirect.py` | encodings-direct-indirect | direct vs indirect encodings (concept diagram) |
| `varmax_aliasing.py` | varmax-input-free | why the VarMax fitness aliases (calibration with known square waves) |
| `boards_differ.py` | boards-differ | the same bitstreams' speed on boards A–I |
| `qd_oscillator_map.py` | qd-oscillator-map | the validated oscillation MAP-Elites archive of board I |
| `j3_wiring_crop.py` | hw-wiring-plan | the J3 half of the annotated pinout with the planned analog wiring |
| `eval_timeline.py` | eval-timeline | the measured stages of one evaluation, digital and analog (from `timing/data/`) |
| `pin_map_landscape.py` | hw-pin-map | both headers pad by pad, wide layout, coloured by connection |
