# Batch 3: multi-output graph bitstreams (offline verification)

All 10 shared FPGA pins are driven in every design. GPIO = the RP2350 pin that counts it
(measured map, docs/03). Predictions: exact graph cycle model; simulated: pin-level simulation
of the packed bitstream.

### b3_mixed
nodes 102, decompile True, contention 0, stray spans 0, node-sim mismatches 0, size 104090 -> OK

| FPGA pin | GPIO | graph / output node | period (clocks) | edges/period | route sw | predicted /s | simulated /s | ok |
|---|---|---|---|---|---|---|---|---|
| 27 | 20 | mod5 / `m5_o` | 10 | 1 | 9 | 4,800,000.00 | 4,800,000.00 | PASS |
| 18 | 27 | mod12 / `m12_o` | 24 | 1 | 6 | 2,000,000.00 | 2,000,000.00 | PASS |
| 19 | 23 | mod63 / `m63_o` | 126 | 1 | 7 | 380,952.38 | 380,952.38 | PASS |
| 20 | 22 | pulseN50 / `p50_o` | 50 | 1 | 5 | 960,000.00 | 960,000.00 | PASS |
| 21 | 26 | fn_and / `fand_o` | 56 | 5 | 5 | 4,285,714.29 | 4,285,714.29 | PASS |
| 23 | 25 | fn_xor / `fxor_o` | 56 | 9 | 7 | 7,714,285.71 | 7,714,285.71 | PASS |
| 25 | 30 | lfsr5_max / `lmax_4` | 31 | 8 | 7 | 12,387,096.77 | 12,387,096.77 | PASS |
| 26 | 24 | lfsr5_p30 / `lalt_4` | 30 | 7 | 5 | 11,200,000.00 | 11,200,000.00 | PASS |
| 9 | 28 | rand_s18 / `rg18_9` | 6 | 1 | 8 | 8,000,000.00 | 8,000,000.00 | PASS |
| 11 | 29 | ring10 / `r10_9` | 20 | 1 | 5 | 2,400,000.00 | 2,400,000.00 | PASS |

b3_mixed: PASS; distinct rates (>1 % apart): yes

Mutation: fn_and output LUT: AND -> pass input A (one LUT; AND -> OR would not change the edge rate).

### b3_mut_lut
nodes 102, decompile True, contention 0, stray spans 0, node-sim mismatches 0, size 104090 -> OK

| FPGA pin | GPIO | graph / output node | period (clocks) | edges/period | route sw | predicted /s | simulated /s | ok |
|---|---|---|---|---|---|---|---|---|
| 27 | 20 | mod5 / `m5_o` | 10 | 1 | 9 | 4,800,000.00 | 4,800,000.00 | PASS |
| 18 | 27 | mod12 / `m12_o` | 24 | 1 | 6 | 2,000,000.00 | 2,000,000.00 | PASS |
| 19 | 23 | mod63 / `m63_o` | 126 | 1 | 7 | 380,952.38 | 380,952.38 | PASS |
| 20 | 22 | pulseN50 / `p50_o` | 50 | 1 | 5 | 960,000.00 | 960,000.00 | PASS |
| 21 | 26 | fn_and* / `fand_o` | 56 | 7 | 5 | 6,000,000.00 | 6,000,000.00 | PASS |
| 23 | 25 | fn_xor / `fxor_o` | 56 | 9 | 7 | 7,714,285.71 | 7,714,285.71 | PASS |
| 25 | 30 | lfsr5_max / `lmax_4` | 31 | 8 | 7 | 12,387,096.77 | 12,387,096.77 | PASS |
| 26 | 24 | lfsr5_p30 / `lalt_4` | 30 | 7 | 5 | 11,200,000.00 | 11,200,000.00 | PASS |
| 9 | 28 | rand_s18 / `rg18_9` | 6 | 1 | 8 | 8,000,000.00 | 8,000,000.00 | PASS |
| 11 | 29 | ring10 / `r10_9` | 20 | 1 | 5 | 2,400,000.00 | 2,400,000.00 | PASS |

b3_mut_lut: PASS; distinct rates (>1 % apart): yes

Predicted to change vs b3_mixed: pin(s) 21 (GPIO 26); all other 9 pins identical.
Bitstream difference vs b3_mixed: 4 bit(s) in 1 tile(s): logic_tile (15,21): 4

Mutation: ring10: node r10_0 now fed from r10_6 instead of r10_9 (one edge).

### b3_mut_edge
nodes 102, decompile True, contention 0, stray spans 0, node-sim mismatches 0, size 104090 -> OK

| FPGA pin | GPIO | graph / output node | period (clocks) | edges/period | route sw | predicted /s | simulated /s | ok |
|---|---|---|---|---|---|---|---|---|
| 27 | 20 | mod5 / `m5_o` | 10 | 1 | 9 | 4,800,000.00 | 4,800,000.00 | PASS |
| 18 | 27 | mod12 / `m12_o` | 24 | 1 | 6 | 2,000,000.00 | 2,000,000.00 | PASS |
| 19 | 23 | mod63 / `m63_o` | 126 | 1 | 7 | 380,952.38 | 380,952.38 | PASS |
| 20 | 22 | pulseN50 / `p50_o` | 50 | 1 | 5 | 960,000.00 | 960,000.00 | PASS |
| 21 | 26 | fn_and / `fand_o` | 56 | 5 | 5 | 4,285,714.29 | 4,285,714.29 | PASS |
| 23 | 25 | fn_xor / `fxor_o` | 56 | 9 | 7 | 7,714,285.71 | 7,714,285.71 | PASS |
| 25 | 30 | lfsr5_max / `lmax_4` | 31 | 8 | 7 | 12,387,096.77 | 12,387,096.77 | PASS |
| 26 | 24 | lfsr5_p30 / `lalt_4` | 30 | 7 | 5 | 11,200,000.00 | 11,200,000.00 | PASS |
| 9 | 28 | rand_s18 / `rg18_9` | 6 | 1 | 8 | 8,000,000.00 | 8,000,000.00 | PASS |
| 11 | 29 | ring10* / `r10_9` | 14 | 1 | 5 | 3,428,571.43 | 3,428,571.43 | PASS |

b3_mut_edge: PASS; distinct rates (>1 % apart): yes

Predicted to change vs b3_mixed: pin(s) 11 (GPIO 29); all other 9 pins identical.
Bitstream difference vs b3_mixed: 40 bit(s) in 1 tile(s): logic_tile (14,3): 40

### b3_shared_fn
nodes 23, decompile True, contention 0, stray spans 0, node-sim mismatches 0, size 104090 -> OK

| FPGA pin | GPIO | graph / output node | period (clocks) | edges/period | route sw | predicted /s | simulated /s | ok |
|---|---|---|---|---|---|---|---|---|
| 27 | 20 | ringA(8) / `sa_3` | 8 | 1 | 7 | 6,000,000.00 | 6,000,000.00 | PASS |
| 18 | 27 | ringB(10) / `sb_4` | 10 | 1 | 4 | 4,800,000.00 | 4,800,000.00 | PASS |
| 19 | 23 | ringC(14) / `sc3_6` | 14 | 1 | 5 | 3,428,571.43 | 3,428,571.43 | PASS |
| 20 | 22 | a.b.!c (LUT 8) / `sf_8` | 280 | 16 | 7 | 2,742,857.14 | 2,742,857.14 | PASS |
| 21 | 26 | AND3 (LUT 128) / `sf_128` | 280 | 18 | 6 | 3,085,714.29 | 3,085,714.29 | PASS |
| 23 | 25 | !b.!c (LUT 3) / `sf_3` | 280 | 24 | 8 | 4,114,285.71 | 4,114,285.71 | PASS |
| 25 | 30 | LUT 49 / `sf_49` | 280 | 30 | 8 | 5,142,857.14 | 5,142,857.14 | PASS |
| 26 | 24 | LUT 53 / `sf_53` | 280 | 37 | 7 | 6,342,857.14 | 6,342,857.14 | PASS |
| 9 | 28 | LUT 73 / `sf_73` | 280 | 44 | 7 | 7,542,857.14 | 7,542,857.14 | PASS |
| 11 | 29 | XOR3 (LUT 150) / `sf_150` | 280 | 55 | 6 | 9,428,571.43 | 9,428,571.43 | PASS |

b3_shared_fn: PASS; distinct rates (>1 % apart): yes

### b3_shared_div
nodes 21, decompile True, contention 0, stray spans 0, node-sim mismatches 0, size 104090 -> OK

| FPGA pin | GPIO | graph / output node | period (clocks) | edges/period | route sw | predicted /s | simulated /s | ok |
|---|---|---|---|---|---|---|---|---|
| 27 | 20 | t1 (/2^2) / `dv_t1` | 4 | 1 | 6 | 12,000,000.00 | 12,000,000.00 | PASS |
| 18 | 27 | t2 (/2^3) / `dv_t2` | 8 | 1 | 7 | 6,000,000.00 | 6,000,000.00 | PASS |
| 19 | 23 | t3 (/2^4) / `dv_t3` | 16 | 1 | 6 | 3,000,000.00 | 3,000,000.00 | PASS |
| 20 | 22 | t4 (/2^5) / `dv_t4` | 32 | 1 | 5 | 1,500,000.00 | 1,500,000.00 | PASS |
| 21 | 26 | t5 (/2^6) / `dv_t5` | 64 | 1 | 7 | 750,000.00 | 750,000.00 | PASS |
| 23 | 25 | t6 (/2^7) / `dv_t6` | 128 | 1 | 6 | 375,000.00 | 375,000.00 | PASS |
| 25 | 30 | t7 (/2^8) / `dv_t7` | 256 | 1 | 7 | 187,500.00 | 187,500.00 | PASS |
| 26 | 24 | t8 (/2^9) / `dv_t8` | 512 | 1 | 7 | 93,750.00 | 93,750.00 | PASS |
| 9 | 28 | t9 (/2^10) / `dv_t9` | 1024 | 1 | 6 | 46,875.00 | 46,875.00 | PASS |
| 11 | 29 | t10 (/2^11) / `dv_t10` | 2048 | 1 | 4 | 23,437.50 | 23,437.50 | PASS |

b3_shared_div: PASS; distinct rates (>1 % apart): yes

All designs pass offline: True (5/5)
