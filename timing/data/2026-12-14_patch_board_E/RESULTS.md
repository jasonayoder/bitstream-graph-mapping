# Patch uploads and the RP2350-only loop — board E (clocked-digital-stream v4)

Medians. Digital stimulus: 4,096 cycles at 1 MHz (measure + reply ≈ 6 ms). *USB write* = the worker writing the file (host clock); *receive*, *apply*, *program* = the firmware's own timers; *per circuit* = send → last result divided by the batch size.

| Case | Batch | Per circuit (s) | USB write (ms) | RP receive (ms) | Patch apply (ms) | FPGA program (ms) | Measure + reply (ms) | Write → result (ms) |
|---|---|---|---|---|---|---|---|---|
| full, alone | 1 | 0.285 | 182.2 | 175.2 | — | 23.6 | 5.9 | 219.2 |
| full, batch of 16 | 16 | 0.231 | 183.1 | 175.8 | — | 23.6 | 5.9 | 220.1 |
| fabric patch, alone | 1 | 0.085 | 7.9 | 1.1 | 7.4 | 23.6 | 6.0 | 45.4 |
| fabric patch, batch of 16 | 16 | 0.061 | 8.0 | 1.1 | 7.4 | 23.6 | 5.9 | 45.4 |
| BRAM patch 2 B, batch of 6 | 6 | 0.063 | 5.0 | 0.1 | 7.4 | 23.6 | 5.9 | 43.7 |
| BRAM patch 512 B, batch of 6 | 6 | 0.063 | 7.3 | 0.3 | 7.4 | 23.6 | 6.0 | 44.6 |
| BRAM patch 15360 B, batch of 6 | 6 | 0.083 | 32.5 | 25.5 | 7.4 | 23.6 | 5.9 | 69.8 |

**The RP2350 alone (bench, 100 iterations each; firmware timers, medians in µs):**

| Case | Change BRAM | Checksum | Interlock | Load (init … close + CDONE) | Load min–max | Stream | One iteration | Total (100) |
|---|---|---|---|---|---|---|---|---|
| bench 0 B, no stream | 0 | 1,339 | 4 | 23,580 | 23,578–23,672 | 0 | 24,922 | 2,492 ms |
| bench 2 B, no stream | 1 | 1,338 | 4 | 23,579 | 23,579–23,656 | 0 | 24,922 | 2,492 ms |
| bench 512 B, no stream | 42 | 1,338 | 4 | 23,579 | 23,578–23,648 | 0 | 24,963 | 2,496 ms |
| bench 15360 B, no stream | 1,230 | 1,338 | 4 | 23,579 | 23,578–23,637 | 0 | 26,151 | 2,615 ms |
| bench 0 B + stream 4,096 cycles | 1 | 1,344 | 7 | 23,597 | 23,593–23,657 | 4,400 | 29,348 | 2,935 ms |
| bench 512 B + stream 4,096 cycles | 44 | 1,342 | 7 | 23,597 | 23,593–23,669 | 4,400 | 29,390 | 2,939 ms |

PC: building 16 circuits took 3.9 s (compile, write, safety checks).
