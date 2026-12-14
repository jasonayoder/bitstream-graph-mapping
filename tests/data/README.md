# tests/data — fixed data the tests compare against

| File | What it is |
|---|---|
| `legacy_reference.json.gz` | Outputs of the retired legacy research code (`legacy/`), captured once on 2026-12-12: logic-tile tables, the IO template, the routing graph, routes to/from the pins, tracer results, interlock verdicts, and the `twoin`/`thompson` templates with sample genomes and their simulated outputs. The slow equivalence tests (`tests/slow/test_chip_equivalence.py`, `test_mode_twoin.py`, `test_modes_more.py`) check that bgm still reproduces them bit for bit — without importing `legacy/`. Format and helpers: `tests/slow/_legacy_reference.py`. |
| `capture_legacy_reference.py` | The script that produced the file above (it ran the legacy half of each original test). It needs `legacy/` (archived: tag `legacy-final`), arachne-pnr and the legacy templates in `build/`, so it cannot run once `legacy/` is gone; it documents how every reference value was made. |
