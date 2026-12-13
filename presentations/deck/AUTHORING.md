# Authoring guide for the deck (`presentations/deck/project/`)

**What this is.** The rules every slide of the project's deck follows, so slides written at different times (or by
different people or agents) read as one deck. The outline is `presentations/OUTLINE.md`; the approved look is the
sample slides `cover`, `fabric-modes`, `fabric-circuits`, `fabric-zigzag`, `fabric-layers`, `hw-equals-model` and
`ablation-boards` in `project/slides/` — read them before writing a slide.

## Files
- `project/slides/<id>.html` — one slide each: exactly one `<section id="<id>" data-transition="fade">…</section>`.
  The id is short kebab-case and unique.
- `project/deck.css` — the shared styles (1920 × 1080 canvas, 128 px margins, palette tokens). Use its classes:
  `eyebrow`, `h2`, `wide-figure` (+ `tall`), `split` (+ `big`) with `points` / `point` (+ `warm`) / `label` / `text`,
  `numbers` / `number-card` / `big` / `what`, `statement` / `flag`, `mode-cards` / `mode-card`, `key`, `footer` with
  `source` and `page`. New classes are allowed when a slide needs them: put them in a `<style>` block at the top of
  the slide's own file, scoped by the slide's id (`#my-slide .thing { … }`), using the palette variables (`--ink`,
  `--body`, `--muted`, `--blue`, `--orange`, `--orange-text`, `--paper`, `--paper2`).
- `project/deck.json` — slide order and sections (edited by whoever assembles the deck).

## Every slide
1. `<p class="eyebrow">Part N · Part title</p>`, then one `<h2>` that states the slide's **claim** in plain words
   (not a topic label), at most ~55 characters so it fits on one line (two lines only if unavoidable).
2. One visual idea: a figure, a diagram, a table, or 3 short points. Text on the slide is short (≤ 12 words per
   point); the explanation goes in the speaker notes.
3. `<div class="footer"><span class="source">…</span><span class="page"></span></div>` — the source of every number
   and figure (journal number + title words, results folder, tool).
4. `<aside>…</aside>` — speaker notes, 3–5 sentences, what the presenter says.
5. Every `<img>` has an `alt` text that describes what the figure shows (the numbers, not "a figure").

## Content rules
- Audience: researchers and students who know what an FPGA is but not the iCE40's bitstream.
- Every number comes from a journal entry (`docs/history/`), a results folder (`results/`) or the code — never from
  memory. If a number in the outline disagrees with the source, the source wins (say so in your report).
- Never cite only a code ("S4", "H7", "decision 11"): add the meaning in words.
- Never mention or interpret the RP2350 die temperature.
- Names: boards by letter (A–I), never serial numbers.

## Figures
- Prefer existing figures in the repository (`results/**`, `docs/figures/`, `docs/learn/figures/`,
  `presentations/slides*/fig/`). New figures: write a small script under `presentations/deck/figures/` (one script
  per figure, a docstring saying what it draws and from which data), save the PNG next to it (150 dpi; text at least
  9 pt in the PNG at the size it is shown; palette from deck.css).
- In the slide, reference a figure that still has to be uploaded as `src="asset:<repository-relative path>"`; the
  person assembling the deck uploads it and replaces the reference with its `/_blob/<id>` URL.

## Checking a slide
Render it at 1920 × 1080 and look at it: nothing may overflow the canvas or overlap the footer (content must end above
y ≈ 940). A preview script: `presentations/deck/preview.py <id> [<id> …]` writes PNGs to a folder you name.
