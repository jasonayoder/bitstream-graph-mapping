# ctrnn/ — CTRNN compiler for the pico2-ice (kept separate from bgm)

Everything about the CTRNN work lives in this folder: notes now, code and tests later (user's instruction,
2026-12-09). Nothing CTRNN-specific goes into `docs/`, `src/bgm/`, `tools/`, `TODO.md` or other shared files. The
only mention outside this folder is one row in `docs/index.md` that points here.

## Status (2026-12-09)
Planning only: no code, no hardware runs. Waiting for the user's answers to decisions D1–D8 and D10 in the plan.

## Contents
| Path | What |
|---|---|
| `notes/01_PLAN.md` | review of what we have, chip resource budget, decisions needed, test ladder, Broccoli review |

## Working rules
- New CTRNN files go here. Notes are numbered inside `notes/` (01, 02, …), independently of `docs/history/`.
- Files outside `ctrnn/` are not edited for this work. Assumption to confirm with the user: code here may import
  the `bgm` package and read `refs/`, `build/` and the bgm docs.
- Anything this work needs changed outside the folder (a firmware state, the interlock, tool installs, downloads)
  is proposed to the user first.
- Hardware rules are the repository's: `docs/guide/operations.md` is binding; boards only through iCEFARM.
- Commits for this work contain only paths under `ctrnn/`: other sessions work in the rest of the repository.
