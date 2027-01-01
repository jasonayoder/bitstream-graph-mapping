# tests/slow — offline tests that build real bitstreams

**What lives here.** Tests that need the open FPGA tool chain (IceStorm, yosys) and take seconds to minutes each, so
they run nightly in CI (job `slow`) and by hand after changes to the chip, routing, mode or backend code. No boards
are used.

**Why they matter.** They are the strongest guarantee that bgm builds exactly the circuits it claims to build:
- **Equivalence with the retired research code.** bgm replaced the research code in `legacy/`, whose circuits were
  proven on hardware. These tests check that bgm still reproduces that code **bit for bit** (bitstream tiles, routing
  graph, routes to and from the pins, templates, simulated outputs). Since 2026-12-12 they compare against the legacy
  outputs frozen once in [`../data/legacy_reference.json.gz`](../data/README.md), so they no longer import `legacy/`.
- **Read-back verification.** The bitstream bgm builds is decoded again and checked against the circuit the genome
  describes: every wire, every logic-table and register bit, no two drivers on one wire.
- **The safety checks.** Every bitstream passes the client verifier (bgm's check on the PC that a design never drives
  FPGA pins 26 or 35, which the microcontroller drives; safety rule S4 in `docs/guide/operations.md`), and designs that
  would drive them are refused.

| File | What it checks |
|---|---|
| `_legacy_reference.py` | helper (not a test): loads the frozen legacy reference and turns tables, graphs and bitstream tiles into comparable digests |
| `test_chip_equivalence.py` | the chip database, routing and bitstream layers reproduce the legacy code exactly: logic-tile tables, the input/output template, the routing graph, routes to output pin 27 and from input pin 26, the wire tracer, and the interlock verdicts |
| `test_mode_twoin.py` | mode `twoin`: identical to the legacy 8×8 pilot (hardware-proven); read-back verification of every variant; templates are deterministic |
| `test_modes_more.py` | modes `thompson` (identical to the hardware-proven legacy template), `onein`, `zigzag`, `alt4`: read-back verification, safety check, no wire with two drivers, the delay-line reference circuit in the model |
| `test_bram_loader.py` | the BRAM loader (`timing/bram/loader/`) in the simulation twin of the stream firmware: run-time writes read back exactly; its bitstream passes S3 and S4 |
| `test_pulse_decay.py` | the pulse ring (`pulse_decay/`): the build's loop and safety checks, and the whole design in the netlist simulation (control, counting, dying and growing pulses, calibration, lap mode; Phase 1's mixes, width counters and quiet state; the reservoir probe's input and feature timing, memory and no latching; the XOR time-delay reservoirs: words give repeatable, distinct transients, a long input is played bit by bit; the network design's block-RAM shell matches the first design, the network generators are well-formed; the search and the transfer tool run end to end on simulated boards, also with a task as the score and without the toolchain; the configurable reservoir, in both generations of its cell, is the network its configuration says, and the two cells compute the same function; the board runner sends the configuration with every stream of every upload batch — a fault found on the chip on 2027-01-01; a fixture makes the folder's plainly named modules (`frames`, `design`, …) the ones imported, whatever another test loaded under the same name) |
| `test_firmware_patch.py` | firmware version 4 against bgm on real bitstreams: the firmware's patch code (compiled on the PC) rebuilds exactly the verified bytes and refuses wrong bases, wrong results and unsafe bits; its BRAM bench changes only BRAM data and the checksum; the stored BRAM layout matches IceStorm; the backend's patch upload delivers exactly the verified bitstreams and falls back to full uploads |
| `test_backends_fake.py` | the hardware backends against a **fake** board server: build → read-back and safety checks → send → parse; round robin over several boards; a refused bitstream stops the run before anything is sent; a failed reservation extension stops the run; the runner's health checks |
| `test_stream2_probe.py` | the multi-output probe circuit for the clocked-digital-stream firmware (outputs on pins 27, 18, 9, 19): read-back, the safety check with the multi-output pin set, the command line format and parser, and a yosys simulation of the bitstream |

Run: `pytest -m slow -q tests/slow` from the repository root (needs IceStorm and yosys; see
[`../README.md`](../README.md)).
