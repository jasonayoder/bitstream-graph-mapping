# Guide for building explorable explanations (this project's copy)

**What this is.** The user's guide for building interactive teaching pages ("explorables"), copied on 2026-12-13 from
[argoshell/BBE-web-education, `docs/explorable-agent-prompt.md`](https://github.com/argoshell/BBE-web-education/blob/main/docs/explorable-agent-prompt.md)
at the user's request (WORKLOG item 11), to be adjusted for this project as we work. The original text follows
unchanged below the line, except that this header and the section **Adjustments for bgm** were added. Where the two
disagree, the adjustments win. The original refers to the beer_web code base (its widgets, scripts and files); here
those names stand for the equivalents we build.

## Adjustments for bgm
*(Filled in as decisions are made; nothing decided yet beyond the copy.)*

- Topics are not tied to one paper: pages teach the framing and ideas (see [the plan](index.md)).
- Measured sections can use this project's own hardware results (`results/`), cited by folder.
- Hardware runs for a page need the user's go-ahead, like every hardware step.

---

# Prompt: building an explorable explanation

Paste everything below the line into a new agent session. Fill in the bracketed parts.

---

You are building an **explorable explanation**: a web page that teaches one model system, one idea at a time, with
interactive figures that the reader changes while reading. The topic is **[paper / model system, with citation]**. The
source material is **[path to the PDF/text, code repository if any]**.

## Read these first

The design principles come from the tutorials collected at https://explorabl.es/tutorials/. Read these before
planning; they are short:

- Bret Victor, *Explorable Explanations* (2011): http://worrydream.com/ExplorableExplanations/. Reactive documents
  let the reader change the author's assumptions and see what follows. Widgets sit inside prose that still reads as
  normal text. A sandbox on its own is not an explanation.
- Bret Victor, *Up and Down the Ladder of Abstraction* (2011): http://worrydream.com/LadderOfAbstraction/. Give
  control over time and parameters first. Then abstract over time (the whole trajectory), then over a parameter (a
  family of curves, a bifurcation diagram). Every abstraction steps back down to the concrete case.
- Nicky Case, *How I Make Explorable Explanations* (2017): http://blog.ncase.me/how-i-make-an-explorable-explanation/.
  Start with a question the reader cares about, and start on the ground with a concrete experience. Climb one step at
  a time, linking the steps with "therefore" and "but". End with an open sandbox.
- Nicky Case, *Explorable Explanations: Design Patterns* (2014): http://blog.ncase.me/explorable-explanations/, and
  *4 More Design Patterns* (2018): https://blog.ncase.me/explorable-explanations-4-more-design-patterns/. Do, show,
  tell; start small and build big; place your bets (predict before the reveal); puzzles that prove understanding;
  sandbox last.
- Nicky Case, *I Do And I Understand* (2015): http://blog.ncase.me/i-do-and-i-understand/. Keep the model simple and
  its whole state visible, and let readers prove the result to themselves.
- Amit Patel, *Making of: Line drawing tutorial* (2017): http://www.redblobgames.com/making-of/line-drawing/. One
  diagram per step, scrubbable numbers, one shared state per diagram, clear affordances, and visible feedback when
  the reader reaches a goal.

If you are working in the beer_web repository, also read `CLAUDE.md`, `docs/explorables.md` (especially "Lessons
from review") and `docs/PLAN.md`. Then look at one finished page end to end, for example
`src/ui/explore/homeostatic/` (live robot figures, measured results, goals) or `src/ui/explore/extended/`, and reuse
its building blocks: `Article`/`Section`, `Scrub`, `Predict`, `Goal`, `Act`, `Aside` and `WhenNear` from
`src/ui/explore/widgets.tsx`.

## How to work with the user

- **Plan in conversation, then build on your own.** Before building, ask a few high-impact questions: what the page
  should argue, which experiments to reproduce, how faithful to be, and where to publish. Once the direction is set,
  work autonomously: install, run, test and commit locally in logical steps.
- **Only push or publish with permission.** Pushing to `main` deploys the site. Do it when a page is verified, and
  only where the user has approved that for this piece of work.
- **The user reads on a phone.** Every layout decision has to work at 390 px wide.
- **Report plainly.** Say what was built, what was checked and what did not reproduce. Don't present a failed check
  as a success.

## Authenticity comes first

The user's standing guidance is to keep these pages as authentic as possible.

- **Ground every claim in the source text.** Read the paper (and the code, if any), cite its figures, and quote
  only briefly. Say when a number is approximate or read off a plot.
- **Reproduce before you explain.** If a paper has no code, reimplement it from the text and evolve or fit your own
  model under the paper's settings.
- **List every gap.** For each choice the paper leaves open, record what you chose and why, in two places: an
  `Aside` on the page ("What the paper leaves open, and what we chose") and the project's plan or notes.
- **When results differ from the paper, find out why before shipping.** Check your implementation against the
  text, and check whether the difference comes from your choices, too little compute, or the method itself. Run
  pilots first. Fix the cause if you can. If it can't be fixed, state the difference on the page plainly.
- **Make the comparison fair before writing caveats.** Use the paper's number of runs, generations and trials when
  that is affordable. A page with a fair comparison can say things directly; caveats that only exist because the
  runs were small or short should go once the full runs are in.
- **Watch for noisy fitness.** The best of a population scored on a few random trials is partly luck, so
  best-of-generation fitness overstates. Re-evaluate the final robots on fresh trials, and use several trials per
  evaluation so that lucky trivial solutions don't take over.
- **Never commit unlicensed source code.** Keep it, and papers, in a gitignored `reference/` folder.

## Page structure

1. **Open with a question about behaviour or biology**, not about the author's background, and give a live preview
   of the payoff if you can.
2. **One idea per section.** Each section reuses the previous section's figure or parameters and adds one thing.
   Draw the contrasts that make the model's choices meaningful (for example, with and without a mechanism).
3. **Predict, then reveal** (`Predict`) before every result that isn't obvious.
4. **Goals** (`Goal`): small puzzles that the figure itself checks, such as "make the robot recover after the swap".
   - Every goal must be reachable, and a script must reach it in a real browser.
   - A goal that needs a precise click on a thin line or point snaps clicks within a finger's width (about 20 px on
     touch, 12 px with a mouse) and has a `hint`.
5. **Climb the ladder of abstraction:** a live trace, then the whole run, then the family of runs or the statistics
   over many trials. Show how each result is known (simulation, continuation or analysis), and check analysis
   against simulation on the page.
6. **A measured section** (for example "How often?") that reproduces the paper's figures with your own runs and
   puts them next to the paper's numbers.
7. **Asides** hold depth (numerics, choices, hints) so the main line stays short.
8. **End with a sandbox**, the big-picture result, the reference, and navigation to the related pages.

## Layout rules (permanent; the user asked for these)

- **Controls go in the caption closest to the plot they change.** This covers scrubbable numbers, sliders and
  checkboxes. In a multi-panel figure, that is the panel's own caption directly under it (`xp-panel-caption`). Only
  controls that change every panel go in the shared caption. The prose never holds a control: it may state the
  current value as plain text and point to the caption.
- **Prose numbers only for things that change no figure.** Numbers that a figure changes belong in its caption.
- **Never describe panels by position** ("left", "right", "above", "below"). Figures stack on phones. Give every
  panel a visible title (`xp-panel-title`) and refer to it by name. Positions inside a single plot ("to the right of
  the crossing") are fine.
- **Every control must visibly change its plot.**
- **Colours come from the theme tokens.** Categorical slots keep one meaning per view (neuron identity owns its
  slots). Connections take the sending neuron's colour, with the sign shown by an end shape or badge.
- **Canvas labels pick the side where they fit** and shorten on narrow screens. Equations wrap on phones.

## Engineering rules

- **Simulations are deterministic and worker-safe.** Use the project's seeded `RandomState`, never `Math.random`.
  Long runs that must match between Node and the browser use the deterministic math in `src/sim/core/detmath.ts`
  (Node's and Chrome's `Math.exp` and `Math.sin` differ in the last bit, and long robot runs diverge).
- **Never simulate during render.** Anything slower than about 50 ms runs as a named job or in a worker. Live
  figures step in scaled real time with a per-frame time budget, pause off screen, and respect reduced motion.
  Every figure below the first screen goes in `WhenNear`.
- **Measured data comes from scripts.**
  - A script (`scripts/<name>-experiments.ts`) writes `presets.json` and `measured.json`, and records the command
    it ran.
  - Page numbers are computed from that data by a `summary()` function, never typed into the prose.
  - Run pilots before long runs, time them, and spread the work across the cores so none sit idle at the end.
  - Run long jobs in the background with checkpoints.
- **Every claim on the page is a test.** Replay stored trials exactly, check each number and statement the prose
  makes, and check that the live figure's default seed reaches each goal. Keep the checks in
  `tests/<page>Explore.test.ts`.
- **Temporary scripts** are named `scripts/.<name>.tmp.*`. Delete them; never commit them.

## Before you call it done

1. Typecheck, lint, the full test suite and the production build all pass.
2. **Desktop and phone (1280 and 390 wide):**
   - screenshot every figure;
   - run a browser script that reaches every goal;
   - confirm there are no console errors.
3. **Long tasks:** measure them at normal CPU speed and at 4× CPU throttle, on load, while scrolling, while
   scrubbing, and with live figures at their fastest speed. Interaction should produce none.
4. Update the plan or notes with what was built, every choice, the failures that led to them, and the results next
   to the paper's.
5. Commit, then push only if approved. Watch the deploy, then check the live page at phone width.
6. Report to the user: what's live, the main result, where it differs from the paper and why, and what was checked.
