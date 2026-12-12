# txsafe worker image — the USB output fix in all bgm firmwares (journal 29)

`bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4-txsafe` = the tone4 image + the same fix for the two other
bgm firmwares:
- `stream` state: `stream3.uf2` = `firmware/clocked-digital-stream` build `stream3_t1` (= stream2_t1, the build it replaces, + fix),
  sha256 6d7503b6…; the unfixed stream2 hung after every 628/756/884-byte result line (4/4, `runs/zlp_stream2_baseline`).
- `pulsecount_v2` state: `pulse_count_v2_s3f.uf2` = `firmware/edge-counter-10ch` variant `s3f` (= s3e + fix, `TX_SAFE=1`),
  sha256 fcf844e2…. Its result line (≤ 320 bytes) cannot reach the hang condition; the fix is defensive. With
  `TX_SAFE=0` the changed source rebuilds s3e identical to the deployed one except the 5-byte build date.
- `tone` state: tone4 (unchanged from the tone4 image).

Build: `docker build -f Dockerfile.txsafe -t bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4-txsafe .` (needs the
tone4 image). Two clean rebuilds of stream3_t1 and s3f byte-identical; stream3's parser/interlock files unchanged.

Apply: dry run, then `docker compose -p icefarm -f <compose.yml> -f compose.override.txsafe.yml up -d --no-deps
--no-build --pull never worker`; 9 ReadyState, 9 available, health 9/9; verification in journal 29.

Rollback: `../icefarm_tone4/compose.override.tone4.yml` (stream2 + s3e back, tone4 stays).
