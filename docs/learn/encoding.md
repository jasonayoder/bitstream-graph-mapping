# Encoding ideas: pin gene, Gray code, clocks and settling

**In one sentence.** The *encoding* is the rule that turns a genome into a circuit; a few small choices in it —
how the output is chosen, whether there is a clock, what happens in loops — decide what evolution can find.

## The idea
[Fabric modes](fabric-modes.md) explain the main part of the genome: a fixed block of bits per node (inputs, truth
table, register). This page covers four ideas around it that come up in every config and result.

## The pin gene and Gray code
Which node drives the output pin? With `output: pin_gene` the genome ends with 8 extra bits: 4 for the row and 4 for
the column of the output node. Each 4-bit field is read as a **Gray-coded** number from 0 to 15 and scaled to the grid
(on 8×8: row = value × 8 ÷ 16, rounded down).

![Table of all 16 four-bit Gray codes in order of their value: each column shows the 4 gene bits as squares (blue = 1), the value 0–15 below, and the resulting row on an 8×8 grid, 0 0 1 1 2 2 … 7 7; neighbouring columns differ in exactly one square](figures/gray_code.png)

*Why Gray code:* in ordinary binary, going from 7 (`0111`) to 8 (`1000`) flips all four bits, so the output could
never move from row 3 to row 4 by one mutation. In Gray code neighbouring values always differ in exactly one bit, so
the **neighbouring row is always one mutation away**. (Not every single-bit flip moves to a neighbour: flipping the
first bit jumps across the grid — mutation can make small and large moves.)

**Worked example.** Pin gene `0110 1100`: the row field `0110` is Gray for 4 → row 4 × 8 ÷ 16 = **2**; the column
field `1100` is Gray for 8 → column **4**. So node (row 2, column 4) drives pin 27. Flip the last row bit (`0111` =
Gray for 5) and the row stays 2; flip the second-to-last (`0100` = 7) and it becomes row 3.

## Clamped input
In modes with an input, the node at the input corner ignores its genome bits and simply copies the external input
(pin 26). This guarantees the signal enters the fabric; whether it reaches the output is up to evolution.

## Clocked vs clockless
- **Clocked** (`clocked: true`, the default for digital tasks): the RP2350 drives the FPGA's clock, one edge per
  cycle. Registered nodes change only at clock edges, so the circuit is a synchronous digital machine and bgm's model
  predicts it exactly.
- **Clockless** (`clocked: false`): the registers are switched off and the FPGA gets no clock at all. Signals then run
  through the logic as fast as the silicon lets them — this is how Thompson's 1996 circuit worked, and how evolution
  finds **oscillators** (with `no_input: true` also the input is removed). The behaviour now depends on real delays,
  temperature and the individual chip, which no cycle model can predict.

## Settling: when a loop has an answer
A circuit without loops computes its output in one pass. A **combinational loop** — nodes that feed each other
without a register in between — may or may not reach a stable value:

![Two panels of waveforms over settling sweeps. Left: a latch, a node that computes node OR x; when the input x pulses high, the node turns to 1 and stays 1 after x returns to 0 — it settles and remembers. Right: a node that computes NOT node flips between 0 and 1 on every sweep and never settles](figures/settling.png)

bgm's cycle model handles a loop by sweeping its nodes repeatedly (up to `settle_iters` times) until nothing changes.
A latch (left) settles and acts as memory. An inverter loop (right) never settles; the model then reports
`converged = False` and its prediction is a guess. On the chip such a loop really oscillates, often at tens of MHz,
and the measured output differs from the guess — the one place where hardware and model disagree
([hardware vs model, all 5,879 evaluations of one run](../../results/2026-12-03_hw_seq10_fabric8_core/README.md)).

## The template
Parts of a mode that never change — the wires to the pins, long wires across the RAM columns, the routing for every
input choice — are computed once and cached as the mode's **template**. Compiling a genome then only writes its
truth-table, register and routing-choice bits into a copy, which takes milliseconds.

## Where it appears in bgm
- Config keys: `mode.params.output` (`pin_gene` or `fixed`), `clocked`, `no_input`, `backend.params.settle_iters`
  ([configs/README.md](../../configs/README.md)).
- Code: `gray_to_int` and `pin_node` in `src/bgm/modes/twoin.py`; settling in `src/bgm/models/step.py`
  ([models README](../../src/bgm/models/README.md)).

## Further reading
- Journals [20 — bgm hardware rollout](../history/20_BGM_HARDWARE_ROLLOUT.md) (all 63 pin-gene routes checked on a board)
  and [22 — varmax without input](../history/22_VARMAX_INPUT_FREE.md) (clockless circuits).
- F. Gray (1953), *Pulse code communication*, US patent 2,632,058 — where the code gets its name.
- A. Thompson (1996), *An evolved circuit, intrinsic in silicon, entwined with physics* — clockless evolution.
