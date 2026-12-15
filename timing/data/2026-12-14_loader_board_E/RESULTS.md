# Run-time block-RAM writes with the BRAM loader — board E

Every evaluation: the loader (reloaded by a 1-byte patch), then writes of random words to random places in the 30 block RAMs and a read-back of each, in one stream (firmware clocked-digital-stream v4).

| Stream clock | Evaluations | Words written and read back | Correct |
|---|---|---|---|
| 125,000 Hz | 3 | 750 | 750 |
| 250,000 Hz | 3 | 750 | 750 |
| 500,000 Hz | 3 | 750 | 750 |
| 1,000,000 Hz | 3 | 750 | 750 |

**Time per word at 1 MHz** (measure + reply on the worker's clock, from the FPGA programmed to the result line; medians):

| Writes per evaluation | Stream cycles | Measure + reply (ms) |
|---|---|---|
| 1 | 35 | 0.29 |
| 16 | 500 | 0.90 |
| 128 | 3,972 | 5.71 |
| 256 | 7,940 | 11.52 |
| 512 | 15,876 | 22.62 |

Straight line: 1.411 µs per stream cycle + 0.22 ms → **43.8 µs per written word end to end**, 22,855 words/s (46 kB/s). The slope also contains the result line, which grows with the stream (one hex digit per 4 cycles); the stream alone runs at 1.074 µs per cycle (the bench: 4,096 cycles in 4.40 ms), i.e. 33.3 µs per word on the board, 30,035 words/s.
