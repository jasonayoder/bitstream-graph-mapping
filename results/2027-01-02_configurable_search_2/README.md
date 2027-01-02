# A second pair of searches on the two configurable reservoir bitstreams: 16.2 and 14.1 of 24 — the first generation ahead again, but its networks lose more than half on the other bitstream (2027-01-02)

**Question.** One bitstream can be many networks if a configuration register chooses their sources, delays and
functions (`pulse_decay/design6.py`). Of its two generations, `v1` (plain multiplexers; a copied signal dies after
about 15 nodes) and `v2` (every stage inverts; the signal survives all 24), the
[first pair of searches](../2027-01-01_configurable_bitstream_search/README.md) ended at 18.4 and 16.7 — one run each,
which ranks nothing. Does `v1` win again from other start networks and in the other order, and does moving a network
between the two again cost 8–16 %? WORKLOG item 31, roadmap step 12.

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; `pulse_decay/evolve_res.py --vrc
<variant> --hours 2` from a frozen copy of the code (`start_item31.sh`) on 2027-01-02: `v1` 03:52–05:53 from twelve new
random networks, then `v2` 05:53–07:54 from the same twelve; 582 and 584 measurements, ten health checks passed in
each, no failed measurement. Score: the strict processing capacity (what a linear readout of the 24 nodes at one
moment can give back of the recent input bits and of their parities), at most 24. Afterwards (08:34–08:44, health
checks passed) the four best networks of each search were measured three more times on **both** bitstreams
(`measure_res.py --also-vrc`). Finally the recordings of both pairs were compared with the **clocked model**: a plain
program in which every link takes exactly the one or two input bits it is meant to take (`model_res.py`).

## Result
![Best network so far against the number of measurements. This pair: v1 (blue) 9.4 after 50 measurements, 13.6 after 200, 15.7 after 400, 16.2 at the end of 582; v2 (orange) 9.0, 10.9, 11.7 and 14.1 at the end of 584. First pair (grey): v1 11.4, 15.2, 17.9, 18.4; v2 11.6, 13.0, 15.8, 16.7](searches.png)

| | Search on `v1` | Search on `v2` | First pair: `v1`; `v2` |
|---|---|---|---|
| Start: the same twelve random networks | 2.6–8.2 | 1.1–8.2 | 0.9–8.9; 1.5–8.1 |
| Best after 50 / 200 / 400 measurements | 9.4 / 13.6 / 15.7 | 9.0 / 10.9 / 11.7 | 11.4 / 15.2 / 17.9; 11.6 / 13.0 / 15.8 |
| End of the search | **16.2** | **14.1** | 18.4; 16.7 |
| Four best networks by order 1 / 2 / 3 / 4 | 5.2 / 7.1–7.3 / 2.9–3.0 / 0.7–1.0 | 6.5 / 6.4–6.8 / 0.7–1.1 / 0.0 | 6.0–6.3 / 8.5–8.8 / 3.1–3.6 / 0.2–0.3; 5.8–6.2 / 8.1–8.2 / 1.7–1.9 / 0.5–0.8 |
| Measured 3 more times on their own bitstream | 16.12–16.23 | 13.97–14.01 | 18.35–18.45; 16.41–16.71 |
| The same networks on the other bitstream | **6.60–7.13** | **13.96–14.00** | 16.94–17.08; 13.78–14.07 |
| Kept on the other bitstream | **43 %** | **100 %** | 92 %; 84 % |

- **`v1` is ahead in both pairs, by 1.7 and 2.1.** That is not yet a proof: if the two were equal, the same one would win
  both pairs in half of all cases.
- **The start matters as much as the bitstream.** Both searches ended 2.2 and 2.6 below those of the first pair.
- **What a move between the bitstreams costs depends on the network, from nothing to more than half.** The `v1`
  networks lose memory (5.2 → 3.6), second order (7.2 → 2.7) and third order (2.9 → 0.5) on `v2`, and become less
  repeatable there (4–5 % of the samples differ when an input is repeated, 0.1 % on `v1`). The `v2` networks lose
  nothing.
- **Why: on neither bitstream do the networks do what their wiring says.** 12 to 22 % of the samples differ from the
  clocked model. On the bitstream a network was found on it scores more than the model, so the search has used the
  delays of those very cells. On other cells that gain can stay, shrink or turn into a loss:

| Best networks of | On their own bitstream: chip / model | On the other one: chip / model | Samples as in the model: own / other |
|---|---|---|---|
| `v1`, this pair | 16.1–16.2 / 9.8–14.7 | 6.6–7.1 / 9.8–14.7 | 81–83 % / 78–79 % |
| `v2`, this pair | 14.0 / 12.0 | 14.0 / 12.0 | 86 % / 88 % |
| `v1`, first pair | 18.4 / 14.0–15.0 | 16.9–17.1 / 14.0–15.0 | 78–79 % / 81 % |
| `v2`, first pair | 16.4–16.7 / 15.8–15.9 | 13.8–14.1 / 15.8–15.9 | 84 % / 86 % |

**Conclusion.** `v1` is so far the better ground for a search (two of two), without being proven better. The more
useful result is the other one: a network found on one set of cells is fitted to their delays, and how much of it
survives on others cannot be told from its score. The same may happen between two chips, which WORKLOG item 32 tests
next. **Limits:** one board (C); two runs per bitstream; the four best networks of a search are relatives, not
independent samples; two hours each, both still rising. Journal
[46](../../docs/history/46_RESERVOIR_MAP_AND_CONFIGURABLE_SEARCH_2.md).

## Files
| File | What |
|---|---|
| `searches.png` | the picture: best so far of this pair and of the first (`compare_evolve.py`) |
| `vrc1.md`, `vrc1.png`; `vrc2.md`, `vrc2.png` | each search by itself: progress, best networks, line of descent, composition (`analyze_evolve.py`) |
| `vrc1_parents_on_both.md`, `.jsonl`; `vrc2_parents_on_both.md`, `.jsonl` | each search's four best networks measured three times on both bitstreams (`<name>@v2` = the network configured on `v2`) |
| `vrc1_log.jsonl`, `vrc2_log.jsonl` | every measurement: network, parent, mutations, capacity by order (strict and windowed), repeatability |
| `vrc1_genomes.json.gz`, `vrc2_genomes.json.gz` | every network (sources, delays, functions, inputs; `"vrc"` names the bitstream it is a configuration of) |
