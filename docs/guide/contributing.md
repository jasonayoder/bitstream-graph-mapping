# Development rules: write for the next person

These rules apply to everything added or changed in this repository, by people and by AI agents alike (agents get
the short version in `CLAUDE.md`). They were set by the project lead on 2026-12-12.

## Who we write for
Assume the reader is an **undergraduate who understands one small piece** — a Python function, a firmware loop, a
YAML file — but not how it fits into the whole. Everything we write should let that person answer three questions
without asking anyone:

1. **What is this?** (in plain words, not in project jargon)
2. **Why does it exist / why does it matter?** (what would break or be impossible without it)
3. **How does it connect?** (what uses it, what it uses, and where it sits in the pipeline:
   genome/graph → mode → bitstream → iCEFARM → board → result → task score → algorithm)

If a sentence only makes sense to someone who was there when it was written, rewrite it.

## The rules

### 1. Every folder has a `README.md`
It states the **purpose of the folder as a whole** (one short paragraph: what lives here, why, how it relates to the
neighbouring folders) and gives a **one-line summary of every file** (and subfolder). For documentation folders built
by MkDocs, `index.md` plays this role.
```markdown
# modes — how a genome becomes a circuit on the fabric

A *mode* defines one way of turning a genome (the evolved description) into a concrete circuit for the iCE40 fabric:
which tiles are used, how nodes connect, where the input and output pins are. The algorithms only see genomes;
the backends only see bitstreams; the mode is the translator between them (see docs/reference/architecture.md).

| File | What it does |
|---|---|
| `base.py` | the interface every mode implements (decode, template, constant/wire genomes) |
| `twoin.py` | two-input LUT nodes on a grid, the main mode used in hardware runs |
| `lutgrid.py` | ... |
| `thompson.py` | ... |

```

### 2. Every file states its purpose at the top
The first lines of a file say what it is for and where it fits. In Python this is the module docstring; in C/C++,
shell, YAML and other files a comment block.
```python
"""Genetic algorithms (microbial tournament GA, Thompson-style generational GA, ...): the evolution loops.

The scheduler calls `ask()` for genomes to evaluate and `tell()` with their fitness; nothing here touches hardware,
so the same algorithm runs in simulation and on boards. Quality-diversity search (MAP-Elites) is in qd.py."""
```
```c
/* timed-analog-measurement: runs one evaluation of an evolved circuit on the pico2-ice for the analog tone task.
 * Receives a bitstream over USB, loads the FPGA, drives a tone into FPGA pin 26, measures pin 27 and reports the
 * result line the iCEFARM worker parses. Built by firmware/timed-analog-measurement/build.sh; flashed by the iCEFARM worker. */
```
```yaml
# Hardware run: evolve a frequency-generating circuit (pulse-count task) on one board, no input, no clock.
# Every option is explained in configs/README.md.
```

### 3. Every function, method and class has a docstring
Say **what it does and why it matters** — the "why" is the part readers cannot recover from the code.
(Illustrative example.)
```python
# not enough
def settle(self, n):
    """Settle the network n times."""

# good
def settle(self, n):
    """Propagate signals through the combinational network n times so outputs reach a steady value.
    Needed because evolved circuits may contain feedback loops; the simulator must iterate until the outputs stop
    changing (or report that they oscillate) before comparing them with the hardware."""
```
Short is fine for obvious helpers ("Return the board serial for a letter from lab/yatima/boards.yaml."), but every
function gets one. Dunder methods (`__init__`, …) are covered by the class docstring.

### 4. Never cite only a number or a code
Not `S4`, `H7`, `decision 11` or `docs/history/18` on their own: add the meaning in words and, where useful, a link —
"the client-side bitstream check (safety rule S4, docs/guide/operations.md)", "decision 11 (algorithms: DEAP and
pyribs)", "journal 25 (VarMax replicate and interleaved ablation)". A reader must understand the sentence without
opening the reference. Every code, decision and journal entry has its name in the
[glossary](../reference/glossary.md); use those names.

### 5. Keep the explanations true
Change the README, the file header and the docstrings **in the same commit** as the code they describe. Stale
documentation is worse than none.

### 6. Every results folder explains its experiment
A folder in `results/` is read by people who were not there — often on a phone, on GitHub. Its `README.md` follows
[`results/TEMPLATE.md`](../../results/TEMPLATE.md): the **question** (what we wanted to know and why), the **setup**
(boards by letter, firmware, config, how it was run, how long), the **result** with the figures **embedded**
(`![what it shows](figure.png)`) and the key numbers, the **conclusion** (what it means, what it does not show), and
the **files** of the folder, one line each, with a link to the journal entry for the full story. Write it in the
same commit as the results; add a row to `results/README.md`. For an ordinary `bgm run`, `bgm results` writes the
folder and the README from the data ([using bgm](using-bgm.md#writing-up-a-run)); you write the conclusion.

### 7. Update everything that depends on a change
A change of behaviour — a firmware version, a new option or default, a new measurement, a safety rule, a renamed
path — is quoted in many places: READMEs, configs, learning pages, figures, slides, STATUS. Before such a change is
called done, **every place that depends on it is checked and updated in the same piece of work**, guided by the
[change map](change-map.md) (`python tools/repo/change_map.py` prints the checklist for the files you changed;
`--since origin/main` for everything not yet pushed). Where the map lists a judgement call — keep the old description
or replace it, new default or option, production or trial, re-measure or keep dated numbers, republish now or later,
keep old configs working — **ask the user** with a recommendation rather than deciding silently. Results folders are
never rewritten; new numbers go in a new folder or the journal. When a place that depends on a change is missing from
the map, add it to `tools/repo/change_map.yaml` (and regenerate the page with `--write-page`). CI prints the same checklist
for every push and pull request, in the log and on the run's summary page (report only, like the readability check).

## Checking the rules
`tools/repo/readability_check.py` measures how far the repository follows rules 1–3 (folder READMEs, file headers,
docstrings) over the files tracked by git (`legacy/` excluded):
```bash
python tools/repo/readability_check.py          # summary per area
python tools/repo/readability_check.py --list   # every missing README, header and docstring
python tools/repo/readability_check.py src/bgm/modes --strict   # exit code 1 if anything is missing there
```
CI runs it on every push in **report-only** mode (it never fails the build), followed by the change-map report of rule 7
(`tools/repo/change_map.py --since <previous commit>`, also on the run's summary page). Baseline on 2026-12-12: 114 folders
without a README, 53 files without a header, 708 functions without a docstring — WORKLOG items 1–8 work these down;
once an area is clean, it can be switched to `--strict` in CI so it stays clean.
