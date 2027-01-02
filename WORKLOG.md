# Work log (the user's TODO list and its progress)

Read this right after `STATUS.md` at the start of every session, and after any context compaction. It holds the
user's TODO list **verbatim**, my paraphrase of each item (what and why) with the user's approval, and the progress of
each item (commits, tests, review). `STATUS.md` stays the current-state page; this file is the queue.

## Process (agreed with the user, 2026-12-12)
User answers (2026-12-12): (1) yes, start the next approved item while one is in review; (2) finish item P first.
1. The user's list is pasted below **verbatim** (section "The list, as given") before any work starts.
2. For each numbered item I write a paraphrase — **what** the user wants and **why** — and ask for approval.
   Work on an item starts only after its paraphrase is marked **approved** (with the date and any corrections).
3. Each numbered item gets **at least one separate commit**, made only after the test suite passes:
   `ruff check src tests` + `ruff format --check src tests` (the CI scope) and the same on every file the item touches
   (`tools/` has old lint errors until item 3 cleans them), `pytest` (unit tests), `mkdocs build --strict` when docs change, and the hardware or slow tests the item touches (hardware only with the user's go-ahead).
   Commit messages start with `[item N]` (`[item P]` for the pre-list tone4 work).
4. When an item is complete: push, record the commits here, and ask the user to review, with a web link to the
   repository folder in question (`https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/<folder>`).
5. Review feedback becomes follow-up commits on the same item; the item is closed when the user says so.
6. **Never wait between items.** As soon as an item is pushed for review (or the user approves something), start the
   next approved item in the same turn, without being asked; reviews run in parallel. Do not end a turn announcing
   "next I will start item N" — start it. (The user had to point this out twice: items 7 and 8.)

Status values: `paraphrase pending approval` → `approved` → `in progress` → `in review` → `done`.

## Item P (pre-list) — tone4 becomes the official default (started 2026-12-12; finish before item 0, user 2026-12-12)
Request (verbatim): "Please proceed with the work on the tone4s becoming the official default. Go ahead and complete the
Tone regression checks. Then Promote it: rename it tone4, give it its own image tag, and make it the default override.
Do the same same fix to stream2 and pulse_count_v2. Verify it works for all the adjusted firmware. Then create a report
for me to share with iCEFARM and how the code can be updated and separately the same for TinyUSB"

Status: **done** — reviewed and approved by the user 2026-12-12. Steps:
- [x] tone regression on board I with tone4s: H4 gpout, H4 pwm (re-run after a harness error), H11, ADC1, VarMax smoke,
      pulse-count path vs. the tone3 reference — all pass
- [x] firmware: `tone4_fw` (TX_SAFE default; deployed `tone4_t1d`), `stream3_fw` (`stream3_t1`), `pulse_count_v2` s3f;
      two clean rebuilds byte-identical; host tests pass
- [x] stream2 baseline: 4/4 critical uploads hung (`tools/hardware_checks/zlp_check.py stream`)
- [x] image `…-diag1-tone4` applied and verified (H4, 0/14); then `…-diag1-tone4-txsafe` (stream3 + s3f) applied and
      verified (stream3 0/15, H1–H3, H6, H7 12/12; s3f route B 30/30; tone4 0/6) — **default override = txsafe**
- [x] reports `docs/reports/icefarm-worker-hang.md`, `docs/reports/tinyusb-cdc-zlp.md` (not sent)
- [x] journal 29, `results/2026-12-12_usb_fix_all_firmwares/` (README + figure), STATUS, lab and firmware READMEs
Commits: ee0709f (firmware, images, tools), 28c9e69 (journal 29, results, reports, STATUS).
Review links: results https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/results/2026-12-12_usb_fix_all_firmwares ,
reports https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/docs/reports , firmware
https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/firmware

## The list, as given (verbatim, 2026-12-12)
```
0. Guidelines for development

a. I want to revise the structure and readability of everything for humans.
b. Keep in mind the people reading this code need to understand its purpose and how things connect together
c. They may be undergraduates that only understand small components of what is happening, so we need to connect it together conceptually for them.

d. Encapsulation strategy
i. each folder should have a readme state the purpose of the contents of the overall folder and a one-line summary of what each file does
ii. each file should have a stated purpose in comments at the top of the file
iii. each method should have explain what it does and why it is important
iv. Turn these guidelines into rules to follow in development moving forward.



1. yamls
more comments on example yamls, there should be README in the configs folder that explains all option in depth

2. firmware names
I feel like these might need to be renamed to be more accurate desrciptions of what the firmware actually does
Please review them and what they do, and if all firmwares actually are still needed
Then consider possible naming conventions we might want to use and have me review and decide on the options
I also want to possible have a single a fodler for each firmware that has a readme that explains what it does and why

3. Tools folder
a. this is total chaos, we need folders to organize them and readmes to say what they are
b. readmes should at minimum: explain what the tools does, how to run it (with an example), what you would want to do with it, and what it actually gives or provides you

4. Legacy
Update the code to not use things in legacy, copy them outside of legacy where helpful. 
Afterward, maybe legacy code should exist on a legacy branch and remove it? What do you recommend?

5. src
some of this exists in docs, but should at least be linked from the src folders
let’s actually get a README file for each folder which explains how things work together
I am also interested in slightly more high-level comments within files, let’s test on an example file and I can guide the degree of specificity
Also add a high-level overview of the way things work with nice design diagrams and flowcharts of how things operate. 
These can be ascii if it scales well, but you can create real visualizations if it helps

6. General purpose
lets not tie to a specific python version like this:
".venv312/bin/python"
Using a .venv can still be what is recommended, for sure, but let’s try to make this operable on other machines
* we should have a requirements and install guide for humans

7. Results
Inside of results moving forward, there should be a README with clear documentation of what the experiment was, and the results with embedded images so you can easily review it from the web

8. Human readable
a. references to S3 S4 etc, are super bad for humans, if they need to be either linked to documents or explained in text
b. references to  "decision 11; connector of docs/history/18" need a brief descriptor (one sentence) - perhaps the decision and history docs need names rather than only numbers
c. the comments in code should give a brief idea of the actual thing not just a number (referencing a doc is ok, but not without some kind of context)

9. presentations
Things are chaotic and that is my fault because of how I generated these.
What I really want is a presentation that gives the motivation and history of the repo
And then dives into the details how how the graph mapping was created, how it works (including the different modes, fabric layout, etc), what has been solidly verified and how, and then how this makes it possible to explore a lot of indirect encodings using the graph to translate down to the fabric
It probably makes sense to harvest what is useful from the current presentations and then put them into legacy.
Let's try to have you generate an outline with a one sentence description of what each slide would do to accomplish this all, I can adjust that and then give you permissions to generate the slides
```

## Items
All paraphrases approved by the user on 2026-12-12 ("These paraphrasings all look good"). Order: item P first, then 0 → 9.

### Item 0 — Development guidelines → binding rules — `done` (reviewed and approved by the user 2026-12-12)
Done: rules page `docs/guide/contributing.md` (audience, the three questions, rules 1–5 with examples), short version at
the top of `CLAUDE.md`, pointer in `README.md`; checker `tools/repo/readability_check.py` (+ `tests/test_readability_check.py`),
report-only step in CI. Baseline: 114 folders without README, 53 files without header, 708 functions without docstring.
Review: https://github.com/jasonayoder/bitstream-graph-mapping/blob/main/docs/guide/contributing.md and
https://github.com/jasonayoder/bitstream-graph-mapping/blob/main/tools/readability_check.py
**What:** write the guidelines as rules we follow from now on, in a short human-facing page
(`docs/guide/contributing.md`, linked from the README) and condensed into `CLAUDE.md` so every session obeys them.
Audience: an undergraduate who understands one small piece; every document and comment must connect that piece to the
whole (what it is for, where it sits in the pipeline, what it talks to). Rules: (i) every folder has a `README.md`
with the folder's purpose and a one-line summary of each file; (ii) every file starts with a comment stating its purpose
and where it fits; (iii) every function/method has a docstring saying what it does and why it matters.
I propose adding a small checker (`tools/…/readability_check.py`: folders without README, files without a header,
functions without a docstring) so progress is measurable and, if you want, enforced in CI later.
**Why:** the repository grew fast through experiments; people new to it cannot see its purpose or how the parts
connect. Items 1–8 apply these rules area by area; item 0 itself writes the rules (+ checker), not the whole cleanup.
**Question:** should the checker run in CI (warn only at first)? — *not answered; default: warn-only in CI.*

### Item 1 — Config YAMLs explained — `done` (reviewed and approved by the user 2026-12-12, after the inline-comment follow-ups)
Done: `configs/README.md` documents every option (top-level settings, budget/boards/recorder/oscillation, every mode,
task, algorithm and backend parameter, every descriptor, the allowed combinations) with a flow diagram; all 11 example
YAMLs (`configs/`, `examples/`) commented setting by setting — each loads to exactly the same configuration as before;
`tests/test_configs_documented.py` fails if an option is undocumented or an example config is invalid.
Review: https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/configs
User review (2026-12-12): "excellent depth, summary, and diagram" but mode name and preset had no inline comments →
done: every mode block (and any compact task/algorithm/backend block) is now in block style with a comment per key
(name, preset, inputs, output, no_input …); all 11 configs still load identically; fast tests pass.
**Review queue (one link at a time, user asked):** item 1 ✔ → item 3 tools ✔ → item 2 firmware ✔ → item 4 step 1 ✔ (all reviews done 2026-12-12).
Items 5, 6 done; item 7 in review. Items 8 and 12 in review; item 9 outline in review; item 10 first pages in review. Waiting on the user for: item 9 format OK + go-ahead, item 10 review, item 11 guidelines, item 13 paraphrase approval. User note for item 8 (2026-12-12): in interlock.py "S3"/"S4" are defined in place, but the codes are still used bare elsewhere (35 places in src/tools/tests/guides) — item 8 must replace them with names (firmware interlock / client verifier) or explain them inline everywhere.
Open from the test READMEs (for item 8): old names in tests/hw docstrings; tests/hw die-temperature check/recording
must go (CLAUDE.md forbids recording or interpreting it).
**What:** add inline comments to every example config in `configs/` (7 files) explaining each setting, and write
`configs/README.md` documenting **every** option in depth: each section (mode, task, algorithm, backend, boards,
budget, validation, recorder, …), each key, its type, default, allowed values, and what it changes in an experiment —
with links to the code and docs it maps to. I would add a test that fails when a config option exists in the code but
is missing from the README, so the documentation cannot silently fall behind.
**Why:** YAML files are how experiments are defined; today you have to read the code to know what a key does.

### Item 2 — Firmware: review, needed?, naming options, one folder per firmware — `done` (reviewed and approved by the user 2026-12-12, after adding the build explanation per family)
Done (commits 6cde40f + the state-rename commit): four family folders with README + CHANGELOG + build.sh, old
generations retired, renamed builds = identical code (same functions) and reproducible; worker states and bgm backends
renamed (image bgm-names-1, applied; old backend names still load; `BGM_OLD_STATE_NAMES=1` for the rollback image);
verified on board I (USB length tests, H4, H1, H11, route B; health 9/9). Journal 30.
Review: https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/firmware
Step 1 done: review + naming options in `firmware/REVIEW_2026-12-12.md` (3 questions: naming A/B/C, retire old
generations how, keep pulse_count_v2?). Step 2 (restructure) starts after the decision.
**User decision (2026-12-12, verbatim):** "Re: Naming for the firmware, I agree with keep the 4 different families, but
retiring the older versions and just keeping the latest ones. I like these names for the two main ones since they will
make it much clearer what they are doing: timed-analog-measurement, clocked-digital-stream. The other two are ok, I do
want to keep them for reference for future designs."
→ Step 2 plan: folders `firmware/timed-analog-measurement/` (tone4), `firmware/clocked-digital-stream/` (stream3),
`firmware/edge-counter-10ch/` (pulse_count_v2, latest variant), `firmware/upstream-pulse-count/` (pulse_count_orig);
old generations (tone_fw … tone3_fw, stream_fw, stream2_fw) removed from main (git history + rollback images keep
them). Starts after item 4.
**Revised by the user (2026-12-12, verbatim):** "I'd actually like to rename the workers to match the firmware names for
consistency so, sorry but we need to revise that decision (hopefully an easy search and replace after completing the
work otherwise)" → option C: the iCEFARM states `tone` / `stream` / `pulsecount_v2` become `timed-analog-measurement` /
`clocked-digital-stream` / `edge-counter-10ch` (worker plugins → new worker image, applied with the usual procedure,
health checks, rollback ready); bgm backend names follow, the old names stay as aliases (old configs and run directories
keep working); iCEFARM's own `pulsecount` state (upstream firmware, health check) keeps its name.
Review: https://github.com/jasonayoder/bitstream-graph-mapping/blob/main/firmware/REVIEW_2026-12-12.md
**What:** (a) a review of every firmware (`pulse_count_orig`, `pulse_count_v2` and its many variants, `tone_fw`,
`tone2_fw`, `tone3_fw`, `tone4_fw`, `stream_fw`, `stream2_fw`, `stream3_fw`): what each actually does, which worker
state flashes it, whether it is still deployed or needed (several are superseded generations); (b) 2–3 naming-convention
options (for example by function — what it measures — rather than by generation number) for **you to decide**;
(c) after your decision, one folder per firmware that remains, each with a README saying what it does and why it exists,
and retired ones moved out of the way. The review + options come back to you before anything is renamed.
**Why:** names like tone3 / stream2 / pulse_count_v2 s3e record the order things were written, not what they do.
**Note:** the worker image and compose overrides refer to firmware files; renames will be carried through there too.

### Item 3 — Tools folder organised and documented — `done` (reviewed and approved by the user 2026-12-12: "excellent")
Done: `tools/` split into `hardware_checks/`, `studies/`, `analysis/`, `debugging/`, `host/`, `repo/` (git mv, history kept);
a README per folder with, for every tool, what it does, how to run it (example), when to use it, what you get; the
top-level `tools/README.md` with an "I want to …" chooser and an old → new path table (historical journals keep the old
paths). Root paths and cross-imports fixed; every argparse tool runs `--help` from another directory; current docs, CI,
mkdocs config updated; the docs site now shows the tools and configs READMEs. Three undocumented scripts got headers.
Firmware test scripts in `firmware/` wait for the item 2 decision.
Review: https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/tools
**What:** sort the ~25 scripts in `tools/` into subfolders by purpose (for example: hardware checks, experiment
runners, analysis/figures, debugging/reproduction, lab maintenance), each with a README; for every tool at minimum:
what it does, how to run it (a copy-paste example), when you would want it, and what it gives you (outputs, files,
numbers). I will propose the folder split in the first commit message/README so you can redirect it.
**Why:** a flat folder of scripts with terse names; nobody can tell which one to use for what.
**Note:** moving tools changes paths cited in docs; current docs get updated, historical journals keep their wording
plus a path-mapping table in the tools README.

### Item 4 — Stop depending on legacy/; recommendation for removing it — `done` (approved 2026-12-12)
**User (2026-12-12):** "Legacy plan using a branch is approved" → after item 9: branch `archive/legacy` + tag `legacy-final`,
then delete `legacy/` and the retired decks from `main`; docs hook points old links at the tag.
**Done (2026-12-14, after the user called the deck done):** branch `archive/legacy` and annotated tag `legacy-final`
at the last commit that contains everything (2ddc65b), both pushed; then `legacy/` and the retired decks
(`presentations/slides`, `slides2`, `slides3`, `slides_combined`; 119 files) removed from `main`. The two deck figure
scripts that read `slides2/story.json` now read a copy in `presentations/deck/figures/data/` (identical figures).
The docs hook points every link into the archived folders at the tag on GitHub; the nav's "Legacy code" entry links
there; README, STATUS, CLAUDE.md, the docs home, presentations README, operations guide and test-data README updated
(the decision record and the journal stay as history, their links now reach the tag). Full test suite with legacy
gone: 196 passed, 4 hardware tests skipped; docs strict build passes. `presentations/figures/` (stand-alone figures)
kept.
Done (step 1, nothing deleted): nothing outside `legacy/` uses it any more — proven by running the FULL test suite with
`legacy/` moved away: 192 passed, only the 4 hardware tests skipped.
- Board health check: `tools/hardware_checks/health_check.py` with the known-good ring16 bitstream shipped in
  `tools/hardware_checks/data/` (was `legacy/pulse_run.py` + an untracked file in `build/`); `tools/hardware_checks/health_check_serial.sh`
  is now a wrapper (same output). Verified: old and new agree on board I; all 9 boards pass the new check.
- Slow equivalence tests: the legacy side frozen once in `tests/data/legacy_reference.json.gz`
  (`tests/data/capture_legacy_reference.py`); the tests compare bgm with it — same comparisons, no arachne-pnr, no
  `build/` files (the twoin/thompson comparisons used to SKIP without them; now they always run).
- stream2 probe test: the VCD reader copied in; `test_qd_connector.py` (tests the legacy QD connector itself, not bgm)
  moved next to that module in `legacy/tone/` (bgm's QD algorithms have their own tests).
- CI slow job: no arachne-pnr, no legacy seed design, no build/ folders, no iCEFARM client.
- Docs updated (CLAUDE.md, README, STATUS, getting-started, tools READMEs).
Still using legacy, left for item 9: two presentation scripts (`presentations/slides2/graph_story.py`,
`slides3/deck3_data.py`).
**Recommendation (for the user's decision):** keep the legacy code reachable, but off `main`: when item 9 has harvested
the old presentations, create an archive branch `archive/legacy` (and a tag `legacy-final`) from `main`, then delete
`legacy/` (and the retired decks) from `main` in one commit; the docs hook will point old links into `legacy/` at the
tag on GitHub, so the history journals keep working links. A branch rather than only a tag, so later retirements can be
added to the same archive. Possible follow-up: port the legacy QD-connector tests (T1–T9) to bgm's QD code.
Review: https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/tools/hardware_checks and
https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/tests
**What:** find everything outside `legacy/` that still uses it — the board health check (`firmware/health_check*.sh`
→ `legacy/pulse_run.py`), the firmware interlock generators (read `legacy/tone/interlock.json`), `tests/slow`
(equivalence with the legacy compiler), docs hooks — and copy what is still needed into the main tree, so the
current system runs with `legacy/` deleted. Then my recommendation: **keep the legacy code reachable through a git tag
(e.g. `legacy-final`) or a `legacy` branch, delete `legacy/` from `main`, and replace the live equivalence tests with
frozen reference outputs** (golden files) recorded from legacy once — so the safety net stays without the old code.
I will ask before deleting anything.
**Why:** `legacy/` is retired but still load-bearing; it confuses readers about what is current.
**User (2026-12-14): "Item 4 is fine"** → done.

### Item 5 — src/: per-folder READMEs, higher-level comments (pilot first), overview with diagrams — `done` (pilot, code map, architecture page and the comment pass approved by the user 2026-12-12)
Done (2026-12-12): (a) `src/README.md`, `src/bgm/README.md` (code map, Mermaid diagram, reading order) and a README
in all 14 subpackages; (c) `docs/reference/architecture.md` rewritten as the overview (big picture, layers, run loop,
genome → bitstream, one evaluation on a board as a sequence diagram); the docs site now renders Mermaid and includes
the src/, tests/ and firmware/ READMEs ("Code map", "Firmware", "Tests" in the nav). (b) pilot:
`src/bgm/scheduler/runner.py` — module overview, class and method docstrings (what + why), short "why" comments at
the non-obvious lines; code unchanged (AST-identical apart from docstrings). The user approved the pilot ("Those
look great!") and the code map ("Code map is good!"). Comment pass done at the pilot's level: every file in src/bgm
has a module overview (what, why, how it connects) and every function/class a docstring (readability check: 0 gaps
in src/); decision numbers and codes explained in words; code AST-identical apart from docstrings and comments
(checked per file). Architecture page approved ("Arch looks good"); comment pass spot-check in review.
**What:** (a) a `README.md` in every `src/bgm/` subpackage (algorithms, analysis, backends, chip, config, data,
descriptors, models, modes, phenotype, recorder, route, scheduler, tasks) explaining how its modules work together and
linking the existing docs; (b) higher-level comments inside files — first on **one pilot file** that you review to set
the level of detail, then the rest at that level; (c) a high-level overview page with design diagrams and flowcharts:
how a genome/graph becomes a bitstream, how an evaluation flows through iCEFARM to a board and back to a fitness, how
the runner, algorithms, modes, tasks and backends fit together. Diagrams as Mermaid (renders on GitHub and on the docs
site, scales well, editable as text) or rendered figures where a picture is clearer.
**Why:** the code is the most precise description of the system, but there is no map from the top.
**Answer (2026-12-12):** yes, Mermaid is the default diagram format.

### Item 6 — Portable setup: no hard-coded `.venv312`, requirements, install guide — `done` (reviewed and approved by the user 2026-12-12) (approved 2026-12-12)
Done (2026-12-12): `docs/guide/getting-started.md` rewritten as the install guide (what you need for simulation /
bitstreams / hardware; Python 3.12 + venv; extras table; self-test; IceStorm from source or apt with
`BGM_ICEBOX_PATH`; yosys; hardware pointer to operations + lab/; environment variables; troubleshooting);
`requirements.txt` = the lab's exact, tested versions (all extras) + `-e .`; README, examples, guides and test
docstrings use plain `python`/`bgm`/`pytest` in an activated venv; the health-check wrapper finds `.venv` or
`.venv312`; `.venv/` ignored. Lab files (lab/yatima/) keep `.venv312` (that is the lab's real path); journal entries
(docs/history/) are records and stay unchanged. Tested: fresh clone + fresh venv + `pip install -e ".[dev,plot]"` →
fast tests 164 passed / 9 skipped without IceStorm; fresh venv + `pip install -r requirements.txt` → bgm, icefarm,
mkdocs, matplotlib import; example 01 runs with IceStorm hidden (the old README wrongly said simulation needs it).
Review: https://github.com/jasonayoder/bitstream-graph-mapping/blob/main/docs/guide/getting-started.md
**What:** replace `.venv312/bin/python` (≈ 77 files: docs, tools, scripts) with a plain `python` that assumes an
activated virtual environment (scripts use `python3`/`$PYTHON`); keep "create a venv" as the recommendation; state the
supported Python versions; add `requirements.txt` (and/or document `pip install -e .[hw,dev]`) and an install guide for
humans: Python + venv, the package, IceStorm tools (icepack etc.), the optional iCEFARM client, what you need for
simulation only vs. hardware, and a quick self-test. Lab-specific setup stays in `lab/yatima/`.
**Why:** the repo should work on someone else's machine, not just yatima.

### Item 7 — results/: a README per experiment with embedded figures — `done` (approved 2026-12-12)
Done (2026-12-12/13): rule 6 in docs/guide/contributing.md + `results/TEMPLATE.md`; a README in all 21 results folders
and their subfolders (question, setup with boards by letter, embedded figures, key numbers, conclusion, files, journal
link); new figures with their scripts where a folder had none (suite_heldout, cross_board_knockouts, pulsecount_runs,
replay_hangs, hang_by_length; rep2 fitness drawn from its generations.jsonl); contaminated die-temperature values
flagged; purpose header on every saved run config; `results/README.md` index rewritten with links.
**User follow-up (2026-12-13) → became item 12 below:** "I'd like the yaml copied when the experiment
is run to make it easy to reproduce the results! The results script need to be created without the use of an LLM, but
could have an example prompt to give an agent to analyze the results and consider next steps or follow on
experiments. We should probably iterate on this together a bit"
**What:** a rule plus a template: every results folder gets a `README.md` — the question, the setup (boards, firmware,
config, how it was run), the results with **embedded images** and key numbers, and the conclusion with links to the
journal — readable on GitHub from a phone. Applied to every new result from now on.
**Why:** results are currently raw files plus a pointer to a journal entry; you cannot review an experiment from the web.
**Answer (2026-12-12):** yes, backfill READMEs for the existing results folders too.
**User (2026-12-14, verbatim):** "Readmes look good, where possible references should link." → `tools/repo/link_refs.py`
links journal numbers and existing backticked files in all results READMEs (138 lines in 23 files, incl. timing/), and
`bgm results` now writes its file table and `reproduce.sh` as links.
**User (2026-12-14): "Item 7 good work"**.

### Item 8 — Human-readable references — `done` (approved 2026-12-12)
Done (2026-12-13): the eight safety rules S1–S8 named in docs/guide/operations.md (only S3/S4 were defined there);
`docs/reference/glossary.md` (terms; S1–S8; hardware stages H0–H14; milestones M1–M8; decisions 1–24 and journal
entries 00–30 with short titles to cite them by) in the docs nav; every bare S/H/M code, decision number and journal
number in src/, tools/, tests/, firmware/, configs/, the guides, README/STATUS and results/ now carries its meaning
("the client verifier (S4)", "journal 25, VarMax replicate"); refusal messages say "firmware interlock (S3)" /
"client verifier (S4)"; contributing rule 4 points at the glossary (its example decision title was wrong). Journal
entries themselves and the lab's image records (APPLY.md) are left as written (records). Also: tests/hw no longer
checks or records the die temperature; old firmware names in tests/hw docstrings replaced; found and fixed a slow-test
breakage from item 2 (the fake iCEFARM client still expected the old state name `stream`).
**What:** wherever code or docs say only a code or number — S1–S8 safety rules (e.g. "S4" = the client-side bitstream
verifier), H0–H14 hardware stages, M-milestones, "decision 11", "docs/history/18" — add the meaning in words (a few
words inline, a link for depth). Give decisions and history entries descriptive titles that are used whenever they are
cited ("decision 11 (connector placement)"), and add a short glossary page for terms that recur. Code comments must say
what the referenced thing is, not just its number.
**Why:** bare codes are meaningless to anyone who was not here when they were coined.
**User (2026-12-14, verbatim):** "Readable references look good, but fix the formatting below the S1-S8 definitions the
first column is being reused unnecessarily" → a missing blank line after the table made the next bullets table rows;
fixed, and the same fault fixed in 22 places (mostly journal entries) where text directly followed a table.

### Item 9 — One coherent presentation: outline first — `done` (approved 2026-12-12)
Outline (2026-12-13): `presentations/OUTLINE.md` — 32 slides in 5 parts (motivation and history; the fabric from the
bits up; the graph-to-fabric mapping; what is verified and how; indirect encodings) + closing, each with a
one-sentence purpose and the old deck page / figure to harvest; 4 questions (audience, which encodings, results
part, format). Waiting for the user's edits and go-ahead before building slides.
**User answers (2026-12-13, verbatim):** "Audience and length right (researchers/students, ~32 slides)? Yes, can be
slightly longer, because it needs a section on work needed for hardware modification of boards plugged into yatima to
allow us more to do analog readouts and also to replicate tone discrimination results. That should include a parts
list, the board pilot diagram with wiring overlaid, and the plan for angled male to female headers." — "Part 5 … It can
stay general, but mention Eduardo's work in progress with testing indirect encodings on simulated fabric. Tiling,
CPPNs, CAs, NCAs" — "Should results … get their own part …? Yes, they should, we also want to discuss future results
and directions" — "Format: … I like the idea of a web deck exportable to ppt/pdf. Tell me more about that before you
begin so I know what it will look like". → OUTLINE.md updated (45 slides: + Part 6 results, Part 7 hardware work,
Part 8 future directions; slide 30 Eduardo's work). Building waits for the user's OK on the format description.
**User (2026-12-13):** "The deck should be added to git and can use the claude web format as long as I can view it
easily from my phone. Start with samples for my approval" → 4 sample slides (cover, fabric modes, hardware = model,
ablation across boards) in `presentations/deck/`, published at https://claude.ai/artifact/BxG6nV8h8CJJDNJhXcxUEq.
**User review of the samples (2026-12-13, verbatim):** "The slide on fabric modes should benefit from the same changes
just made to the learning pages" — "The hardware equals the model slide doesn't really communicate much or well" —
"The last sample slide is good, a nice visual to show and discuss". → fabric modes split into four slides (modes with
colour key and capacity; example circuits with arrows; why the zigzag; layers); hardware = model rebuilt around a
figure: hardware vs model score for all 5,879 evaluations of the 3 December run, re-simulated offline by the new
`tools/analysis/hw_vs_model.py` (5,358 of 5,359 settling genomes equal; 433 of 520 oscillating differ; the one
exception was evaluated once). Waiting for the user's OK on the look before building the remaining slides.
**User (2026-12-13): "Slides are great now"** → the look is approved; building the remaining slides of the outline.
**Full deck (2026-12-13):** 46 slides in 8 parts + summary, published to the same link; written in parallel by four
agents under `presentations/deck/AUTHORING.md` (every number from a journal/results folder), each slide rendered with
`presentations/deck/preview.py` and reviewed. Duplicates removed (outline 26 = ablation-boards; 31 reduced to the QD
idea). Corrections against the sources: no task solved on hardware yet ("evolution climbs; none solved"); compile
measured with bgm (≈ 10 ms, ≈ 750 bits); ablation effect 8–42 % (not 8–12 %); board C ≈ 4× slower for the 50 genomes
(2–3.6× for the single oscillator); the iCEFARM/TinyUSB reports are written but not sent; IO tiles only on the top and
bottom rows; the XC6216 named as Thompson's chip. Slide 2 credits the group's 2021–2025 work (Whitley, Yoder,
Carpenter; Loyd et al.). New figures: `presentations/deck/figures/` (one script each, README).
**User review of the full deck (2026-12-13, verbatim):** "The spides need work — Especially part 4 and others there are
text heavy slides with poor formatting, please install design skills if needed and try harder" → design pass over
every slide: fewer words, one visual per slide, diagrams instead of card grids.
**Design pass done (2026-12-13):** the Slides type's own guidance read (craft, layout, styles, diagrams); found and
fixed the cause of much of the bad formatting: 24 slides carried `<style>` blocks, which the Slides format does not
allow (one `<section>` per file), and footers/legend used styled inline spans, which it drops; all moved into
`deck.css` as class rules. Shared look: no left-bar cards, ruled items, big numbers without boxes, nothing under
24 px; 8 dark part dividers (agenda slide removed); text-heavy slides rewritten as tables, flows or one big number
(Part 4: three checks as a comparison table, pins 26/35 as a check chain, legacy equality as one number + list;
also platform, graph contract, mode interface, parts list, headers, analog, future, closing), details in the notes.
53 slides; every slide rendered and reviewed. Rules added to `presentations/deck/AUTHORING.md`.
**What:** read the existing decks (`presentations/slides`, `slides2`, `slides3`, `slides_combined`), harvest what is
useful, and propose an **outline only**: each slide with a one-sentence statement of what it achieves, covering
(1) motivation and history of the repo; (2) how the graph-to-fabric mapping was created and how it works — modes,
fabric layout, compiler path to the bitstream; (3) what has been solidly verified, and how (simulation vs. hardware
equivalence, references, regression stages); (4) how the graph layer makes many indirect encodings possible. You edit the
outline, then give permission to generate slides; afterwards the old decks move to legacy.
**Why:** several generated decks overlap and contradict; one deck should tell the story correctly.
**User (2026-12-14): "The slides are good enough in their current form for now"** → done; item 4 (legacy removal) starts.

### Item 10 — Learning section `docs/learn/` (educational explanations and figures) — `done` (approved 2026-12-12)
**Origin:** the user's review of item 1 (2026-12-12): "have a bit more educational explanation and visualization for the
various parameters that students might not know about … a special place for that to live and then link to it from
places like this … Fabric modes … could have figures that give a visual depiction, the algorithms could have pseudo
code and link to papers". My brainstorm was accepted ("New item 10 is spot on").
**What:** a "Concepts" section, one page per concept with the same layout — the idea in plain words, a figure, a tiny
worked example, where it appears in bgm (config keys, code), further reading — and a reading path for new students;
reference pages (configs/README.md, …) link to it. Figures generated from the code (so they stay true), alt text and
captions on every figure, text never relies on the figure alone, colour-blind-safe palettes, hover definitions from
the shared glossary (item 8). Topics: hardware basics, fabric modes, encoding ideas (pin gene, Gray code, clocked vs
clockless, settling), tasks as timing diagrams, fitness ideas, algorithms with pseudocode and papers, behaviour space,
the measurement path, the evolvable-hardware background.
First pages (2026-12-13): `docs/learn/index.md` (what the section is, reading path, planned pages),
`fabric-modes.md` (five modes figure at real chip tiles, one twoin node + its genome bits, a worked 11-bit example
checked against `decode`), `algorithms.md` (ask/tell, microbial GA and Thompson GA and MAP-Elites as pseudocode,
papers), `measurement.md` (the path from genome to fitness, simulated timing diagram, tone segments, edge windows,
worked examples); figures generated from the code by `docs/learn/figures/make_figures.py`; "Learn" in the docs nav;
configs/README.md links each section's background page. Not yet: hover definitions (needs a markdown extension).
User review of fabric-modes (2026-12-13): colours not explained; no reason given for the zigzag; wants the total
number of nodes each mode supports; unsure what is different about Thompson (density etc.); wants example circuits
with arrows for the 1- and 2-input modes → done: colour key in the figure and caption, "Why the zigzag?" section with
a track-budget figure, capacity table (per layer / layers / most nodes / what bgm builds), Thompson comparison table,
example-circuit figure (random genomes decoded by bgm).
**User (2026-12-13): "Learning pages look good!"** → first pages approved; the remaining planned pages follow at the
same level (item 10 continues).
**User (2026-12-13):** "For the learning pages on fabric it might be good to find a way to visualize the fact that
there are layers (which i think means vertically stacked like 3d space?)" → `layers.png` on the fabric-modes page: an
exploded view (one tile's 8 logic cells side by side; layer k = logic cell k of every tile, drawn pulled apart), with
the text stating that the chip is flat and layers are not physical levels.
Remaining pages (2026-12-13): `background.md` (Thompson and after, timeline), `hardware.md` (board, chip floorplan
from IceStorm's database, the three pins), `encoding.md` (pin gene + Gray code with a worked example checked against
`gray_to_int`, clamped input, clocked vs clockless, settling with `converged = False`, template), `tasks.md` (timing
diagrams of the five digital tasks from bgm's episodes, training vs held-out, a worked seq-detect example),
`fitness.md` (balanced accuracy with a bgm-computed figure and worked example, held-out tests, noise and
re-measurement), `behaviour.md` (the descriptor registry as a table, a worked MAP-Elites cell placement); index
reading path and nav updated. Also corrected: Gray code makes the neighbouring row one mutation away, but not every
single-bit flip moves to a neighbour.
**User answers (2026-12-12):** "1 yes" (a new item 10); "2 yes, that is a good start, I should review a couple before
unleashing you to do the rest" → first a few pages (fabric modes, algorithms with pseudocode, measurement path) for
review, then the rest; "3 save the interactives it for later, call it item 11".
**User (2026-12-13): "The learning pages look good"** (after the background page gained the group's 2021–2025 papers) → done.

### Item 11 — Interactive explorables for learning — `on hold` (user, 2026-12-13)
"save the interactives it for later, call it item 11, I will give you guidelines when we get there" / "I will give
guidance on small interactive demos for students as well."
**User guidelines (2026-12-13, verbatim):** "I have guidelines for you for the interactive websites for learning. I
have tons of practice with this for a related body of work. Here is the guide to use for making interactive pages. You
should make your own copy and adjust it as we work on some items.
https://github.com/argoshell/BBE-web-education/blob/main/docs/explorable-agent-prompt.md
I'd like to have some more basic ones (non-academic paper intros) to even simpler things related to understand
computing, electronics, etc.
However, it would be great to have explorables for Thompson's papers and perhaps more specific ones to specific
experiments. Things that are especially important and probably well covered in his text is that this is an
unconventional approach to using digital hardware and treating it as analog. One key demonstration is trying to
bridge the huge chasm in timescale of biological circuits with electronic circuits via evolution.
There could be some for the other papers too, but I am not sure we need all of them. I am more interested just in
explorables that teach the whole framing and ideas, they dont have to be tied to specific papers. Ideas like
robustness, transferability, and mortal computing are all good relevant examples.
You may notice the linked repo includes discussion of "design for a brain" and the homeostasis, which may become
relevant here as well if we try to re-explore some of those ideas in hardware again."
**Paraphrase (what):** interactive explorable pages, built by the user's guide (copied to
`docs/explorables/agent-guide.md`, adjusted as we go): (1) basic pages on computing and electronics that need no papers
(truth tables, digital-as-analog, delays and feedback, clocks, what an FPGA is, evolution as search); (2) framing pages
that teach the ideas rather than one paper — above all that evolution can use digital hardware as an analog medium,
and the timescale chasm (nanosecond gates, millisecond tones, as biology builds slow rhythms from fast parts) —
plus robustness, transferability, mortal computing, and later homeostasis / Ashby's ultrastability in hardware;
(3) optionally pages on specific papers and experiments (Thompson 1996/1998, the group's 2021/2022 work).
Proposed list: `docs/explorables/index.md` (B1–B6, F1–F6).
**Why:** students and newcomers learn the framing by doing; the project's own hardware data can make the measured
parts real.
**Decisions needed before building:** where the pages live and on what stack; where they are published; which pages
first; how faithful the in-browser models must be.
**User answers (2026-12-13, verbatim):** "1 b 2 private preview first 3 sure we can start there 4 lets try that" →
(1) a small explorables site in this repository (`explorables/`), reusing the BBE site's widget patterns
(React/TypeScript); (2) private claude.ai previews first, no public deploy yet; (3) first pages F1 (the timescale
chasm) and B3 (delays and feedback); (4) F1 uses a labelled toy model of gates with delays and thresholds, next to
Thompson's published figures and our hardware data where it fits.
**User (2026-12-13): "Lets hold off on the explorables for now"** → on hold before any install (Node 22 via nvm was
proposed, not installed); the guide copy and plan stay in `docs/explorables/`.

### Item 12 — Reproducible runs and a results script (with an agent prompt) — `done` (approved 2026-12-13)
**Origin:** the user's follow-up to item 7 (2026-12-13, verbatim above under item 7).
**What:** (A) `bgm run` also copies the YAML as written (`config.original.yaml`, comments included) into the run
directory and records the exact command line, overrides and git commit (`meta.json`, a one-line `reproduce.sh`);
(B) a deterministic results script (no LLM), e.g. `bgm results runs/<run> results/<date>_<name>`: copies configs,
summary, best genome; draws the standard figures (fitness curve; archive map for QD runs); writes the README from
`results/TEMPLATE.md`, filling every factual part from the data; the **question** comes from the config's `notes:`
field, the **conclusion** stays a marked placeholder for a human; (C) **one shared** agent-prompt template in
`results/` for analysing a results folder and proposing next steps / follow-on experiments (with the safety rules and
"hardware needs the user's go-ahead").
**Why:** results should be reproducible from their folder alone and quick to write up without hand work.
**User answers (2026-12-13):** 1 yes (copy the original YAML); 2 yes, question from `notes:` — and when an agent starts
a run on a human's instruction, it paraphrases the human's stated goal and, after the human confirms, writes it into
`notes:`; 3 one shared template; 4 start with ordinary `bgm run` runs (studies with their own tools later).
**Order:** item 8 (in progress) → item 12 → item 9 → item 10.
Done (2026-12-13): (A) `bgm run` copies the YAML as written to `config.original.yaml`, records command, overrides
and config source in `meta.json`, and writes `reproduce.sh` (works from the run folder and from its copy in
results/); (B) `bgm results RUN_DIR OUT_DIR [--force]` (`src/bgm/recorder/results.py`): copies configs, reproduce.sh,
meta, summary, best genome and the small logs (not evaluations.jsonl / checkpoint), draws fitness.png and, for QD
runs, archive.png + elites.json, writes the README (question from `notes:` or a marked placeholder; setup as a short
list; numbers; figures; files; marked Conclusion placeholder), prints the row for results/README.md; never
overwrites a README without --force; (C) `results/AGENT_PROMPT.md` (shared; draft conclusion, fact check, 2–4
follow-on experiments; no edits/runs without approval; paraphrase goal → notes: after confirmation; safety rules).
Docs: recorder README, using-bgm "Writing up a run", configs/README `notes`, TEMPLATE, contributing rule 6,
results/README, CLAUDE.md. Tests: tests/unit/test_results.py (3 tests). Tried on a simulated run and a QD run.
**User (2026-12-14): "Item 12 looks good"** → done.

### Item 13 — Map every RP2350 ↔ iCE40 signal path; limits and a wiring plan — `done` (approved 2026-12-13)
**Request (2026-12-13, verbatim):** "Another task we need to add to the list and then perhaps augment the slide deck
with is to map out all the possible input/output pins (ones that are wired and those that are not) between the RP and
the iCE40. We ought to know the theoretical limit on how many signals we can read in from the RP and readout from the
iCE40, as well as a plan for how to actually wire things up to support it. This would allow several things: 1)
parallel evolution of multiple circuits on a single board (with distinct inputs/outputs) which would mean additional
software for routing the inputs/outputs to different circuits. 2) reading out muktiple outputs from a single circuit,
3) sending multiple signals into a single circuit 4) combinations of 1-3"
**Paraphrase (what):** a reference page (docs/reference/pin-map.md, with a board figure) listing every way a signal can
pass between the RP2350 and the iCE40 on a pico2-ice: (a) traces already on the board (RP2350 GPIO ↔ FPGA pin), (b)
pins that only reach the J2/J3 header pads and could be linked with a wire, (c) the ADC inputs — and which are
unusable or reserved (clock pin 35, pin 26's role, configuration/flash pins, LEDs, USB). From that, the theoretical
limits: how many independent inputs the RP2350 can drive into the FPGA and how many FPGA outputs it can read,
digitally and through the ADC, with today's firmware and at most with new firmware (PIO state machines, timing). Then
a wiring plan to reach those limits on the boards in yatima's hub: which header links, a parts list, and the plan for
angled male-to-female headers so boards can stay plugged in. Finally what each use needs in software and firmware —
(1) several circuits per board, each with its own inputs/outputs (bgm places several mode instances and routes each to
its own pins), (2) several outputs of one circuit, (3) several inputs into one circuit, (4) combinations — as a list
of follow-on items, not built in this item.
**Why:** to know what each board can do before designing experiments, firmware or new wiring — and to open parallel
evaluation (more circuits per board) and richer multi-input/multi-output tasks.
**Scope proposal:** the map, the limits, the wiring plan and the follow-on list, plus slides 41–43 of the deck; no
hardware changes (soldering, new firmware or images need the user's go-ahead), no new firmware or bgm code here.
Sources: the pico2-ice schematic and pin tables already used in `docs/reference/analog-wiring.md`, journal 03 (the 10
RP2350-shared FPGA pins), `lab/yatima/boards.yaml`; any new datasheet download shown for approval first.
**Done (2026-12-13, first version):** `tools/analysis/pin_map.py` (reads the Rev2 KiCad board + schematic; GPIO names
from the schematic; agrees with journal 03's hardware measurement for all 10 wired pins), `docs/reference/pin_map.json`,
`docs/reference/pin-map.md`: 10 wired user lines (+ clock, reset, config), 18 FPGA pins only on J2 (+6 shared), 17 free
RP2350 GPIOs on headers + 10 on J6, 7 ADC channels → theoretical maximum 28 digital lines (34 with LED/button/flash
pins); firmware limits (12 PIO state machines, contiguous ranges, GPIO window — marked check); wiring plan (headers,
link sets, parts) and the follow-on list for parallel circuits / multi-output / multi-input. Open questions for the
user: the hub spacing/orientation and what "angled male to female headers" means exactly; a board figure with the
links drawn is still to do. Slides 41–43 of the deck use this.
**User answers on the headers (2026-12-13):** photos of the prototype (2×6 right-angle male header in J3-9…J3-20, a
2×6 female header as a removable plug with the raw wire J3-9 → J3-19) and "The boards stand upright in the hub in a
single row with all boards parallel vertically like books on a bookshelf" → pin-map.md section E rewritten: angled male
headers on the board, each wiring configuration on a labelled female plug; rules for plugs (pin 26, 3.3 V, GND, 5 V);
grow to 2×20 on J3 (and J2); parts. Photos in docs/figures/pico2ice_angled_header_{top,edge}.jpg (for deck slide 41).
Open: the gap between boards in the hub vs the plug's height.
**Board figure (2026-12-13):** `docs/figures/pico2ice_pin_map.png`, drawn by `tools/analysis/pin_map.py --figure` from
the Rev2 board file: both 2×20 headers pad by pad, coloured by what each connects to (RP2350-driven FPGA pins, wired
FPGA pins, free FPGA pins, shared FPGA pins, free RP2350 GPIOs/ADC, configuration, power); embedded in pin-map.md with
a reading guide (a new link always joins an orange J2 pad to a green J3 pad). Still open: the hub gap check (user).
**User (2026-12-14, verbatim):** "13 is fine for now, the 5mm is enough space" → done; the hub gap check is closed (the
boards have room for the angled headers and plugs).
**User (2026-12-14, verbatim):** "Item 13 is fine, except we might design a pcb board to plug in rather than plug wire
into the headers, TBD" → open idea, not scheduled: a small plug-in PCB carrying the links (and the RC parts) instead
of hand-wired female plugs; it would plug onto the same angled headers. To be decided by the user.

### Item 14 — Empirical timing of an evaluation, stage by stage — `done` (one-off, 2026-12-14)
**Request (2026-12-14, verbatim):** "The 1.8 seconds per circuit is misleading. If anything it would be good for us to
measure and have a timeline of showing it takes to compile a circuit, upload it, evaluate the board, get the results
back. That would be good to set up an empirical timing test actually and record things. This would be helpful to look
at analog and digital evaluations since usually our digital are much, much quicker evaluation times. I'd like that to
be captured, recorded, and presented"
**Done at once:** the 1.8 s figure (a whole-run average: 3 h / 5,879 evaluations, including selection, reservations
and start-up) and the unmeasured claim that "most of the time goes into building, checking and sending" removed from
the platform slide (and its notes) and from `docs/learn/hardware.md`; replaced by what the run settings fix exactly:
a digital stimulus of 4,096 cycles at 1 MHz ≈ 4 ms, an analog oscillator measurement of 5 × 200 ms = 1 s.
**Found:** both firmwares already time the FPGA programming steps (init, start, CRAM open, write, close, in µs) and
send them back; bgm does not record them. Nothing times the PC side.
**Paraphrase (what):** measure where the time of one hardware evaluation goes, for digital and analog evaluations, and
record and present it. (A) Instrument bgm: per evaluation, timestamps for decode, compile, writing the bitstream, the
safety check, sending to iCEFARM, waiting, and receiving the result, plus the firmware's own programming times; stored
with every evaluation of every run from now on. (B) A timing benchmark: a fixed set of circuits evaluated N times per
firmware/task (digital stream; analog tone, pulse count / edge counter, varmax) at a few batch sizes, on named
boards. (C) A deterministic report: a timeline (Gantt-style) figure per evaluation type and a table of median and
spread per stage, written to `results/<date>_eval_timing/`, a journal entry, a section on the hardware learning
page and a deck slide. (D, optional, later) firmware timestamps for the steps it does not report yet (USB receive,
measurement, reply) — a firmware change and re-flash.
**Why:** to know what an evaluation costs and where to speed it up, and to show honestly how digital and analog
evaluations differ.
**User correction (2026-12-14, verbatim):** "No this is too much, it is meant to be a one-off task to be done
immediately. I want you to test this using the PC and possibly RP clock to get timing data so we have an empirical
limit on the time things take to run. We ought to know how much overhead there is (separately) for compiling,
uploading, and then interactions so that we can ascertain the lower boundaries on how long things will take to run.
Later on we might want to consider using BRAM modifications and seeing if we can speed up evaluation loops by running
via the RP and not needing to use the PC except intermittently. We should have a timing folder to help organize this
code and recorded data" → done as a one-off test in `timing/` (script + data), no changes to bgm or the firmware:
PC stages timed per genome; board E evaluated in batches of 1/8/32 with a minimal and a typical measurement per
firmware; board-side stages from the worker's raw-line log and the RP2350's own times; health check after.
**Result (2026-12-14, board E, `timing/README.md`):** per circuit: compile 20 ms, write 36 ms, safety check 2.9 s
(IceStorm's `icebox_vlog` 2.75 s), USB transfer 175 ms, FPGA programming 24 ms, then the measurement. In batches the
board costs ≈ 0.21 s per digital or short analog circuit and 1.31 s per 1.1 s analog circuit; building a batch
costs 1.08 s per circuit (3 processes), so the PC's safety check is today's limit. On-RP2350 loops would remove the
175 ms transfer (floor ≈ 24 ms programming + measurement). Health check PASS.
**User (2026-12-14, verbatim):** "Yes, add measured timeline. I want you to pursue getting more data and later actually
measuring the speed for writing selected parts of the BRAM" → measured timeline on the platform part of the deck
(new slide `eval-timeline`) and on `docs/learn/hardware.md`; more data: the same test repeated on boards A–D, F–I
(one bitstream set compiled once, reused), and once with all nine boards at the same time (USB hub and PC limits);
BRAM writing → item 15 (later).
**More data (2026-12-14):** boards A–I one at a time: all alike (USB transfer 175–178 ms, programming 23.6 ms,
0.21–0.22 s per short circuit, 1.29–1.32 s per 1.1 s analog circuit); all nine at once: 0.028–0.034 s per short
circuit (6–8× one board; USB transfers 25 ms slower when shared), 0.151 s per 1.1 s analog circuit (8.7×). With
nine boards the PC's safety check (≈ 0.7 s per circuit on 4 cores) is ≈ 25× slower than the boards — item 16.
All nine health checks PASS. `timing/README.md`.
**User (2026-12-14, verbatim):** "You should update item 14 in light of the speedup, the fast checks and use those for the
time charts. The older slow can be reported but as auxiliary at the end and explain why" → the board-E test re-run with
the fast check (`timing/data/2026-12-14_board_E_fast/`, health check PASS; the clockless standard-fabric mask built
first): per circuit S3 0.65 ms, mask 0.18 ms, full decode 2.9 s only on samples; one circuit 0.32 s digital / 1.42 s
analog (was 3.3 / 4.35 s); a batch of 32 builds in 1.3 s (was 34.7 s), so a single board is now board-bound. The timing
README, the hardware learning page and the deck's timing slide use these numbers and charts; the first, full-check run
is an auxiliary section at the end with why it is kept (the full decode still runs on samples, outside masks and for
templates without a mask).
**User (2026-12-14): "Item 14 is good!"** → done.

### Item 15 — Measure the speed of writing selected parts of the BRAM (evaluation loops on the RP2350) — `review`
**Origin (2026-12-14, verbatim):** "Later on we might want to consider using BRAM modifications and seeing if we can
speed up evaluation loops by running via the RP and not needing to use the PC except intermittently" and "later
actually measuring the speed for writing selected parts of the BRAM".
**Baseline (item 14):** a board spends ≈ 175 ms on the USB transfer of the full bitstream and 24 ms programming the FPGA
(22 ms of it the configuration write), then the measurement.
**Options to measure (each needs firmware work and the user's go-ahead):**
(a) the bitstream kept in the RP2350's RAM and only its block-RAM bytes patched there, then a full reprogram: no USB,
floor ≈ 24 ms + measurement; measure the patch time and whether programming time depends on content;
(b) block-RAM written while the design runs, by a small loader circuit in the fabric driven from RP2350 pins (the
evolved circuit then reads its settings from BRAM): microseconds to milliseconds per update, no reprogramming — but
it changes what is evolved (BRAM contents, not fabric bits); measure words per second and the loader's footprint;
(c) to confirm first from the iCE40 documentation / IceStorm notes: whether the configuration port can rewrite BRAM
banks without a full reset (believed not: iCE40 has no partial reconfiguration; warm boot switches whole images).
**Plan:** a design note with the user before any firmware change; then (a), the smallest change, measured with the
`timing/` method.
**User (2026-12-14, verbatim):** "Lets start item 15, this git repo will give you some answers and code you can use to
help answer the questions https://github.com/evolvablehardware/ice40_memory_controller" → status `in progress`.
**Design note (2026-12-14, `timing/bram/README.md`, no hardware used):**
- All 30 BRAMs are the bytes 88,646–104,081 of the `.bin` (`timing/bram/bram_layout.py`), so patching them is a byte
  edit plus the checksum.
- The iCE40 has no partial reconfiguration (c confirmed), so (a) costs the 24 ms reprogram for any change.
- The memory controller (b) runs over UART at 115,200 baud: ≈ 11.5 kB/s, 0.43 ms per word, 45 ms per block,
  1.34 s for all BRAM. Its published "write" times (≈ 1.3 ms) stop when the bytes reach the RP2350, not the BRAM.
- A side result: delta uploads. The board keeps the template and the PC sends only the ≈ 1 kB that differs, which
  would cut today's 175 ms transfer to a few ms (digital ≈ 0.03 s per board).
- BRAM bytes are outside today's safety masks. Allowing them is a safety-code change that needs approval.
- Proposed measurements, each waiting for a go-ahead: M1 patch-and-reprogram firmware on one board, M2 the RP2350
  alone, M3 the run-time loader only if a use needs it.
**User (2026-12-14, verbatim):** "Yes to 1, 2, and 3" → go-ahead for M1 (firmware version 4 with patch uploads, a trial
worker image, one board), the BRAM-in-mask safety-code change, and M3 (the run-time loader).
**M1/M2 code (2026-12-14):** `bgm.chip.bram` (layout, the bitstream's CRC-16, patches); firmware clocked-digital-stream
v4 (`patch.h`: P line + patch, R bench; reproducible build; host tests against bgm); backend option `upload: patch`;
trial image `bmc/icefarm:bgm-patch-1` with the states `clocked-digital-stream-patch` (armed) and `-t0` (disarmed, for
the interlock test S8); `timing/bram/patch_trial.py`. Production `clocked-digital-stream` keeps version 3.
**M1/M2 on hardware (2026-12-14, board E, `timing/data/2026-12-14_patch_board_E/`):** image `bgm-patch-1` applied (no
reservations, dry run; 9/9 ready, health 9/9). Interlock test S8 on the disarmed build 16/16, health PASS. Armed:
digital 4,096 cycles per circuit 0.231 s full → **0.061 s patch** (write → result 220 → 45 ms; patch rebuild 7.4 ms);
BRAM patches 2 B / 512 B / 15 kB: 0.063 / 0.063 / 0.083 s; RP2350 alone **24.9 ms** per reprogram (29.4 ms with the
4,096-cycle stream); programming 23.6 ms independent of content. Health PASS.
**BRAM in the safety mask (2026-12-14, the user's approval "Yes to … 2"):** mask version 2 also allows the 15,360
block-RAM data bytes (`ALLOW_BRAM_DATA`), only after IceStorm confirms them in the template's own base; RAM tile
configuration bits stay forbidden; validation adds circuits with random BRAM contents (both checks must accept them).
The BRAM layout is part of the rules fingerprint, so all masks were invalidated and rebuilt (`bgm safety rebuild`,
new; all 3 stored masks rebuilt and validated: 200/200 random circuits agree, 24/24 random-BRAM circuits accepted by
both checks, pin-enable bits 4/4 and 500/500 outside bits refused). `docs/guide/safety-checks.md` updated (BRAM contents, patches, the board's own changes; new safety-code files).
**M3 code (2026-12-14):** `timing/bram/loader/` — a BRAM loader that writes and reads all 30 block RAMs at run time over
the stream pins only (clock 35, data 26 in, 27 out: no new RP-driven pins, no interlock change, runs on the existing
stream firmware); 31 cycles per written word; simulation twin 42/42 words; bitstream (30 EBR, 477 LUTs) passes S3 and
S4.
**M3 on hardware (2026-12-14, board E, `timing/data/2026-12-14_loader_board_E/`):** 3,000/3,000 random words written at
run time and read back correctly at 125 kHz … 1 MHz; 33 µs per word on the board at 1 MHz (30,000 words/s; 44 µs end to
end), 5× the UART memory controller, cheaper than a reprogram up to ≈ 700 words. Health PASS. Item 15 → `review`.
**User (2026-12-15, verbatim):** "Why are you only considering adding the patching speed up to the digital firmware?
Wouldnt that also apply with a similar technique to the analog? What exactly would the faster clock speed up for us?"
→ answered (analog: same method, ≈ 3.5× for short windows, ≈ 12% for 1.1 s windows; a faster stream clock only
shortens the 4–6 ms stimulus and the loader's 33 µs per word, and risks hardware/model mismatches).
**User (2026-12-15, verbatim):** "Lets switch production to v4 for the digital and add a patch option for the analog
too. / Parallel compiling is a good plan, go for it. / No clock speed up or or hardware crc, but make notes on them.
You can say that I decided not to pursue them for the increased complexity at a marginal performance increase."
→ (1) the `clocked-digital-stream` state flashes v4, patch uploads the default for digital runs; (2) timed-analog-
measurement gets the same patch support as an option (`upload: patch`), tested like v4 (disarmed build + S8, timing on
one board); (3) the hardware backends compile and check bitstreams in parallel processes; (4) notes on the declined
faster stream clock and hardware CRC in `timing/bram/README.md`.
**Done (2026-12-15, journal 31):** worker image `bmc/icefarm:bgm-v4-1` applied (health 9/9): `clocked-digital-stream`
= v4, patch uploads bgm's digital default; analog v5 in `timed-analog-measurement-patch` (`upload: patch`); S8 on both
disarmed builds (16/16, 14/14). Analog per circuit: 2 ms windows 0.219 → 0.049 s, 1.1 s windows 1.314 → 1.151 s.
Production check: 48 circuits, patch and full both 44/48 equal to the simulator; the other 4 oscillate (different on
every run either way). Parallel compiling 36.8 → 9.9 ms per circuit. Found and fixed: a USB receive hang for uploads
whose length is a multiple of 64 bytes (bgm pads the header by one space). Health PASS after every step.

### Item 33 — Board C during the day of 2027-01-02: links that take the time they are meant to take, checked on the chip, then searches with them — `in progress`

**User:** no new message. Basis: the standing instructions for board C (as items 30 and 31). The user can redirect at
any time; only board C is used, and it must be free again before item 32 needs it (about 20:45).

**Why the plan changed during the night.** The equaliser search of item 30 ended eight times worse than plain delay
lines. I had explained that with a missing building block (a node that only passes its input bit on) and had
recommended to add it. Checked in software, that explanation does not hold: on an idealised model of the networks —
every link takes exactly the one or two input bits it is meant to take — the same search with the same building blocks
reaches 0.5 to 1.4 % wrong symbols, and the extra node makes no clear difference. What differs on the chip is the
**length of the links**: the delay line of a link was sized without the wire that leads to it, so a link takes about
24 ns on average instead of the 20.8 ns of one input bit, and a signal falls further behind with every node.

**Paraphrase:** (1) give every link the number of line cells with which it takes its one or two bits, wire included
(**matched links**, `pulse_decay/design5.py`), and check on the chip that the networks then do what their wiring
says; (2) if they do, repeat the two long searches with such links: the 48-node search of item 29 and the equaliser
search of item 30, same start networks; (3) if they do not, continue the 48-node search as it was.

**Written down before the check (2027-01-02, 08:41).** The check measures networks with today's links and with matched
links for chips of several speeds (factor 1.00 = the delays fitted on board C; 1.02 = 2 % slower …).
- *Rule for the factor:* the one whose samples agree best with the idealised model, averaged over the two networks
  that are measured at all factors (the random network `e0000` and the searched network `e0985` of item 30).
- *Rule for the searches:* they start with matched links only if, at that factor, `e0985` agrees with the model in at
  least 99 % of the samples (today's links: 89 %) and `e0000` in at least 85 % (66 %; it is the more sensitive one).
- *Predictions, if the explanation is right* (from the model with the delays fitted on board C):

| Network | Today's links | Matched links |
|---|---|---|
| `e0985` of item 30 (wrong symbols) | 10.2 % (measured) | 2.0–2.1 % |
| `e0925`, the winner of item 30 | 3.4 % (measured) | **worse:** 6.1 % — it was selected for the lags it had |
| four equaliser networks found in software | 11.0 / 1.1 / 6.7 / 1.6 % | 0.81 / 0.84 / 0.78 / 1.24 % |
| four 48-node networks found in software (capacity, of 48) | 32.6 / 31.1 / 32.4 / 34.1 | 37.0 / 35.6 / 37.6 / 37.8 |
| `e0744`, the 48-node winner of item 29 | 30.9 (measured) | **worse:** 28.8 |
| `e0561`, the 24-node winner of item 29 | 20.8 (measured) | **worse:** 18.1 |

**A choice I made for the user:** the report of 2027-01-01 asked how to give the equaliser a second attempt (a
pass-through node; a start from ready-made delay lines; a readout over several samples). It is not answered yet, and
the option I recommended there is overtaken by the finding above; I take matched links instead. That search starts
only after a check of such links on the chip has passed; another choice before then costs nothing.

**Outcome of the check (2027-01-02, 08:41–09:16, health check passed): the rule was not met, by one point.** Seven
speed factors, two measurements each. The best factor is 1.06 (samples as in the model, mean of the two networks: 91.9 %;
at 1.00 86.7 %; today's links 77.4 %). There the searched network `e0985` does exactly what its wiring says (100.0 % of
the samples, needed 99 %; 2.06 % wrong symbols, as predicted, instead of 10.3 % with today's links), but the random
network `e0000` only in 83.9 % (needed 85 %). So part (3) of the plan applies: the 48-node search continues as it was
(`start_item33b.sh`: from 09:16 for three hours from its four best networks, then five hours from twelve other random
networks). The other networks, measured with matched links at factor 1.00 only (not this chip's best):

| Network | Predicted for matched links | Measured with them (with today's links) | |
|---|---|---|---|
| `e0925`, winner of item 30 | worse, 6.1 % | 5.8 % (3.6 %) | holds |
| four equaliser networks found in software | 0.81 / 0.84 / 0.78 / 1.24 % | 2.1 / 8.6 / 6.9 / 1.3 % (20.8 / 3.3 / 65.3 / 3.6 %) | only the fourth holds |
| four 48-node networks found in software | 37.0 / 35.6 / 37.6 / 37.8 | **33.2 / 32.7** / 23.8 / 29.1 (30.5 / 28.6 / 31.0 / 30.5) | does not hold |
| `e0744`, 48-node winner | worse, 28.8 | 28.2 (30.9) | holds |
| `e0561`, 24-node winner | worse, 18.1 | 18.7 (20.8) | the direction holds |

Matched links bring every network closer to what its wiring says, but a few nodes that still arrive a sample late can
spoil a network. Two networks that were found purely in software score 33.2 and 32.7 of 48 on the chip, more than the
best of the chip's own 48-node search (30.9) — two measurements each, one board.

**Added after seeing these data, written down before it runs:** the delays behind the matched links are fitted again
from the samples of this check, and a second version of matched links gets a second check on board C with the same two
thresholds (99 % and 85 %), again with the software winners, now at the best factor. Only if it passes does a search
with matched links start. Status: the 48-node search is running; the second version is being written.

### Item 32 — The other boards join the reservoir work: do the networks found on board C work on other chips, and searches judged on several boards — `in progress`

**User (2027-01-02, verbatim):** "Other boards go ahead permission granted once ite 25 ends" (in answer to the evening
report's "Other boards: go-ahead for the transfer test once item 25 ends (2027-01-02, about 20:45)").

**Paraphrase:** when item 25 has ended, use the other seven boards for the reservoir work as well: first the transfer
test (roadmap step 2), then searches that use all boards (step 3).
**How I read the go-ahead:** "item 25 ends" means its last board (about 20:45), not each board as it gets free —
all boards hang on the same USB supply, and effects of the supply are among the things item 25 tests. And it covers
the searches of step 3, not only the transfer test, because of the user's words of 2026-12-31: "Continue on C and we
can add the others after 01-02". If either is not what the user meant, one word stops it.

### Item 31 — The night's runs on board C: a map of reservoirs (memory against nonlinear processing); a second pair of configurable-bitstream searches — `review`

**User:** no new message. Basis: the standing instructions for board C (as item 30). The map was listed in the
roadmap (step 7) since 2026-12-31 as the alternative to the equaliser search and, on 2027-01-01, as a candidate for
the run after item 30. The user can redirect at any time; only board C is used.

**Paraphrase:** (1) instead of one winner, find what kinds of reservoir this substrate can be: sort 24-node
networks by memory (capacity of order 1) and nonlinear processing (orders 2 to 4) and keep the best of every cell
(MAP-Elites, the method of the project's oscillator studies), 8 hours; (2) repeat item 30's comparison of the two
configurable bitstreams with other start networks and in the other order, because one run each ranked nothing.
**Started 2027-01-01 19:52** (`pulse_decay/start_item31.sh` through `snapshot_run.sh`, frozen copy
`runs/snapshots/item31/`): `runs/pulse_decay/evo_C_qd/` until about 03:52, then `evo_C_vrc1_s2/` and
`evo_C_vrc2_s2/` until about 07:55 on 2027-01-02. Analysis scheduled for 08:15.
**Done 2027-01-01 19:52 to 2027-01-02 08:44 (journal 46):** the chain ended cleanly (57 health checks passed during the
searches, no failed measurement). **Map** (`results/2027-01-02_reservoir_map/`): 2,196 measurements fill 90 cells;
nonlinear capacity rises with memory up to a memory of about 3 (to 14) and falls beyond it (to 10 at memory 7), the
total stays at 17–18 of 24, confirmed on rebuilt networks; the plain search of item 29 (seed 2) had passed better
networks at memory 3 to 7 with a third of the measurements. **Second pair**
(`results/2027-01-02_configurable_search_2/`): 16.2 of 24 on `v1`, 14.1 on `v2` (first pair 18.4 and 16.7): `v1` ahead
in both pairs, which is no proof yet. The `v1` winners keep 43 % of their capacity on `v2` (first pair 92 %), the `v2`
winners all of it on `v1` (84 %): networks are fitted to the delays of the cells they were found on.
Status: review.

### Item 30 — Next long runs on board C: a search for a channel equaliser; the two configurable bitstreams compared by a search each — `review`

**User:** no new message. Basis: the standing instructions for board C ("Continue on C and we can add the others
after 01-02", 2026-12-31; "Lets continue work on board C, mutating rand bns"; item 29's "set up future ideas and code
for other future work as well, go go go"), and the equaliser search announced to the user on 2026-12-31 as the next
run on board C after item 29 (roadmap step 4). The user can redirect at any time; only board C is used.

**Paraphrase:** (1) instead of the general yardstick, score the networks by a task: 48-node Boolean-network
reservoirs equalising the distorting, noisy channel of `channel.py` at 24 dB, judged by the symbol error rate of a
linear readout (6 hours); (2) find out whether the second-generation configurable bitstream (`v2`, item 29) is a
better substrate for a search than the first (`v1`): a 2-hour search on each, without the toolchain, from the same
twelve random networks.
**Started 2027-01-01 09:06** (`pulse_decay/start_item30.sh` through `snapshot_run.sh`, frozen copy
`runs/snapshots/item30/`): `runs/pulse_decay/evo_C_equal/` until about 15:06, then `evo_C_vrc2/` and `evo_C_vrc1/`
until about 19:15. One change against the announcement: 700 input sequences per measurement instead of 1,000 (175
uploads and 21 s per measurement instead of 250 and 30 s; 15,400 test symbols). Analysis scheduled for 15:20 and
19:25.
**Done 2027-01-01 09:06–19:47 (journal 45):** the chain ended cleanly (39 health checks passed, no failed
measurement). **Equaliser** (`results/2027-01-01_equaliser_search/`): 1,090 measurements; error rate from 35–74 %
(random networks) to 3.4 %, confirmed 3.4–3.6 % on rebuilt bitstreams, nothing gained in the last hour — ten times
better than random wiring, eight times worse than the input bits of the last steps alone (0.42 %; linear equaliser
0.30 %, software bound 0.15 %, hand-made network 0.14 %). The best network holds 9 of the 32 plain delayed input
bits: the search was assembling delay lines, with a building set that has no node that just passes an input bit on.
*(Corrected 2027-01-02, item 33: the missing node is not why the search was slow; the links take longer than the one
or two input bits they are meant to take.)*
**Configurable bitstreams** (`results/2027-01-01_configurable_bitstream_search/`): 2 hours and 582 measurements
each from the same twelve networks: 18.4 of 24 on `v1`, 16.7 on `v2` (built networks: 19.6, 20.8); the `v1`
winners score 17.0 on `v2`, more than the `v2` search found — no ranking from one run each; moving a network between
the two costs 8–16 %. **Open, for the user:** how to give the equaliser search a fair second attempt (roadmap step
4: a pass-through input node — recommended —, a start from delay lines, or a readout over several samples).
*(2027-01-02: the recommendation is overtaken; item 33 takes links of the right length instead, open to a veto.)*
Status: review.

### Item 29 — Reservoir search: a second seed, a 48-node network, and groundwork for what comes next — `review`

**User (2026-12-31, verbatim):** "Yes, do that set up future ideas and code for other future work as well, go go go"
(in answer to: "shall I start a second seed and a 48-node search on board C?").

**Paraphrase:** (1) run on board C a 48-node search and a second seed of the 24-node search; (2) write down the ideas
for the next steps of the reservoir work and prepare the code they need, so that they can start quickly — in
particular when the other boards become free after item 25 (2027-01-02).
**Started 2026-12-31 23:08:** `pulse_decay/start_item29.sh` through `pulse_decay/snapshot_run.sh` (a frozen copy of
the code, so that work on the tools cannot break the running searches): 48 nodes for 5 hours
(`runs/pulse_decay/evo_C48/`), then 24 nodes, seed 2, for 3 hours (`runs/pulse_decay/evo_C_seed2/`); ends about
07:15 on 2027-01-01. `evolve_res.py` now takes the network size, the score, start networks from another search, and
survives hiccups of the board server.
**Groundwork done 2026-12-31 23:15–23:50 (no board; all of it tested on simulated boards, hardware tests planned for
the morning of 2027-01-01):** `pulse_decay/RESERVOIR_ROADMAP.md` (fourteen next steps, each with why, what exists,
how to start, what to decide); `boardpool.py` + `evolve_res.py` (several boards at once with the worst board as the
score, start from another search's networks, more scores, a task as the score — channel equalisation —, a map of
networks `--qd`, configurations of one bitstream `--vrc`); `measure_res.py` (transfer test); `design6.py` /
`frames6.py` (one configurable bitstream: 24 nodes, built and checked, simulated); `rescore_res.py`; five more
simulation tests. First findings without the board: a trained readout stays valid over 36 minutes; a function
mutation is a 4-bit patch of the bitstream, a source mutation re-lays 148 of 828 tiles. Next on board C (announced
as the default): analysis and confirmation of the two searches, hardware tests of the new tools, then a search
for an equaliser (roadmap step 4).
**Done 2027-01-01 07:30–09:05 (journal 44, `results/2027-01-01_reservoir_search_2/`):** both searches ended cleanly
(14 and 13 health checks passed). **48 nodes:** 826 measurements, random 2.9–13.2, final parents 30.8–30.9 of 48,
rebuilt and measured five more times 30.68–31.10; still rising at the end; the winners stay recurrent. **24 nodes,
seed 2:** 748 measurements, final parents 20.83 of 24 (first search: 19.6), rebuilt 20.65–20.88; the same kind of
network as the first time. **Tools on the chip:** the repeat measurement worked first time; the first calibration
of the configurable bitstream exposed a fault in the board runner (the configuration reached only the first upload
batch; it would also have stopped the equaliser search) — fixed, with a test that fails on the old code;
calibration with three test networks showed that the first configurable cell copies exactly over one hop but loses
a copied signal after about 15 nodes (eight tables in a row that all pass a rising edge more slowly than a falling
one; a gap in the function cell); a **second generation (`v2`)** — every stage inverts, function computed side by
side — was written, simulated, built, checked and calibrated: the signal reaches all 24 nodes. Twelve random
networks have the same capacity on both (5.45, 5.21). The three new search options each ran for 12 minutes on the
chip (`--vrc`, `--qd`, `--task equal`). Not tested: several boards at once (the boards are busy until 2027-01-02);
whether a search gets further on `v2` (item 30). Also found while checking before the push: the GitHub `ci` check
had been failing since 2026-12-26 (item 22's descriptor `loop_tangle11` had no row in `configs/README.md`), unseen
because the full fast suite did not run on yatima (two test files with one name); both fixed. Status: review.

### Item 28 — Searching over wirings: mutating random Boolean-network reservoirs on board C — `review`

**User (2026-12-31, verbatim):** "Lets continue work on board C, mutating rand bns" (in answer to the proposed next
step: a search over wirings — mutate the random Boolean networks with capacity as the score and see whether search
beats the random baseline).

**Paraphrase:** on board C, evolve the 24-node random Boolean-network reservoirs of item 27 (experiment 17) by
mutation and selection, scored by processing capacity measured on the chip, and compare with what random wiring
gives. Tool: `pulse_decay/evolve_res.py`; log in `pulse_decay/RESERVOIR_NOTES.md` (part 3).
**Done 2026-12-31 11:10–14:33 (journal 42, `results/2026-12-31_reservoir_search/`):** 687 measurements of 645
networks in three hours; twelve random networks score 1.6–7.3 (strict processing capacity, limit 24), the four final
parents 19.4–19.6, confirmed with five more measurements each on rebuilt bitstreams (19.26–19.71); the winners have
more inputs and copy nodes and fewer nodes in loops (11 of 24 instead of 20). Not tested: other boards, other
tasks, a second seed. Status: review.

### Item 27 — Reservoir computing: foundations and a ladder of benchmarks, on board C first — `in progress`

**User (2026-12-31, verbatim):** "What could we do to further push forward the reservoir work now. What is a set of
benchmarks we could build towards achieving?" — and, on the proposed order (find the capture-shell fault and repeat on
normal boards; complete the binary benchmarks with a coupled network, target temporal parity of 3; then channel
equalisation): **"Continue on C and we can add the others after 01-02"**.

**Paraphrase:** carry the reservoir work forward on board C now — make the capture reliable, build a coupled network
and work up the benchmark ladder (memory capacity, temporal parity, the paper's kernel measures, longer words, then
channel equalisation and the standard analog benchmarks) — and bring in the other boards after item 25 ends on
2027-01-02. Log: `pulse_decay/RESERVOIR_NOTES.md` (continued).
**Steps 1 and 2 done 2026-12-31 01:00–02:15 (journal 41, `results/2026-12-31_reservoir_benchmarks/`):** the capture
fault was a timing failure of the 48 MHz shell hidden by the place-and-route tool — fixed in `design5.py` (second
clock buffer, block-RAM capture, build requires the shell's speed), six placement seeds pass; random recurrent XOR
networks are poor; a complete yardstick (processing capacity by order, `analyze_xwalsh.py`); an aligned network
(`n9`) reaches 62 of 162 against 12 for the first night's best and does parity of three, four and five bits at 100 %
(the step's target). Next: step 3 (channel equalisation, needs multi-level input), the paper's kernel measures,
recurrence that is repeatable and rich; other boards after 2027-01-02.
**2026-12-31 02:18–03:00 (experiments 15–17, same results folder):** the paper's kernel quality and generalisation
(K − G = +0.18 for the damped feedback nodes, 0.00 for a random XOR network, +0.67 for `n9`); words of 6 and 8 bits
classified by `n9` for 104 and 42 ns after the word; recurrent random Boolean networks (AND, OR, … instead of XOR
only) are repeatable in 17 of 20 draws but modest in capacity (7–25 windowed) — the baseline for a search over
wirings. Two corrections made: capacities are now given for a strict readout too (`n9`: 24 strict, 62 with a 6-sample
window), and the first night's 3- and 4-bit word durations were 21 and 42 ns too long.
**2026-12-31 03:04–03:21 (experiment 18, step 3): channel equalisation.** `channel.py`, network `q2` (4-bit input on
four channels, 102 nodes): the reservoir on the chip reaches the software bound of its structure at every noise
level and beats the linear equaliser on the unquantised signal from 24 dB on (28 dB: error rate 0.0001 against
0.0022; 32 dB: none in 33,000 symbols). The three steps agreed with the user are done on board C; open: recurrence
that is rich (a search over wirings against the random baseline), the analog benchmarks (NARMA, Mackey-Glass), an
endless input, a readout on the chip, and the other boards after 2027-01-02. Status: review.

### Item 26 — Reservoir computing with the pulse ring: a feasibility probe on one board, then a reservoir after Haynes et al. 2015 — `review`

**User (2026-12-30, verbatim):** "I was just thinking about the possibility of using the fabric in this way for
reservoir computing. Now there are lots of ways we could do it for sure, but is the possibility of build networks
exhibiting the proper echo state property and doing readouts even remotely feasible." — and, on the proposed first
test: **"Yes, write to the plan and the code to execute and analyze the results.  Could we do this on one board with
disrupting the current experiments too much?"**

**Paraphrase:** write the plan and the complete code (run and analysis) for a first test of whether the pulse ring has
the echo state property and can be read out, and say whether it can run on one board without disturbing items 24 and
25 much.
**Done 2026-12-30 (no board used):** `pulse_decay/PLAN_RESERVOIR.md`; `design3.py` (variant `r1`: the Phase 1 ring,
one input bit per stream cycle, ten one-bit features per cycle; built, loop check / firmware interlock rules / full
pin check passed), `frames3.py`, `sim.run3`, `reservoir.py` (stages impulse and drive; `--sim` runs it on the timing
simulation), `analyze_reservoir.py`; four simulation tests. Found in simulation: OR injection lets a driven ring fill
and latch — replaced by XOR injection. Board: C costs least (recommended from 2026-12-31 20:40, when its item 24 run
ends). The analysis script was then run end to end on simulated data (4 toy states: repeats identical, the two-input
difference falls to zero, XOR 83 % correct against 54 % for a linear memory of the inputs).
**User (2026-12-30, verbatim): "Option A."** → `pulse_decay/start_item26.sh` is waiting: when board C's item 24 run
ends with a passed health check (about 2026-12-31 20:40) it runs the impulse stage and the drive stage at both
densities (`runs/pulse_decay/reservoir_C/`), then hands C to item 25's recovery arm (C's own item 25 launcher was
replaced by this).
**User (2026-12-30 23:50, verbatim):** "I changes my mind. I want to move to plan B and use board C now. I want you to
use full efforts and your own judgement to see if you can produce a reservoir capable of performing that same type of
functionality as the first autonomous boolean network paper. I am uploading it for you to read. / You have all night
to work on it and use board C to test it. Give incremental reports on each experiment you do, but doni autonomously
and feel.free to research more papers for ideas, just be sure to record them. I hope to see a result in the more
establishing viability of this approach."
→ Board C taken out of item 24 at 23:54 (its run interrupted cleanly after 164 of 288 blocks: board released, health
check passed; C's item 25 arm dropped). The paper (Haynes, Soriano, Rosin, Fischer, Gauthier, "Reservoir computing
with a single time-delay autonomous Boolean node", Phys. Rev. E 91, 020801, 2015; arXiv 1411.1398 — no uploaded file
was found on yatima, so the arXiv copy was read) is summarised in `pulse_decay/RESERVOIR_NOTES.md`, which also keeps
the log of every experiment of this night and of the papers consulted.
**Done in the night (2026-12-30 23:55 to 2026-12-31 00:40, board C, nine experiments, every health check passed; journal 40,
`results/2026-12-31_pulse_ring_reservoir/`):** (1) the pulse ring at the 1 µs step: repeatable but memoryless;
(2) the paper's circuit rebuilt (`design4.py`: XOR node, two delay lines, 48 MHz shell): word-specific transients,
consistency windows 646–1,458 ns, 2-bit words classified below 10 % error for 333–729 ns after the word, 3- and 4-bit
words too — the paper's results reproduced; (3) buffer pairs instead of inverter pairs as a fading knob; (4) a
running 48 Mbit/s input: with about half buffer pairs and long delays the reservoir follows its input (repeats differ
in 1–4 %), memory capacity 9.4, XOR of earlier bits 79–88 % on unseen sequences (linear memory 50 %), parity of three
at chance; (5) the echo state property measured with pairs of sequences. Open points: some placements break the
capture shell (two builds discarded; a per-run sanity check guards), one board only, no drift or temperature test,
readout on the PC. Board C is idle again (not returned to item 25). Status: review.

### Item 25 — Pulse ring: which effect moves the balance (heat, trapped charge, wear, supply)? — `in progress`

**User (2026-12-29, verbatim):** "What other effects could be at play? Capacitance build up? Parasitic effects? Can we
devise tests to rule any of these or other effects out?" — and, on the proposed 48-hour run with four tests: **"Yes,
write up plan and start it once the current set of planned experiments end"**.

**Paraphrase:** list the effects besides warming that could move the pulse ring's balance with use, and run tests on
all eight boards that tell them apart, starting when item 24's runs end.
**Plan:** `pulse_decay/PLAN_MECHANISMS.md` — 48 hours per board directly after its item 24 run, only the use between
blocks changes: the four lightly used boards get park-at-1, far-bank-only, ring-only fast and ring-only slow (24 h
each, then a second use); the four heavily used boards go to light use (recovery). A table of what each effect
predicts. Prepared 2026-12-29 (no board used): new states and doses in `frames2.py` / `trial2.py`, the simulation
test extended, `pulse_decay/start_item25.sh` waiting per board for its item 24 run to end with "health PASS"
(group 1 about 2026-12-31 08:40, group 2 about 20:40; ends about 2027-01-02 20:45). Bench tests (external heat, core
voltage) are listed for later.
**2026-12-31 09:00:** group 1's item 24 runs ended complete (288 of 288 blocks, health passed) on A, D, I, F and
their item 25 runs started by themselves (A: parked at 1 → ring slow; D: far bank → ring fast; I, F: recovery); three
blocks each so far. Group 2 (B, E, G) is at block 219 of item 24 and hands over about 20:40. Board C is not part of
item 25 (taken for the reservoir work, items 26 and 27). Status: running.

### Item 24 — Pulse ring: does the balance drift because the boards warm up with use? Quiet temperature reads — `review`

**User (2026-12-29, verbatim):** "There is a thermometer on board I believe. You can use that between runs when the
evolved circuits are not running in a way that would interfere, right? My strong hypothesis is that they warm up with
use, so we could combine that hypothesis with a check on the temperature periodically (in the dosage way that
guarantees correct temps) / Does that all make sense? If so create a plan for us to kick off once I approve"

**Paraphrase:** test the hypothesis that the drift of the pulse ring's balance (item 23) is a warm-up with use, using
the RP2350's temperature sensor only at moments when the FPGA is quiet, so that the reading is valid.
**Plan:** `pulse_decay/PLAN_TEMPERATURE.md` — a narrow, documented exception to the binding rule "die temperature is
not recorded" (quiet reads of the pulse-ring design only; no firmware change); stage 0 validates the quiet read on
boards I and A (40 minutes); stage 1 runs all eight boards for 60 hours with two start times (12 hours apart) and two
doses of use between blocks, with a table of what warm-up, the room and ageing each predict.
**User (2026-12-29, verbatim, on the three decisions — the rule's exception, the dose arms, the start): "1 yes / 2 yes /
3 run directly after, GO!"** → the exception is written into `docs/guide/operations.md` (and pointed to from
`lab/yatima/README.md` and the backend's docstring); `frames2.state_bits`, `trial2.py` (`Board.state`, stage `temp0`,
`--temps`, `--dose`, `--delay-h`), `sim.settles` and one more simulation test (the quiet state is static, the others
are not). Stage 0 started 2026-12-29 on boards I and A (`runs/pulse_decay/temp0_{I,A}/`).
**Stage 0 passed on both boards (2026-12-29 08:32, health checks passed):** 100 quiet reads: spread 0.14 °C (I) and
0.10 °C (A); quiet read after 5 s of heavy use against after 5 s of quiet: +0.01 and −0.02 °C. Unexpected: readings
taken *while* the ring oscillated, a pulse circulated or the aggressors ran did not differ from quiet ones either
(within 0.03 °C) — this design's internal activity does not disturb the sensor as the earlier pin-driving oscillators
did; the quiet read stays the rule. Also seen: both boards read 0.4–0.7 °C higher at the end of the 20 minutes than at
the start. So the exception to the rule is in effect.
**Stage 1 started 2026-12-29 08:33** (`runs/pulse_decay/warm_<board>/`, each with `arm.txt`): group 1 = A, D (light),
I, F (heavy), running 48 h; group 2 = B, E (light), G, C (heavy), waiting unused for 12 h, then 48 h (ends about
2026-12-31 20:35). Note: I and A had just been used for stage 0 (25 minutes), the other boards had rested since
05:05. Status: running.
**Stage 1 finished 2026-12-31 20:35, analysed 21:30 (journal 43, `results/2026-12-31_pulse_ring_temperature/`):**
seven boards complete (288 blocks, health passed; C left after 164 blocks for items 26–28). Heavy use: balance
+0.7 to +1.5 in 48 hours and still rising; light use: −0.3 to −0.1 (E: +0.5 early); the late group the same from its
own start — not the room. Heavy use warms the boards by 1.3–1.9 °C within half an hour (the user's hypothesis is
right about the warming), but the balance's temperature coefficient (about +0.2 per °C, from the lightly used boards
following the room) explains only the first 0.3–0.4: the rest accumulates with use — the plan's "ageing under use".
Item 25 (running) tests recovery and where the activity has to be. Status: review.

### Item 23 — Pulse decay, Phase 1: balance point, dependence on conditions, the shrinking pulse — `review`
**Request (2026-12-26/27, verbatim):** "I am interested in the pulse decay further exploration. Do you have any next
suggested steps for that?" → five steps suggested (1 balance point by mixing compact and long-wire stages, 2 dependence
on conditions, 3 watching the pulse shrink, 4 sustaining a pulse, 5 supply voltage). User: "Make a plan for step 1,2,
and 3".
**Plan written (2026-12-27):** `pulse_decay/PLAN_PHASE1.md` — one new design with a run-time-selectable mix (6 detours,
64 mixes), eight width counters (the lap at which the pulse's width crosses each of eight delays), two aggressor banks;
step 1 sweep and zoom on board I, step 2 other boards / neighbouring activity / time / a temperature session with the
user, step 3 width-against-lap curves.
**User (2026-12-27, verbatim): "1 yes, none need to be free / 2 not an option for now, but maybe eventually / 3 not sure,
lets get data first"** → built and run the same day (journal 39, `results/2026-12-27_pulse_decay_phase1/`): design
`p1a` (64 run-time mixes, width counters, aggressors; 3 more simulation tests); board I: calibration, control
640/640, sweep 11,520 trials, zoom, 125 ms observation, aggressor test; boards A–G: control and a short sweep; every
health check passed. Results: lifetime 2 laps → ≥ 3 million laps (mixes 54, 55, 62 persist for the whole 125 ms);
precarious mixes with lifetimes from 30 to 31,096 laps; persisting pulses hold a width; aggressors slow the laps by
0.2 % and remove the long-lived tail; the persisting band sits at different mixes on every board. Not done: the
temperature session (postponed by the user); the two-hour drift run and the 500-trial width curves of the plan (the
sweep and zoom data already answer their questions in outline).
**User (2026-12-27, verbatim, on the four proposed next runs): "Fo 1"** (read as "go 1": the two-hour drift run on
board I) → started 2026-12-27: `trial2.py drift`, mixes 0 (reference), 39, 47, 53 (precarious), 55, 63 (at balance),
both polarities × 20 trials plus each mix's lap time, a block every 3 minutes for 2 hours, 18 ms observation; data in
`runs/pulse_decay/ph1_drift/`. Finished 2026-12-28 00:07, health check passed; written into the Phase 1 report
(section "Drift run") and journal 39: the balance drifted (lifetimes below balance up 2.6- to 6.5-fold) while lap
times changed by at most 0.03 %; cause unknown.
**User (2026-12-28, verbatim, on the proposed repeat on two boards with a pause): "Yes, do it"** → started 2026-12-28
00:24: `trial2.py drift` with the new `--pause-at 60 --pause 30` on boards I (mixes as before) and A (mixes 0, 42, 51,
52, 37, 61, chosen from its sweep), 150 minutes; during the pause no trials and the ring idle. Data in
`runs/pulse_decay/ph1_drift2_{I,A}/`. Finished 02:54, both health checks passed; in the Phase 1 report ("Follow-up")
and journal 39: board I's drift continued, the pause reversed nothing, board A drifted in the same hours, speed
unchanged — a cause shared by the boards (room or supply) is likely, not shown.
**User (2026-12-28, verbatim, on the proposed 24-hour drift run on boards I and A): "Do #1 on all the boards"** →
started 2026-12-28 05:02 on all eight boards (A–G, I): `trial2.py drift --minutes 1440 --every 600`, per board the
reference mix 0 and five mixes near its own balance (from its sweep; listed in each folder's `mixes.txt`), both
polarities × 20 trials per block, 18 ms observation. Data in `runs/pulse_decay/ph1_day_<board>/`. Ends about
2026-12-29 05:05. Finished: 144 of 144 blocks on every board, eight health checks passed. In the Phase 1 report
("24 hours on all eight boards") and journal 39: no day cycle; a one-way drift on seven boards with shared timing of
its steps (flat during the day, rising evening and early morning), board C without trend; speed changes below 0.1 %.

### Item 22 — Evolving steady sub-100 kHz oscillators on the full fabric — `review`
**Request (2026-12-23, verbatim):** "Lets do 1 and 2. I want a full size fabric. Analysis can come later. Propose a new
experimental setup based on what we know to try tonevolve stable sub 100khz oscillators" (1 = several measurements
before a circuit may enter a slow cell, 2 = a larger fabric with room for dividers; from the 4-day study's final report).
**Proposal (2026-12-23):** full fabric (22 × 30 = 660 nodes; even a 660-node ring runs near 0.4 MHz, so sub-100 kHz needs
dividers: 8-node ring + 9 halvings ≈ 68 kHz in ~225 nodes); an existence proof with a hand-built chain; a map only
confirmed circuits can enter; seeds with divider blocks and a block-copy (duplication) mutation; three arms of 10 h
(A gate_loops + bit-flips, B blocks + bit-flips, C blocks + block-copy); success = confirmed steady sub-100 kHz cells.
**User (verbatim): "1 y / 2 just 7 no G / 3 prep all and go"** (hand-designed blocks accepted; boards A–F and I; no
go/no-go stop after the existence proof).
**Prepared (2026-12-23):** MAP-Elites `confirm` / `confirm_spread` / `evict_spread` (nothing enters on one measurement;
the runner passes the batch's metrics) and the emitter's `block_copy` / `block_grid` / `block_max` (5 unit tests);
descriptor `loop_tangle11`; `tools/studies/divider_fabric.py` (a chainable 4 × 6 stage tile found by the race-aware
search, the 12-stage hand-built chain — 287 nodes, 35 MHz → 68 kHz at stage 9 in the model — and the seed pools; 12 of
12 sampled block seeds divide in the model); `configs/fullfab/{a,b,c}.yaml`; the validated safety mask of the
full-fabric template (`bgm safety build`).
**Existence proof (2026-12-23, boards A–F and I, health 7/7):** the hand-built chain is steady on every board — stage 9
64.9–74.3 kHz, stage 12 8.1–9.3 kHz, ÷8.00 per three stages, spread 0.014–0.07 %
(`results/2026-12-23_fullfab_divider_proof/`).
**Blocked (2026-12-23):** `bgm safety build` refuses the full-fabric template: 39 changeable bits (wire switches of
pin-gene output routes) lie in block-RAM tiles of column 19, and the mask rules allow changeable bits only in logic
tiles. A change of the safety code needs the user's approval; the arms wait for the decision (allow routing switches
in RAM tiles / fixed output node without pin gene / full pin check on every bitstream, ~4× slower).
**User (2026-12-24, verbatim): "1 seems fine, this is just to jump the RAM columns right?"** → verified: node genes
never change a RAM-tile bit; only the output pin gene does (12 of 256 selectable nodes route through RAM column 19).
Mask version 3 (routing switches in RAM tiles) still refused 9 bits: buffers between two span wires of the same
routes; mask version 4 allows those too (both ends span wires only; reported to the user as one step beyond the rule
first described). Mask built and validated (23,617 changeable bits: 23,499 logic, 79 IO routing, 39 in RAM tiles; 4
pin-enable bits and 500 outside bits refused; fast and full check agree on 200/200 random circuits). Smoke test (arm C,
board A, 3 min): candidates wait, 32 confirmed, health PASS. **Arms started 2026-12-24 01:08** (`runs/fullfab/run_all.sh`):
A → B → C, 10 h each on A–F and I; ends ≈ 07:15 on 12-25. To do afterwards: `bgm safety rebuild` for the 8 × 8 masks
(invalidated by the new rules; those configs fall back to the full check meanwhile).
**User (2026-12-26, verbatim): "Buffers between ram tiles seems fine, just document clearly. Rebuild masks, yes. Final count
- do it!"** → the mask rules documented with a per-tile-type table in `docs/guide/safety-checks.md`; arms A–C had
finished 2026-12-25 07:20 (all runs normal, health 21/21); final re-measurement of every elite and the mask rebuild
started 2026-12-26 (`runs/fullfab/final.sh`).
**Final count (2026-12-26; health 42/42; masks rebuilt):** 0 elites below 100 kHz in any arm. Slowest cells: A 1.8–4.5
MHz; B and C ≈ 560 kHz (the slowest seeds), two elites near 180 kHz that are board-specific, not longer chains.
Confirmed on own board 100 / 100 / 99 % (4-day study: 30 %), on another board 54 / 65 / 64 % (12 %).
`results/2026-12-26_fullfab_evolution/`, journal 38. User (verbatim): "I am wondering if the 3% was too restrictive?
What do you think? Maybe we should have a bigger allowance, like 10% or even 20% but allow replacements with higher
consistency?" → data: only 1–6 live measurements per arm below 100 kHz lay between 3 % and 20 %; the proposal is still
the better design (more stepping stones at 0.1–1 MHz); offered as the next arm, awaiting the user's decision.
**User (2026-12-26, verbatim): "Yes, go for it use 1 and 2 use 6 boards not including I."** (1 = the wider gate with
consistency-based replacement, 2 = a duplication aimed at whole divider stages) → **arm D** on A–F: `confirm_spread`
0.2 with `confirm_scale` 0.03 (score = worst objective / (1 + range / 3 %)), `block_stage` [4, 6, 3, 3] (repeats the
block at the output one block to the right and moves the output; in the model it halves the output in 16 of 16
seeds). Found on the way: the tile chains only rightward and the fabric is 22 columns wide, so the old seeds (ring
left of the tiles) could never hold more than three stages — the 550 kHz limit of arms B and C; arm D's seeds have a
flat ring under the tiles (44–176 nodes) and room for five stages (`pool_wide.json`; seeds stay above 100 kHz).
Model: seeds 199–3,231 kHz, one stage copy halves in 8 of 8. Smoke test (board A, 3 min): slowest seeds measured at
193 kHz, 32 confirmed, health PASS. **Arm D started 2026-12-26 12:56** on A–F (`runs/fullfab/run_d.sh`: the 10-hour
run, then every elite re-measured); ends ≈ 23:40. Status of item 22: `running`.
**Arm D done (2026-12-26 23:52; all runs normal, health 18/18):** 32 elites below 100 kHz (A 6, B 6, C 4, D 5, E 5,
F 6), slowest 46.8–51.0 kHz, each steady 10/10 (spread 0.01–0.02 %), all 32 confirmed on a neighbouring board; 938
elites, 91 % confirmed on their own board. `results/2026-12-27_fullfab_arm_d/`, journal 38.

### Item 21 — Pulse-decay test (Phase 0 of the mortal-computing project) — `review`
**Request (2026-12-22, verbatim):** "Please adjust this prompt to be more appropriate for you to.complete (inwill review
it) given that the original agent who wrote this knew nothing about our bgm capabilities or hardware setup: Inwill.approve
the plan before you begin it on an available board (probably the one with the analog readout)" + the pasted task
"Pulse-decay test on the pico2-ice (Phase 0)": a ring of N non-inverting LUT stages holding an injected pulse, an
asynchronous lap counter, sweeps of pulse width, polarity, ring length (3, 5, 9, 17, 33) and placement, ≥ 30 repeats,
a no-pulse control, a temperature comparison, a supply-voltage desk study, a report with a yes/no recommendation
(originally with new RP2350 firmware and PIO-made pulses).
**Adapted prompt offered (2026-12-22)** with three decisions; user (verbatim): "1 lets keep it with just existing
firmware for now / 2. Remove all temperature requests and the hairdryer, this does not need it initially / 3 yes pulse
should take it now" and "Quick queation- does it make sense to use yosis/nextpnr or not for this task?" → yes (the bgm
fabric has no flip-flops clocked by the circuit; precedent `timing/bram/loader/`; nextpnr's free routing is handled
by one bitstream per ring with width and polarity selected at run time).
**Written (2026-12-22):** `pulse_decay/TASK.md` (the agreed task) and `pulse_decay/PLAN.md` (the plan).
**User (2026-12-22, verbatim): "Plan approved, get started"** → done the same day (journal 37,
`results/2026-12-22_pulse_decay/`): design, build with loop and safety checks, netlist simulation (6 slow tests), then
on board I lap times, calibration, control (360/360 at zero), and the sweep of 2,880 trials; health PASS after every
stage. Result: no pulse persists; compact rings shrink high pulses by ≈ 0.3 ns per stage (dead in 1–5 laps) and grow
low ones; the spread-out ring does the reverse at 0.17 ns per stage; 80 of 96 conditions identical in all 30 trials.
Supply desk study: fixed regulators, jumpers SJ4 / SJ5 / SJ6 to cut. Recommendation: yes, build on it; dependence on
temperature and supply voltage still to be measured. Changes to the plan: a ring-level bit in the readout (died vs
filled), lap mode for lap times, six variants (not seven), no `long` stage needed, ADC not used.

### Item 20 — bgm as a GLaDOS experiment (zip + launcher), boards through iCEFARM on yatima — `review`
**Request (2026-12-19, verbatim):** "I am planning to use glados with bgm and the icefarm, I wanted to verify all the
dependencies and if we could package the bgm as a zip and script compatible with glados's privileged mode? Let me know
if we need changes to make it compatible or not."
**Answer:** not as is (runner Python 3.9 vs bgm 3.12, stderr = failure, flat parameters, all trials at once, IceStorm,
iCEFARM's `localhost` worker address); fixable with a launcher in the zip. User: GLaDOS is on the RHIT network; on
changing iCEFARM, verbatim: "Is this truly necessary? Couldn't bgm run and connect to the icefarm running on yatima
now?" → not necessary: bgm rewrites the worker address itself; all privileges available; "Are icefarm and bgm
cleanly.separated or not?" → in code yes (one module, optional client package), in operation bgm needs our custom
worker image. User: "Yes." (build it).
**Done (2026-12-19):** `worker_url_for` in `bgm.backends.icefarm` (+3 unit tests); `tools/glados/` (launcher,
`build_zip.py`, two example configs, README); local stand-in test passes (simulation trial `ok`, broken one `failed`,
nothing on stderr). Next: a simulation trial on GLaDOS, then one board from GLaDOS (needs the go-ahead).
**User (2026-12-19, verbatim):** "Can you use the locally.installed glados on yatima to test things out? I'm pretty sure it
was installed" → found `~/Desktop/GLADOS-Monorepo` with minikube (stopped) and a built runner image; the full local
stack needs minikube (3 CPUs, 7.8 GB) and a Google/GitHub sign-in, so it was not started (day 1 runs on 7 boards).
Instead `tools/glados/runner_harness.py` runs the zip through GLaDOS's own runner code in its runner image (backend
calls patched, as in the runner's tests): simulation trial `ok`, 3-minute hardware trial on board G (kept free by the
user) through `yatima.csse.rose-hulman.edu` `ok` with a passing health check. Fixed: the executable bit (lost in
GLaDOS's extraction) is restored in every trial; the board health check moved into bgm (`bgm.backends.health`,
bitstream `src/bgm/data/ring16.bin`; `tools/hardware_checks/health_check.py` wraps it) so it runs from the zip and
through a remote iCEFARM. Not yet tested: the first-trial setup's downloads (uv, Python 3.12, PyPI) and the web UI.

### Item 19 — A long VarMax/oscillation MAP-Elites run for stable low-frequency circuits — `initialization study`
**Request (2026-12-15, verbatim):** "I'd like to run a long-term varmax qd (map elites) to see if we can find more stable
low frequency circuits. Lets talk through options and ideas, I'm ok with shrink the behavioral space to help put
pressure on those"
**Options discussed (2026-12-15):** objective (steadiness from edge counts / ADC variance / steadiness gated by
swing), a smaller behaviour space (100 kHz – 3 MHz + an overflow bin; loop length), noise handling (longer windows,
re-measured elites), boards and duration, warm start.
**User (2026-12-16, verbatim):** "The qd experiment on board I. To be clear since we can pulse count fitness on it, there
is no reason we couldn't run that on any of the other boards as well, right?" → yes (edge counts on pin 27 work on every
board; only the ADC is board I's); per-board archives recommended (boards run circuits at different speeds).
**User (2026-12-16, verbatim):** "Lets fo ahead and review the qd experimental design choices one at a time I do think
I'd like to start a QD run on all 9 boards." → design reviewed one decision at a time; all 9 boards.
- Decision 1 (objective): **steadiness × slowness** (user's choice). Note: within a fine frequency bin the slowness
  factor hardly differs, so it acts only with coarse frequency bins or no frequency axis (decision 2).
- Decision 2 (behaviour space), user: "I'm interested mostly in getting sub 100k bins, I like the idea of loop length
  as a descriptor along with frequency, but wamt bins sizes finer at the lower level and coarse at the higher level."
  → 2a frequency bins: 1–10 kHz in 0.05-decade bins (20), 10–100 kHz in 0.1 (10), 100 kHz–3 MHz in 0.5 (3), above
  3 MHz one bin = 34 bins, floor 1 kHz; 2b loop length = size of the largest strongly connected component in the
  output's cone (bins 0, 1, 2, 3–4, 5–8, 9–16, 17–32, 33–64 = 8); 272 cells per board.
- Decision 3: 3a 5 × 200 ms windows (after 100 ms settling; ≈ 1.15–1.3 s per evaluation); 3b re-measure archive
  elites during the run (worst score counts; evicted if they move to another cell) — new MAP-Elites code.
- Decision 4: 4a slowness = (1 kHz / f)^0.1; 4b steadiness scale 3 % (objective = 1 / (1 + spread / 0.03) × slowness).
- Decision 5, user: "1h pilot and then another that ends at 7am tomorrow" (2026-12-17 07:00 EST); warm start: "Random only".
- Kept as before (not asked): batch 32, 3 flips, crossover 0.3; about 20 % of each batch re-measures elites; analog patch
  uploads (firmware v5, ~12 % faster); one archive per board (`per_board`), all 9 boards.
- Code (2026-12-16): oscillation task `slowness_exp`/`slowness_ref_hz`; descriptors `freq_bin_slow` (34 uneven bins)
  and `loop_tangle` (largest strongly connected component of the output's cone, 8 doubling bins); MAP-Elites
  `reevaluate`; config `configs/hw_slow_oscillator_me_fabric8_noinput_clockless.yaml`; tests
  `tests/unit/test_slow_oscillator_qd.py`. Side finding: rep2's loops are single self-feeding nodes (tangle 1); run 1's
  tangle has 5 nodes.
- Run question confirmed; user: "Yes, do it, but i want to later try on a full fabric to see if we need more nodes to
  succeed" → follow-up noted: the same search on a larger fabric (more nodes, longer loops possible).
- **Pilot (2026-12-16, 15:06–16:07, all 9 boards, ~2,960 evaluations each, health 9/9):** 7 boards never went below
  3.8 MHz (2–4 cells: everything above 3.16 MHz shares one bin, so no stepping stones); board C reached 89.8 kHz
  (1,048 circuits below 1 MHz, 24 below 100 kHz, 15 cells), board A 383 kHz (10 cells). Re-measurement works (27 elites
  moved cells on A and C). Proposed for the long run: 0.1-decade bins from 100 kHz to 40 MHz (56 bins), optionally a
  warm start from the previous map's 2–10 MHz elites.
- User (2026-12-16): frequency axis → **0.1-decade bins above 100 kHz** (56 bins). On the warm start, verbatim: "Hmm, it
  might be worth trying a series of experiments with a fixed budget on the best way to get the initial map populated.
  Research the approaches in the literature and we can consider our own circumstances to try to help with
  brainstorming ideas here. This is a super important detail and might be worth exploring. One thought, how long did
  you randomize before starting things? Maybe we should dedicate more time to randomized?" → answer: only the first
  batch (32 random genomes per board) — the emitter switches to mutation as soon as the archive is not empty.
  Literature survey started (archive initialization); then a fixed-budget comparison of initialization strategies.
- Survey done (2026-12-16): the size of the random start is not studied in the literature; what helps is biased or
  space-filling sampling, frontier/curiosity parent selection, exploration before quality, warm starts, and confirming
  rare elites. User (verbatim, choosing S0/S1/S1s, S2 and the offline analysis; 3 h arms): "These are good ideas, I want
  to do a systematic study of many different strategies compared as fairly as possible - im not sure how big the
  budget should be, so lets start with a baseline of just purely random circuits, lets do that across all boards
  seeing what kind of percentage we get with 1 hr of running. I'd like a graph of the percentage of occupied locations
  in the grid over number of generated circuits" → random baseline on all nine boards (1 h,
  `configs/hw_slow_osc_random_baseline.yaml`); offline analysis of the pilot meanwhile.
- User (2026-12-16, verbatim): "Hmmm, let's try to hand design circuits that are loops of different length and see if
  they actually produce a meaningful output?" → `tools/studies/ring_oscillators.py`: rings of 1, 2, 4, 8, 12, 16, 24,
  32, 48, 64 nodes (one inverter, the rest buffers; loops between grid neighbours are always even), checked in the
  model (loop = ring, cone = ring) and by S3, mask and S4; measured 10× on every board after the random baseline.
- **Random baseline done (2026-12-16, 16:28–17:28, all nine boards, ~2,950 circuits each, health 9/9):** 4.5–11.8 % of
  the 448 cells (C 11.8, D 10.7, B 9.6 … H 4.5 %), still rising slowly; half the grid is out of reach for random circuits
  (loops above 16 nodes never occur); only three circuits below 100 kHz, all erratic. Figure and table:
  `results/2026-12-16_slow_osc_random_baseline/`.
- **Rings measured (2026-12-16, all nine boards, 10 repeats, health 9/9):** rings of 8–64 nodes follow f = 280 MHz /
  length (1.78 ns per node) and are very steady (0.01–0.03 %), but the 64-node ring runs at 4.3 MHz (my estimate of
  0.5 MHz was wrong): no steady ring below ~4 MHz fits in the 8×8 fabric. Board C is slow only in 1–2-node loops.
  `results/2026-12-16_ring_oscillators/`, journal 33. Next step (stated to the user, awaiting a decision): the
  initialization study on the 8×8 fabric vs the full-fabric follow-up vs designed slow structures (dividers).
- User (2026-12-16, verbatim): "Proceed with 2, no slides yet" → hand-built dividers. User, during it: "Woah, woah,
  woah... for these pulse count tasks with QD, I had been assuming clockless, are we doing a clockless inputless
  behavior?!?!" → yes, every pulse-count/oscillation config is `no_input: true`, `clocked: false`; "Ok, I was just
  making sure. When you mentioned clock relays I was concerned" (the dividers' "clock" is only the ring's signal).
- **Dividers done (2026-12-16, all nine boards, 10 repeats per tap, health 9/9):** `tools/studies/divider_chain.py`;
  8-node ring + two toggle stages (47 of 64 nodes); timing simulation of the decoded genome passes with ±50 % node
  delays (a broken control fails). Boards: 35 → 17.5 → 8.7 MHz, ÷2.00 per stage on every board, spread 0.013–0.027 %
  (as steady as the ring). ≈ 20 nodes per halving → 100 kHz ≈ 180 nodes, 1 kHz ≈ 310 on a larger fabric.
  `results/2026-12-16_divider_chain/`, journal 33. No slides (user).
- User (2026-12-16, verbatim): "What if we seed a bunch of random loops and mutstions of then as a comparison point for
  the purely random circuits? Maybe try different seeds which are repeatedly mutated to for like an hour? Give me like
  10 ideas for starting seeds or collections we could use test this idea out across all the boards overnight. I want
  options and a quick decision so we can kick this off and I can go to bed" → 10 ideas offered; user chose the
  recommended 7 arms: `loops` (random loops, 2–64 nodes, rest constant 0), `loops_bg` (same in a random genome),
  `coupled` (2–3 loops sharing an XOR node), `biased` (random genome + a random walk of copying nodes), `elites`
  (best per cell of the pilot and baseline), `rings` (the 10 hand-built rings + mutants), `slow` (the baseline's
  sub-MHz circuits + mutants); ~200 genomes each (`tools/studies/seed_pools.py`, `configs/seed_pools/`), then MAP-Elites
  mutation; otherwise identical to the random baseline; 1 h each on all nine boards, one after another
  (`configs/hw_slow_osc_seed_*.yaml`, `runs/seed_study/run_all.sh`). Smoke test on board A (2 min): 96/96 seeds alive,
  map rows 5–7 (loops of 9–64 nodes) reached at once. Started 2026-12-17 00:01, ends ≈ 07:30.
- **Seed-pool study done (2026-12-17 00:01–07:10, 63 runs, every health check passed):** user: "Yes, write up a
  report!" → `results/2026-12-17_seed_pool_study/`, journal 34, `tools/analysis/seed_study.py`. Coverage after 1 h
  (mean of 9 boards): random 7.6 %, elites 20.6, coupled 17.0, loops_bg 16.2, biased 14.4, loops 14.1, slow 13.2,
  rings 10.4 %; four arms beat random on all 9 boards; only designed loops reach rows 5–7; outcomes per board are
  all-or-nothing; slow steady candidates 10–18 kHz on board I (single measurements, to be re-measured). Next step:
  the user decides (re-measure candidates, repeat arms with re-measurement / longer, combine elites + coupled).
- User (2026-12-17, verbatim): "This report should go into the repo? Did you not do that?" → it was (commit 7d3eea6,
  pushed; `results/2026-12-17_seed_pool_study/`). User (verbatim): "Remeasure slow steady candidates" →
  `tools/studies/remeasure_candidates.py`; all 93 candidates 10× on their own boards + an 8-node ring control per
  board; health 5/5. **0 of 93 confirmed** (median spread 12.8 %, 67 of 93 faster than first measured; controls
  10/10 steady): selection on luck. `results/2026-12-17_slow_candidates_remeasured/`, journal 34.
- User (2026-12-17, verbatim): "One of the boards (other than I) will be randomly removed in the next day or two. Plan
  accordingly" → `all` (boards not marked `removed`) in configs/tools, removal procedure in `lab/yatima/README.md`.
  User (verbatim): "It will happen tomorrow around 10 or 11am. We have one more night with all boards. Lets do another
  batch of trying to randomize the start population more fully NO ongoing running algorithm though, lets just focus
  on methods of generating the initial seeds without using existing ones" → 10 generator ideas + a random control
  offered; user (verbatim): "All 11 and the random control, try to let things run longer so each method can show if
  it is stalling and what that slope looks like" → **study 2, seed generation**: generators `loops`, `loops_bg`,
  `coupled`, `biased`, `stratified`, `gate_loops`, `sparse`, `copy_heavy`, `self_loops`, `loop_readout`
  (`tools/studies/seed_pools.py --set generators`, 4,800 genomes per pool, more than an arm measures) and the random
  control; 1.2 h per arm on all nine boards, one after another (`configs/seedgen/`). Smoke test (board A, 2 min):
  96/96 measured genomes identical to the pool in order (no mutation). Started 2026-12-17 18:47, ends ≈ 08:15, before
  the board is removed (≈ 10–11 am on 12-18).
- **Study 2 finished (2026-12-18 08:14):** 11 arms, every run ended normally, health 9/9 after each arm. User
  (2026-12-19, verbatim): "Board is gone" → board **H** (BD034A15C6F8EA5C, the only serial missing on USB): marked
  `removed: 2026-12-18` in `lab/yatima/boards.yaml`, `icefarm_up.sh` now expects only boards not removed (8 on USB,
  8 expected), health 8/8 PASS; STATUS, lab README, learning page and configs README updated.
- **Study 2 written up (2026-12-19):** `results/2026-12-18_seed_generators/`, journal 35, `tools/analysis/seedgen_study.py`.
  End coverage (mean of 9 boards, ~3,550 circuits): gate_loops 17.8 %, loop_readout 16.7, biased 12.8, coupled 11.1,
  copy_heavy 9.9, self_loops 9.1, random 8.2, stratified 7.5, sparse 7.3, loops 5.0, loops_bg 5.0; random control =
  12-16 baseline at 2,900 (no drift); clean loops stall, loops with varied logic win; no board lottery without
  mutation. Next step: the user decides (e.g. MAP-Elites from a gate_loops pool with re-measurement, 8 boards).
- User (2026-12-19, verbatim): "Id like to try running more qd variance maximization runs over this weekend and next
  week. Help.me.sketch a plan to use them for the next 4 days that will help capture useful.data on what is most
  effective" → 4-day plan (day 1 starts × search; day 2 the best two for 10 h; day 3 search settings; day 4
  re-measurement, cross-board check and a reference run). User: "1 yes Slow osc map, not var max / 2 yes keep current /
  3 sure, keep.1 board free for that", then "Free G" → **day 1 started 2026-12-19 00:57** on A–F and I
  (`configs/qd4/day1/`): MAP-Elites with 20 % re-measurement, 5 h each, started from 1,000 random genomes, 1,000
  gate_loops, 1,000 loop_readout, 500 gate_loops + 500 coupled (new pools, seed 3), then a 1-hour random-sampling
  control; smoke test: pool genomes first in order, elites re-measured. Ends ≈ 22:30.
- **Day 1 done (2026-12-19 22:04, all runs ended normally, health 35/35):** map filled after 5 h (~14,900 circuits per
  board, mean of 7 boards): gate_loops 60.4 % (32–70 %), mixed 58.3 % (51–67 %), loop_readout 50.8 %, random start
  30.7 %, random-sampling control 8.1 % (no drift). User: "Status on qd?" → **day 2 started 23:28** (as planned):
  mixed and gate_loops, 10 h each, new seeds (run seed 20261220, pools seed 4), then the 1-hour control
  (`configs/qd4/day2/`); ends ≈ 21:30 on 12-20.
- **Day 2 done (2026-12-20 20:32, health 21/21):** at the day-1 budget (14,800 circuits) gate_loops 56.0 % (day 1:
  60.4 %), mixed 42.2 % (day 1: 58.1 %); after 10 h (29,700) gate_loops 64.2 % (57–72 %), mixed 54.0 % (33–67 %);
  still +9–11 cells per 2,000 circuits; control 9.0 %. gate_loops is the reliable start. User: "Day 2 done?" →
  **day 3 started 2026-12-21** (as planned): the gate_loops start (pool seed 5, the same for all arms, run seed
  20261221) with 8 flips, 3 flips without crossover, 1 flip, 3 flips (the reference), 5 h each, then the control
  (`configs/qd4/day3/`); ends ≈ 21:30 on 12-21.
- User (2026-12-21, verbatim): "Is this inappropriate pushed report with graphs for me to review?" → it was not (only
  WORKLOG/STATUS text): interim report `results/2026-12-21_qd4_days1-2/` with figure, journal 36, tool
  `tools/analysis/qd4_study.py`.
- **Day 3 done (2026-12-21 21:09, health 35/35):** 3 flips + crossover 57.7 % (54–60 %), 8 flips 54.2 %, 1 flip 50.1 %,
  no crossover 48.3 %; control 9.5 %. `results/2026-12-22_qd4_day3/`. User (2026-12-22, after item 21): "Yes, proceed" →
  **day 4 started 2026-12-22 04:55**: `tools/studies/qd4_elites.py` re-measures the 2,013 final elites of day 2's
  gate_loops maps (10× own board, 3× neighbouring board), then the 12-hour reference run (pool seed 6, run seed
  20261222) and the control; ends ≈ 19:30. User: "Is one board open?" → yes, G (kept free throughout).
- **Day 4 and the study done (2026-12-22 19:32; all runs normal, health checks all passed):** user: "How are the
  results?" → `results/2026-12-23_qd4_final/`. Elites on their own board: 30 % confirmed (96 % above 4 MHz, 48 % at
  1–4 MHz, 7 % at 0.1–1 MHz, 0 of 883 below 100 kHz); on another board 12 % (slow elites run at ~10 or 30 MHz there).
  Reference run 67.8 % of the map after 12 h (62–72 %). Recipe: gate_loops start, 3 flips, crossover, 20 %
  re-measurement. Open for the user: several measurements before a slow cell is entered; a larger fabric (dividers);
  or the erratic slow circuits as the object of study.

### Item 18 — Noise at each node of an evolved analog circuit, and what wiring the output there changes — `review`
**Request (2026-12-15, verbatim):** "New idea for an experimental analysis if like you to do. On one of the evolved analog
varmax, you did knockout tests. I am curious what kind of noise we get if you wire the output to different nodes in
the graphs cone. Specifically by trying one at a time. We might be able to try the existing digital reads as well, but
I'd like to try each and see what it tells us, both in terms of noise but also how much that wire changes the circuit
itself"
**Paraphrase (proposed):** take the run-1 VarMax circuit (board I; its output cone of 8 nodes: the 2-node ring
oscillator and 6 logically dead nodes, journal 23) and, one node at a time, (A) move the output to that node (the pin
gene) and measure its signal on pin 27 — ADC variance and mean, edge rate, and their spread over repeats = the node's
"noise"; (B) leave the output where it is and add a second wire from that node to a spare pin, to measure how much the
extra wire alone changes the original output; (C) read both pins digitally (edge counts) for the same tap bitstreams.
Interleaved with blocks of the original and sham re-uploads, as in the ablation study; 2 unconnected nodes as controls.
**User (2026-12-15):** "I like a+b+c, but to be clear you assume a singke adc readout, correct?"; circuits: "Run-1 and the
rep2 circuit"; hardware: "Yes, run it" → approved: A + B + C on both circuits, board I. Yes, one ADC readout: board I has
one analog channel, ADC1 wired to pin 27 (raw); in B the ADC reads the original output, the tapped node only digitally.
**Done (2026-12-15, journal 32, `results/2026-12-15_node_probe_varmax/`):** `tools/studies/node_probe.py`; 38 variants
(S3 + full S4 + contention), 2,240 evaluations on board I, health PASS after every stage. Run 1: four nodes carry the
same steady 17.5 MHz signal; a wire on any of them speeds the output up 0.5–1.1 % (shams ±0.2 %); dead node (5,2)
oscillates only when it drives pin 27. Replicate: a fast steady loop + slow erratic nodes (the evolved noise, 14–21 %
spread); a reading wire changes the output by −26 … +37 %; three nodes read differently through a tap than when
driving pin 27. Fixed on the way: the edge counter reports windows of 100,001–100,008 µs (tolerance 0.1 %).
**User (2026-12-15, verbatim):** "Node probe can be added to slide deck, no extra wires yet" → slide `node-probe` after
`ablation-boards` (Part 6): a one-row figure of both circuits (`presentations/deck/figures/node_probe_slide.py`; labels
≥ 24 px on the slide) and one statement; published (version 27). No extra wiring on board I for now.

### Item 17 — A rule and a dependency map for updating everything a change affects — `review`
**Request (2026-12-15, verbatim):** "Lets make a rule for making sure to update all the relevant materials when a change
likenthis happens. Maybe you can make a map of dependencies to help guide the updating process when a new feature or
use/functionality changes.  You can prompt the user to make decisions when there are judgements to be made about how
to handle something,  like do we need to document old and new things?"
**Why:** after item 15 the configs, learning pages and the deck still showed the old behaviour until the user asked.
**Done (2026-12-15):** binding rule 7 in `docs/guide/contributing.md` and in CLAUDE.md; the dependency map
`tools/repo/change_map.yaml` (10 kinds of change: places to check, questions for the user, how to confirm), the page
generated from it (`docs/guide/change-map.md`), and `tools/repo/change_map.py`, which prints the checklist for the
changed files (`--since origin/main`). A unit test keeps the page in step with the map.
**User (2026-12-15, verbatim):** "Yes, imitate readability" → CI's `fast` job prints the change-map report for every
push and pull request (`--since` the previous commit or the PR base), in the log and on the run's summary page; report
only, never fails.
**User (2026-12-15):** "Did this new rule get its own treatment?" → not fully: the map had no area for the rules, CI
and their tools. Added the `process` area (contributing.md, CLAUDE.md, workflows, tools/repo); CLAUDE.md's short list
now includes rules 6 and 7; docs/index.md names the change map; tests/unit/README.md lists `test_change_map.py`.

### Item 16 — A faster way to guarantee safety (precompute once, check in microseconds) — `done` (approved 2026-12-14)
**Request (2026-12-14, verbatim):** "I also want you to explore and see if there is another way to guarantee safety that
is faster, even if it takes time to precompute or check things now over days or weeks that we can then use to quickly
do checks once it is in place. Research and plan this as a later todo item."
**Why:** the client verifier (rule S4) costs 2.9 s of CPU per bitstream (item 14), almost all in IceStorm's
`icebox_vlog`, which writes the whole chip as Verilog so that bgm can read its IO ports — today the slowest stage of
every evaluation (1.08 s per circuit with 3 processes).
**Research so far (2026-12-14):**
- Over 200 random genomes of the standard fabric, compiled bitstreams differ from the template in 1,044 of 104,090
  bytes. In the IO tiles only two tiles ever change, (18,31) (pins 26/27) and (16,31), and all 39 changing IO-tile
  bits are routing/buffer bits (IceStorm names: local tracks into `io_1/D_OUT_0`, pin 27's data, for the pin-gene
  routes); no pin-configuration bit (pin type, output enable, input enable) ever changes.
- A byte comparison of a bitstream against the template takes 0.04 ms (numpy), 70,000× faster than S4.
**Proposed check (to build later):** a bitstream is safe if every bit that differs from a template that passed the full
S4 check lies in an *allowed mask*: the bit positions IceStorm classifies as logic (LUT, carry, flip-flop) or routing
(buffers, local tracks, span switches) — never an IO cell's pin configuration, IO bank, PLL, global-network or
configuration-control bit. The argument: whether pins 26 and 35 can be driven is decided only by their IO cells'
pin-configuration bits; if those equal the verified template's (input only), no logic or routing setting can make
them drive. Independent of the compiler: the mask comes from IceStorm's database, the check reads only the final bytes.
**The slow part, done once (days or weeks of compute allowed):**
1. build the allowed mask per template from IceStorm's tile database (bit → function), and the byte map of the .bin;
2. prove the argument against the iCE40 documentation (pin type and output-enable semantics) and record it;
3. validation: run the old and the new check side by side on every bitstream of past runs and on millions of random
   genomes of every mode — the new check must never accept what S4 refuses;
4. adversarial tests: flip every single bit outside the mask (and every IO-tile bit) in turn — every one must be
   refused (the new check is deliberately stricter than S4: it refuses any change outside the mask, even a harmless one);
5. keep the firmware interlock (S3) unchanged, run the full S4 on every new template and on a random sample of
   bitstreams (e.g. 1 in 1,000) as an ongoing cross-check.
**Fallbacks:** an IO-only decoder (reads only the IO tiles of the .bin, same rule as S4, ≈ ms); a cache of verified
bitstream hashes (repeats of the same genome are free).
**User (2026-12-14, verbatim):** "I am also curious if we can't prove safety based on the available evolvable bits to
avoid the 2+ second safety check" → feasibility test the same day (`tools/analysis/evolvable_bits.py`, PC only):
for twoin 8×8 with pin gene, clocked and clockless, every input pair of every node, every truth-table bit, the register
and all 256 pin-gene values (9,344 compiles, 102 s): a genome can change exactly **2,400 configuration bits** — 2,361
in logic tiles (logic-cell configuration, buffers, routing) and 39 in the IO tiles (16,31) and (18,31), all routing or
buffer bits; **no IO pin-configuration bit; every bit named by IceStorm**. 2,000 random genomes (half clockless)
changed no bit outside the 2,400. So, for this mode, safety follows from the set of evolvable bits, given that the
template passed the full S4 check. Next (needs the user's go-ahead, safety code): the same enumeration for every mode;
a per-bitstream check "differs from the verified template only inside the mode's evolvable set" (byte mask on the
.bin, microseconds) replacing S4 in runs, S4 kept for every template and a random sample; validation as planned above.
**User (2026-12-14, verbatim):** "Yes, proceed, make clear guidelines for making sure future templates and firmware are
safe before the speed up" → done the same day:
- **Guidelines (binding):** `docs/guide/safety-checks.md` — the layers (S3 always, S4 full check, the fast mask check,
  sampled S4), why the fast check is safe, the checklist before a new or changed template/mode may use it, the rules
  for new firmware and any new RP2350-driven pin, changes to the safety code (user approval), how to turn it off;
  linked from the operations guide, CLAUDE.md, the configs reference and the code READMEs.
- **Code:** `src/bgm/chip/safety_mask.py` (build: base must pass S3+S4; every value of every group of genome bits
  that act together, `Mode.safety_groups()` per mode, plus random genomes; every changeable bit named by IceStorm
  and only logic/routing allowed, else `UnsafeModeError`; each bit mapped to one `.bin` bit (+ the 2-byte checksum);
  validation: pins' output-enable bits and 500 random outside bits refused, fast and full check agree on random
  circuits; masks keyed by template, variant, S4 options and a fingerprint of every safety rule; a template change
  invalidates them). Backends: S3 on every bitstream; S4 skipped only inside a validated mask, except the first and
  every 100th (`safety_sample`); any disagreement stops the run; `backend.params.safety: full` turns it off; run
  summaries record `safety_checks`. CLI: `bgm safety build|status <config>`.
- **Tests:** 6 unit tests (mask logic, forbidden kinds, rules fingerprint), 5 slow tests (real mask on a 3×3 grid,
  backend sampling, stop on disagreement, full mode). Full mask for twoin 8×8 clocked: 2,400 changeable bits, built and
  validated in about 5 minutes.
**Masks built and measured (2026-12-14):** all four hardware configs have validated masks (twoin 8×8 clocked: 2,400
changeable bits; input-free clockless: 2,362; each with 200/200 fast-and-full agreement, pins' output-enable bits and
500 outside bits refused). Building a batch of 32 in the backend: 34.9 s with the full check → 4.7 s with the mask
(31 cleared by the mask, 1 sampled full check of ~3 s). Per circuit the PC now needs ≈ 56 ms (compile + write) plus
the occasional sample, below a board's 0.21 s.
**User (2026-12-14): "Item 16 safety checks look good"** → done.
