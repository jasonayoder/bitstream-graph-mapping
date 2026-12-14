# timing/ — how long a hardware evaluation takes, stage by stage

**What this folder is.** A one-off empirical timing test (WORKLOG item 14) and its recorded data: how much time one
evaluation of a circuit on a pico2-ice board spends in compiling, the safety check, uploading, programming the
FPGA, measuring and returning the result — separately, for digital and analog evaluations — so we know the lower
bounds. It is the baseline for later ideas such as running the evaluation loop on the RP2350 (e.g. changing only
block-RAM or a few configuration bits on the board) and using the PC only now and then.

| File | What |
|---|---|
| [`timing_test.py`](timing_test.py) | the test: `pc` (PC stages only), `hw --board E` (PC + one board), `report <data folder>` (tables + figure) |
| `data/<date>_board_<letter>/` | one recorded run: `pc.json`, `board.json` (PC timestamps), `evaluations.json` (per-evaluation stages), `summary.json`, `RESULTS.md`, `timeline.png`, `health.txt` |
| `data/<date>_board_<letter>.log` | the console output of that run |

## Method
Three clocks are combined:

1. **PC** (`time.perf_counter`, `time.time`): per genome, decoding, compiling into the cached template, writing the
   104,090-byte bitstream, and the safety check (firmware interlock S3 + client verifier S4: no design may drive
   FPGA pins 26 or 35); per batch, the reservation extension, sending, and the arrival time of every result.
2. **The iCEFARM worker's raw-line log** (`runs/icefarm_rawlog/<serial>.log`, host clock): when the worker began and
   finished writing each bitstream to the board's USB port, and when each line from the firmware arrived.
3. **The RP2350's own clock**, printed by the firmware for every evaluation: how long receiving the bitstream took,
   and the five FPGA programming steps (init, start, configuration-memory open, write, close) in microseconds.

The board test uses bgm's own iCEFARM backend (every bitstream passes the safety checks), random genomes of the
standard fabric (twoin 8×8 with pin gene), batches of 1, 8 and 32, and two measurements per firmware: minimal
(digital: 16 clock cycles; analog: 2 ms) and typical (digital: 4,096 cycles at 1 MHz; analog: 0.1 s lead +
5 × 200 ms windows). Results are not scored. The board gets the health check afterwards.

## Results (2026-12-14, board E, `data/2026-12-14_board_E/`)
![Two timelines. Top: one evaluation sent alone, from the start of compiling: about 3.3 s for digital and the short analog measurement, 4.35 s for the 1.1 s analog measurement; almost all of it is the safety check (2.9 s). Bottom: the board side alone: USB transfer about 175 ms, FPGA programming 24 ms, then the measurement (6 ms digital 4,096 cycles, 3 ms analog 2 ms, 1,101 ms analog 1.1 s)](data/2026-12-14_board_E/timeline.png)

**Per circuit, by stage (medians):**

| Stage | Time | Measured with |
|---|---|---|
| decode genome → graph | 0.5 ms | PC |
| compile into the cached template | 20 ms | PC |
| write the 104,090-byte bitstream file | 36 ms | PC |
| **safety check (S3 + S4)** | **2,920 ms** (of which `icebox_vlog` 2,750 ms, `iceunpack` 200 ms) | PC |
| USB transfer to the board | 175 ms (≈ 0.6 MB/s) | worker log and RP2350, agree |
| FPGA programming (init, start, open, write, close) | 24 ms (write 22 ms) | RP2350 |
| measurement + result line | as configured: digital 16 cycles 0 ms, 4,096 cycles 6 ms; analog 2 ms → 3 ms, 1.1 s → 1,101 ms | worker log |
| result back to the PC (one evaluation alone) | 60–90 ms | PC + worker log |
| reserving the board (once per run) | 8 s; 18 s if the worker first flashes another firmware | PC |

**Per circuit in batches** (send → last result ÷ batch size): digital 0.21–0.22 s, analog 2 ms 0.21 s, analog
1.1 s 1.31 s, for batches of 8 and 32 — the board's own time (≈ 0.20 s + measurement), so iCEFARM and the result
return are hidden by pipelining. A single evaluation sent alone takes 0.26–0.30 s (digital / short analog).
Building a batch (compile + safety check, 3 processes) takes 34.7 s for 32 circuits: **1.08 s per circuit, five
times the board's time** — and it runs before the batch is sent, not alongside it.

**What sets the lower bounds:**
1. **Today, the PC is the limit: the safety check.** 2.9 s of CPU per bitstream, almost all in IceStorm's
   `icebox_vlog`, which writes the whole chip as Verilog only so that bgm can read its IO ports. With all 4 cores of
   this PC the floor is ≈ 0.73 s per circuit; a check that decodes only the IO tiles (the same rule, much less work)
   would remove most of it. Being safety code, any change needs its own tests against the current check.
2. **The board's floor is ≈ 0.20 s + the measurement**, almost all of it the USB transfer of the full 104 kB
   bitstream (175 ms); programming the FPGA is 24 ms. So digital evaluations cost ≈ 0.2 s on a board whatever the
   stimulus length (16 or 4,096 cycles), while analog ones cost what their measuring windows last (1.1 s → 1.3 s).
3. **An evaluation loop on the RP2350** (the bitstream kept on the board, only changed bits or block-RAM contents sent
   or generated there) would remove the 175 ms transfer: the floor would be the 24 ms programming (less if only part
   of the configuration memory is rewritten — not measured) + the measurement. Digital evaluations could then run
   at ≈ 30 ms instead of ≈ 200 ms per board.
4. Nine boards in parallel divide the board time by nine, but only if the PC side keeps up (point 1).

The board passed the health check afterwards (`health.txt`). Raw data: `pc.json`, `board.json`,
`evaluations.json`; tables: `RESULTS.md`.

## Batching (iCEFARM's batch client)
Every board test above already sends through iCEFARM's batch client, as bgm's runs do: it streams the bitstreams of a
batch to the board 5 at a time and keeps the next ones queued, so the trip from the PC to the board and back
overlaps with the board's work. The effect, from the same data: one circuit sent alone costs 0.26–0.30 s (digital,
short analog), in batches of 8 or 32 it costs 0.21 s — the board's own time. Batching cannot go lower on one board,
because each full 104 kB bitstream still crosses USB one after another (175 ms). What batching does **not** hide today:
bgm builds and safety-checks a whole batch before it sends the first bitstream, so the 2.9 s per circuit adds to the
board time instead of overlapping it; streaming each bitstream to iCEFARM as soon as it is verified would overlap the
two (still limited by the slower of the two, today the safety check — see WORKLOG item 16).

## After the fast safety check (WORKLOG item 16, 2026-12-14)
With a validated safety mask the PC builds and checks a batch of 32 circuits in **4.7 s instead of 34.9 s** (31 cleared
by the mask in ~0.1 ms each, 1 sampled full check of ~3 s, plus 56 ms per circuit to compile and write). The PC side is
then ≈ 60–150 ms per circuit — below one board's 0.21 s, so single-board runs become board-bound; with nine boards
(≈ 0.03 s per circuit) compiling and writing the bitstream are the next limit. [Safety checks](../docs/guide/safety-checks.md).

## More data: every board, and all nine at once (2026-12-14, `data/2026-12-14_board_*`, `data/2026-12-14_parallel/`)
One set of 32 verified bitstreams was compiled once and reused, so these runs time the board side only. Every board
passed the health check afterwards.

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
- **Lower bound with today's pipeline and nine boards: ≈ 0.03 s per circuit on the board side.** The PC's safety
  check (2.9 s of CPU per bitstream, 4 cores) then needs ≈ 0.7 s per circuit — about 25 times slower than the nine
  boards, so the PC side (item 16, a faster safety check) is what limits nine-board runs.
