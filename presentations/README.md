# Presentations

Slide decks and the figure scripts behind them. Kept in the repo to be reworked and extended (decks are built from
the scripts here; the PDFs/PPTX are the last builds).

**Being replaced (WORKLOG item 9):** one coherent deck is planned; its outline for review is
[`OUTLINE.md`](OUTLINE.md). The decks below stay until the new one is built, then move to `legacy/`.

| Folder | Deck | Built with |
|---|---|---|
| `slides/` | iCE40 bit evolution (`ice40_bit_evolution.pdf/.pptx`) | `make_figures.py` (reads `build/anatomy.json`), `build_deck.js` |
| `slides2/` | Graph to .asc (`graph_to_asc.pdf/.pptx`) | `graph_story.py` (uses `legacy/graph_asc.py`), `build_deck2.js` |
| `slides3/` | Fabric structure (`fabric_structure.pdf/.pptx`) | `deck3_data.py` (uses `legacy/`), `build_deck3.js` |
| `slides_combined/` | All three combined (`bitstream_mapping_combined.pdf/.pptx`) | `build_combined.js`, `add_transitions.py` |
| `figures/` | Stand-alone figures (skewed/zigzag grids, Thompson cell, folded torus) | the `.py` next to each figure |

`slides2/` and `slides3/` share `slides/node_modules` (symlinks; `npm install` in `slides/`). Paths: moved from the
repo root to `presentations/` on 2026-12-11; the scripts resolve the repo root two levels up.
Journal figures for the docs live in `docs/figures/`, run figures in `results/`.
