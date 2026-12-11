# Legacy research code (read-only)

The original research code that came before the `bgm` package (moved here from the repo root and `tone/` on
2026-12-11, milestone M8; the live runs r2c / r2n / d8a were retired). `bgm` reproduces its compiler, modes and
templates bit for bit; `tests/slow/` checks that equivalence against these files, so keep them runnable.

| Path | What | Journal |
|---|---|---|
| `graph_asc.py`, `span_route.py`, `experiment_lib.py` | graph → .asc → .bin compiler, local + span routing | history/02, 03 |
| `experiment.py`, `run.sh`, `REPORT.md` | tile-replication experiment (yosys/arachne seed) | history/01 |
| `tile_anatomy.py`, `TILE_ANATOMY.md` | bit-level tile anatomy | history/01 |
| `grid_study.py` | grid-mode routability study | history/13 |
| `pulse_test.py`, `pulse_run.py`, `batch2.py`, `batch3*.py`, `full_fabric_test.py`, `analyze_rejections.py` + `*.md` | hardware batches and offline checks | history/04–06 |
| `tone/` | tone-discrimination stack: designs, firmware clients, fitness, Thompson / two-input / fabric modes, the legacy GA runs (`evolve*.py`, `continuous*.sh`) | history/09, 12–15, 17 |
| `design/` | Verilog seed + pin constraints used by `experiment.py` | history/01 |

Paths: scripts compute their directory as before, so `legacy/build` and `legacy/firmware` are symlinks to the repo-root
`build/` (run data, not in git) and `firmware/`. The journal (`docs/history/`) quotes the old paths (`tone/...`,
repo-root `*.py`). The legacy checkpoints of r2c / r2n / d8a stay in `build/evolve/`.
New work belongs in `src/bgm/`, never here.

**Still in use:** the board health check (`firmware/health_check_serial.sh`, also called by `bgm` at the end of every
hardware run) runs `legacy/pulse_run.py` on `build/fwtest/recovered.json` (the ring16 reference). Keep both.
