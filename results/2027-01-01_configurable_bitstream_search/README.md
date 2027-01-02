# A search without the toolchain on two configurable reservoir bitstreams: 18.4 and 16.7 of 24, and the better wires did not win (2027-01-01)

**Question.** One bitstream can be many networks if the network's choices are made by multiplexers that a
configuration register sets (`pulse_decay/design6.py`); a search then needs no toolchain. That morning the first
such bitstream (`v1`) turned out to lose a signal that is copied from node to node, and a second generation (`v2`:
every stage inverts) carries it through all 24 nodes
([calibration](../2027-01-01_reservoir_search_2/README.md)). WORKLOG item 30, roadmap step 12: (1) does a search get
further on the bitstream whose signals survive? (2) How close does a search over configurations come to the
searches over networks built one by one (19.6 and 20.8 of 24)? (3) What does a network lose when it is moved from
one bitstream to the other?

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; `pulse_decay/evolve_res.py --vrc
<variant> --hours 2` from a frozen copy of the code (`start_item30.sh`): `v2` 15:07–17:07, then `v1` 17:08–19:08 on
2027-01-01; 582 measurements each (one every 12.4 s), ten health checks passed in each, no failed measurement.
Both searches start from the **same twelve random networks** (the start of the morning's 12-minute check; the two
bitstreams offer every node the same eight candidate sources per input, so a network is the same 288 configuration
bits on both) and use the same score as every capacity search here: the strict processing capacity, at most 24.
Afterwards (19:37–19:47, health checks passed) each search's four final parents were measured three more times on
**both** bitstreams, turn and turn about (`measure_res.py --also-vrc`).

## Result
![Best network so far against the number of measurements for four 24-node searches. Search over configurations of the first-generation bitstream (blue): 11.4 after 50 measurements, 15.2 after 200, 17.9 after 400, 18.4 at the end of 582. Second generation (orange): 11.6, 13.0, 15.8 and 16.7. For reference the two searches over networks built one by one (grey): the first reaches 17.2 after 200 and 19.7 at the end of 687, the second seed 19.7 after 200 and 20.8 at the end of 748](searches.png)

| | Search on `v1` (first generation) | Search on `v2` (second generation) | Built networks (two searches, 3 hours) |
|---|---|---|---|
| Start | the same twelve random networks: 0.9–8.9 | 1.5–8.1 | twelve random each: 1.6–7.3; 1.4–13.7 |
| Best after 50 / 200 / 400 measurements | 11.4 / 15.2 / 17.9 | 11.6 / 13.0 / 15.8 | 12.2 / 17.2 / 19.2; 17.2 / 19.7 / 20.4 |
| Final parents | **18.4** (after 582) | **16.5–16.7** (after 582) | 19.4–19.6 (687); 20.8 (748) |
| By order 1 / 2 / 3 / 4 | 6.0–6.3 / 8.5–8.8 / 3.1–3.6 / 0.2–0.3 | 5.8–6.2 / 8.1–8.2 / 1.7–1.9 / 0.5–0.8 | 6.1–6.2 / 7.5–8.6 / 4.2–6.2 / 0.3–1.5 |
| Final parents measured 3 more times on their own bitstream | 18.35–18.45 | 16.41–16.71 | |
| The same four networks on the other bitstream | **16.94–17.08** on `v2` | **13.78–14.07** on `v1` | |
| Measurements per hour | 291 | 291 | 229; 249 |

- **The better wires did not win.** From the same start and with the same budget the search on `v1` ended at 18.4,
  the one on `v2` at 16.7. Both were still rising slowly.
- **That is not a verdict against `v2`.** The networks found on `v1` score 17.0 when they are configured on `v2`
  unchanged — more than the search on `v2` found there itself. So `v2` holds networks of at least 17, and the lower
  end of its search is at least partly the path that one run took. With one run per bitstream the two cannot be
  ranked; what can be said is that carrying signals through all nodes gave no visible advantage in two hours on
  this yardstick (as the twelve random networks already suggested in the morning: 5.45 and 5.21).
- **Moving a network to the other bitstream costs 8–16 %.** Same chip, same network, other cells and wires:
  networks found on `v1` keep 92 % on `v2` (18.4 → 17.0), networks found on `v2` keep 84 % on `v1` (16.5 → 13.9).
  What is lost differs. The `v1` networks lose their third-order capacity on `v2` (3.3 → 1.6) and a quarter of
  their windowed capacity (44 → 34), while memory and second order hold. The `v2` networks lose memory and second
  order on `v1` (5.9 → 4.9 and 8.2 → 6.6) — what one expects where copied signals die on the way.
- **Without the toolchain the search stays behind the built networks.** After 400 measurements the two searches
  over configurations stand at 17.9 and 15.8, the two over built networks at 19.2 and 20.4; the better of the two
  ends 1.2–2.4 below the built searches' ends, after fewer measurements. It is not much faster either: a candidate
  costs 12.4 s against 14.5–15.7 s, because three build processes nearly keep up with the board. What it saves is
  the computer, not the board's time; what it offers beyond that — the same wires for every candidate, one
  bitstream for every board — was not tested here.
- **What the winners are made of:** on `v1` 6.5 input nodes, 10.5 copy nodes and 14 nodes in loops; on `v2` 7.8
  input nodes, 6 copy nodes, 12 nodes in loops, more XOR (4.0 against 2.5). Both moved the way the built networks
  did (more inputs, more copies, fewer loops than the random start: 4.0, 3.2, 17.4).

**Conclusion.** A search over the configurations of one bitstream works on the chip and comes within a few points
of searches that build every candidate; which of the two bitstreams is the better ground for it is open, and the
physically cleaner one is not automatically it. **Limits:** one board (C); one run per bitstream (the two ends differ
by 1.7, two searches over built networks from different starts differed by 1.2); two hours, both still rising; the
candidate lists restrict every node to eight sources per input, the built networks choose freely; transfer was
measured between two bitstreams on one chip, not between chips. Journal
[45](../../docs/history/45_EQUALISER_SEARCH_AND_CONFIGURABLE_SEARCH.md).

**Later (added 2027-01-02, nothing above changed):** a [second pair of searches](../2027-01-02_configurable_search_2/README.md)
from other random networks ended at 16.2 on `v1` and 14.1 on `v2`: `v1` ahead again. There a move to the other
bitstream cost the networks between nothing and 57 %, so the 8–16 % measured here is not a general figure.

## Files
| File | What |
|---|---|
| `searches.png` | the picture: best so far of the two searches and of the two searches over built networks (`compare_evolve.py`) |
| `vrc1.md`, `vrc1.png`; `vrc2.md`, `vrc2.png` | each search by itself: progress, final parents, line of descent, composition (`analyze_evolve.py`) |
| `vrc1_parents_on_both.md`, `.jsonl`; `vrc2_parents_on_both.md`, `.jsonl` | each search's four final parents measured three times on both bitstreams (`<name>@v2` = the network configured on `v2`) |
| `vrc1_log.jsonl`, `vrc2_log.jsonl` | every measurement: network, parent, mutations, capacity by order (strict and windowed), repeatability |
| `vrc1_genomes.json.gz`, `vrc2_genomes.json.gz` | every network (sources, delays, functions, inputs; `"vrc"` names the bitstream it is a configuration of) |
