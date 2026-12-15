# Project instructions (bitstream-graph-mapping / bgm)

**Development rules (binding, user 2026-12-12; full text with examples: `docs/guide/contributing.md`).** Write for an
undergraduate who understands one small piece: every README, header and docstring says what the thing is, why it
matters and how it connects to the rest. (1) Every folder has a `README.md`: the folder's purpose + a one-line summary
of each file. (2) Every file states its purpose in a comment/docstring at the top. (3) Every function, method and class
has a docstring: what it does and why it matters. (4) Never cite only a number or code (S4, H7, "decision 11",
"history/18"): add the meaning in words. (5) Update READMEs/headers/docstrings in the same commit as the code.
(6) Every results folder explains its experiment (`results/TEMPLATE.md`). (7) Update everything a change affects
(change map, below).
Measure with `python tools/repo/readability_check.py` (report-only in CI).

- **Update everything a change affects (binding, user 2026-12-15; `docs/guide/contributing.md` rule 7):** before a change of
  behaviour (firmware, options/defaults, measurements, safety, modes, paths) is done, run `python tools/repo/change_map.py`
  (or `--since origin/main`) and check/update every place it lists — READMEs, configs, learning pages, figures, slides,
  lab docs, STATUS, WORKLOG, journal — in the same piece of work. Ask the user on its judgement calls (old vs new
  documentation, default vs option, production vs trial, re-measure vs dated numbers, republish now or later, old
  configs) with a recommendation. Missing dependencies go into `tools/repo/change_map.yaml`. CI prints the same report for
  every push (report only, like the readability check).
- Start every session (and after any context compaction) with `STATUS.md` (current state, roadmap) and `WORKLOG.md`
  (the user's TODO list verbatim, approved paraphrases, per-item progress and the review process), then `lab/yatima/README.md` (the local host, boards,
  iCEFARM images, start-up and recovery — the ONLY place for lab-specific knowledge), `docs/guide/operations.md`
  (hardware safety rules — binding) and `docs/decisions/` (authoritative decisions, currently 0001-bgm-v1).
- Keep `STATUS.md` current; record results as a numbered journal entry in `docs/history/` and keep summaries in
  `results/` (indexed in `results/README.md`). New lab facts go into `lab/yatima/` (board facts into `boards.yaml`).
- New work goes into `src/bgm/` (editable install; on yatima in `.venv312`), `tools/` (index in `tools/README.md`), `configs/`,
  `examples/`. The retired research code (`legacy/`) and the old decks were removed from `main` on 2026-12-14 and
  are archived on the branch `archive/legacy` (tag `legacy-final`); nothing uses them: the slow tests
  compare against their outputs frozen in `tests/data/legacy_reference.json.gz`, and the board health check is
  `tools/hardware_checks/health_check.py` (via `tools/hardware_checks/health_check_serial.sh`). `ctrnn/` is separate work with its own rules (`ctrnn/README.md`).
- WORKLOG items: when one is pushed for review or the user approves something, start the next approved item in the
  same turn without being asked (reviews run in parallel); never stop at "next I will start item N".
- Starting a run for the user: paraphrase their goal in one or two sentences, and after they confirm, write it into
  the config's `notes:` (it becomes the Question of the `bgm results` README). Write up runs with `bgm results`.
- Configs and tools name boards by letter (`lab/yatima/boards.yaml`); do not hard-code serials.
- Never open `/dev/ttyACM*` directly; boards are used only via iCEFARM, health check after every hardware step.
- FPGA designs must never drive FPGA pins 26 or 35 (RP2350-driven); every bitstream passes S3, and S4 or a validated
  safety mask. New templates, modes, firmware or safety-code changes follow `docs/guide/safety-checks.md` (binding)
  before they may use the fast check; changes to the safety code need the user's approval.
- The RP2350 die-temperature reading is contaminated by FPGA activity: never record or interpret it.
- Hardware runs, firmware or image changes and anything that re-flashes boards need the user's go-ahead.
- After a reboot iCEFARM does not start by itself: `lab/yatima/icefarm_up.sh` (plan) then `--go`. Never
  `docker compose up` without `-p icefarm` and the applied override.
- Keep CI green (GitHub Actions: `fast` on every push, `slow` nightly, `docs` strict build): run `ruff check`,
  `ruff format --check` and the unit tests on `src tests` before pushing; `mkdocs build --strict` after doc changes.
- The docs site runs on yatima at http://127.0.0.1:8008 (user service `bgm-docs`, live reload).
- Commit and push progress to `origin/main`; end commit messages with the attribution line. Push with the gh credential
  helper (`git config --global credential.https://github.com.helper '!/snap/bin/gh auth git-credential'`); never ask
  for or paste tokens.
