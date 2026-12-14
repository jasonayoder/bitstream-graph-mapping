# Replicate oscillator: both "unconnected" nodes knocked out together, on three boards (2026-12-09/10)

**Question.** Knocking out (4,4) or (5,6) alone changes the [replicate oscillator](../2026-12-08_hw_varmax_rep2/README.md)
on board I. What happens when both are knocked out at once — and does the interleaved design find the effect on
other boards too?

**Setup.** Pair knockouts built with [`tools/studies/build_pair_knockouts.py`](../../tools/studies/build_pair_knockouts.py) ((4,4) and (5,6) both 0 or both 1; two
tiles changed, safety-checked). Interleaved design (150 rounds × 10 conditions, paired with the same round's
originals) on boards I, G (B6E5) and C (0DD7); digital readout only on G and C. Board names in the figures are serial prefixes: 800C = F, C47D = A, 0DD7 = C, 776A = D, BD03 = H, B6E5 = G, 28D0 = I, 34F6 = E, EFB5 = B ([`lab/yatima/boards.yaml`](../../lab/yatima/boards.yaml)).

## Result
![Knockout × board table now including the pair knockouts (last two columns) and the interleaved results on boards C, G and I (marked ◆): the pair slows the oscillator by 80 % on G, speeds it up by 32 % on I, and changes it by −3 % on C](matrix.png)

| Knockout (edge rate) | board I | board G | board C |
|---|---|---|---|
| (4,4) = 0 / 1 | +24.6 / +24.6 % | −36.5 / −37.6 % | −0.3 / −0.3 % |
| (5,6) = 0 / 1 | +16.7 / +17.0 % | −35.8 / −35.1 % | −2.6 / −2.5 % |
| both = 0 / 1 | +32.5 / +32.8 % | −80.1 / −81.1 % | −2.9 / −2.9 % |
| (6,6) = 0 (negative control) | −1.7 % (n.s.) | −1.0 % (n.s.) | +0.1 % (n.s.) |
| core (7,4) input B cut | +50.5 % | −70.6 % | −31.1 % |

- The effect of the two unconnected nodes is **real on all three boards** and identical for level 0 and 1, but its
  **sign and size are board-specific**.
- Combined, the two knockouts are less than multiplicative on board I, additive on C, and more than multiplicative on
  G (0.635 × 0.642 = 0.41 expected, 0.19 measured).
- Board I's circuit was much steadier in this session (single-evaluation sd 13 % vs 53 % the evening before), and its
  ADC-variance effects changed sign: effect sizes depend on the oscillator's state.

![Fabric map of the interleaved effects](fabric.png)

![Drift of the original and per-round effects (the die-temperature panel is not valid)](drift.png)

The die-temperature values in these files (`temp_c`, the "die temp" panel) are **not a temperature**: the RP2350 sensor reading is contaminated by FPGA activity (correction of 2026-12-10, [journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md)). Do not interpret them.

**Conclusion.** Parts with no wire to the output can matter on every board tested, but how they matter differs from
chip to chip and from session to session — a warning for any claim about a single evolved circuit on a single board.
Full story: [journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md).

## Files
| File | What |
|---|---|
| [`matrix.png`](matrix.png) | knockout × board table with the pair knockouts |
| [`fabric.png`](fabric.png) | interleaved effects on the fabric |
| [`drift.png`](drift.png) | the original's drift and the per-round effects |
