# pulse_decay — does a pulse circulating in unclocked logic run down? (Phase 0 of the mortal-computing project)

A pulse injected into a ring of non-inverting lookup-table stages on the iCE40UP5K either dies out, persists or grows.
This folder holds the first experiment of a project on precarious "mortal" computing on an FPGA (Beer & Di Paolo
2023): find out whether, and how, an unsustained pulse decays (WORKLOG item 21). It is separate from bgm's evolved
circuits: the design is written in Verilog and built with Yosys / nextpnr / IceStorm (bgm's 2-input fabric has no
flip-flops clocked by the circuit itself, which the lap counter needs); bgm supplies the safety checks, the iCEFARM
backends and the lab rules. Plan approved by the user on 2026-12-22; done the same day: results in
[`results/2026-12-22_pulse_decay`](../results/2026-12-22_pulse_decay/README.md) (journal 37). Build: `python pulse_decay/build.py`; test without a board:
`pytest tests/slow/test_pulse_decay.py`; trials on a board: `python pulse_decay/trial.py <stage> <out>`.

| File | What |
|---|---|
| `TASK.md` | the task as agreed with the user (the original request adapted to this lab; the user's decisions applied) |
| `PLAN_RESERVOIR.md` | plan (WORKLOG item 26): can the pulse ring work as a reservoir? A feasibility probe on one board |
| `snapshot_run.sh`, `start_item29.sh`, `start_item29_checks.sh`, `start_item30.sh`, `start_item31.sh`, `start_item33.sh`, `start_item33b.sh` | run a long job from a frozen copy of this folder (so that editing it meanwhile cannot break the job); the jobs run that way: the two searches of WORKLOG item 29, the three 12-minute checks of the new search options on a chip, item 30's chain (a 6-hour search for a channel equaliser, then a 2-hour search on each configurable bitstream) item 31's (an 8-hour map of reservoirs, then a second pair of configurable-bitstream searches) and item 33's (a check on the chip of links that take the time they are meant to take, then the 48-node search continued) |
| `evolve_res.py`, `analyze_evolve.py` | the search over reservoir wirings on one or several boards (mutate a Boolean network, build, measure its processing capacity on the chip, keep the best; `--qd`: a map of kinds of network instead of one winner; `--matched`: links that take the time they are meant to take; `--pass-nodes`: nodes that only pass an input bit on; `--sim`: a dry run on simulated boards) and its analysis |
| `model_res.py` | does the chip do what a network's wiring says? Compares measured networks, sample by sample, with a plain program in which every link takes exactly one or two input bits (`--scan`: which speed factor makes matched links fit this chip best) |
| `collect_nets.py` | puts networks of several searches into one file for `measure_res.py`, as they are or with links matched for given speeds |
| `design6.py`, `frames6.py` | one bitstream, many networks: a Boolean-network reservoir whose sources, delays, functions and inputs are chosen by a configuration register that a command frame loads (the search then needs no toolchain: `evolve_res.py --vrc`); its stream protocol. Two generations of the cell: `v1` (plain multiplexers and buffers; on the chip a signal copied from node to node is gone after about fifteen hops) and `v2` (every stage inverts, the function computed side by side: a copied signal reaches the last of 24 nodes whole). Built, checked, simulated, calibrated on the chip (2027-01-01) |
| `analyze_taps.py`, `compare_evolve.py` | which recent input bits a network holds plainly — as an exact copy in some node, the only form a linear readout can use directly (how far a search got towards delay lines); several searches in one picture, best network so far at equal numbers of measurements |
| `analyze_chain.py` | the calibration of a configurable bitstream from the trials of `xres.py chain` (test networks: every node passes the input on / pairs with one hop / one chain through all nodes): per node after how many samples a rising and a falling step of the input show, how exactly, and how much of the input is left; the picture comparing two bitstreams |
| `rescore_res.py` | a finished search under other yardsticks (which of its networks is best at the parity of three bits, at nonlinear processing alone, …), and whether a readout trained on one measurement stays valid on later ones — from the raw trials every measurement keeps |
| `boardpool.py`, `measure_res.py` | one worker process per board (reserve, measure a network, health check, release) and the measurement all search tools share; the transfer test: named networks of a search measured again on one or several boards, all with the same input sequences within a repeat (`--also-vrc`: the same networks as configurations of two configurable bitstreams) |
| `channel.py`, `analyze_xeq.py` | the channel-equalisation benchmark: the distorting, noisy channel and its quantisation; symbol error rates of the reservoir and of reference equalisers |
| `analyze_xkernel.py` | kernel quality and generalisation rank of a reservoir, the figure of merit of Haynes et al. |
| `design5.py`, `frames5.py`, `rdesign.py`, `analyze_xwalsh.py` | the second generation: networks of XOR nodes with block-RAM capture and a shell the tools can time (and generators for random, layered, systematic and aligned networks; "matched links": as many line cells per link as make it take one or two input bits, its wire included); its stream protocol; the selector that lets the runner and analyses serve both generations; processing capacity by order (parities of subsets of the last 8 input bits) |
| `RESERVOIR_ROADMAP.md` | where the reservoir work stands, the tools that exist, and the next steps with how to start each and what has to be decided (WORKLOG item 29) |
| `RESERVOIR_NOTES.md` | lab notes of the reservoir experiments on board C (night of 2026-12-30/31): the target paper, every experiment and its result, papers consulted |
| `design4.py`, `frames4.py`, `xres.py`, `analyze_xres.py`, `analyze_xstream.py` | a reservoir after Haynes et al. 2015 — XOR nodes with two delay lines each, played and sampled by the chip's 48 MHz oscillator: design, stream protocol, board runner, analysis of isolated words (consistency window, word classification) and of running input sequences (memory curve, XOR and parity tasks, repeatability) |
| `design3.py`, `frames3.py`, `reservoir.py`, `analyze_reservoir.py` | the reservoir probe: its design (input stream, per-step features), stream protocol, board runner (`--sim`: on the timing simulation) and analysis |
| `PLAN_MECHANISMS.md`, `start_item25.sh` | plan (WORKLOG item 25, approved): which effect moves the balance — heat, trapped charge, wear or supply; and the script that starts each board's run when its item 24 run has ended cleanly |
| `analyze_warm.py` | analysis of the warm-up experiment (WORKLOG item 24): balance score and quiet temperature by dose of use and start time |
| `PLAN_TEMPERATURE.md` | plan (WORKLOG item 24, awaiting approval): is the drift of the balance a warm-up with use? Quiet temperature reads, two start times, two doses of use |
| `PLAN_PHASE1.md` | the plan for Phase 1 (balance point, dependence on conditions, the shrinking pulse): awaiting approval |
| `PLAN.md` | the plan to approve: design, checks before hardware, trials, analysis, stop conditions |
| `design.py` | writes each ring variant's Verilog, every ring, delay and pulse cell fixed to a logic cell; documents the design |
| `pulse_ring.pcf` | the pins: clock 35 and data 26 in, pin 27 out |
| `build.py` | Yosys → nextpnr → icepack per variant, then the checks: loop preserved, firmware interlock rules, full pin check; writes the manifest |
| `frames.py` | the stream protocol: command frames in, ring level and lap count out; what a trial's readings mean |
| `sim.py` | event-driven timing simulation of the synthesized netlist (logic check of the whole design, not a model of the chip) |
| `analyze.py` | turns the logged trials into data.csv, the summary tables and the figure |
| `design2.py`, `frames2.py`, `trial2.py`, `analyze2.py`, `analyze_drift.py`, `analyze_day.py` | Phase 1 (the last two analyse the drift runs and the 24-hour run on all boards): the design with run-time mixes, width counters and aggressors; its protocol; its board runner; its analysis (results: `results/2026-12-27_pulse_decay_phase1`) |
| `trial.py` | runs the stages on a board through iCEFARM (calibration, control, first look, sweep, long trials) and logs every trial |
