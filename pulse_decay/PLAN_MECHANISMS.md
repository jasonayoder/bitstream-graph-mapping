# Plan: what moves the pulse ring's balance — heat, trapped charge, wear, or the supply? (WORKLOG item 25)

**Status: approved by the user on 2026-12-29 ("Yes, write up plan and start it once the current set of planned
experiments end"). Starts by itself when item 24's runs end; progress in WORKLOG item 25.**

## Question
Item 24's interim result: boards under heavy use between blocks warm by 1.0–1.6 °C within half an hour and their
balance drifts; lightly used boards warm by 0.1–0.4 °C and stay flat. But the warming is complete after half an hour
while the balance keeps moving for hours. The user asked what else could be at play ("Capacitance build up? Parasitic
effects?") and for tests that rule effects in or out.

## Candidates and what tells them apart
| Effect | In words | Its signature |
|---|---|---|
| Warming | rise and fall delays change differently with temperature | follows the quiet temperature; complete in about 30 minutes; reverses when use stops |
| Trapped charge (bias temperature instability) | a transistor held on, or switching, slowly shifts its threshold | goes on for hours, slowing; recovers partly and slowly; its direction depends on the level the ring is parked at |
| Hot-carrier wear | each switching event damages a little | grows with the number of toggles; does not recover |
| Supply sag | the core voltage moves with the chip's total activity | follows activity anywhere on the chip; reverses at once |
| Charge on floating nodes ("capacitance build-up") | charge left on unconnected wires | would be wiped by reloading the FPGA — the runner reloads it about 40 times per block and the drift survives: already unlikely |
| Coupling from neighbours | parasitic coupling into the ring's wires | immediate, not slow (item 23's aggressor test: 0.1–0.2 %) |
| Room, shared USB supply | outside the chip | same clock time on all boards whatever they do |

## The run: 48 hours per board, same bitstream, same blocks, new uses between blocks
Everything as in item 24's stage 1 (bitstream `p1a`; per board its six mixes; a block every 10 minutes; quiet
temperature reads at the start and end of every block and in mid-gap). Only the state **between** blocks differs.
Each board starts when its own stage 1 run has ended and passed its health check (group 1: 2026-12-31 about 08:40;
group 2: about 20:40), so that every board's record continues without a gap and the switch of use is the experiment:
each board is its own before/after comparison.

| Board | Use in stage 1 (48 h before) | Hours 0–24 | Hours 24–48 | Tests |
|---|---|---|---|---|
| A | light (parked at 0) | **parked at 1** | ring oscillating, slowest mix | 1, then 4 |
| D | light | **far aggressor bank only** | ring oscillating, fastest mix | 2, then 4 |
| B | light | **ring oscillating, fastest mix** (about 32 MHz) | far bank only | 2 and 4, then 2 |
| E | light | **ring oscillating, slowest mix** (about 11 MHz) | parked at 1 | 2 and 4, then 1 |
| I, F, G | heavy | **light (recovery)** | light (recovery) | 3 |
| C | heavy | light (recovery) | light | 3 (reported separately: C is the abnormal board) |

1. **Park polarity** (trapped charge against heat): the ring held static at level 1 instead of 0. Nothing toggles,
   so no heat. Warming predicts no change; trapped charge predicts a drift, opposite to whatever parking at 0 did.
2. **Where the activity is** (global against local): far bank only (heat and supply load, the ring's transistors at
   rest) against ring only (the ring's transistors working, little heat). Heat or supply predicts that the far bank
   moves the balance in proportion to the temperature rise; wear or trapped charge in the ring predicts that only
   the ring's own oscillation does.
3. **Recovery:** the four heavily used boards go to light use. Heat and supply: back within about half an hour,
   with the temperature. Trapped charge: back partly, over hours. Hot-carrier wear: not at all.
4. **Toggle count:** ring oscillating in the fastest and in the slowest mix (three times fewer toggles, but the
   slow mix also works the detours' far buffers). Hot-carrier wear scales with the toggles.
5. **The room as a free experiment** (no new run): all boards dipped by about 0.5 °C in the afternoon of 12-29. If
   the lightly used boards' balance followed, that gives the balance change per degree without any use.

The second 24 hours repeat tests 1, 2 and 4 on other boards; they come after another use on the same board, so they
count as a replication with that caveat.

**Analysis:** per board the balance index and the quiet temperature across stage 1 and this run, with the switches
marked; the change of the index per degree for each kind of use (one number if heat is the cause, different numbers
if not); the recovery curves against the temperature's; a table "effect — prediction — observed".

**Not in this run (need the user at the bench):** warming a lightly used board from outside (the cleanest test of
heat alone); a multimeter on the 1.2 V core supply under light and heavy use.

## What is changed
`pulse_decay/frames2.py` (states `park1`, `far`), `pulse_decay/trial2.py` (`--dose` values, `--dose2`, `--switch-h`),
one simulation test extended (parked at 1 is static; far bank and both ring speeds are not). No firmware, bitstream
or safety-code change. The quiet temperature read is used as approved for item 24. `pulse_decay/start_item25.sh`
starts each board's run after its stage 1 run reports "health PASS" (a board whose check failed is not started).
All eight boards busy until about 2027-01-02 20:45; health check on every board at the end.
