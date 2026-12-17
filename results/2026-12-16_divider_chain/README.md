# Hand-built frequency dividers behind a ring oscillator, on all nine boards (2026-12-16)

**Question.** The hand-built rings showed that no ring in the 8×8 clockless fabric is slower than 4.3 MHz
([results/2026-12-16_ring_oscillators](../2026-12-16_ring_oscillators/README.md)). The user chose to test, before
anything else, whether slow and steady output can come from a different structure (WORKLOG item 19, verbatim:
"Proceed with 2, no slides yet"): a frequency divider, which halves a frequency with a fixed number of nodes per
halving. Do dividers built only from the fabric's 2-input nodes — clockless and input-free, as in the slow-oscillator
search — work on the boards, and are their outputs as steady as the ring that drives them?

**Setup.** Mode `twoin` 8×8, own/0 inputs, pin gene, no input, clockless (the slow-oscillator search's mode; "clock"
in the tool means only the ring's own signal passed on by copying nodes). An 8-node ring (rows 0–1, ~35 MHz) drives
two toggle stages, each a master–slave flip-flop of eight NAND-type nodes with its inverted output fed back, placed
in a 4 × 6 box by a search that respects the two race rules of a master–slave flip-flop (`layout.txt`):

```
~S1   ~S1    S1   Sb1   ~S1   ~S1    d2   Sb2
~S1     .   ~c1    d1   ~S1   ~S1    c2    S2
~S1     .    c1   ~ring ~S1    b2   Mb2   ~S2
 a1   ~a1    M1   ~ring ~S1    a2    M2   ~S2
~ring  b1   Mb1   ~ring   .   ~S2   ~S2   ~S2
~ring   .     .   ~ring   .     .     .     .
 R7    R6    R5    R4     .     .     .     .
 R0    R1    R2    R3     .     .     .     .
```

R0–R7 the ring (R0 inverts); a, b, M, Mb, c, d, S, Sb + stage number the toggle stages; `~X` a relay copying X;
`.` constant 0. 47 of 64 nodes: 8 ring, 16 logic, 23 relays. Checked first in an event-driven timing simulation of
the decoded genome (1.78 ns per node, the rings' measured delay): 20 of 20 random starts divide correctly with
±15 %, ±30 % and even ±50 % node-to-node delay differences, and a deliberately broken version (stage 1's master
gating nodes 6× slower) fails in 4 of 10 — the simulation can tell (`simulation.txt`). Three genomes differ only in
the output pin gene: the ring, stage 1's S, stage 2's S. Each measured 10× on every board in random order
(timed-analog-measurement edge counts on pin 27, 5 × 200 ms windows; every bitstream through the firmware interlock
rules and the safety mask or full pin check; one process per board; health check passed on all nine boards).
Tool: `tools/studies/divider_chain.py design|simulate|measure|report`.

## Result
![Two panels against the output tap (ring, stage 1, stage 2), all nine boards. Left, frequency in MHz on a log scale: about 35, 17.5 and 8.7 MHz, exactly on a dashed line of the ring frequency halved per stage; board C slightly above the others. Right, window-to-window spread in percent on a log scale from 0.01 to 10: all boards between 0.013 and 0.027 percent at every tap](dividers.png)

| Tap | Frequency (9 boards) | Spread between windows | Ratio to the previous tap |
|---|---|---|---|
| ring | 33.5–37.1 MHz | 0.016–0.025 % | — |
| stage 1 | 16.8–18.5 MHz | 0.013–0.027 % | ÷2.00 on every board |
| stage 2 | 8.38–9.27 MHz | 0.013–0.025 % | ÷2.00 on every board |

All 270 measurements alive; worst single spread 0.05 %; the 18 per-board ratios lie between 1.9994 and 2.0000 (the
taps are measured in separate uploads, so this includes drift). Per-board table: [`RESULTS.md`](RESULTS.md).

**Conclusion.** Dividers built from the fabric's 2-input nodes work first time on every board, and each stage halves
the frequency exactly without adding any unsteadiness: the output is as steady as the driving ring. In the 8×8
fabric this does not reach below the ring floor — two stages take 39 nodes and end at ~8.7 MHz, and a third does not
fit — but it changes what a larger fabric needs: about 20 nodes per halving instead of doubling a ring's length. From
a 35 MHz ring, 100 kHz takes ~8.5 halvings (≈ 180 nodes) and 1 kHz ~15 (≈ 310 nodes), against ~2,800 nodes for a
100 kHz ring; both well inside the iCE40UP5K's 5,280 logic cells. Limits: one layout, two stages, 10 repeats per
board; whether evolution can find such structures is a separate question. Full story:
[journal 33 — the slow-oscillator search](../../docs/history/33_SLOW_OSCILLATOR_SEARCH.md).

## Files
| File | What |
|---|---|
| `dividers.png` | the figure: frequency and spread per tap, all nine boards |
| `RESULTS.md` | per-board table: median frequency, spread and ratio to the previous tap |
| `layout.txt` | the layout above, with its legend |
| `simulation.txt` | the timing simulation of the decoded genome, 20 random starts |
| `circuits.json` | the three genomes (one per output tap) and the layout with every node's reads |
| `measurements_<board>.jsonl` | every measurement on board A … I: tap name and the 5 window frequencies |
