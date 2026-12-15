# tests/unit — fast tests of single parts of bgm

**What lives here.** Tests that need only Python (no FPGA tools, no boards) and finish in about 30 seconds together.
They run on every push (CI job `fast`) and must pass before every commit. Each file tests one area of `src/bgm/`.

| File | What it checks |
|---|---|
| `test_package.py` | smoke test: the package and every subpackage import, the version is right, `bgm info` runs and reports the library versions |
| `test_config_runner.py` | config validation (wrong keys and impossible combinations are refused), the run recorder, and a complete simulated run including checkpoint and resume |
| `test_algorithms.py` | every search algorithm follows the ask/tell contract (it proposes genomes, receives their scores), is deterministic for a seed, makes progress on a toy problem (OneMax: maximise the number of 1 bits), and the quality-diversity archives fill correctly |
| `test_tasks.py` | the digital tasks (delay line, sequence detection, …): target outputs, which cycles are scored, stimuli per seed, scores |
| `test_pulsecount.py` | the target-frequency task: the measurement header sent to the board, frequencies per window, fitness ordering, when it counts as solved, config checks, seeding from earlier genomes |
| `test_tone_analog.py` | the analog tone task (Thompson's tone discriminator): tone sequences, fitness variants, the simulated pipeline |
| `test_phenotype_models.py` | the layer between genome and circuit: how each mode decodes a genome (`twoin`, the output-pin gene, the grid modes, `zigzag`, `thompson`), and the cycle-by-cycle circuit model used by the `sim` backend (register timing, finding combinational loops, fast model = reference model) |
| `test_references.py` | the hand-built reference circuits (controls that show a task is solvable in a mode) solve their tasks in the model |
| `test_ablation.py` | ablation analysis: knocking out single nodes of an evolved circuit, classifying their role, and the statistics |
| `test_bram.py` | patches and the bitstream checksum (`chip/bram.py`): the CRC-16 icepack writes, patches that rebuild exactly the target, malformed patches refused, a consistent stored BRAM layout |
| `test_change_map.py` | the dependency map of rule 7 (`tools/repo/change_map.yaml`): well formed, its page `docs/guide/change-map.md` generated and current, a firmware change brings up the firmware area and the questions for the user |
| `test_deck_slides.py` | every deck slide is well formed (one `<section>` named like its file, all tags balanced) and listed in `deck.json` — the deck's viewer does not forgive a stray closing tag |

Run: `pytest -m "not slow and not hw" -q` from the repository root (see [`../README.md`](../README.md)).
