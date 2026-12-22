# Resume here (state on 2026-12-12)

Read this page first in a new session, then `ctrnn/README.md` (rules) and the notes it points to.

## 1. Where things stand (updated 2026-12-22)
| Item | State |
|---|---|
| Planning decisions | answered by the user 2026-12-10 (`01_PLAN.md` §6) |
| Reference and fixed-point model | done (`03`) |
| Tool chain, bitstream map | done (`02`, `04`) |
| **CTRNN core** | **done in simulation (`05`)**: one bitstream runs any network up to 14 neurons, bit for bit equal to the model on both oscillators, loadable at run time over the input pin; 1,452 logic cells, 4 block RAMs, 1 DSP |
| Wider checks, first optimisation | done (`06`): ten random networks of sizes 1–14 bit-exact in simulation; 48 random oscillators within about 0.1 % in period; pipelined sum, selectable table size, read-out interval |
| Stand-alone safety check | `tools/check_bitstream.py`; the core's bitstream passes |
| Isolation | user 2026-12-22: keep everything in `ctrnn/`, it may move to its own repository. Nothing imports `bgm` |
| Hardware | **first runs done on board G, 2026-12-22 (`07`)**: two-neuron oscillator and a run-time-loaded five-neuron network, every bit equal to the model at 250 kHz and 1 MHz. Only board G is released for this work (`tools/hw_run.py` enforces it) |
| Demos on board G | done (`08`, `results/2026-12-22_board_G/`): whole oscillations by chaining streams (8,088 steps), coarse time steps, 20 random networks of sizes 1–14, the 1,024-entry table: about 7,900 values, no mismatch |
| Plans, not built | `09` firmware that continues a run across streams; `10` sensor inputs and motor outputs for an inverted pendulum (stages P0–P4, questions for the user) |
| Firmware | nothing changed. bgm's stream firmware already gives what the core needs (clock, one input bit, sampled outputs); bgm also proved run-time block RAM writes on a board (its WORKLOG item 15) |

## 2. Check that the environment is still good (2 minutes, offline)
```bash
cd ~/Desktop/bitstream-mapping-claude/ctrnn
tools/fetch_refs.sh && tools/build_ref.sh           # Beer's files (not in git) and the reference runner
../.venv312/bin/python -m pytest -q                 # expect 19 passed
ls build/tools/nextpnr-ice40                        # rebuilt place-and-route tool (not in git)
```
If `build/` is gone (fresh clone, cleanup): rebuild nextpnr with the recipe in `02` §3 (about 15 minutes); the tests
rebuild the rest themselves.

## 3. Next steps
Without approval (offline, or on board G with the `tools/hw_*.py` scripts and a health check around each session):
1. Plan 10 stages P0 and P1: pendulum simulation with the fixed-point CTRNN; inputs and motor read-out in the core.
2. Plan 09 step 1 and 2: code and host-test the continue line (no image is applied).
3. A leaner Euler datapath and a registered product (`06` §5); several networks per bitstream.

Needs a go-ahead: applying any firmware or worker image (`09` step 3, `10` P3/P4); any board other than G.
Open questions for the user: `09` §4 (where the firmware lives), `10` §6 (the pendulum rig; options surveyed in `11`).

## 4. Go-aheads: what to say, what each one unlocks
Nothing below happens without the matching go-ahead. Each is independent.

| # | Go-ahead | Say something like | What I need from you | What then happens |
|---|---|---|---|---|
| G1 | Hardware tests of the components | "go ahead on hardware with board E" | a board letter from `lab/yatima/boards.yaml` that no other run is using; the core exists (`05`) | the core's bitstream on that board with the existing stream firmware: read-out compared bit for bit with the model, then a run-time load; a health check after each step; stop at the first unexpected result |
| G2 | Design of the RP2350 memory controller | "write up the memory controller proposal" | nothing | a paper proposal only: protocol, pins, safety checks, firmware changes. Nothing is built |
| G3 | Build and deploy that firmware | "approved, build and apply the firmware" (after reading G2) | approval of the proposal; a quiet moment, because applying a worker image re-flashes all boards | new firmware state, offline tests, image applied under the repository's procedure |
| G4 | Verilog simulator | either run `sudo apt install iverilog verilator` yourself, or say "build Icarus in user space" | – | only needed for cocotb-style tests; not needed for §3 |
| G5 | How the hardware test reaches a board | "use the icefarm client directly from ctrnn" or "call bgm's tools as external commands" | – | ctrnn stays import-free either way (user 2026-12-22); this decides whether the runner talks to iCEFARM itself (needs the `icefarm` Python package and the stream state's name) or shells out to bgm |
| G6 | Bok, further | "build Bok's main branch and retry" | – | a container build of the unreleased compiler and a re-run of `tools/bok/examples/`; the release cannot build this datapath (`04` §7) |

G1 is the next one: the core is ready for a board. G5 must be settled with it.

## 5. Things a new session must know
- All CTRNN files stay in `ctrnn/`; commit only `ctrnn/` paths. Other sessions work in the rest of the repository.
- The repository was reorganised after 2026-12-10: status is in `STATUS.md`, board and iCEFARM material in
  `lab/yatima/`, hardware rules still in `docs/guide/operations.md`. Paths in notes 01–04 that mention
  `tools/icefarm_up.sh` or `docs/guide/icefarm-startup.md` are older; use `lab/yatima/`.
- Another session added `firmware/stream3_fw` on 2026-12-12 (stream2 with a USB output fix, same protocol). Check
  `STATUS.md` for which worker image is applied before any hardware step, and base the memory controller (G2) on
  the newest stream firmware.
- Place and route with `build/tools/nextpnr-ice40` only; arachne-pnr bitstreams are refused by the firmware.
- No password-less `sudo` on this account.
- Left on the machine by this work: container image `ctrnn-bok:0.16.1` (352 MB, `docker rmi` to remove) and
  about 380 MB in `ctrnn/build/`.

## 6. Open technical points (not blocking)
- Formats were studied on two circuits only; widen before trusting them (`03` §5).
- 48 MHz for the DSP path is unproven (tool estimate 68 MHz, datasheet worst case 50 MHz).
- DSP configuration checked at two of eight sites; site (0,15) differs in IceStorm's table.
- The single-port RAM has no usable simulation model; not needed for small networks.
- Whether block RAM contents survive a reload (plan test H10) is documented by Lattice but untested here.
