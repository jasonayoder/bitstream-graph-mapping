# bgm/backends — where genomes are evaluated

**What it does.** A backend takes a batch of genomes and a stimulus and returns one `Evaluation` per genome: the
sampled outputs (digital tasks) or the measured segments/windows (analog and frequency tasks), plus information such
as whether a simulated circuit settled.

| Backend | Runs on | Used for |
|---|---|---|
| `sim` | the software model (`models/`): fast, no boards | development, algorithm comparisons, checking hardware results |
| `clocked-digital-stream` | boards via iCEFARM, firmware of the same name: one input bit per clock cycle, output sampled every cycle; since 2026-12-15 by default as *patches* (`upload: patch`, firmware v4): each board gets the verified base once and then only the bytes in which a circuit differs from it (≈ 1 kB instead of 104 kB, 0.061 instead of 0.231 s per circuit; `chip/bram.py`, WORKLOG item 15); `upload: full` sends whole bitstreams | digital tasks; must match the model bit for bit |
| `timed-analog-measurement` | boards via iCEFARM, firmware of the same name: timed segments, optional tone into pin 26, high time / edges / ADC voltage of pin 27; option `upload: patch` (state `timed-analog-measurement-patch`, firmware v5) | `tone-analog`, `pulsecount`, `oscillation`, `varmax` |
| `varmax` | boards via iCEFARM's own `variance` state | the original variance-maximisation setup |

**Compiling** runs in the backend's worker processes (`backend.params.workers`, default one per CPU up to 4: 36.8 → 9.9 ms per circuit on yatima), the same processes that run the
full S4 checks.

**Why it matters.** Separating *where* a circuit runs from *what* it must do lets every experiment run first in
simulation and then unchanged on hardware — and lets hardware results be checked against the model.

**Safety (docs/guide/operations.md).** Before anything is sent to a board, a hardware backend compiles every genome
to a bitstream file and passes it through the client verifier (`chip/interlock.verify_file`: the design must never
drive FPGA pins 26 or 35). One refused bitstream stops the run before anything is sent (`SafetyError`). The firmware
interlock check (S3) runs on every bitstream; with a validated safety mask (`chip/safety_mask.py`, `bgm safety build`)
the slow full decode (S4) is skipped for bitstreams inside the mask, except the first and every 100th
([safety checks](../../../docs/guide/safety-checks.md)). Board
reservations are extended before every batch, evaluations go round robin over the reserved boards, and the boards
are health-checked at the end of a run and after any error.

```mermaid
sequenceDiagram
    participant R as Runner
    participant B as hardware backend
    participant W as iCEFARM worker
    participant F as board firmware
    R->>B: evaluate(genomes, stimulus)
    B->>B: mode.compile + write_bin per genome
    B->>B: verify_file per bitstream (refuse = stop)
    B->>W: extend reservation; header line + bitstream files
    W->>F: over USB serial, one evaluation at a time
    F-->>W: one result line per evaluation
    W-->>B: results
    B-->>R: Evaluation per genome (outputs / segments)
```

**How it connects.** Built by the runner (`get_backend(name, mode=…, clocked=…, serials=…)`); uses `modes/`,
`phenotype/pack.py`, `chip/interlock.py`, `models/` (sim) and iCEFARM's client library (hardware). Boards are named
by letter in the config (`config/lab.py`). Firmware: [`firmware/README.md`](../../../firmware/README.md).

| File | What it does |
|---|---|
| `base.py` | `Evaluation`, the registry (`register_backend`, `get_backend`), the former names (`tone`, `stream`) and their translation |
| `sim.py` | `SimBackend`: decode → phenotype → compiled model (`models/fast.py`) or full model with traces (`models/step.py`), optionally in parallel processes |
| `icefarm.py` | the hardware backends: reservation, build + verify, send, parse; the stream line format; `SafetyError`; health checks |
| `__init__.py` | exports `get_backend`, `BACKENDS`, `Evaluation` |
