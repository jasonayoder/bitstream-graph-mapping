# tools/hardware_checks — does a board measure correctly?

Files: the checks below and the wrappers (the health check's known-good bitstream is `src/bgm/data/ring16.bin`, part of the bgm package since 2026-12-19)
`health_check_serial.sh <board>` (prints the worker's firmware status, then runs `health_check.py`) and
`health_check.sh` (= board A).

Each check sends circuits with a **known** answer (a constant, a wire that copies the input, a counter that divides the
clock to a known frequency) through one real measurement path and compares what comes back. Run one after a firmware
or worker-image change, after rewiring a board, or whenever results look suspicious — before blaming evolution.
All use hardware (one board via iCEFARM; ask first) and end with a health check. Results: printed, and saved where noted.

### `health_check.py` — is the board working at all? (run after every hardware step)
- **What it does:** loads one known-good circuit — a 16-stage ring oscillator, 1.5 MHz on FPGA pin 27, shipped as
  `src/bgm/data/ring16.bin` (checksum verified; the check itself is `bgm.backends.health`, this script wraps it) — through iCEFARM's own `pulsecount` state and checks the one-second edge count
  is within −0.1 % … 0 % of the prediction. Waits for the board to become available; always ends the reservation.
  `tools/hardware_checks/health_check_serial.sh <board>` is a wrapper around it (used by many scripts).
- **Run:** `python tools/hardware_checks/health_check.py I` (or `tools/hardware_checks/health_check_serial.sh I`)
- **Use it when:** after every hardware step, after a worker restart, whenever a board behaves oddly (rule in
  [operations](../../docs/guide/operations.md)).
- **You get:** `ring16 … measured 1499498 … PASS` and `1/1 evaluations passed their band`; results appended to
  `runs/health_checks.jsonl`; exit code 0 = healthy.

### `hw_adc1_check.py` — the analog readout (ADC1) of an analog-wired board
- **What it does:** loads three designs through the `timed-analog-measurement` state — output pin 27 held high, held low, and copying the
  tone — and prints, per segment, the ADC1 mean voltage (the J3-9 → J3-19 wire, [analog wiring](../../docs/reference/analog-wiring.md))
  and the digital duty cycle.
- **Run:** `python tools/hardware_checks/hw_adc1_check.py I`  (board letter or serial)
- **Use it when:** you wired a board for analog readout, or before a variance-maximisation run.
- **You get:** e.g. high ≈ 3300 mV, low ≈ 4 mV, tone ≈ 1650 mV at duty 0.50 — if not, the wire or the firmware is wrong.

### `hw_varmax_smoke.py` — the variance (VarMax) measurement path
- **What it does:** input-free, clockless designs (constants, a ring oscillator, random circuits) on an analog-wired
  board, each measured twice; prints the ADC1 variance at 10 kS/s and at the raw 250 kS/s, and the ADC1 mean.
- **Run:** `python tools/hardware_checks/hw_varmax_smoke.py I`
- **Use it when:** before a `varmax` run, or after a `tone` firmware change.
- **You get:** constants ≈ 0, an oscillator clearly > 0, and the two repeats close to each other.

### `pulsecount_check.py` — the frequency (edge counter) path
- **What it does:** (A) clocked counters of known frequency (48 MHz / div / 2^(k+1)) through the real pulse-count task
  path: relative error and window-to-window spread; (B) one frequency with windows from 5 ms to 1 s (the result must
  not depend on the window); (C) constants and the fitness of known frequencies against several targets; (D) optional:
  evolved genomes repeated 5×.
- **Run:** `python tools/hardware_checks/pulsecount_check.py I --out runs/pulsecount_check [--genomes runs/<run1>,runs/<run2>]`
- **Use it when:** before pulse-count or oscillation runs, after a `tone` firmware change.
- **You get:** a table per section and `<out>/check.json`; errors of a few parts per million above ~10 kHz, within one
  counted edge per window below.

### `zlp_check.py` — the USB output (the firmware hang of journals 28/29)
- **What it does:** sends constant-0 circuits with stimuli chosen so the firmware's result line has an exact length;
  the upload *after* a 628/756/884-byte line shows whether the USB output stalls (the old firmwares hung every time;
  tone4 / stream3 must not). Recovers automatically from a hang (worker restart + health checks).
- **Run:** `python tools/hardware_checks/zlp_check.py tone I --out runs/zlp_tone --rounds 5`
  (or `stream`); then `python tools/hardware_checks/zlp_check.py report runs/zlp_tone`
- **Use it when:** after any change to the `tone` or `stream` firmware, or to the iCEFARM worker.
- **You get:** hangs per result-line length (`report`); expected: 0 hangs. Needs the worker image with the raw-line log
  (`runs/icefarm_rawlog/`).
