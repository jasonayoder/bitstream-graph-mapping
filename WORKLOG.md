# Work log (the user's TODO list and its progress)

Read this right after `STATUS.md` at the start of every session, and after any context compaction. It holds the
user's TODO list **verbatim**, my paraphrase of each item (what and why) with the user's approval, and the progress of
each item (commits, tests, review). `STATUS.md` stays the current-state page; this file is the queue.

## Process (agreed with the user, 2026-12-12)
1. The user's list is pasted below **verbatim** (section "The list, as given") before any work starts.
2. For each numbered item I write a paraphrase — **what** the user wants and **why** — and ask for approval.
   Work on an item starts only after its paraphrase is marked **approved** (with the date and any corrections).
3. Each numbered item gets **at least one separate commit**, made only after the test suite passes:
   `ruff check src tests tools`, `ruff format --check src tests tools`, `pytest` (unit tests), `mkdocs build --strict`
   when docs change, and the hardware or slow tests the item touches (hardware only with the user's go-ahead).
   Commit messages start with `[item N]`.
4. When an item is complete: push, record the commits here, and ask the user to review, with a web link to the
   repository folder in question (`https://github.com/jasonayoder/bitstream-graph-mapping/tree/main/<folder>`).
5. Review feedback becomes follow-up commits on the same item; the item is closed when the user says so.

Status values: `paraphrase pending approval` → `approved` → `in progress` → `in review` → `done`.

## Item 0 — tone4 becomes the official default (started 2026-12-12, before the list; the user's request)
Request (verbatim): "Please proceed with the work on the tone4s becoming the official default. Go ahead and complete the
Tone regression checks. Then Promote it: rename it tone4, give it its own image tag, and make it the default override.
Do the same same fix to stream2 and pulse_count_v2. Verify it works for all the adjusted firmware. Then create a report
for me to share with iCEFARM and how the code can be updated and separately the same for TinyUSB"

Status: **in progress**. Steps:
- [ ] tone regression on board I with tone4s (R1 H4 gpout ✔, R2 H4 pwm — rerun needed (harness error), R3 H11 ✔,
      R4 ADC1 ✔ health, R5 VarMax smoke, R6 pulsecount_check vs tone3 reference) — `runs/tone_regression_tone4s.log`
- [x] firmware built offline: `tone4_fw` with TX_SAFE as default (deployed build = `tone4_t1d`), `stream3_fw`
      (= stream2 + fix), `pulse_count_v2` variant `s3f` (= s3e + fix; s3e from the changed source differs from the
      deployed s3e only in the build date) — outputs in `firmware/out/txsafe/` (not in git)
- [ ] reproducibility + host tests for tone4_t1d, stream3_t1d, s3f
- [ ] stream2 baseline: show the hang with exact line lengths (`tools/zlp_check.py stream`) on the current image
- [ ] image `…-diag1-tone4` (tone4 as `tone.uf2`) → apply, verify, default override
- [ ] image with stream3 + s3f → apply, verify each (zlp_check, H1/H6/H7 stream stages, pulse_count_v2 check)
- [ ] reports for iCEFARM and for TinyUSB (`docs/reports/`), journal 29, STATUS, lab docs; push; review link

## The list, as given
(not yet received)

## Items
(paraphrases will be added here)
