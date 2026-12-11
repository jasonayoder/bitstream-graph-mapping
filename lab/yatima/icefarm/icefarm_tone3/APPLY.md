# tone3 worker image — APPLIED 2026-12-09

`bmc/icefarm:v2-tone5-stream2-tone2-tone3` = `v2-tone5-stream2-tone2` + tone3 firmware in the `tone` state (`tone3.uf2` =
`firmware/out/tone3_t1d.uf2`, sha256 9f9c3e95…). ToneState parser unchanged (it already stores extra key=value fields).
tone3 = tone2 + RP2350 die temperature `temp0=` (before the timed window) and `temp1=` (after it) in the result line;
(the client used to record `temp_c`; removed 2026-12-10 because the reading is contaminated.)

Applied (user go-ahead 2026-12-09): compose dry run, then
`docker compose -p icefarm -f <compose.yml> -f compose.override.tone3.yml up -d --no-deps --no-build --pull never worker`.
9 ReadyState, health 9/9, board I remeasure OK (fitness 0.47-0.49, temps 28-32 C).
**Sensor: NOT VALID while a circuit runs (2026-12-10 correction, docs/history/25): the reading is contaminated by FPGA activity; bgm no longer records it.**

Rollback: `docker compose -p icefarm -f <compose.yml> -f ../icefarm_tone2/compose.override.tone2.yml up -d --no-deps --no-build --pull never worker`.
`tools/icefarm_up.sh` still defaults to the tone2 override: set ICEFARM_OVERRIDE to the tone3 file for `--compose`.
