# Digital task pilot on hardware — plan and progress

Date: 2026-12-01. Task source: `docs/references/user/BENCHMARKS_task_suite_2026-12-01.md`. Assessment:
docs/16 §8. Board: 4th board **776AD2A4E188A95A** (available; first use → health check + controls first).

## Task choice: delay line, d = 8 (`delay-line`)
- Easiest of the suite: "easy anchor, at the ceiling" in the user's simulator; a reference circuit exists
  (path of d + 1 = 9 registered tiles); partial credit from the Markov input (switch p = 0.25) gives a
  graded signal (an output k cycles off still matches ≈ 0.5 + 0.5·0.5^k).
- Needs only N/E/S/W inputs + registers (no own/0 options), one input pin, one output pin, a clock.
- Alternative if preferred: edge detector (`seq-detect 10`, needs 2 registers + AND).

## Why new firmware is unavoidable
The suite is cycle-synchronous: an input bit per clock cycle and the output sampled after every edge.
The current `tone` firmware only plays square waves and reports high time per segment, so per-cycle
balanced accuracy cannot be measured with it.

## Steps and approval gates
| Step | What | Where | Gate |
|---|---|---|---|
| P1 | **Fabric template** "contract" variant of mode 1: 8×8 grid in the center island, tile (0,0) = clamped input source fed from pin 26 (placed at (17,30), reached directly by pin 26), output fixed at the far corner (W3 arm; no pin gene), N/E/S/W inputs + register bit; fixed output route to pin 27 | offline | — |
| P1v | Verification as for docs/15: contention/stray, tracer, interlock; **stream testbench** (icebox_vlog + yosys, per-cycle input, sample after each edge) == node model with the suite's Step() semantics; reference delay-line circuit scores BA = 1.0 in simulation | offline | — |
| P2 | **Firmware state `stream`**: RP2350 PIO drives the clock pin 35 (GPIO 21) as a *stepped* clock, puts input bit t on pin 26 (GPIO 24) before edge t, samples pin 27 (GPIO 20) after the edge; client sends the bit streams in a header, firmware returns the sampled bits; same safety net and S3 interlock (pins unchanged: 26/35 inputs, 27 output); clock rate configurable (start 1 MHz) | offline build + host tests + reproducibility + disassembly checks (as for v2/tone) | — |
| P3 | **iCEFARM overlay image** with the `stream` state (rollback tag ready, `docker compose -p icefarm … --dry-run` first, no active reservations, 8 × ReadyState check) | iCEFARM | **user go-ahead (container change)** |
| P4 | Board D hardware tests, one stage at a time + health checks: H0 health; S1 passthrough design (returned bits = input, known latency); S2 constants (BA 0.5); S3 reference delay line d = 8 (**BA = 1.0**), d = 0…3 (partial-credit curve as predicted); S4 random loop-free genomes: hardware bits == simulation bit-for-bit; S5 random genomes with loops: status ok (log reality gap) | board D | **user go-ahead (new firmware on a board)** |
| P5 | **Evolution pilot**: delay line d = 8, Markov streams (training 16 × 128 cycles from the run seed, held-out 64 × 128 fixed seed), fitness = balanced accuracy; GA per Q-b; continuous runner with health checks + diversity metrics; success = held-out BA ≥ 0.95 | board D | runs after P4 passes |
| P6 | Report: hardware vs the user's simulator on the same genomes (if Q-e), solve time, diversity | — | — |

Throughput estimate: 16 × 128 = 2,048 cycles ≈ 2 ms at 1 MHz → an evaluation is dominated by the bitstream
load (~1–2 s?): ~2,000–3,000 evaluations/hour (vs ~550 for the tone task). The user's budget of 128,000
evaluations would take ~2 days on one board.

## Decisions needed from the user
- **Q-a** Approve P2 (new firmware state) and P3 (iCEFARM image change), and board D 776AD2A4E188A95A.
- **Q-b** Algorithm: our DEAP GA (Thompson settings, pop 50) or the suite's settings (microbial GA, pop 32,
  ring topology radius 2, infection 0.5, mutation 0.004 per bit)?
- **Q-c** Start state (docs/16 Q17): zero start after configuration + episodes run back-to-back (state carries
  over, first d cycles of each episode unscored) — no extra pin; or the s_r mechanism with an extra RP-driven
  pin (firmware + interlock change) to reproduce the 2-state panel exactly?
- **Q-d** Clock rate for the stepped clock (1 MHz proposed; slower = more settle margin).
- **Q-e** Use the user's C++ simulator on the same genomes for a sim-vs-hardware comparison (match `ran1`
  streams)? Can it be added to the project (repository path)?

## Decisions (user, 2026-12-01)
Q-a approved (firmware, iCEFARM image, board D 776AD2A4E188A95A); Q-b DEAP GA; Q-c zero start; Q-d 1 MHz;
Q-e not yet (no C++ simulator comparison for now).

## Progress (2026-12-01)
| Step | Status |
|---|---|
| P1 template | done: `tone/fabric.py` (8×8, (0,0) at (17,30) clamped input, far corner (10,23) → pin 27) on mode-1 code (`twoin.Config` gained rows/in_node/out_node/clamp_input) |
| P1v offline | **PASS** (`tone/fabric_check.py`, `FABRIC_CHECK.md`): contention 0, no stray switches, colbuf, tracer, interlock; per-cycle pin simulation == Step() model bit for bit (reference delay 8 → BA 1.0, delay 3, constants, random loop-free genomes with registers). Bug found and fixed in the shared mode-1 code: the input route used a node-layer local track (`local_g3_0`) that apply_genome cleared per candidate → IO-route tracks are now reserved (mode-1 regression re-run: PASS). Testbench note: yosys' clock starts low, giving one extra edge before cycle 0 (modelled in the check; the firmware has no such edge) |
| P2 firmware | done: `firmware/stream_fw` (fork of tone_fw: same protocol, safety net, interlock, loader); PIO stepped clock 30 PIO cycles per FPGA cycle (setup 1/3, sample 2/3 after the edge; stalls only stretch a phase); **clock stopped before the bitstream is written (zero start)**; header `S hz= n= bits=<hex>`, result `pulses: <ones> stream: ok … out=<hex>`; host tests 17/17 parse + 24/24 interlock; builds reproducible (4 variants identical); disassembly: safety net first, disarmed builds have no GPIO 24 hand-over, armed exactly one (gpio_set_function(24, PIO0)) |
| P3 image | **applied 2026-12-01 21:4x** (pre-checks: 0 reservations, 8 available, config hash = running; dry run; 8 ReadyState; health checks A/B/D PASS): `bmc/icefarm:v2-tone5-stream1` = v2-tone5 + StreamState.py + 1 config line + 1 import + stream.uf2 (stream_t1 1c1bbac9…); offline import/parse test OK; rollback file `compose.override.rollback-v2-tone5.yml`; apply file `compose.override.stream.yml`. Applying restarts the worker → re-flashes all 8 boards incl. A/B (r2c/r2n must be stopped and resumed) |
| P4 tests | **ALL PASS on board D** (health check after every stage): S0 combinational copy; S1 constants; **S2 toggle flip-flop exact → zero start confirmed** (no clock edge before cycle 0); **S3 reference delay line d = 8 → balanced accuracy 1.0 on hardware**, d = 3 and d = 0 exact; S4 4 random loop-free genomes with registers; S5 6 random genomes with loops — every one **bit-for-bit identical to the Step() model** (2,048 cycles each) |
| P5 evolution | **run d8a started 2026-12-01 21:59 on board D** (`tone/continuous_fabric.sh d8a 776AD2A4E188A95A`: 3 h chunks + health checks; DEAP GA pop 50; validation on 64 held-out episodes every 10 gens): ~93 s per generation (~1.6 s per evaluation); gen 0 best 0.512 train / 0.497 held-out |
