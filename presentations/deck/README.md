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

Images on the slides are uploaded copies of figures from this repository (`results/`, `docs/learn/figures/`,
`docs/figures/`), referenced as `/_blob/<id>`; each slide's footer names its source. Edits made in the browser are
saved to the published deck; they are brought back into these files when the deck is next revised.

**Status (2026-12-13):** four sample slides for the user's approval of the look — cover, fabric modes, hardware =
model, ablation on nine boards.
