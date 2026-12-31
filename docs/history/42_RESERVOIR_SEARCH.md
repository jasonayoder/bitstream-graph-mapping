# 42 Searching over the wiring of a reservoir on the chip (2026-12-31)

WORKLOG item 28 ("Lets continue work on board C, mutating rand bns"), after journal 41. Results:
[`results/2026-12-31_reservoir_search/`](../../results/2026-12-31_reservoir_search/README.md); log:
`pulse_decay/RESERVOIR_NOTES.md`, part 3 (experiment 19).

## What was built
`pulse_decay/evolve_res.py`: steady-state mutation and selection over 24-node Boolean-network reservoirs
(`design5.boolean_net`), scored by the strict processing capacity measured on the chip; three build workers, one
board; `design5` reads further variants from a file (`PULSE_VARIANTS`); `analyze_evolve.py`.

## What came out (board C, 11:10–14:17 and 14:27–14:33, all health checks passed)
- 687 measurements of 645 networks in three hours (about 12 s per measurement, 40 s per build on three workers).
- Twelve random networks: 1.6–7.3. The four final parents: 19.4–19.6 of a possible 24, confirmed by five more
  measurements each of rebuilt bitstreams (19.26–19.71); repeats differ in 0.4–0.5 % of samples.
- The winners have more input nodes, more copy nodes (delay lines), fewer nodes in feedback loops (11 of 24 instead
  of 20) — towards the hand-made design, still recurrent.
- The best network recalls the last seven bits at 99.8–100 % and computes XOR of two earlier bits at 91–99 %;
  parity of three 62 %.

## Things to remember
- Three false starts in ten minutes, all of the kind "a second process reads what the first is still writing or
  does not know yet": write shared files whole and swap them in; tell the running process what the workers know.
- The score's limit is the number of captured signals; larger networks or more captured points raise the ceiling.
- The search acts on the network description and the toolchain builds each candidate; mutating the bitstream
  directly (bgm's way) would remove the 40 s build.
