# tools/firmware_trials — scripts from the firmware development trials (2026-11)

**What lives here.** The scripts used to develop and test the first bgm firmwares on hardware, one change at a time
(November 2026: the staged `pulse_count_v2` = today's `firmware/edge-counter-10ch`, the first tone firmware, the
iCEFARM VarMax state). They are kept so those trials can be understood and repeated; several depend on files from that
time (`build/`, the variant binaries in `firmware/out/`, the legacy `pulse_run.py`) and on firmware variants that are
no longer built, so treat them as **historical**. For current checks use `tools/hardware_checks/`. Moved here from
`firmware/` on 2026-12-12 (WORKLOG item 2).

| File | What it did |
|---|---|
| `route_a.py` | "route A": temporarily replaced the worker's `pulsecount` firmware file with a test variant, ran a test, restored the original (`status` still shows which firmware the worker holds — the health-check wrapper prints it) |
| `route_a_step.sh` | one guarded route-A step: refuse unless the original file is in place, run, restore, health check |
| `route_b_test.py` | "route B": end-to-end test of the `pulsecount_v2` state (now edge-counter-10ch): 10 channels against predicted frequencies, default and 100 ms windows. Still works: `ICEFARM_SERIAL=<serial> python tools/firmware_trials/route_b_test.py` (needs `build/route/manifest_discovery.json`) |
| `icefarm_v2_client.py` | the small client for that state used by `route_b_test.py` |
| `make_fwtests.py`, `make_discovery_tests.py` | built the test sets (bitstreams + expected counts) for the staged trial into `build/` |
| `varmax_test.py` | first test of iCEFARM's own VarMax (`variance`) state on an unwired and a wired board |
| `stress_build.sh` | rebuilt the firmwares many times to catch compiler crashes and non-reproducible builds (superseded by `firmware/repro_check.sh`) |
