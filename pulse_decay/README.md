# pulse_decay — does a pulse circulating in unclocked logic run down? (Phase 0 of the mortal-computing project)

A pulse injected into a ring of non-inverting lookup-table stages on the iCE40UP5K either dies out, persists or grows.
This folder holds the first experiment of a project on precarious "mortal" computing on an FPGA (Beer & Di Paolo
2023): find out whether, and how, an unsustained pulse decays (WORKLOG item 21). It is separate from bgm's evolved
circuits: the design is written in Verilog and built with Yosys / nextpnr / IceStorm (bgm's 2-input fabric has no
flip-flops clocked by the circuit itself, which the lap counter needs); bgm supplies the safety checks, the iCEFARM
backends and the lab rules. Status: **plan awaiting the user's approval — nothing built, no board used.**

| File | What |
|---|---|
| `TASK.md` | the task as agreed with the user (the original request adapted to this lab; the user's decisions applied) |
| `PLAN.md` | the plan to approve: design, checks before hardware, trials, analysis, stop conditions |
