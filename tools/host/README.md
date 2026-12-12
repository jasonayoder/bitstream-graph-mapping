# tools/host — checks of the lab computer

Introduced when the lab computer had a faulty RAM module (journal 19; fixed 2026-12-07): long hardware runs should not
start, or continue, on a host that corrupts memory or runs out of it.

### `hw_guard.sh` — go / stop before a hardware stage
- **What it does:** exits 0 (go) unless the kernel logged a new segfault since a reference time or free memory is
  below a minimum; prints both numbers. Many hardware tools call it before and during long runs.
- **Run:** `tools/host/hw_guard.sh` (defaults for yatima) or `tools/host/hw_guard.sh "2026-12-07 00:00" 8000`
- **Use it when:** before any long hardware run (the tools do it for you).
- **You get:** `hw_guard: OK` or `hw_guard: STOP …` with the reason; exit code 0 / 1.

### `memchk.py` — user-space memory test
- **What it does:** fills an array of the given size (GB) with test patterns and counts mismatches when reading back.
- **Run:** `python tools/host/memchk.py 12`
- **Use it when:** after a hardware change of the host, or if unrelated programs crash.
- **You get:** the number of mismatches (0 expected).
