# Results log (chronological)

## Offline experiments
| Date | Experiment | Result | Details |
|---|---|---|---|
| 11-17 | Tile replication (`experiment.py`) | Seed counter tile copied into 660 tiles: identical decode, 660 identical counters, 0 shorts; 132 tiles lose ColBufCtrl | `REPORT.md` |
| 11-17 | Tile anatomy + local-only genome (`tile_anatomy.py`) | Gene-encoded genomes: 0 spans, 0 shorts, placement-independent. Raw-bit mutation: ~65 % of tracks read spans, 50/60 shorted (LUT cascade) | `TILE_ANATOMY.md` |
| 11-18 | Graph compiler self-test (`graph_asc.py`) | 10/10 random graphs (6–96 nodes): decompile = compile, deterministic pack, 0 sim mismatches; mutations change 1–25 bits in one tile | `GRAPH_ASC.md` |
| 11-18 | Full fabric (`full_fabric_test.py`) | 5,280 nodes, 13,156 / 21,120 edges, all 8 checks pass | `FULL_FABRIC*.md` |
| 11-18 | Edge rejections (`analyze_rejections.py`) | 309/3,190 rejected; 308 track capacity, 1 pin reach, 0 search | README |
| 11-24 | Pulse bitstreams (`pulse_test.py`) | 5/5 pass offline (104,090 bytes, header = iCEFARM ref, pin sim = prediction) | `PULSE_OFFLINE.md` |
| 11-24 | Span routing (`span_route.py`) | 5,280/5,280 LCs reach all 10 shared pins (2–10 switches); 4 demos + 10-pin discovery design pass offline | `ROUTING.md` |
| 11-26 | Batch 2 (`batch2.py`) | 21/21 pass offline; graph cycle model = pin-level sim | `BATCH2.md` |
| 11-27 | Batch 3 (`batch3.py`), multi-output | 5 designs × 10 pins (mixed graphs, LUT mutant, edge mutant, shared 3-ring functions, shared divider chain): all pass offline; pin sim = graph model on all 50 pins; rebuild byte-identical; LUT mutation = 4 bits in 1 tile, edge rewire = 40 bits in 1 tile, each changes only its own pin | `BATCH3.md` |
| 11-26 | Firmware build | Docker rebuild = deployed firmware (except build date); v2 variants s0–s3, s1w, s2a build clean | `firmware/README.md` |

## Hardware runs (via iCEFARM, one board each time)
| Date | Board | Set | Firmware | Result |
|---|---|---|---|---|
| 11-24 | 0DD72323B12CBB01 | ring16/240/480, lfsr8, ring16_moved (local output path) | deployed | 15/15 in 0..−0.1 % |
| 11-24 | C47D0549D1C3DCA2 | 4 span-routed rings (island 1, island 3, centre, corner) | deployed | 12/12 |
| 11-26 | C47D0549D1C3DCA2 | batch 2: 21 graphs × 3 (mod5/12/50/63, pulseN50, fn_and/or/xor/nand, mutation pairs, lfsr5 ×2, rand ×3, placement ×4; up to 24 MHz) | deployed | 63/63 |
| 11-26 | C47D0549D1C3DCA2 | firmware trial step 1 (stage0.json ×2) | v2 s0 | 8/8 |
| 11-26 | C47D0549D1C3DCA2 | step 2 recovery test (H) | v2 s0 | 32 hang/recover cycles, board back to ReadyState |
| 11-26 | C47D0549D1C3DCA2 | step 3 (stage1.json ×2) | v2 s1 | 8/8 within ±0.0005 % |
| 11-26 | C47D0549D1C3DCA2 | step 4 (stage3.json ×2) | v2 s3 | **0/8 (all 0 pulses)** |
| 11-26 | C47D0549D1C3DCA2 | step 5a (stage2_gpio20.json ×2) | v2 s2a | 8/8 within ±0.0005 % |
| 11-26 | C47D0549D1C3DCA2 | step 5b (stage2_gpio20.json ×2) | v2 s2 | **0/8 (all 0 pulses)** |
| 11-26 | C47D0549D1C3DCA2 | step 5c (stage3.json ×2) | v2 s1w | 8/8 within ±0.021 % |
| 11-26 | C47D0549D1C3DCA2 | 6a (stage2_gpio20.json ×2) | v2 s2b (8 ch) | 8/8 |
| 11-26 | C47D0549D1C3DCA2 | 6b (stage2_gpio20.json ×2) | v2 s2c (10 ch, fixed) | 8/8 |
| 11-26 | C47D0549D1C3DCA2 | 6c negative control (×1) | v2 s2x | hang/watchdog loop as predicted (no records) |
| 11-26 | C47D0549D1C3DCA2 | discovery design, layout 1, one channel per run (×2) | v2 s2c, s2cr1-9 | 6 as predicted; 8 on other pins than the schematic text says; 36-38 = 0 (map evidence, recorded as pass=false) |
| 11-26 | C47D0549D1C3DCA2 | discovery design, layout 2 (GPIO 20, 22-30), one channel per run (×2) | v2 s2d, s2dr1-9 | **20/20 within ±0.001 %** — all 10 pins |
| 11-26 | C47D0549D1C3DCA2 | s3d_check (4 W tests + header-less discovery, ×2) | v2 s3d | 8/8 W; header-less 2 × 15,000 (sticky window bug) |
| 11-26 | C47D0549D1C3DCA2 | s3d_check | v2 s3e | **10/10** |
| 11-28 | C47D0549D1C3DCA2 | dithered tone deployed to the `tone` state (v2-tone2→5, three segment-timing fixes); post-checks: detector 0.99960 (gpout), controls ≈ 0, PWM regression pass | tone state | see docs/12 §6 |
| 11-28 | C47D0549D1C3DCA2 | dithering: GPOUT tone (tonesrc=gpout) checks + edge-pulse width L=1..16, locked vs dithered ×2 | tone_t1d (route A) | locked: 0/6.65/13.3/20 ns, non-monotonic, jumps between repeats; dithered: 1.65→28 ns smooth, repeat ±<1 ns |
| 11-27 | C47D0549D1C3DCA2 | tone stage 6: hand-built detector + controls, Thompson 10×500 ms | `tone` state | detector **0.99962**; clock off 0; const/pass/inv ≤ 0.00002 |
| 11-27 | C47D0549D1C3DCA2 | tone stage 4 (FPGA input path) and 5b (`tone` iCEFARM state: passthrough, const1/0, Thompson 10×500 ms, interlock) | tone_t1d | all pass; passthrough Thompson fitness 0.00000 |
| 11-27 | C47D0549D1C3DCA2 | tone stages 1-3 (route A): clock ÷1/÷2/off, interlock accept/reject, tone loopback 1 kHz / 10 kHz / two-tone | tone_t0d, tone_t1d | all pass (details docs/09 section 10) |
| 11-27 | C47D0549D1C3DCA2 | iCEFARM `variance` (VarMax) state: const0 / const1 / ring16 ×2 | variance (iCEFARM) | identical readings (mean 54 counts) and fitness 0.56-0.71: the ADC reads an unconnected pad (docs/04) |
| 11-27 | C47D0549D1C3DCA2 | batch 3: 5 multi-output designs × 2 (`batch3_run.py`) | `pulsecount_v2` | **100/100 channel reads**, worst error 2.1e-5; each mutant changed only its own pin (GPIO 26: 4.29 M -> 6.00 M; GPIO 29: 2.40 M -> 3.43 M), other 9 pins unchanged |
| 11-27 | C47D0549D1C3DCA2 | route B: discovery ×2 (1 s) + ×1 (100 ms, client W header) | `pulsecount_v2` (s3e) | **30/30 channel reads**, all 10 channels per evaluation, window_us 1000001-1000008 / 100001 |
| 11-26 | C47D0549D1C3DCA2 | health checks after each step | deployed | all pass (after 5b: one reservation miss while re-flashing, retry passed) |

Totals (from `build/pulse/hardware_results.jsonl`, 279 records, 2026-11-27 08:45): **247 pass**.
All 32 non-passing records are explained: v2 s3 0/8 and s2 0/8 (loader starved of a PIO); 14 layout-1
discovery reads predicted from the wrong "schematic text" map (they are the map evidence); 2 s3d reads
hit by the sticky-window bug. Health checks with the deployed firmware: 35/35 so far (2 on the route B worker).

## Key numbers
- The deployed counter window is 999–1000 ms, so readings are always 0 to −0.1 % low. v2 s1 removes this
  (±0.0005 %, a few counts high, consistent with alarm latency).
- 48 MHz clock is exact (clk_usb). The counter works at ≥ 24 MHz output, and catches 21 ns pulses.
- About 1.2 s per evaluation with the deployed firmware (load + 1 s window). The recovery cycle is ~12 s.
