# Tools

Command-line scripts around the `bgm` package (run them from the repository root with `.venv312/bin/python`). Each
script's docstring has its usage. None of them involves an AI agent: rules and thresholds are on the command line.
Hardware tools reserve boards through iCEFARM, accept a serial or a board letter (`lab/<lab>/boards.yaml`), and run a
health check at the end. Lab start-up and recovery scripts are in [`lab/yatima/`](../lab/yatima/README.md).

## Analysis of evolved circuits (reusable)
| Tool | Hardware | What |
|---|---|---|
| `plot_twoin_circuit.py` | no | draw an evolved `twoin` circuit: node grid, output cone, functional core |
| `readability_check.py` | no | measures the development rules (docs/guide/contributing.md): folders without README, files without a purpose header, functions without a docstring; `--list`, `--strict` |
| `zlp_check.py` | yes | exact-result-line-length USB hang test for the `tone` and `stream` firmwares (journals 28/29) |
| `draw_analog_wiring.py` | no | J2/J3 header map with the 7 analog channels (`docs/figures/pico2ice_analog_channels.*`); `--check` verifies the pad table against the KiCad board file |
| `ablation.py` | yes | knockout study (`auto`: screen → group bisection → confirmation → report.md + figure); resumable |
| `interleaved.py` | yes | drift-proof knockout replication: every round measures all conditions in random order; `analyze` gives paired effects |
| `build_pair_knockouts.py` | no | build + verify (S3/S4) group knockouts (e.g. two nodes at once) for `interleaved.py` |
| `plot_ablation_maps.py` | no | figures: board × knockout matrix, fabric map, drift strip (journal 25) |
| `proxy_study.py` | yes/no | digital vs analog readout (offline / calibration with known square waves / cross-board); `calib_genome` = known-frequency test circuits |

## Oscillation, pulse count and QD
| Tool | Hardware | What |
|---|---|---|
| `pulsecount_check.py` | yes | checks the pulse-count measurement path: known frequencies, window lengths, dead circuits, repeatability |
| `build_qd_seed_pool.py` | no | warm-start pool (one genome per archive cell) from earlier runs' evaluations |
| `plot_qd_archive.py` | no | archive heat map (frequency × cone size, colour = consistency) + coverage/QD-score curves; `--validated` |
| `validate_archive.py` | yes | re-measure every elite with the held-out windows (winner's curse, mode switching); resumable |
| `hw_varmax_remeasure.py` | yes | re-measure a VarMax run's best genome n times |
| `hw_varmax_smoke.py`, `hw_adc1_check.py` | yes | smoke tests of the VarMax path and of an analog-wired board's ADC1 |

## Firmware hang investigation (journal 27)
| Tool | Hardware | What |
|---|---|---|
| `hang_repro.py` | yes | `exact` / `replay` / `soak` / `pairs` reproduction and `lengths` (constant 0 with stimuli that give exact result-line lengths — the deterministic hang test, journal 28), per-evaluation timeouts, automatic recovery (worker restart + health checks) and diagnostics (worker threads, raw-log tail) at each hang; `report` (also hangs by result-line length from the diag1 raw log) |

## Experiments and sweeps
| Tool | Hardware | What |
|---|---|---|
| `hw_suite.py` | yes | the user's digital task suite on several boards (one queue per board; journal 21) |
| `sweep_sim.py` | no | offline algorithm sweep over seeds and settings (sim backend) |

## One-off studies (kept for reproducibility of the journal)
`cross_board_genomes.py`, `cross_board_knockouts.py` (journal 24 §C tables), `hw_retest_elites_seq10.py` (journal 20).

## Documentation
| Tool | What |
|---|---|
| `mkdocs_hooks.py` | mkdocs hook: renders the repository pages (STATUS, lab/, examples/, …) in the site and turns links that leave `docs/` into site pages or GitHub links |

## Host checks
| Tool | What |
|---|---|
| `hw_guard.sh` | before hardware stages: no kernel segfaults since a reference time, enough free memory (defaults for yatima; journal 19) |
| `memchk.py <GB>` | user-space memory test (fill + compare patterns; expect 0 mismatches) |
