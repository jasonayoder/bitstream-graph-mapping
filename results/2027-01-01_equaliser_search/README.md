# A search for a channel equaliser on the chip: ten times better than random wiring, ten times worse than plain delay lines (2027-01-01)

**Question.** The searches so far were judged by a general yardstick (processing capacity). A task shows use
(WORKLOG item 30, roadmap step 4; announced to the user on 2026-12-31 as the next run on board C): can a search
that is judged by a task alone find a 48-node reservoir that equalises a distorting, noisy channel — and does it get
past what a plain readout of the recent input bits gives, that is, does it invent useful combinations? For
comparison: the hand-made network `q2` (102 nodes: delay lines for the four input bits plus their combinations)
reaches the best error rate software can reach
([benchmarks](../2026-12-31_reservoir_benchmarks/README.md), journal 41).

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; `pulse_decay/evolve_res.py
--task equal --snr 24 --nodes 48 --hours 6` from a frozen copy of the code (`start_item30.sh`), 2027-01-01
09:06–15:06; all 19 health checks passed, no failed measurement, no candidate refused by the build. The task
(`channel.py`): 4-level symbols pass a linear filter, a distortion and noise (signal-to-noise ratio 24 dB); the
channel's output, as a 4-bit number per step, is the network's input on four channels (channel 0 = most significant
bit); the symbol sent two steps earlier is to be recovered. A measurement plays 700 stretches of 64 symbols; a
linear readout of the **present** sample of the 48 node outputs is fitted on 60 % of the stretches and judged on the
rest (15,400 symbols): the score is the symbol error rate. Network and search as in the capacity searches: each
node a two-input function of two other nodes one or two steps earlier, up to 16 nodes XOR one input bit on; four
parents, children with one to three mutations, twelve random start networks. Afterwards (19:26–19:36, health check
passed) the four final parents and two random start networks were rebuilt and measured five more times with fresh
stretches (`measure_res.py --task equal`).

## Result
![Symbol error rate (logarithmic, fewer errors upward) against the number of measurements. Grey dots, every measurement; blue line, the best network so far. The random start networks lie between 35 and 74 %. The best falls to 20 % within 50 measurements, 10 % at 160, 6 % at 500 and 3.4 % from measurement 900 on, where it stays to the end at 1,090. Three dashed lines far above mark the yardsticks: the input bits of the last steps alone 0.42 %, a linear equaliser on the unquantised signal 0.30 %, the software bound 0.15 %](equal.png)

| Readout of … | Symbol error rate |
|---|---|
| Twelve random 48-node networks | 35–74 % (median 68 %) |
| **Four final parents of the search** | **3.4 %**; rebuilt, five more measurements each: 3.4–3.6 % (all 20: 3.2–3.7 %) |
| The input bits of the last 8 steps alone (32 plain signals: what delay lines give) | 0.42 % |
| A linear equaliser on the unquantised channel output | 0.30 % |
| Any function of each of the last 8 samples (software bound) | 0.15 % |
| The hand-made network `q2`, 102 nodes (2026-12-31, its own measurement) | 0.14 % |

- **The search works on a task — slowly.** 1,090 measurements of 1,023 networks; the best error rate fell from
  36 % (best random network) to 9.8 % after one hour, 6.0 % after three and 3.4 % after five; the last hour brought
  nothing. 92 % of all mutated networks beat the best random one. Rebuilt networks repeat their error rates.
- **It did not reach the plain solution, let alone pass it.** Plain delay lines for the four input bits — 32 of
  the 48 nodes would do — give 0.42 %, eight times fewer errors than the best network found; the hand-made network
  25 times fewer.
- **But it was building exactly that** (`taps.md`, `analyze_taps.py`): the best network holds plain copies of the
  three most significant input bits at the present step and one and two steps back — 9 of the 32 plain delayed bits
  — and a nearly plain one (0.94–0.99) three steps back for two of them; the best random network held 1. Of the
  least significant bit no node shows more than 85 %, and nothing reaches further back than three steps.
- **Why it is slow:** this family of networks has no node that simply passes an input bit on. An input node XORs
  its bit onto a function of two other nodes, and a linear readout cannot undo an XOR; a plain copy exists only
  where that function happens to stay silent. That is what the search found: every plain input node of the best
  network has an AND-type function (AND, or "a and not b") whose two sources keep it at 0; XOR nodes vanished from
  the winners (0.2 per network, 3.8 at the start), and all 16 allowed input nodes are in use. Every further plain
  bit costs several mutations that each have to pay off.
  *(Correction, 2027-01-02: this is not why the search was slow. In software, on a model in which every link takes
  exactly one or two input bits, the same search with the same building blocks reaches 0.5–1.4 % wrong symbols, and a
  pass-through node makes no clear difference. On the chip the links take about 3 ns longer than one input bit, because
  their delay lines were sized without the wire that leads to them. WORKLOG item 33.)*

**Conclusion.** Judged by a task, mutation and selection on the chip improve steadily and repeatably, but in six
hours they were still assembling the delay lines that a designer writes down at once, with a building set that
lacks the obvious piece. The question behind the experiment — can search add useful combinations beyond the plain
bits? — was therefore not reached. The fair second attempt gives the search that piece (an input node that only
passes its bit on, or a start from ready-made delay lines) and then asks again; alternatively a readout over
several samples takes the memory out of the network's hands. *(Overtaken, see the correction above: the second
attempt gets links of the right length instead.)* **Limits:** one run, one seed, one board (C), one noise
level; the readout sees the present sample only; error rates from 15,400 test symbols (one error = 0.006 %); the
explanation of the slowness is read from the winners' nodes and the network family's definition, not tested by a
second run. Journal [45](../../docs/history/45_EQUALISER_SEARCH_AND_CONFIGURABLE_SEARCH.md).

## Files
| File | What |
|---|---|
| `equal.png`, `equal.md` | progress of the search, final parents next to the yardsticks, line of descent, composition, repeat measurements (`analyze_evolve.py`) |
| `taps.md` | per network (two final parents, two random ones): for every input bit and number of steps back, the largest share of samples in which some node equals that bit (`analyze_taps.py`) |
| `log.jsonl` | every measurement: network, parent, mutations, error rate of the network and of the three yardsticks on the same stretches |
| `genomes.json.gz` | every network as a `design5` variant: unpack and build with `PULSE_VARIANTS=<file>` |
| `confirm.jsonl` | the repeat measurements of rebuilt networks |
