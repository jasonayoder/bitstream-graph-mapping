# Span routing to output pins

## 1. Coverage: route length (switches) from every LC to each RP2350-shared pin

| FPGA pin | IO cell | LCs that can reach it | min | median | max switches |
|---|---|---|---|---|---|
| 27 | (18, 31, 1) | 5280 / 5280 | 2 | 7 | 9 |
| 18 | (22, 0, 1) | 5280 / 5280 | 2 | 7 | 10 |
| 19 | (21, 0, 1) | 5280 / 5280 | 2 | 7 | 10 |
| 20 | (19, 0, 1) | 5280 / 5280 | 2 | 7 | 10 |
| 21 | (18, 0, 1) | 5280 / 5280 | 2 | 7 | 9 |
| 23 | (19, 31, 0) | 5280 / 5280 | 2 | 7 | 10 |
| 25 | (19, 31, 1) | 5280 / 5280 | 2 | 7 | 10 |
| 26 | (18, 31, 0) | 5280 / 5280 | 2 | 7 | 9 |
| 9 | (15, 0, 0) | 5280 / 5280 | 2 | 6 | 9 |
| 11 | (17, 0, 0) | 5280 / 5280 | 2 | 7 | 9 |

## 2. Pin-27 demos over spans (testable with the current pulsecount firmware)

| test | ring tiles | route switches | decompile | contention | stray spans | node-sim mismatches | predicted pulses/s | simulated pulses/s | result |
|---|---|---|---|---|---|---|---|---|---|
| span_ring_island1 | [(2, 3), (3, 3)] | 8 | True | 0 | 0 | 0 | 1,500,000 | 1,500,000 | PASS |
| span_ring_island3 | [(22, 5), (23, 5)] | 8 | True | 0 | 0 | 0 | 1,500,000 | 1,500,000 | PASS |
| span_ring_centre | [(11, 15), (12, 15)] | 8 | True | 0 | 0 | 0 | 1,500,000 | 1,500,000 | PASS |
| span_ring_corner | [(1, 30), (2, 30)] | 7 | True | 0 | 0 | 0 | 1,500,000 | 1,500,000 | PASS |

## 3. Multi-pin discovery design (needs the multi-channel firmware to measure)

Output IO-cell bits learned from an arachne design (pin: settings):

- pin 27 (18, 31, 1): IOB_1 PINTYPE_0 @(18, 31), IOB_1 PINTYPE_3 @(18, 31), IOB_1 PINTYPE_4 @(18, 31), IoCtrl REN_0 @(18, 31), IoCtrl cf_bit_39 @(18, 31)
- pin 18 (22, 0, 1): IOB_1 PINTYPE_0 @(22, 0), IOB_1 PINTYPE_3 @(22, 0), IOB_1 PINTYPE_4 @(22, 0), IoCtrl REN_0 @(22, 0), IoCtrl cf_bit_39 @(22, 0)
- pin 19 (21, 0, 1): IOB_1 PINTYPE_0 @(21, 0), IOB_1 PINTYPE_3 @(21, 0), IOB_1 PINTYPE_4 @(21, 0), IoCtrl REN_0 @(21, 0), IoCtrl cf_bit_39 @(21, 0)
- pin 20 (19, 0, 1): IOB_1 PINTYPE_0 @(19, 0), IOB_1 PINTYPE_3 @(19, 0), IOB_1 PINTYPE_4 @(19, 0), IoCtrl REN_0 @(19, 0), IoCtrl cf_bit_39 @(19, 0)
- pin 21 (18, 0, 1): IOB_1 PINTYPE_0 @(18, 0), IOB_1 PINTYPE_3 @(18, 0), IOB_1 PINTYPE_4 @(18, 0), IoCtrl REN_0 @(18, 0), IoCtrl cf_bit_39 @(18, 0)
- pin 23 (19, 31, 0): IOB_0 PINTYPE_0 @(19, 31), IOB_0 PINTYPE_3 @(19, 31), IOB_0 PINTYPE_4 @(19, 31), IoCtrl REN_1 @(19, 31), IoCtrl cf_bit_35 @(19, 31)
- pin 25 (19, 31, 1): IOB_1 PINTYPE_0 @(19, 31), IOB_1 PINTYPE_3 @(19, 31), IOB_1 PINTYPE_4 @(19, 31), IoCtrl REN_0 @(19, 31), IoCtrl cf_bit_39 @(19, 31)
- pin 26 (18, 31, 0): IOB_0 PINTYPE_0 @(18, 31), IOB_0 PINTYPE_3 @(18, 31), IOB_0 PINTYPE_4 @(18, 31), IoCtrl REN_1 @(18, 31), IoCtrl cf_bit_35 @(18, 31)
- pin 9 (15, 0, 0): IOB_0 PINTYPE_0 @(15, 0), IOB_0 PINTYPE_3 @(15, 0), IOB_0 PINTYPE_4 @(15, 0), IoCtrl REN_1 @(15, 0), IoCtrl cf_bit_35 @(15, 0)
- pin 11 (17, 0, 0): IOB_0 PINTYPE_0 @(17, 0), IOB_0 PINTYPE_3 @(17, 0), IOB_0 PINTYPE_4 @(17, 0), IoCtrl REN_1 @(17, 0), IoCtrl cf_bit_35 @(17, 0)

| FPGA pin | ring length | route switches | predicted pulses/s | simulated pulses/s |
|---|---|---|---|---|
| 27 | 16 | 6 | 1,500,000.00 | 1,500,000.00 |
| 18 | 24 | 5 | 1,000,000.00 | 1,000,000.00 |
| 19 | 32 | 6 | 750,000.00 | 750,000.00 |
| 20 | 40 | 6 | 600,000.00 | 600,000.00 |
| 21 | 48 | 5 | 500,000.00 | 500,000.00 |
| 23 | 56 | 5 | 428,571.43 | 428,571.43 |
| 25 | 64 | 6 | 375,000.00 | 375,000.00 |
| 26 | 72 | 6 | 333,333.33 | 333,333.33 |
| 9 | 80 | 7 | 300,000.00 | 300,000.00 |
| 11 | 88 | 7 | 272,727.27 | 272,727.27 |

Discovery design: decompile True, contention 0, stray spans 0, node-sim mismatches 0, 104090 bytes -> PASS

## Hardware run 2026-11-24: span-routed demos on pin 27 (board C47D0549D1C3DCA2, current pulsecount firmware)

| test | measured (3 runs) | error range | result |
|---|---|---|---|
| span_ring_island1 | 1,499,047, 1,499,903, 1,498,886 | -0.0743% .. -0.0065% | 3/3 PASS |
| span_ring_island3 | 1,499,881, 1,499,658, 1,499,971 | -0.0228% .. -0.0019% | 3/3 PASS |
| span_ring_centre | 1,498,753, 1,499,935, 1,499,549 | -0.0831% .. -0.0043% | 3/3 PASS |
| span_ring_corner | 1,499,735, 1,498,524, 1,499,445 | -0.0984% .. -0.0177% | 3/3 PASS |

All 12 within the [-0.1%, 0%] pass band (predicted 1,500,000 pulses/s). The span routes work on silicon
from both outer logic islands, the centre and the far corner, on a second board.
