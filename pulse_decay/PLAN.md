# Plan for the pulse-decay test (to be approved by the user before any board is used)

Task: [`TASK.md`](TASK.md). Six steps; steps 1–3 need no board.

## 1. Design (Verilog, one bitstream per ring variant)
One top module with parameters N and the placement, so that **every pulse width and both polarities run on the
identical physical ring** (nextpnr chooses the wires, so two builds of "the same" ring differ; widths and polarity are
therefore selected at run time, the nextpnr seed is fixed, and each build's routed delays are recorded).

- **Ring:** N `SB_LUT4` buffers, each fixed to a logic cell (BEL constraint), `keep`; stage 0 is the injection stage:
  `ring_in = clear ? idle : (polarity ? prev | pulse : prev & ~pulse)`, idle level = 0 for a high pulse, 1 for a low
  one (still one 4-input LUT: prev, pulse, clear, polarity).
- **Pulse generator:** `pulse = trig & ~trig_delayed`; `trig_delayed` is the trigger after a chain of fixed LUT
  buffers with 8 taps (1, 2, 3, 4, 6, 9, 14, 20 stages) chosen by a 3-bit select through a multiplexer.
- **Command register (system clock):** the input bit of every cycle is shifted in; a cycle counter executes one
  command byte every 8 cycles: bits = clear, trigger, capture, polarity, 3 × width select, counter reset.
- **Lap counter:** 24 toggle flip-flops in a ripple chain, the first clocked by a ring tap (opposite the injection
  stage), asynchronous reset from the command register.
- **Readout:** on `capture`, a 24-bit shift register (system clock) copies the counter and shifts it out on pin 27,
  one bit per cycle. A copy taken while the counter runs can be inconsistent, so the lap count of a trial is the
  first of two consecutive identical copies.
- **Calibration build:** the pulse generator's delay chain closed into an inverting ring, its frequency divided by
  2^10 onto pin 27: gives every tap's delay in nanoseconds (width estimates), and with the ring's own stages the lap
  time.

## 2. Build and checks without a board
`build.sh` as in `timing/bram/loader/` (yosys → nextpnr with fixed seed, loops allowed for timing analysis → icepack →
icetime). Checks: the netlist after place-and-route still contains every ring and delay-chain LUT at its fixed cell
(read back from the `.asc`); a simulation of the control, counter and readout logic with unit delays (a pulse
circulates and is counted; no pulse → 0; clear works); every bitstream passes S3 and the full pin check S4 with outputs
= pin 27 only. If the loop cannot be preserved after two approaches: stop and report.

## 3. Trial protocol in the stream firmware
One upload = one stream of up to 16,384 cycles at 1 MHz holding several trials. A trial: clear + counter reset (8
cycles), release, trigger with the chosen width and polarity (8 cycles), then copies of the counter every 32 cycles
(24 to shift out) until two agree, at most ~2 ms; pulses still running then are `timed_out` and get one long trial
(a whole stream, 16 ms) to see whether they ever stop, plus their lap frequency (lap-count difference between two
copies a known number of cycles apart). Lifetime in time = cycles until the count stopped (resolution 32 µs) and,
finer, laps × lap time. The runner decodes the output bits; a unit test feeds it a simulated stream.

## 4. Hardware runs (board I, through bgm's backend, health check after each step)
a. Calibration build: tap delays and stage delay (a few uploads). b. Control: every ring variant, 30 trials without
a pulse — any count ≠ 0 stops the work and is reported first. c. One ring (N = 9 compact), all widths, both
polarities, 5 repeats: a first look, reported before the full sweep. d. Full sweep: 7 variants × 8 widths × 2
polarities × 30 repeats = 3,360 trials, in random order within each variant (≈ 15 minutes of board time).

## 5. Supply-voltage desk study
From `refs/pico2-ice/schematic`: regulators and rails of the UP5K core and I/O banks, what is adjustable as built,
what modification each change would take. No hardware changes; a link is shown before any further document is fetched.

## 6. Analysis and write-up
`results/<date>_pulse_decay/` (data.csv, plots of lifetime against width per ring and polarity, survival curves,
trial-to-trial spread, threshold estimates), the report answering the task's questions with a yes/no recommendation,
a journal entry, STATUS and WORKLOG. Optional afterwards, only if asked: the duty cycle of a persisting pulse from
board I's ADC (a direct measure of shrinking or growing), which needs a pulse triggered without the stream firmware.

## Risks known now
- Widths are whole stage delays (~1–2 ns), so short rings get few usable widths (a pulse must be shorter than one
  lap): N = 3 may only show "dies at once" or "saturates".
- A pulse narrower than a stage can pass is swallowed at the first stage: that is a result, not a failure.
- A persisting pulse's lap rate may exceed what the first counter flip-flop can follow (short rings, > 200 MHz):
  the calibration and the control show this; such rings are then reported as "not countable" instead of with numbers.
