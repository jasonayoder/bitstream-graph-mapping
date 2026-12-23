# tools — command-line scripts around the bgm package

**What lives here.** `bgm` (in `src/bgm/`) is the library and the `bgm run` command that evolves circuits. The scripts
here do everything *around* a run: check that a board measures correctly, study an evolved circuit (knock parts out,
compare boards), draw figures, reproduce problems, and keep the lab computer and the repository healthy. None of them
involves an AI agent: every decision rule and threshold is on the command line or in the script.

**Conventions.** Run them with the Python of your virtual environment (`python tools/<folder>/<tool>.py …`); each
script's docstring (the first lines of the file) has its exact usage. Tools that use **hardware** reserve boards
through iCEFARM (never the serial port directly), accept a board letter (`I`) or a serial, check every bitstream before
sending it (it must not drive the pins the RP2350 drives — safety rules in
[docs/guide/operations.md](../docs/guide/operations.md)), and run a board health check at the end. Ask before using
boards. Lab start-up and recovery scripts are in [`lab/yatima/`](../lab/yatima/README.md); firmware build and test
scripts are in [`firmware/`](../firmware/README.md).

## Folders
| Folder | What it is for | Tools |
|---|---|---|
| [`hardware_checks/`](hardware_checks/README.md) | Does a board measure correctly? The board health check, and quick checks of one measurement path with known circuits and known answers. | `health_check`, `hw_adc1_check`, `hw_varmax_smoke`, `pulsecount_check`, `zlp_check` |
| [`glados/`](glados/README.md) | Packaging bgm as a GLaDOS experiment (zip, launcher, example configs). | `build_zip`, `glados_main` |
| [`studies/`](studies/README.md) | Experiments on evolved circuits beyond a plain run: knockouts, drift-proof replication, cross-board comparisons, re-measurements, the task suite. | `ablation`, `interleaved`, `build_pair_knockouts`, `proxy_study`, `validate_archive`, `hw_varmax_remeasure`, `hw_suite`, `cross_board_genomes`, `cross_board_knockouts`, `hw_retest_elites_seq10`, `node_probe`, `ring_oscillators`, `divider_chain`, `seed_pools`, `remeasure_candidates`, `qd4_elites`, `divider_fabric` |
| [`analysis/`](analysis/README.md) | Offline (no hardware): figures, algorithm sweeps in simulation, warm-start pools. | `plot_twoin_circuit`, `plot_qd_archive`, `plot_ablation_maps`, `draw_analog_wiring`, `sweep_sim`, `build_qd_seed_pool`, `slow_osc_features`, `qd_coverage`, `seed_study`, `seedgen_study`, `qd4_study` |
| [`debugging/`](debugging/README.md) | Reproducing and diagnosing problems. | `hang_repro` |
| [`host/`](host/README.md) | The lab computer itself. | `hw_guard.sh`, `memchk` |
| [`repo/`](repo/README.md) | The repository: documentation site, readability rules and the change map (what to update when something changes). | `readability_check`, `mkdocs_hooks`, `change_map` |
| [`firmware_trials/`](firmware_trials/README.md) | Historical: scripts from the firmware development trials of 2026-11 (route A/B tests, test-set builders). | `route_a`, `route_b_test`, `make_fwtests`, … |

## "I want to …"
| … | Use |
|---|---|
| see what an evolved circuit looks like | `analysis/plot_twoin_circuit.py` |
| find out which parts of an evolved circuit matter | `studies/ablation.py auto`, then `studies/interleaved.py` to confirm small effects |
| check that a board works at all (after every hardware step) | `hardware_checks/health_check.py` (or `tools/hardware_checks/health_check_serial.sh`) |
| check a board's ADC / frequency counter / USB output | `hardware_checks/hw_adc1_check.py`, `pulsecount_check.py`, `zlp_check.py` |
| check that a QD archive is not full of lucky measurements | `studies/validate_archive.py`, then `analysis/plot_qd_archive.py --validated` |
| compare algorithm settings cheaply | `analysis/sweep_sim.py` (simulation) |
| run the whole digital task suite on several boards | `studies/hw_suite.py` |
| check the lab computer before a long hardware run | `host/hw_guard.sh` |
| see how far the repository follows the documentation rules | `repo/readability_check.py` |

## Old paths (before 2026-12-12)
Older journal entries and run logs cite the tools by their old location `tools/<name>`. Each tool kept its file name:

| Old | New |
|---|---|
| `tools/hw_adc1_check.py`, `hw_varmax_smoke.py`, `pulsecount_check.py`, `zlp_check.py` | `tools/hardware_checks/…` |
| `tools/ablation.py`, `interleaved.py`, `build_pair_knockouts.py`, `proxy_study.py`, `validate_archive.py`, `hw_varmax_remeasure.py`, `hw_suite.py`, `cross_board_genomes.py`, `cross_board_knockouts.py`, `hw_retest_elites_seq10.py` | `tools/studies/…` |
| `tools/plot_twoin_circuit.py`, `plot_qd_archive.py`, `plot_ablation_maps.py`, `draw_analog_wiring.py`, `sweep_sim.py`, `build_qd_seed_pool.py` | `tools/analysis/…` |
| `tools/hang_repro.py` | `tools/debugging/hang_repro.py` |
| `tools/hw_guard.sh`, `memchk.py` | `tools/host/…` |
| `tools/readability_check.py`, `mkdocs_hooks.py` | `tools/repo/…` |
| `firmware/health_check_serial.sh`, `health_check.sh` | `tools/hardware_checks/…` |
| `firmware/route_a.py`, `route_a_step.sh`, `route_b_test.py`, `make_fwtests.py`, `make_discovery_tests.py`, `varmax_test.py`, `icefarm_v2_client.py`, `stress_build.sh` | `tools/firmware_trials/…` |
