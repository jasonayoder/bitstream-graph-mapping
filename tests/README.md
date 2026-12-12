# tests — automatic checks that bgm still does what it should

**What lives here.** The test suite of the `bgm` package, run with `pytest`. It is split by cost and by what a test
needs, because some checks take milliseconds and others need the FPGA tool chain or real boards:

| Folder | Kind | Needs | When it runs |
|---|---|---|---|
| [`unit/`](unit/README.md) | **fast** tests of single parts (algorithms, tasks, configs, the circuit model, the runner) | Python only | on every push (CI job `fast`) and before every commit |
| [`slow/`](slow/README.md) | **slow** offline tests: build real bitstreams and check them bit by bit, compare with the retired research code's frozen outputs, run the hardware backends against a fake board server | IceStorm / yosys (installed in CI) | nightly (CI job `slow`) and after changes to the chip, routing or mode code |
| [`hw/`](hw/README.md) | **hardware** tests on real boards through iCEFARM | a free board and the user's go-ahead | never automatically; by hand after firmware or worker image changes |
| [`data/`](data/README.md) | fixed data the slow tests compare against (the frozen legacy reference) | — | — |
| `test_configs_documented.py` | fast: every config option is documented in `configs/README.md`, and every example config in `configs/` and `examples/` is valid | Python only | with the fast tests |
| `test_readability_check.py` | fast: tests of `tools/repo/readability_check.py`, the tool that measures the development rules (README per folder, file headers, docstrings) | Python only | with the fast tests |

**Why it matters.** bgm turns genomes into FPGA bitstreams that are sent to real boards. A wrong bit can mean a
circuit that differs from what the model predicts — or, in the worst case, a design that drives a pin the
microcontroller also drives. The tests make sure that every change keeps the bitstreams, the model and the safety
checks exactly right, and that experiments stay reproducible.

**How to run** (from the repository root):
```bash
pytest -m "not slow and not hw" -q          # fast suite (~30 s): what CI runs on every push
pytest -m slow -q tests/slow                # slow suite (minutes): what CI runs nightly
BGM_HW_SERIAL=<serial> pytest -m hw tests/hw -x   # hardware stages: only with the user's go-ahead (see hw/README.md)
```
The markers `slow` and `hw` are declared in `pyproject.toml`; tests carrying them are skipped unless selected.
Before pushing, also run `ruff check src tests` and `ruff format --check src tests` (docs/guide/contributing.md).

**How it connects.** The tests import `bgm` from `src/` (editable install). Hardware tests use the same backends as
`bgm run`, so a passing hardware stage means real experiments work end to end. CI is defined in
`.github/workflows/ci.yml`.
