# Patch uploads — board E (state timed-analog-measurement-patch)

Medians. Digital: 4,096 cycles at 1 MHz (measure + reply ≈ 6 ms); analog: windows as named. *USB write* = the worker writing the file (host clock); *receive*, *apply*, *program* = the firmware's own timers; *per circuit* = send → last result divided by the batch size.

| Case | Batch | Per circuit (s) | USB write (ms) | RP receive (ms) | Patch apply (ms) | FPGA program (ms) | Measure + reply (ms) | Write → result (ms) |
|---|---|---|---|---|---|---|---|---|
| full 2 ms, alone | 1 | 0.287 | 182.2 | 180.5 | — | 23.7 | 2.8 | 216.3 |
| full 2 ms, batch of 16 | 16 | 0.219 | 177.3 | 175.5 | — | 23.7 | 2.8 | 211.4 |
| full 1.1 s, batch of 8 | 8 | 1.314 | 177.1 | 175.3 | — | 23.7 | 1,101.0 | 1,309.6 |
| patch 2 ms, alone | 1 | 0.086 | 2.9 | 1.1 | 6.7 | 23.7 | 2.8 | 36.7 |
| patch 2 ms, batch of 16 | 16 | 0.049 | 3.0 | 1.1 | 6.7 | 23.7 | 2.8 | 36.7 |
| patch 1.1 s, batch of 8 | 8 | 1.151 | 3.3 | 1.2 | 6.7 | 23.7 | 1,101.0 | 1,135.2 |

**The RP2350 alone (bench, 100 iterations each; firmware timers, medians in µs):**

| Case | Change BRAM | Checksum | Interlock | Load (init … close + CDONE) | Load min–max | Stream | One iteration | Total (100) |
|---|---|---|---|---|---|---|---|---|

PC: building 16 circuits took 3.5 s (compile, write, safety checks).
