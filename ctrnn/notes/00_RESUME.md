# Resume here (state on 2026-12-12)

Read this page first in a new session, then `ctrnn/README.md` (rules) and the notes it points to.

## 1. Where things stand
| Item | State |
|---|---|
| Planning decisions | answered by the user 2026-12-10 (`01_PLAN.md` §6) |
| Reference | Beer's `CTRNN.cpp` compiled unchanged; Python port gives identical numbers (`03`) |
| Fixed-point model | `ctrnn_fp/fixed.py`; within 0.02 % of Beer's float Euler in period on two oscillators (`03`) |
| Tool chain | yosys + rebuilt nextpnr build block RAM and DSP designs that pass both safety checks (`02`, `04`) |
| Parameters through the bitstream | rule verified for all 30 block RAMs (`04` §5); the patcher itself is not written |
| Register-level components | **not started** (only three throw-away probes exist in `rtl/probes/`) |
| Hardware | **nothing has run on a board** |
| Firmware | **nothing changed**; the RP2350 memory controller exists only as an intention |
| Last commit touching `ctrnn/` | `0c0b4e1` plus the commit that adds this page |

## 2. Check that the environment is still good (2 minutes, offline)
```bash
cd ~/Desktop/bitstream-mapping-claude/ctrnn
tools/fetch_refs.sh && tools/build_ref.sh           # Beer's files (not in git) and the reference runner
../.venv312/bin/python -m pytest -q                 # expect 19 passed
ls build/tools/nextpnr-ice40                        # rebuilt place-and-route tool (not in git)
```
If `build/` is gone (fresh clone, cleanup): rebuild nextpnr with the recipe in `02` §3 (about 15 minutes); the tests
rebuild the rest themselves.

## 3. Next step that needs no approval
Build the components as register-level designs, one at a time, each equal to `ctrnn_fp/fixed.py` bit for bit in
simulation (`tools/sim_stream.sh` pattern, tests in `tests/`):

1. serial shell (shift in, shift out, frame decoder)
2. block RAM read and write through the shell
3. multiply-accumulate step on one DSP block (instantiate the block; synthesize without `-dsp`, see `04` §3)
4. sigmoid unit (256-entry table of σ − ½ and its differences, 8-bit interpolation, mirrored)
5. Euler update unit (two multiplies on the full difference)
6. one neuron, then Beer's two-neuron oscillator (`nets/beer2_osc.ns`)
7. the bitstream patcher (host side), from the rule in `04` §5

To start this, say: **"continue with the offline components"**.

## 4. Go-aheads: what to say, what each one unlocks
Nothing below happens without the matching go-ahead. Each is independent.

| # | Go-ahead | Say something like | What I need from you | What then happens |
|---|---|---|---|---|
| G1 | Hardware tests of the components | "go ahead on hardware with board E" | a board letter from `lab/yatima/boards.yaml` that no other run is using; components of §3 must exist first | plan tests H1–H9, one at a time, with the existing stream firmware, a health check after each; stop at the first unexpected result |
| G2 | Design of the RP2350 memory controller | "write up the memory controller proposal" | nothing | a paper proposal only: protocol, pins, safety checks, firmware changes. Nothing is built |
| G3 | Build and deploy that firmware | "approved, build and apply the firmware" (after reading G2) | approval of the proposal; a quiet moment, because applying a worker image re-flashes all boards | new firmware state, offline tests, image applied under the repository's procedure |
| G4 | Verilog simulator | either run `sudo apt install iverilog verilator` yourself, or say "build Icarus in user space" | – | only needed for cocotb-style tests; not needed for §3 |
| G5 | `bgm` reuse | "ctrnn may import bgm" or "keep ctrnn standalone" | – | decides whether the safety checks and the iCEFARM client are imported or re-implemented |
| G6 | Bok, further | "build Bok's main branch and retry" | – | a container build of the unreleased compiler and a re-run of `tools/bok/examples/`; the release cannot build this datapath (`04` §7) |

G1 is the usual next one once §3 is done. G5 should be settled before G1, because hardware tests need the safety
checks and the board client.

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
