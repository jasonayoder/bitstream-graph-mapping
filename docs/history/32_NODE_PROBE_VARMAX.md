# 32 Node probe: what each node of an evolved analog circuit carries, and what reading it changes (2026-12-15)

WORKLOG item 18, the user's question: "what kind of noise we get if you wire the output to different nodes in the
graph's cone … one at a time … both in terms of noise but also how much that wire changes the circuit itself".
Results, figure and tables: [`results/2026-12-15_node_probe_varmax/`](../../results/2026-12-15_node_probe_varmax/README.md).

## Method
Board I (one analog channel: ADC1 on pin 27). The two VarMax circuits with knockout studies (run 1, journal 23; the
replicate, journal 25). Per node of the output's cone, and two unconnected control nodes: **A** — the pin gene moves
the output to the node; **B** — an extra wire from the node to pin 18, the evolved output staying on pin 27 (analog
firmware); **C** — the B bitstreams on the edge-counter firmware (edges on pins 27 and 18). The knockout studies'
interleaved design and statistics (20 per variant and 20 of the original after it, shams, permutation tests with
false-discovery correction, effects beyond every sham). New tool `tools/studies/node_probe.py`; the extra-wire
bitstreams are built with the probe's `configure_output` and `route_to_pin` (a route that touches no existing net) and
checked with S3, the full S4 (outputs 27 and 18) and a contention check. Health checks passed after every stage.

## Findings
- **Run 1 (ring oscillator):** four nodes carry the same steady 17.5 MHz signal (spread 0.2–0.3 %), the rest are
  static. A wire on any oscillating node speeds the output up by 0.5–1.1 % (shams ±0.2 %), in the analog and the
  digital reading alike; wires on two static nodes +0.2–0.4 % (digital). The dead node (5,2) oscillates (20.3 MHz) only
  when it drives pin 27 itself; through a tap it is static.
- **Replicate:** a fast steady loop of four nodes (≈ 31–33 MHz, 0.3–0.5 % spread) and slow erratic nodes (the
  output, (5,5) and the unconnected (4,4): 2–7 thousand edges per ms, 14–21 % spread, the highest ADC variance — the
  evolved "noise"). Extra wires change the output's edge rate between −26 % and +37 % (shams ±9.9 %), and three of the
  fast-loop nodes read differently through a tap than when they drive pin 27 (static, or slow and erratic).
- **Conclusion:** reading a node is part of the circuit. Robust oscillators pay about 1 %; sensitive, erratic circuits
  can be changed by a third by the wire meant to observe them — the same picture as the knockouts, where logically
  irrelevant nodes mattered.

## Limits
One board, one session. The edge counter sees edges only (no level for static nodes). The tapped node is read only
digitally (one analog channel). Moving the output also removes the evolved output's own wire, so A and B/C are
different circuits by construction — which is part of the finding.
