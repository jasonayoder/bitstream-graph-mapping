# Pulse-count bitstreams: offline verification

Pin-level simulation of the icebox_vlog netlist of each unpacked bitstream: rising edges on pin 27, converted to pulses/s at 48 MHz, versus the analytic prediction.

| test | nodes | tiles | bytes | header = iCEFARM ref | decompile | contention | spans | node-sim mismatches | edge spacing (cycles) | predicted pulses/s | simulated pulses/s | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring16 | 16 | 2 | 104090 | True | True | 0 | 0 | 0 | [32.0] | 1,500,000.00 | 1,500,000.00 | PASS |
| ring240 | 240 | 30 | 104090 | True | True | 0 | 0 | 0 | [480.0] | 100,000.00 | 100,000.00 | PASS |
| ring480 | 480 | 60 | 104090 | True | True | 0 | 0 | 0 | [960.0] | 50,000.00 | 50,000.00 | PASS |
| lfsr8 | 18 | 4 | 104090 | True | True | 0 | 0 | 0 | [32.0, 48.0, 64.0] | 752,941.18 | 752,941.18 | PASS |

LFSR: XNOR taps (8,6,5,4), period 255 steps, 64 rising edges of l7 per period; one step per 16 clocks.
| ring16_moved | 26 | 12 | 104090 | True | True | 0 | 0 | 0 | [32.0] | 1,500,000.00 | 1,500,000.00 | PASS |

All pass: True

## Hardware run 2026-11-24 (board 0DD72323B12CBB01, via iCEFARM pulsecount)

| test | predicted pulses/s | measured (3 runs) | error range | result |
|---|---|---|---|---|
| ring16 | 1,500,000.00 | 1,498,643, 1,499,949, 1,498,568 | -0.0955% .. -0.0034% | 3/3 PASS |
| ring240 | 100,000.00 | 99,925, 99,913, 99,965 | -0.0870% .. -0.0350% | 3/3 PASS |
| ring480 | 50,000.00 | 49,982, 49,976, 49,960 | -0.0800% .. -0.0360% | 3/3 PASS |
| lfsr8 | 752,941.18 | 752,486, 752,209, 752,475 | -0.0972% .. -0.0605% | 3/3 PASS |
| ring16_moved | 1,500,000.00 | 1,498,829, 1,498,651, 1,499,705 | -0.0899% .. -0.0197% | 3/3 PASS |

All 15 within 0.1%. Every error is negative and between 0 and -0.1%. That matches the firmware's
counting window: it ends at `to_ms_since_boot() + 1000`, so it lasts 999-1000 ms depending on where in a
millisecond counting starts. The deviation is a measurement artifact, not circuit behaviour.
Placement test: ring16 and ring16_moved agree within that window error.
