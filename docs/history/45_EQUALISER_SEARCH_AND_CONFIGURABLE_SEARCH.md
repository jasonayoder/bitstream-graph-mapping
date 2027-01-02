# 45 A search judged by a task, and a search without the toolchain on two bitstreams (2027-01-01)

WORKLOG item 30 (the next long runs on board C, started on the standing instruction to continue there), after
journal 44. Results: [`results/2027-01-01_equaliser_search/`](../../results/2027-01-01_equaliser_search/README.md)
and [`results/2027-01-01_configurable_bitstream_search/`](../../results/2027-01-01_configurable_bitstream_search/README.md);
log: `pulse_decay/RESERVOIR_NOTES.md`, part 3 (experiments 25–27).

## What was done
One chain on board C from a frozen copy of the code (`start_item30.sh`), 09:06–19:08, then repeat measurements
19:26–19:47; every health check passed (19 + 10 + 10 during the searches, 3 after), no failed measurement.
1. **A search for a channel equaliser** (6 hours): 48-node Boolean-network reservoirs, scored by the symbol error
   rate of a linear readout of their present state on the distorting, noisy channel of `channel.py` at 24 dB.
2. **A search on each configurable bitstream** (2 hours each, no toolchain): `v2` (every stage inverts; a copied
   signal survives all 24 nodes), then `v1` (loses it after about 15), both from the same twelve random networks.
3. New small tools: `analyze_taps.py` (which recent input bits a network holds plainly), `compare_evolve.py`
   (several searches in one picture), `analyze_evolve.py` now reports a task search in error rates with the
   yardsticks drawn in.

## What came out
- **Equaliser:** 1,090 measurements; error rate from 35–74 % (random networks) to 3.4 % (confirmed 3.4–3.6 % on
  rebuilt bitstreams); nothing gained in the last hour. The yardsticks on the same data: the input bits of the last
  eight steps alone 0.42 %, a linear equaliser 0.30 %, the software bound 0.15 %; the hand-made 102-node network
  0.14 %. So: ten times better than random wiring, eight times worse than plain delay lines.
- **What the search built is the beginning of the plain solution:** plain copies of the three most significant
  input bits at the present step and one and two steps back (9 of 32 plain delayed bits; best random network: 1).
  The network family has no node that just passes an input bit on — an input node XORs its bit onto a function of
  two other nodes, which a linear readout cannot undo — so every plain bit had to be made by finding an AND-type
  function that stays silent.
  *(Correction, 2027-01-02: this is not why the search was slow. In software, on a model in which every link takes
  exactly one or two input bits, the same search with the same building blocks reaches 0.5–1.4 % wrong symbols, and a
  pass-through node makes no clear difference. On the chip the links take about 3 ns longer than one input bit, because
  their delay lines were sized without the wire that leads to them. WORKLOG item 33.)*
- **Configurable bitstreams:** the search on `v1` ended at 18.4 of 24, on `v2` at 16.7 (582 measurements each, both
  still rising); built networks reached 19.6 and 20.8. The better wires did not win — and the `v1` winners, moved
  to `v2` unchanged, score 17.0 there, more than the `v2` search found. One run each: no ranking.
- **Moving a network between the two bitstreams costs 8–16 %,** and what is lost fits the wires: `v2`'s networks
  lose memory and second-order capacity on `v1` (where copied signals die), `v1`'s networks lose third-order
  capacity on `v2`.
- **Speed without the toolchain:** 12.4 s per candidate against 14.5–15.7 s with builds. The measurement is the
  cost; the toolchain was never the bottleneck at 24 nodes.

## Things to remember
- **Check what the search space contains before asking a search for it.** The equaliser's plain solution (delay
  lines of the input bits) was not directly expressible: no pass-through node. Six hours went into inventing one.
  The hand-made network has such nodes (`{"in": ch, "links": []}`); the random-network generator does not.
  *(2027-01-02: the advice stands, the example does not — see the correction above. What was wrong was the length of
  the links, not the set of nodes.)*
- **A first explanation in a report is a hypothesis.** In the afternoon I wrote that the winners' AND/OR nodes
  "mix the samples rather than store them". Measuring which bits the nodes hold (`analyze_taps.py`) showed the
  opposite role: the AND-type input nodes are how the network stores plain bits. Corrected in the evening report.
- **Draw the yardsticks into the picture.** The first figure of the equaliser search showed a curve rising
  nicely; only with the three yardsticks drawn in does it show how far below them the search stayed.
- **One run per arm ranks nothing.** The two configurable searches differ by 1.7; two searches over built
  networks with different starts differed by 1.2. Measuring each search's winners on the other bitstream was the
  cheap way to see that the lower end was not the substrate's ceiling. A second pair runs in the night (item 31).
