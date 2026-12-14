# Dithered digital readout for the tone task (2026-11-28)

Related: `11_DIGITAL_VS_ANALOG_READOUT.md` (why the readout matters), `09_TONE_DISCRIMINATION_PLAN.md`.

## 1. The concept (plain language)
The RP2350 checks the FPGA output (pin 27 → GPIO 20) at 75 MHz, i.e. every 13.33 ns, and counts how many
checks find it high ("high time"). If the tone and the sampler run from the same clock, **every tone period
is checked at exactly the same moments**. A pulse that is 5 ns longer then either never gains a check
(reading unchanged in every period) or gains a whole 13.33 ns check (reading jumps) — the readout moves
only in 13.33 ns steps per edge: a staircase, and small changes are invisible.

*Ruler analogy:* a ruler marked only in whole centimetres, always laid at the same spot, reads 10 for a
10.2 cm and a 10.4 cm pencil every single time. **Dithering = shifting the ruler by a random fraction of a
centimetre each time you measure.** The 10.4 cm pencil then reads 11 in ~40 % of measurements and 10 in
~60 %; the average is 10.4 — finer than the markings. For us each tone period is one measurement; if the
sample grid lands at a different fraction of 13.33 ns in each period, a pulse 5 ns longer gains an extra
sample in ~5/13.33 = 38 % of periods, and the average over a 500 ms segment shows the true +5 ns.

It fixes: timing shifts and short pulses that *cross the logic threshold* (and the aliasing of signals at
"lucky" frequencies). It does NOT fix: signals that never reach a logic level (runt pulses, mid-voltage
outputs) — only the analog readout (J3-19 / J3-37) sees those. Cost: a little statistical noise
(~1e-6 of full scale per segment), far below the 13.33 ns step it removes.

## 2. Why it is subtle on this board: everything shares one crystal
- The sampler (PIO, clk_sys 150 MHz, 2 cycles/sample = 13.33 ns) and the PWM tone (clk_sys) are on the
  same 6.67 ns grid → sliding the sampler by whole system cycles gives only **2 phases** per sample
  (13.33 → 6.67 ns resolution).
- Even a tone from another clock (clk_usb, 48 MHz) stays locked if its period is "round": 1 kHz and
  10 kHz periods are whole numbers of every clock period on the board (500 µs = 37,500 samples exactly).
- **Solution used:** tone from clock generator **GPOUT2** (GPIO 24's function 9) sourced from clk_usb, with
  an **odd number of 48 MHz cycles per half period** (24,001 → 999.958 Hz; 2,401 → 9,995.8 Hz). Tone edges
  then step by 45 × (1/6 ns) modulo the 80/6 ns sample period → they walk through **16 phases** → ~0.83 ns
  resolution. Tones are 42 / 417 ppm off nominal — irrelevant for the task.
- Datasheet (8.1.3.3): GPOUT divisor changes are synchronised to the end of the output cycle → glitch-free
  tone switches (like the PWM's double-buffered TOP).
- Simulated (`tone/readout_sim.py`, edge pulses at 10 kHz), measured width vs true width:
  locked: 0 ns for 1-6 ns, 13.33 ns for 8-20 ns; 2-phase: 6.67/13.33/20 ns steps; **16-phase: tracks the
  true width within ~0.8 ns**; analog: exact.

## 3. Implementation (firmware/tone_fw, 2026-11-28)
- Header option `tonesrc=pwm|gpout` (default `pwm`, the original, tested path). `gpout` requires tones
  ≥ 750 Hz (GPOUT divisor ≤ 65535 from 48 MHz); validated in `tone_parse.h` (host-tested).
- `gpout` start: pad 2 mA + slow slew, then `clock_gpio_init_int_frac16(24, CLK_USB, div, 0)`.
  Switch: write the GPOUT2 divisor, then take the next rising edge of GPIO 24 as the switch moment.
  Release (always): GPIO 24 → SIO input with pull-down, then `clock_stop(clk_gpout2)`.
- Result line reports `tonesrc=` and the actual tone frequencies.
- Safety checks repeated: builds reproducible; safety net first; disassembly: disarmed builds have **no**
  GPIO 24 drive at all (PWM 0, GPOUT 0); armed builds exactly one PWM and one GPOUT call site, both only
  reachable after interlock → load → CDONE.

## 4. Test design
Edge-pulse circuits `tone/edge_pulse.py`: out = tone XOR (tone delayed through L buffer LUTs), clockless;
a pulse of the chain's propagation delay at every tone edge (20,000 pulses/s at 10 kHz), L = 1..16.
Pulse width (ns) = high_us / (2 × f × 1 s). Same circuits measured with `tonesrc=pwm` (locked) and
`tonesrc=gpout` (dithered), twice each, via route A (`build/tone/dither/`), plus regressions and
GPOUT loopback/high-time checks first. Results: section 5.

## 5. Results (hardware, 2026-11-28, board C47D0549D1C3DCA2, route A, armed `tone_t1d`)
**First attempt stopped at the GPOUT loopback (H2):** 10 kHz 9,986 instead of ~9,996 and a two-tone
sequence 1,091 instead of ~1,100 (about one 1 kHz period lost each time). Causes and fixes:
- the SDK's `clock_gpio_init` enables the generator before writing the divisor → the first cycle runs at
  the previous divisor → now: divisor written before enable, and the segment starts at the first real
  rising edge;
- the "next rising edge" guess for when a new divisor takes effect was one cycle early → now the firmware
  **measures** it: new divisor written right after a rising edge, then rising edges are timestamped until
  the spacing matches the new period. Rebuilt; reproducible; safety checks repeated (disarmed builds: no
  GPIO 24 drive of either kind; armed: one PWM + one GPCK call site). `gpout` limited to ≤ 50 kHz tones.

**Second run, all pass (health check after every step):**
| Step | Expected | Measured |
|---|---|---|
| H1 PWM regression: const1 / const0 / passthrough high time | 1e6 / 0 / 5e5 µs | 999,976 / 0 / 499,998 |
| H2 GPOUT loopback 1 kHz / 10 kHz / A100+B100 ms | ~999-1,000 / ~9,996 / ~1,100 | 999 / 9,996 / 1,100 |
| H3 GPOUT high time const1 / const0 / passthrough | 100 / 0 / 50 % | 999,891 / 0 / 499,916 µs (window starts at the first real edge) |
| H4 comparison, 36 evaluations | — | below |

**H4: edge-pulse width (ns) vs delay-chain length L, 10 kHz, 1 s, two repeats each:**
| L | locked (PWM) r1, r2 | dithered (GPOUT) r1, r2 |
|---|---|---|
| 1 | 0.00, 0.00 | 1.65, 1.65 |
| 2 | 0.00, 0.00 | 3.70, 3.60 |
| 3 | 0.00, 0.00 | 5.25, 5.70 |
| 4 | 0.00, **6.65** | 6.65, 6.65 |
| 6 | **13.30, 0.00** | 9.95, 9.95 |
| 8 | 6.65, 6.65 | 14.16, 14.11 |
| 10 | 20.00, 20.00 | 17.46, 17.46 |
| 12 | 13.30, 13.30 | 21.66, 20.96 |
| 16 | 20.00, 20.00 | 28.31, 27.46 |

Findings:
1. **Locked readout = coarse, non-monotonic, and not repeatable.** Only 0 / 6.65 / 13.3 / 20 ns appear
   (multiples of 133 µs high time = one 13.33 ns sample on half of the 20,000 pulses). It is
   non-monotonic in L (L = 8 reads less than L = 6; L = 12 less than L = 10), and **the same circuit
   jumps a whole step between two evaluations** (L = 4: 0 → 6.65; L = 6: 13.3 → 0) because the PWM tone
   starts at a random system-clock phase relative to the sampler in each evaluation (2 possible phases).
   For evolution that is a fitness that can change by ±1.3e-4 on re-evaluation of an unchanged circuit,
   while differences below that are invisible.
2. **Dithered readout = smooth, monotonic, repeatable.** ≈ 1.7 ns per buffer LUT (linear from 1.65 ns at
   L = 1 to ~28 ns at L = 16); repeats agree within 0-0.85 ns; even a 1.65 ns pulse is measured. Matches
   the 16-phase simulation (~0.8 ns resolution).
3. In fitness units at 10 kHz: 1 ns of pulse width = 2e-5 of high fraction; the locked step is 1.33e-4.
   Dithering makes early, ns-scale improvements visible (docs/11, factor 1-2) — for above-threshold effects.
   Sub-threshold effects still need the analog readout.
4. The simulation (docs/11) assumed one fixed locked phase; the hardware shows the phase is random per
   evaluation (2 options), which adds the repeatability problem on top of the coarseness.

## 6. Deployment to the `tone` state and three segment-timing fixes (2026-11-28, user's go-ahead)
**Client default:** `tone/sequence.header(..., tonesrc="gpout")` writes `tonesrc=` explicitly into every
header (dithered by default; `tonesrc="pwm"` still available; the firmware's own default stays `pwm`).
`stage5b_test.py` asks for PWM explicitly (regression of the original path).
Deployed in steps, each with a route-A regression (H1-H3) first, then rollback tag + rollback file,
pre-checks, dry runs, apply, readiness from the worker log, and post-checks (pulsecount, pulsecount_v2,
stage 5b PWM, stage 6 GPOUT, `tone/dither_state_test.py`, final health):
| Image | Firmware | Finding in the post-checks | Fix |
|---|---|---|---|
| v2-tone2 | first dithered build | detector 10 kHz-after-1 kHz segments 0.0012 high: boundaries off ~0.6 ms | the divisor change takes effect at half-period granularity → compare **half**-periods |
| v2-tone3 | half-period detection + `high_ns` field | 1 kHz-after-10 kHz 0.9998 (physically ≤ 0.9991) | counters were read only after the switch was *recognised* (one new half-period late) → read them at every edge, keep the switch-edge reading |
| v2-tone4 | switch-edge reading for the segment end | detector exactly 1.00000 (too good): the new segment still started late, the half-period went nowhere | start the next segment from the same switch-edge reading (settle 0) |
| **v2-tone5** | segment start = switch edge | **detector 0.99960: 1 kHz-after-10 kHz 0.999 (its real ~0.5 ms lag, = PWM), 10 kHz 0.0**; controls ≈ 0 | — (current) |

Route A could not catch these: it only sees totals, which do not depend on where a boundary lies.
Added: per-segment `high_ns` (8th field; µs rounding cost 2 ns per pulse at 1 kHz × 500 ms).
Settle windows shorter than the switch-recognition delay (one new half-period) start at the first
possible reading; the reported scored duration is exact either way.

Locked vs dithered through the `tone` state (v2-tone5, A 500 ms + B 500 ms): L2 locked 0 pulses / 0 ns,
dithered 6.6 ns; L6 locked **0 µs high although 1,002 / 9,998 pulses were counted** (the previous run gave
13.33 ns), dithered 10.83 ns twice; L12 locked 13.33 ns, dithered 21.0 ns. (L2 gpout: only ~531/5,461 of
the expected pulses cross the input threshold — a ~6.6 ns pulse is near the limit of the pin.)

## 7. Status
- Worker image `bmc/icefarm:v2-tone5` (firmware tone_t1d ca1782bf); rollback chain
  rollback-v2-tone4/3/2 → rollback-v2-tone (PWM-only tone) → rollback-pulsecount-v2 → base.
- Use `tonesrc=gpout` (client default) for evolution.
