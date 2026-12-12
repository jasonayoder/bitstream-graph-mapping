# Results (kept summaries)

Full run data lives in `runs/` (not in git: every evaluation, checkpoints). What is worth keeping is copied here: the
resolved config, summaries, small logs, figures. One folder per result, named `<date>_<what>`; the journal entry explains it.

| Folder | What | Journal |
|---|---|---|
| `2026-12-02_seq1101_fabric8_core_sim` | first bgm result: seq-detect 1101 solved in simulation (held-out 0.974) | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| `2026-12-03_hw_seq10_fabric8_core{,_s2,_s3}` | falling-edge detector evolved on hardware, 3 seeds | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| `hw_references.jsonl` | all 11 reference circuits on hardware (score 1.0) | [20](../docs/history/20_BGM_HARDWARE_ROLLOUT.md) |
| `2026-12-04_hw_suite/` | the digital task suite on hardware (11 settings) | [21](../docs/history/21_SUITE_ON_HARDWARE.md) |
| `2026-12-05_hw_varmax_noinput_clockless` | input-free clockless VarMax, run 1 (best 0.19, 2-node ring) | [22](../docs/history/22_VARMAX_INPUT_FREE.md) |
| `2026-12-06_ablation_*` | ablation of the run-1 VarMax circuit and of seq-detect 1101 | [23](../docs/history/23_ABLATION_VARMAX.md) |
| `2026-12-06_proxy_varmax` | digital vs analog readout (calibration, across circuits) | [24](../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| `2026-12-07_cross_board` | run-1 circuit and its knockouts on all 9 boards | [24 §C](../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| `2026-12-08_hw_varmax_rep2` | VarMax replicate (best 0.50, 8-node circuit), remeasures, its ablation report | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| `2026-12-09_rep2_ablation_maps`, `2026-12-10_rep2_pair_maps` | board × knockout matrix, fabric map, drift strip | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| `2026-12-09_interleaved/` | interleaved knockout replications (board I twice, B6E5, 0DD7) | [25](../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| `2026-12-10_pulsecount/` | target-frequency runs (1 MHz ×3, 5 MHz, 10 MHz solved, pilot) | [26](../docs/history/26_PULSECOUNT_TASK.md) |
| `2026-12-12_usb_fix_all_firmwares/` | the USB output fix in tone4, stream3, pulse_count_v2 s3f: before/after hang test, regression stages (README with figure) | [29](../docs/history/29_USB_FIX_ALL_FIRMWARES.md) |
| `2026-12-11_hang_rootcause/` | raw-line-log sessions: pairs, replay, exact-length tests (tone3, tone4b, tone4r), the fix tone4s (lengths, 600-evaluation replay); the 10 stalls in the raw log | [28](../docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md) |
| `2026-12-11_hang_repro/` | firmware-hang reproduction: exact replay, constant-0 soak, 600-evaluation replay (event logs) | [27](../docs/history/27_FIRMWARE_HANG_PLAN.md) |
| `2026-12-10_qd_oscillation_boardI` | oscillation MAP-Elites (591/736 cells), warm-start pool, archive figures (training and validated), validation of 388 elites, the two genomes that hung the firmware | [26](../docs/history/26_PULSECOUNT_TASK.md) |

Notes: "temperature" values in results before 2026-12-10 come from a die sensor that is contaminated by FPGA activity —
do not interpret them ([operations](../docs/guide/operations.md)). Board serials ↔ letters: `lab/yatima/boards.yaml`.
