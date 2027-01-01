# 43 The pulse ring's drift: caused by use, but not through the temperature (2026-12-31)

WORKLOG item 24 (the user's hypothesis: the boards "warm up with use"; plan `pulse_decay/PLAN_TEMPERATURE.md`).
Results: [`results/2026-12-31_pulse_ring_temperature/`](../../results/2026-12-31_pulse_ring_temperature/README.md).

## What was done
- The rule "the RP2350's temperature reading is never recorded" got one documented exception, approved by the user:
  the quiet read of the pulse-ring design (`docs/guide/operations.md`); stage 0 validated it on boards I and A.
- Stage 1, 2026-12-29 08:33 to 2026-12-31 20:35: 48 hours per board, two start times 12 hours apart, light or
  heavy use between blocks (`trial2.py drift --temps --dose`), seven boards complete (board C left after 27 hours
  for the reservoir work). Analysis: `pulse_decay/analyze_warm.py`.

## What came out
- Heavy use: the balance drifts (+0.7 to +1.5 score units in 48 hours, still rising); light use: it stays
  (−0.3 to −0.1; one board +0.5 early). The late group behaves the same from its own start: not the room.
- Heavy use warms the board by 1.3–1.9 °C within half an hour (light: 0.3–0.7 °C); after that the temperature only
  follows the room while the balance keeps moving.
- The balance's real temperature coefficient, from the lightly used boards following the room: about +0.2 per °C —
  enough for the first 0.3–0.4 of the heavy boards' change, not for the rest.
- So: ageing under use (accumulating with activity, not levelling in 48 hours), plus a small temperature effect.
  Phase 1's drift on every board is explained by its protocol (the ring oscillated between blocks).

## Next
Item 25 is running on seven boards until 2027-01-02 20:45: recovery after heavy use, the ring parked at the other
level, activity away from the ring against the ring's own, fast against slow oscillation.
