# timing/data — recorded timing runs

One folder per run of `../timing_test.py` (named `<date>_board_<letter>`), plus its console log. Each folder holds the
raw PC timestamps (`pc.json`, `board.json`), the per-evaluation stages joined with the worker's raw-line log and the
RP2350's own times (`evaluations.json`), the medians (`summary.json`, `RESULTS.md`), the timeline figure
(`timeline.png`) and the board's health check after the run (`health.txt`). The method and the findings are in
[`../README.md`](../README.md).

| Run | What |
|---|---|
| [`2026-12-14_board_E/`](2026-12-14_board_E/) | first run, full safety decode on every bitstream (kept as reference): board E, digital and analog, batches of 1/8/32, minimal and typical measurements |
| [`2026-12-14_board_A/`](2026-12-14_board_A/) … `_board_I/` (except E) | the same test on each other board, board side only (one prebuilt bitstream set) |
| [`2026-12-14_parallel/`](2026-12-14_parallel/) | all nine boards at once: 32 circuits per board per case (8 for analog 1.1 s) |
| [`2026-12-14_boards.log`](2026-12-14_boards.log) | the console output of the per-board and all-boards runs |
| [`2026-12-15_s8_digital_board_E/`](2026-12-15_s8_digital_board_E/s8.json), [`…_s8_analog_board_E/`](2026-12-15_s8_analog_board_E/s8.json) | the interlock test S8 on the disarmed production builds (digital v4 16/16, analog v5 14/14) |
| [`2026-12-15_patch_analog_board_E/`](2026-12-15_patch_analog_board_E/RESULTS.md) | analog patch uploads (timed-analog-measurement v5): full vs patch, 2 ms and 1.1 s windows |
| [`2026-12-15_model_check_board_E/`](2026-12-15_model_check_board_E/model_check.json) | production check: 48 circuits through bgm's backend, patch vs full vs the simulator; `repeat_4.json`: the 4 oscillating circuits run 6 times |
| [`2026-12-15_parallel_compile/`](2026-12-15_parallel_compile/result.json) | `../compile_parallel.py`: seconds to build 32 circuits with 1, 2, 3, 4 worker processes (no hardware) |
| [`2026-12-14_loader_board_E/`](2026-12-14_loader_board_E/RESULTS.md) | WORKLOG item 15, M3 (`../bram/loader/loader_trial.py`): run-time block-RAM writes with the BRAM loader — read-back at 125 kHz … 1 MHz, time per word (`loader.json`, `RESULTS.md`) |
| [`2026-12-14_patch_board_E/`](2026-12-14_patch_board_E/RESULTS.md) | WORKLOG item 15, firmware v4 (`../bram/patch_trial.py`): the interlock test S8 on the disarmed build (`s8.json`), then full vs patch uploads, BRAM patches and the RP2350-only bench (`trial.json`, `RESULTS.md`) |
| [`2026-12-14_board_E_fast/`](2026-12-14_board_E_fast/) | the same test with the fast safety check (WORKLOG item 16): the timing that runs now have |
