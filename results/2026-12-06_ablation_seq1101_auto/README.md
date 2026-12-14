# Ablation of a digital circuit: the control for the oscillator study (2026-12-06)

**Question.** The evolved oscillator responded to logically "dead" parts. Is that a property of evolved hardware in
general, or of circuits whose behaviour *is* timing? A clocked digital circuit is the control: the evolved
sequence detector (output 1 after the input sequence 1, 1, 0, 1) from the [first bgm result](../2026-12-02_seq1101_fabric8_core_sim/README.md).

**Setup.** Board C, clocked-digital-stream firmware (then `stream`) at 1 MHz, the fixed training stream. The same
automatic pipeline as the [oscillator ablation](../2026-12-06_ablation_varmax_auto/README.md): screen (every cone
knockout 5× between blocks of the original; the 54 unconnected nodes as two groups) → confirm (20× per block).
Metrics: task score and **mismatch** — the fraction of output bits that differ from the original circuit's output.

## Result
![Map of the 8×8 fabric, knockouts to 0 (left) and to 1 (right): every node of the logical core changes the output (mismatch +6.6 to +89 %); no other node is marked](figure.png)

| Class | Knockouts | With an effect |
|---|---|---|
| core (the nodes the output logically depends on) | 32 | **32** (mismatch +6.6 to +89 %) |
| unconnected (54 nodes) | 2 group tests | **0** — not a single output bit changed |

The original circuit is perfectly repeatable (score 0.976, mismatch 0 in every measurement), so even a single
changed bit would have shown.

**Conclusion.** In a clocked digital circuit only the logical core matters; parts without a logical role change
nothing. The physical effects seen in the oscillator appear where timing **is** the behaviour. Full story:
[journal 23 — ablation of the evolved VarMax circuit](../../docs/history/23_ABLATION_VARMAX.md).

## Files
| File | What |
|---|---|
| [`report.md`](report.md) | the pipeline's complete report |
| [`figure.png`](figure.png) | the fabric map above |
| [`confirm_selection.json`](confirm_selection.json) | which knockouts went to confirmation (here only the two group controls) |
| [`screen/`](screen/), [`confirm/`](confirm/) | the two stages: plan, every evaluation, one summary row per knockout |
