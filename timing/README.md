# timing/ — how long a hardware evaluation takes, stage by stage

**What this folder is.** A one-off empirical timing test (WORKLOG item 14) and its recorded data: how much time one
evaluation of a circuit on a pico2-ice board spends in compiling, the safety check, uploading, programming the
FPGA, measuring and returning the result — separately, for digital and analog evaluations — so we know the lower
bounds. The results below are with the **fast safety check** (WORKLOG item 16) that hardware runs now use; the first
run, before it, is kept at the end. It is also the baseline for later ideas such as running the evaluation loop on
the RP2350 (e.g. changing only block-RAM or a few configuration bits on the board) and using the PC only now and then.

| File | What |
|---|---|
| [`timing_test.py`](timing_test.py) | the test: `pc` (PC stages only), `hw --board E` (PC + one board), `boards` (every board, then all at once), `report <data folder>` (tables + figure) |
| [`data/`](data/README.md) | the recorded runs, one folder each, with its console log; the newest is `2026-12-14_board_E_fast/` |
| [`compile_parallel.py`](compile_parallel.py) | building bitstreams with 1–4 worker processes (`data/2026-12-15_parallel_compile/`) |
| [`bram/`](bram/README.md) | WORKLOG item 15: changing block-RAM contents between evaluations and loops on the RP2350 — design note, BRAM layout in the bitstream, proposed measurements |

## Method
Three clocks are combined:

1. **PC** (`time.perf_counter`, `time.time`): per genome, decoding, compiling into the cached template, writing the
   104,090-byte bitstream, and the safety checks one by one — the firmware interlock S3, the fast safety-mask check,
   and the full decode S4 (which runs only on sampled bitstreams; timed here for reference); per batch, the reservation
   extension, building, sending, the arrival time of every result, and how many bitstreams each check cleared.
2. **The iCEFARM worker's raw-line log** (`runs/icefarm_rawlog/<serial>.log`, host clock): when the worker began and
   finished writing each bitstream to the board's USB port, and when each line from the firmware arrived.
3. **The RP2350's own clock**, printed by the firmware for every evaluation: how long receiving the bitstream took,
   and the five FPGA programming steps (init, start, configuration-memory open, write, close) in microseconds.

The board test uses bgm's own iCEFARM backend (every bitstream passes the safety checks), random genomes of the
standard fabric (twoin 8×8 with pin gene), batches of 1, 8 and 32, and two measurements per firmware: minimal
(digital: 16 clock cycles; analog: 2 ms) and typical (digital: 4,096 cycles at 1 MHz; analog: 0.1 s lead +
5 × 200 ms windows). Results are not scored. The board gets the health check afterwards.

## Results with the fast safety check (2026-12-14, board E, `data/2026-12-14_board_E_fast/`)
![Two timelines. Top: one evaluation, from the start of compiling: 0.32 s for digital 4,096 cycles, 0.33 s for 16 cycles, 0.31 s for analog 2 ms and 1.42 s for analog 1.1 s; the largest part is the USB transfer (about 180 ms), then compiling and writing (56 ms), the safety check (about 30 ms amortised), programming (24 ms). Bottom: the board side alone: USB transfer about 177 ms, FPGA programming 24 ms, then the measurement (6 ms digital 4,096 cycles, 3 ms analog 2 ms, 1,101 ms analog 1.1 s)](data/2026-12-14_board_E_fast/timeline.png)

**Per circuit, by stage (medians):**

| Stage | Time | Measured with |
|---|---|---|
| decode genome → graph | 0.5 ms | PC |
| compile into the cached template | 20 ms | PC |
| write the 104,090-byte bitstream file | 36 ms | PC |
| **safety check: firmware interlock S3** | **0.65 ms** (every bitstream) | PC |
| **safety check: safety mask** | **0.18 ms** (every bitstream) | PC |
| safety check: full decode S4 | 2,925 ms, on the first bitstream and 1 in 100 (≈ 29 ms per circuit on average) | PC |
| USB transfer to the board | 175–182 ms (≈ 0.6 MB/s) | worker log and RP2350, agree |
| FPGA programming (init, start, open, write, close) | 24 ms (write 22 ms) | RP2350 |
| measurement + result line | as configured: digital 16 cycles 0 ms, 4,096 cycles 6 ms; analog 2 ms → 3 ms, 1.1 s → 1,101 ms | worker log |
| result back to the PC (one evaluation alone) | 20–40 ms | PC + worker log |
| reserving the board (once per run) | 8 s; 18 s if the worker first flashes another firmware | PC |

**One circuit, start to finish:** about **0.32 s** digital (4,096 cycles), 0.31 s short analog, **1.42 s** typical
analog. The first circuit of a run takes about 3 s longer: it always gets the full decode.

**Per circuit in batches:** building costs **42 ms per circuit** (1.3–1.4 s for 32, all 32 cleared by the mask), the
board 0.20–0.22 s (digital, short analog) or 1.31 s (1.1 s analog); the trip to the board and back is hidden by
iCEFARM's batching. So a single-board run is now **board-bound**: ≈ 0.25 s per digital circuit including the build.

**What sets the lower bounds now:**
1. **The board: ≈ 0.20 s + the measurement**, almost all of it the USB transfer of the full 104 kB bitstream
   (175 ms); programming the FPGA is 24 ms. So digital evaluations cost ≈ 0.2 s on a board whatever the stimulus
   length (16 or 4,096 cycles), while analog ones cost what their measuring windows last (1.1 s → 1.3 s).
2. **The PC: ≈ 42–56 ms per circuit** to compile and write the bitstream (the safety check is now ≈ 1 ms plus the
   sampled full decode). Below one board's time, but with nine boards (≈ 0.03 s per circuit, below) it becomes the
   limit again — unless compiling overlaps with sending, or runs in several processes. **Since 2026-12-15 the backends
   compile in their worker processes** (one per CPU, up to 4): 36.8 ms per circuit in one process, 18.0 / 13.8 /
   **9.9 ms** with 2 / 3 / 4 (`compile_parallel.py`, `data/2026-12-15_parallel_compile/`).
3. **An evaluation loop on the RP2350** (the bitstream kept on the board, only changed bits or block-RAM contents sent
   or generated there) would remove the 175 ms transfer: the floor would be the 24 ms programming + the measurement.
   Measured since (WORKLOG item 15, firmware v4, [`bram/README.md`](bram/README.md)): **patch uploads** (only the
   ≈ 1 kB that differs from a base the board keeps) cut a digital evaluation from 0.231 to **0.061 s** per circuit;
   the **RP2350 alone** reprograms in 24.9 ms (29.4 ms with a 4,096-cycle evaluation). Programming is 23.6 ms whatever
   the content — the iCE40 cannot rewrite only part of its configuration, so that is the floor for any change.

The board passed the health check afterwards (`health.txt`). Raw data: `pc.json`, `board.json`,
`evaluations.json`; tables: `RESULTS.md`.

## Batching (iCEFARM's batch client)
Every board test here sends through iCEFARM's batch client, as bgm's runs do: it streams the bitstreams of a batch to
the board 5 at a time and keeps the next ones queued, so the trip from the PC to the board and back overlaps with the
board's work. The effect: one circuit sent alone costs 0.22–0.24 s from sending to its result (digital, short analog),
in batches of 8 or 32 it costs 0.20–0.22 s — the board's own time. Batching cannot go lower on one board, because each
full 104 kB bitstream still crosses USB one after another (175 ms). bgm builds a whole batch before it sends the first
bitstream; with the fast safety check that costs ≈ 1.3 s per 32 circuits and is no longer what limits a single board.

## Every board, and all nine at once (2026-12-14, `data/2026-12-14_board_*`, `data/2026-12-14_parallel/`)
One set of 32 verified bitstreams was compiled once and reused, so these runs time the board side only — which the
safety check does not affect. Every board passed the health check afterwards.

**The nine boards behave alike** (batches of 32; analog 1.1 s: batch of 8):

| Board | USB transfer (ms) | FPGA programming (ms) | digital 16 cycles (s/circuit) | digital 4,096 cycles | analog 2 ms | analog 1.1 s |
|---|---|---|---|---|---|---|
| A | 175.0 | 23.6 | 0.210 | 0.222 | 0.219 | 1.315 |
| B | 177.3 | 23.6 | 0.213 | 0.222 | 0.213 | 1.315 |
| C | 177.1 | 23.6 | 0.213 | 0.222 | 0.213 | 1.315 |
| D | 177.5 | 23.6 | 0.213 | 0.222 | 0.216 | 1.315 |
| E | 176.0 | 23.6 | 0.208 | 0.222 | 0.211 | 1.314 |
| F | 176.3 | 23.6 | 0.213 | 0.222 | 0.213 | 1.315 |
| G | 177.5 | 23.6 | 0.213 | 0.222 | 0.213 | 1.290 |
| H | 177.5 | 23.6 | 0.213 | 0.222 | 0.200 | 1.315 |
| I | 176.6 | 23.6 | 0.213 | 0.222 | 0.206 | 1.315 |

**All nine boards at once** (32 circuits per board; analog 1.1 s: 8 per board):

| Case | Circuits | Send → last result | Per circuit | Speed-up over one board | USB transfer, median / max |
|---|---|---|---|---|---|
| digital 16 cycles | 288 | 9.2 s | 0.032 s | 6.6× | 195 / 257 ms |
| digital 4,096 cycles | 288 | 8.1 s | 0.028 s | 7.9× | 202 / 266 ms |
| analog 2 ms | 288 | 9.8 s | 0.034 s | 6.3× | 198 / 255 ms |
| analog 1.1 s | 72 | 10.8 s | 0.151 s | 8.7× | 200 / 256 ms |

- Sharing the USB host slows each transfer by about 25 ms (176 → 200 ms median), so short evaluations gain 6–8×
  from nine boards, not 9×; long analog measurements gain almost the full 9×.
- **With nine boards the board side reaches ≈ 0.03 s per circuit**; the PC's 42–56 ms per circuit (compile and
  write, single process) is then the limit — about 1.5× the boards. Compiling in several processes, or alongside
  sending, would bring the two together.

## Auxiliary: before the fast safety check (the first run, `data/2026-12-14_board_E/`)
The first run of this test (the same plan, earlier the same day) checked **every** bitstream with the full decode S4,
as bgm did before WORKLOG item 16. It is kept because it measures what the full decode costs, and the full decode
still runs: on the first bitstream of a run and 1 in 100 after it, on any bitstream outside a safety mask, and on
every bitstream of a template that has no validated mask (or with `backend.params.safety: full`).

![Two timelines from the first run: one evaluation took about 3.3 s (digital) and 4.35 s (analog 1.1 s), almost all of it the 2.9 s safety check; the board side was the same as now](data/2026-12-14_board_E/timeline.png)

- **The full decode costs 2,920 ms per bitstream**, of which IceStorm's `icebox_vlog` takes 2,750 ms (it writes the
  whole chip as Verilog only so that bgm can read its IO ports) and `iceunpack` 200 ms.
- One circuit sent alone took **3.3 s** (digital) and **4.35 s** (analog 1.1 s) instead of 0.32 s and 1.42 s.
- Building a batch of 32 took **34.7 s** (1.08 s per circuit with 3 processes) instead of 1.3 s — five times the
  board's own time, which made the PC the bottleneck of every run, and about 25 times the nine boards' time.
- The board side (USB transfer, programming, measurement) was the same as in the run above.

This is why the fast check was built: it replaces the 2.9 s decode by a 0.18 ms comparison for every bitstream that
provably keeps the verified pin configuration ([safety checks](../docs/guide/safety-checks.md)).
