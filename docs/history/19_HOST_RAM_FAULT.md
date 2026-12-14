# 19 Host memory fault (2026-12-02)

**Conclusion:** strong evidence of faulty RAM, not yet proof. A boot-time memory test (memtest86+) is needed to
confirm it and to find the failing module. All hardware runs are stopped until then.

## Crash history (kernel log, 30 days)
| When | Crashed programs | Count |
|---|---|---|
| Nov 13 08:53 | tracker-miner (desktop indexer) | 1 |
| Nov 23 01:10 / 09:43 | apport (crash reporter), mongosh ×2 | 3 |
| **Dec 2 01:25–01:29** | arachne-pnr ×2, iceunpack, python3.10, python3.12 ×8 | **12** |
| after Dec 2 01:29 (checked 03:14, 09:13, 13:34) | — | **0** |

- Unrelated programs in separate processes crashed: a user-space bug cannot do that; the cause sits below them
  (RAM, CPU or kernel).
- All are invalid reads ("error 4") at addresses that look like bit-flipped pointers (e.g. `0x100000aad6e9`).
- The burst happened at peak memory load (three live runs + their verifier pools + a slow test building large
  routing tables); no crashes since, at lower load. No kernel machine-check/EDAC messages (none are expected:
  the i5-2400 platform has non-ECC RAM).

## Effect on the runs
The S4 decoder (icebox_vlog / iceunpack) crashed → the client verifier refused the bitstreams (fail-safe) → r2n and
d8a stopped themselves (01:27, 01:29); r2c was stopped by hand (STOP file + SIGTERM, 01:30). Health checks of boards
A, B and D: PASS. Board safety does not depend on host RAM: S3 (pin 26/35 output enables) also runs in the RP2350
firmware.

## Memory test (`tools/memchk.py`, user space, no reboot)
Fills a uint64 array with patterns and compares; passes 4–5 recompute a pattern with an extra temporary array
(two identical, deterministic computations — they can only differ through faulty memory).
| Size | Fixed-pattern passes 0–3 | Computed passes 4–5 |
|---|---|---|
| 1 GB | 0 | 0 |
| 2 GB | 0 | 0 |
| 6 GB (~19 GB resident) | 0 | **153 and 1,010 corrupted words** |

Errors are non-deterministic and appear only when most of the RAM is in use: consistent with a bad region of
physical memory that is reached only at high occupancy.

## Not determined
DIMM population/part numbers (`dmidecode` needs root); a user-space test cannot target physical addresses or rule
out the memory controller/kernel. CPU temperature ~60 °C (overheating unlikely). Uptime 47 days at the time.

## To do (user)
1. Reboot → Ubuntu GRUB menu → **Memory test (memtest86+)**, at least one full pass. (Rebooting stops iCEFARM;
   bring it back with [`tools/icefarm_up.sh`](../../lab/yatima/icefarm-startup.md).)
2. If errors: test one module at a time, replace/remove the failing one.
3. Afterwards: `.venv312/bin/python tools/memchk.py 12` (expect 0), health check every board, then decide which
   runs to restart (legacy r2c/r2n/d8a or new bgm runs).
