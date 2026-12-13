# presentations/deck — the one coherent deck (WORKLOG item 9)

**What lives here.** The source files of the project's presentation, built as a web deck (the claude.ai Slides
format): it opens in any browser, including on a phone, can be presented full-screen, and downloads as PowerPoint or
PDF. The published deck: https://claude.ai/artifact/BxG6nV8h8CJJDNJhXcxUEq (private; shared from its page's Share
menu). Its outline and the decisions behind it: [`../OUTLINE.md`](../OUTLINE.md).

| File | What |
|---|---|
| `project/deck.json` | the index: title, slide order, sections, typefaces |
| `project/deck.css` | the shared look: colours, type scale, layouts used by the slides |
| `project/slides/<id>.html` | one slide each (HTML on a 1920×1080 canvas; speaker notes in its `<aside>`) |
| `AUTHORING.md` | the rules every slide follows (structure, content, figures, checking) |
| `preview.py` | renders slides to PNG at 1920×1080 with headless Chrome, for checking before publishing |
| `assets.json` | which repository file each uploaded figure (`/_blob/<id>`) came from (used by `preview.py`) |
| `figures/` | scripts and PNGs of figures drawn for the deck (each script says what it draws and from which data) |

Images on the slides are uploaded copies of figures from this repository (`results/`, `docs/learn/figures/`,
`docs/figures/`, `figures/`), referenced as `/_blob/<id>` (listed in `assets.json`); each slide's footer names its source. Edits made in the browser are
saved to the published deck; they are brought back into these files when the deck is next revised.

**Status (2026-12-13):** the look is approved (sample slides: cover, four fabric-mode slides, hardware = model,
ablation on nine boards); the remaining slides of the outline are being built.
