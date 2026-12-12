# tools/debugging — reproducing and diagnosing problems

### `hang_repro.py` — reproduce the firmware hang (journals 27–29)
- **What it does:** reproduces the board hang that turned out to be a USB effect (a result line of 628/756/884 bytes
  left the board's ready line stuck on the host). Modes: `exact` re-sends the batches that hung; `replay` sends the two
  suspicious circuits and controls in random order; `soak`, `pairs` and `lengths` are focused tests (`lengths` sets the
  exact result-line length — the deterministic test, now also `tools/hardware_checks/zlp_check.py`). Every evaluation
  has a timeout; a hang is recorded with diagnostics (worker threads, the board's last raw lines) and recovered
  automatically (worker restart, health check of every board). Resumable.
- **Run:** `python tools/debugging/hang_repro.py replay runs/<qd run> I --out runs/hang_repro_x --rounds 30`, then
  `python tools/debugging/hang_repro.py report runs/hang_repro_x`
- **Use it when:** a hang comes back, or as a template for reproducing another rare hardware problem (timeouts,
  automatic recovery and diagnostics are the reusable part).
- **You get:** `<out>/events.jsonl` (every evaluation, every hang with its diagnostics) and a report of hangs by the
  circuit evaluated just before and by result-line length.
