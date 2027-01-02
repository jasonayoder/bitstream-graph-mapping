# 46 A map of reservoirs, and a second pair of searches on the configurable bitstreams (2027-01-02)

WORKLOG item 31 (the night's runs on board C, started on the standing instruction to continue there), after journal
45. Results: [`results/2027-01-02_reservoir_map/`](../../results/2027-01-02_reservoir_map/README.md) and
[`results/2027-01-02_configurable_search_2/`](../../results/2027-01-02_configurable_search_2/README.md); log:
`pulse_decay/RESERVOIR_NOTES.md`, part 3 (experiments 28–30).

## What was done
One chain on board C from a frozen copy of the code (`start_item31.sh`), 2027-01-01 19:52 to 2027-01-02 07:54, then
repeat measurements 08:24–08:44; every health check passed (37 + 10 + 10 during the searches, 3 after), no failed
measurement.
1. **A map instead of a winner** (8 hours, `evolve_res.py --qd`): 24-node Boolean-network reservoirs sorted by memory
   (how many recent input bits a linear readout can give back) and nonlinear processing (how many parities of two to
   four of those bits it can give back); the best network of every combination is kept and bred from (MAP-Elites, the
   method of the project's oscillator studies).
2. **A second search on each configurable bitstream** (2 hours each, no toolchain in the loop): `v1` first this time,
   then `v2`, both from the same twelve new random networks; then each search's winners measured on both bitstreams.
3. **A new tool, `model_res.py`:** does the chip do what a network's wiring says? It runs the network as a plain
   program in which every link takes exactly the one or two input bits it is meant to take (the "clocked model"), on
   the very inputs the chip got, and compares sample by sample.

## What came out
- **The map:** 2,196 measurements fill 90 combinations. Up to a memory of about three bits, nonlinear processing grows
  with memory (to 14); beyond it one costs the other (10 at a memory of seven), while the total stays at 17 to 18 of
  24. Rebuilt networks confirm the values.
- **The map's edge is not the chip's limit:** the plain search of item 29 (seed 2), which only looked at the total, had
  passed better networks at every memory from 3 to 7, with a third of the measurements.
- **Counting parts does not tell a memory network from a nonlinear one:** along the edge the networks have nearly the
  same numbers of input nodes, copies, AND/OR types and nodes in loops. The wiring makes the difference.
- **Configurable bitstreams, second pair:** 16.2 of 24 on `v1`, 14.1 on `v2` (first pair: 18.4 and 16.7). `v1` is ahead
  in both pairs; two of two would also happen in half of all cases if the two were equal.
- **Moving a network to the other bitstream costs between nothing and 57 %,** not the 8–16 % of the first pair. The new
  `v1` winners fall from 16.2 to 6.6–7.1 on `v2`; the new `v2` winners keep everything on `v1`.
- **On no bitstream do the networks do exactly what their wiring says:** 12 to 22 % of the samples differ from the
  clocked model. On the bitstream it was found on, a winner scores more than the model: the search has used the real
  delays of those cells.

## Things to remember
- **A map is not a better search for the top.** It spends its measurements on all kinds of networks. Use it to see
  what is possible, or to find an unusual mix.
- **Two of two is not a proof.** It takes more pairs, or a reason, to call one bitstream better.
- **A network found on one set of cells is fitted to their delays.** Its score does not say how much of it survives
  elsewhere; compare it with the clocked model, or measure it elsewhere, before trusting a transfer.
- **Have the next job waiting before the running one ends.** Board C stood idle from 07:54 to 08:23 because the next
  launcher was not ready.
