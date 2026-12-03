# stream2 worker image (bgm M7) — APPLIED 2026-12-03 04:18

Applied per the procedure below (no reservations, dry-run, rollback dry-run OK): 8 ReadyState, no worker errors, health
check 8/8, H6 multi-output probe PASS (pins 27/18/9/19 bit for bit), H1 regression PASS, temp_c reported (27.4 °C).

`bmc/icefarm:v2-tone5-stream2` = `v2-tone5-stream1` + stream2 firmware in the `stream` state + parser update.
Built 2026-12-02 (`docker build -f Dockerfile.stream2 -t bmc/icefarm:v2-tone5-stream2 .`), stream2.uf2 =
`firmware/out/stream2_t1.uf2` (sha256 87368ab6…). Backward compatible: without `outs=` the result line is that of
stream1 plus `temp_c=`, so legacy runs (d8a) keep working.

## Changes
- firmware/stream2_fw: header key `outs=<pins>` (27, 18, 19, 20, 21, 23, 25, 9, 11; never 26/35) samples up to 9
  FPGA outputs per cycle (PIO `in pins, 11` over GPIO 20–30, 31 PIO cycles per FPGA cycle), result `o<pin>=<hex>`;
  RP2350 temperature `temp_c=` in every ok line; every FPGA-output GPIO is an SIO input with no pulls at boot and
  before every run. Interlock S3 unchanged (size, header, OE bits of pins 26/35).
- StreamState.py: `o<pin>` values stay hex strings; `temp_c` parsed as float.

## Offline checks done
host parser tests (valid sets, 26/35/duplicates/malformed refused), interlock identical to stream_fw, clean build
(no warnings, 44 KB text, 178 KB bss), parser unit check, probe design: read-back netlist, S3+S4 with the stream2
output set (single-output S4 refuses it), yosys simulation 60/60 edges (tests/slow/test_stream2_probe.py).

## Apply (only with the user's go-ahead after the host RAM fix; docs/guide/operations.md)
```bash
cd ~/Desktop/bitstream-mapping-claude/patches/icefarm_stream2
C="docker compose -p icefarm -f $HOME/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml"
# 1. no reservations active (all runs stopped), boards health-checked
$C -f compose.override.stream2.yml up -d --no-deps --no-build --pull never --dry-run worker
$C -f compose.override.stream2.yml up -d --no-deps --no-build --pull never worker
# 2. wait for 8 ReadyState lines in the worker log; health check every board
# 3. H6 on a free board: BGM_HW_SERIAL=<serial> .venv312/bin/python -m pytest -m hw tests/hw/test_stream2.py -x
#    and the regression stage H1 (tests/hw/test_stages.py::test_h1_stream_fabric8)
```
Rollback: `$C -f ../icefarm_pulsecount_v2/compose.override.stream.yml up -d --no-deps --no-build --pull never worker`.
