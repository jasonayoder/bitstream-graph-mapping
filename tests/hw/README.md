# tests/hw — hardware test stages on real boards

**What lives here.** Tests that send bitstreams to a real pico2-ice board through iCEFARM and compare what the board
does with what bgm's circuit model predicts. They carry the pytest marker `hw` and **never run automatically**:
they occupy a board and re-flash it, so they need the user's go-ahead (docs/guide/operations.md) and a health check
before and after. Run them after firmware or worker image changes, or before trusting a new hardware feature.

**Why they matter.** The fast and slow tests prove that bgm builds the bitstream it intends to; only these prove that
a real chip then behaves like the model — bit for bit for clocked circuits — and that the whole path (backend,
iCEFARM, firmware, result parsing, runner) works end to end.

**How to run** (from the repository root, one free board; `-x` stops at the first unexpected result):
```bash
BGM_HW_SERIAL=<serial> pytest -m hw tests/hw -x                    # all stages
BGM_HW_SERIAL=<serial> pytest -m hw tests/hw/test_stages.py -x     # one file
BGM_HW_SERIAL=<serial> BGM_HW_SERIAL2=<serial> pytest -m hw tests/hw/test_more_hw.py -k pool   # needs two boards
```
Every bitstream still passes bgm's safety check on the PC (a design may never drive FPGA pins 26 or 35) and the
firmware's own check on the board; the backends refuse otherwise.

The stages are numbered H0, H1, … in the order they were introduced:

| File | Stage | What it checks |
|---|---|---|
| `test_stages.py` | H0, H5 | board health check before and after |
| | H1 | clocked-digital-stream firmware, mode `twoin` (8×8): the delay-line reference, constant and random genomes equal the model bit for bit |
| | H2 | the same on the `twoin` variant with own-output/zero inputs and the output-pin gene |
| | H3 | the same on modes `zigzag` and `alt4` |
| | H4 | timed-analog-measurement firmware: Thompson-mode wire and constant control circuits give the expected output |
| `test_stream2.py` | H6 | the multi-output probe circuit (pins 27, 18, 9, 19 = input, NOT input, input, input one cycle late) bit for bit |
| `test_references_hw.py` | H7 | every model-verified reference circuit and the evolved sequence detector (1101) equal the model on the held-out stimulus and score the same |
| `test_more_hw.py` | H8 | the full fabric (22 × 30 tiles, including wires across the RAM columns): flood genomes (registered delay = distance to the input) and constants equal the model |
| | H9 | mode `thompson` on the clocked-digital-stream firmware equals the model |
| | H10 | output-pin gene: all 63 output routes drive pin 27 |
| | H11 | the analog tone task through `bgm run` on hardware (2 generations, timed-analog-measurement backend) |
| | H12 | the same with a pool of two boards |
| | H13 | stopping and resuming a run on hardware |
| | H14 | MAP-Elites (quality diversity) on hardware |

**Known to be out of date (to be fixed in WORKLOG item 8, human-readable references):** some docstrings still use
the old names (`stream2` firmware, the image `bmc/icefarm:v2-tone5-stream2`, the folder `patches/`) and codes like
"M6"/"S3". `test_stream2.py` also checks that the board's die temperature is in a plausible range, and
`test_references_hw.py` writes it into its results; that reading is contaminated by FPGA activity and must not be recorded or interpreted
(CLAUDE.md), so both should be removed.
