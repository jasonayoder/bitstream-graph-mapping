# Plan: firmware that continues a run across streams (not built; needs a go-ahead)

User, 2026-12-22: "No new firmware yet, but plan one to allow multiple streams."

## 1. The problem
With the stream firmware (bgm `firmware/clocked-digital-stream`, version 4) every evaluation is: header line, a
bitstream or patch, interlock, FPGA load, one stream of at most 16,384 cycles, one result line. The FPGA is
reconfigured every time, so the network's state is lost; note 08 works around it by re-sending the state.
Measured cost of the workaround: about 1.6 s per stream on the PC side, 600+ cycles of loading per stream.

## 2. Proposed change (version 5), smallest first
| # | Change | What it gives | Size of the change |
|---|---|---|---|
| F1 | **Continue line**: a header `S ... keep=1` that is NOT followed by a file. The firmware runs the stream on the FPGA as it is: no interlock, no load, the clock simply continues from where it stopped | runs of any length; no state hand-over; a stream costs only its USB round trip | one header key, one branch in the main loop. Version 4 already runs a stream without a new full file (patch path), so the structure exists |
| F2 | **Zero run**: a header key `idle=<cycles>` = that many cycles with the input at 0 after the listed bits | long quiet runs without megabytes of hex zeros in the header | small: the PIO feed loop counts instead of reading bits |
| F3 | **Sparse read-out**: return only the pins asked for (already possible with `outs=`), and optionally only the cycles where a chosen pin (sync) was high plus the following 48 | result lines stay short on long runs | moderate; can wait |
| F4 | Larger maximum per stream (65,536 cycles) | fewer round trips | constants and buffer sizes; check RAM |

F1 alone removes the reload. F1 + F2 make a 100,000-step run a handful of round trips.

## 3. Rules F1 must obey (safety)
- `keep=1` is accepted only if, since power-up or the last error, a bitstream passed the interlock and loaded
  (CDONE high). Otherwise the answer is a `rejected` line and nothing is driven.
- Any new bitstream or patch replaces the loaded design as today; a failed load clears the "loaded" flag.
- Pin handling stays as it is: the RP2350 drives only the clock (FPGA pin 35) and the data pin (26), releases the
  data pin after every stream, holds the clock low between streams. No new RP-driven pin, so the interlock and the
  safety masks do not change.
- The watchdog and the fixed output framing of version 4 (one USB burst per line) stay.

## 4. Where the code would live
The firmware and the worker image overlay are bgm's (`firmware/`, `lab/yatima/icefarm/`), outside `ctrnn/`. Two
ways, for the user to choose:
- **(a) in bgm**: version 5 of `clocked-digital-stream`, useful to bgm's digital tasks too (long streams). Follows
  bgm's rules (change map, safety-check guide, WORKLOG). `ctrnn/` only uses it.
- **(b) a fork inside `ctrnn/firmware/`** with its own worker state name, so the folder stays movable. The worker
  image still has to carry it, which is a change in `lab/yatima/icefarm/` either way.
Recommended: (a), because the image is shared anyway and the change is small and general.

## 5. Steps and gates
| Step | What | Gate |
|---|---|---|
| 1 | Code F1 (+F2); host tests of the header parser and the loaded-flag logic; reproducible build; disarmed twin | offline, no approval |
| 2 | Client side in `ctrnn/tools/hw_run.py`: `Board.stream(None, bits)` = continue | offline |
| 3 | Trial worker image with the new firmware as an extra state (production states unchanged), rollback file ready | **go-ahead; applying an image re-flashes all boards, so only when no study runs** |
| 4 | On board G: disarmed interlock test; `keep` refused before any load and after a refused bitstream; then a chained run WITHOUT state hand-over equals the model across 50 streams; health checks | part of the go-ahead of step 3 |
| 5 | Report; promote or roll back | user |

## 6. What it would give (estimates to confirm in step 4)
N = 2 at 1 MHz: 38 cycles per step, so 26,000 steps per second of board time; one oscillation period at step 0.01
(2,900 steps) in 0.11 s instead of about 13 s of chained streams.
