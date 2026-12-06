# tone2 worker image — APPLIED 2026-12-05

`bmc/icefarm:v2-tone5-stream2-tone2` = `v2-tone5-stream2` + tone2 firmware in the `tone` state (`tone2.uf2` =
`firmware/out/tone2_t1d.uf2`, sha256 ea1db900…) + ToneState parser with the fields `var1_dec_x100`, `var1_raw_x100`.
tone2 = tone_fw + `tonesrc=none` (GPIO 24 never driven: input-free experiments) + per-segment ADC1 variance (mean |Δ|
of consecutive ADC1 samples, decimated by `vdec`, and raw). Interlock S3 unchanged.

Checks: host parser tests; clean build; parser accepts tone2 and older lines; dry-run + rollback dry-run; applied:
9 ReadyState (board I recovered from the stuck iCEFARM VarMax firmware by the worker restart), health 9/9, H4 tone
regression PASS, VarMax smoke on board I (const 0/1 ≈ 0, ring oscillator ≈ 120, random oscillators ≈ 180–190 counts,
repeatable).

Rollback: `docker compose -p icefarm -f <compose.yml> -f ../icefarm_stream2/compose.override.stream2.yml up -d --no-deps --no-build --pull never worker`.
