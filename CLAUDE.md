# Project instructions (bitstream-graph-mapping / bgm)

- Start every session with `docs/index.md` (status, boards, where things are), then `docs/decisions/` (authoritative
  decisions, currently 0001-bgm-v1) and `docs/guide/operations.md` (hardware safety rules — they are binding).
- The new package is `src/bgm/` (editable install in `.venv312`); the original research code (repo root, `tone/`)
  stays runnable and moves to `legacy/` only at a clean restart of the live runs (decision 22).
- Never edit code that a live run re-imports (`tone/evolve.py`, `tone/evolve_fabric.py`, `tone/continuous*.sh`,
  and their imports) while r2c/r2n/d8a run.
- Never open `/dev/ttyACM*` directly; boards are used only via iCEFARM, health check after every hardware step.
- FPGA designs must never drive FPGA pins 26 or 35 (RP2350-driven); every bitstream passes the S4 client verifier.
- Commit and push progress to `origin/main`; end commit messages with the attribution line.
