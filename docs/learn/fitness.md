# Fitness ideas: balanced accuracy, held-out tests and noise

**In one sentence.** *Fitness* is the number that tells evolution how good a circuit is; it has to reward the real
skill, not a trick — and on hardware it has to survive being measured twice.

## The idea
Evolution is very good at finding the easiest way to score well. If the score has a loophole, evolution finds it
before it finds the circuit we wanted. Three ideas close the common loopholes.

## Balanced accuracy: no prize for a constant output
In many tasks the correct output is mostly 0 — a sequence detector says 1 only when the pattern appears. Plain
accuracy (the fraction of cycles answered correctly) then rewards a circuit that always outputs 0:

![Bar chart for the sequence detector 101, where only 14 % of scored cycles have target 1. Four candidate outputs: always 0 scores 0.86 plain accuracy but 0.50 balanced accuracy; always 1 scores 0.14 and 0.50; random output 0.50 and 0.50; the perfect output 1.00 and 1.00](figures/balanced_accuracy.png)

**Balanced accuracy** averages two hit rates: how many of the target-1 cycles the circuit got right, and how many of
the target-0 cycles. A constant output gets one of them fully right and the other fully wrong: 0.5, the same as
guessing. Only a circuit that really detects the pattern climbs above 0.5. All digital tasks in bgm use it.

**Worked example.** Eight scored cycles, targets `1 1 0 0 0 0 0 0`, circuit output `1 0 0 0 0 1 0 0`:

- target-1 cycles: 2, of which 1 right → hit rate 1/2;
- target-0 cycles: 6, of which 5 right → hit rate 5/6;
- balanced accuracy = (1/2 + 5/6) / 2 = **0.67** (plain accuracy would say 6/8 = 0.75).

## Held-out tests: did it learn the rule?
Selection sees only the training episodes. The final judgement uses **held-out** episodes the algorithm never saw
([tasks](tasks.md)): a task is solved only if the best circuit reaches balanced accuracy ≥ 0.95 on them. This catches
circuits that fit the particular training streams without computing the rule. In practice the two usually agree
for clocked digital circuits (the 3 December hardware run: training 0.835, held-out 0.837), but the held-out number
is the one reported.

## Noise: would it score the same again?
- **Clocked digital circuits are deterministic.** Re-measuring the 12 best circuits of a hardware run three times on
  one board and once on another gave exactly the same score every time.
- **Analog and free-running circuits are not.** A clockless oscillator's frequency drifts with temperature and differs
  between chips. If each circuit is measured once and the best are kept, selection keeps the *luckiest*
  measurements: a circuit that happened to look steady once. In the oscillator map of 10 December, re-measuring the
  elites with longer windows showed that above about 3 MHz they were real (frequencies reproduced), while below
  3 MHz most were not ([results](../../results/2026-12-10_qd_oscillation_boardI/README.md)).

So for noisy tasks bgm (1) measures over several windows and scores *consistency* (how steady the result is), and
(2) re-measures elites before believing them (`tools/studies/validate_archive.py`).

## Where it appears in bgm
- `balanced_accuracy` and `scored_pairs` in `src/bgm/tasks/base.py`; `Task.solved` (the 0.95 rule); every task's
  `score` ([tasks README](../../src/bgm/tasks/README.md)).
- `validate_every:` in a config: how often the held-out set is evaluated during a run
  ([configs/README.md](../../configs/README.md)).
- Re-measurement: [`tools/studies/`](../../tools/studies/README.md).

## Further reading
- K. H. Brodersen, C. S. Ong, K. E. Stephan, J. M. Buhmann (2010), *The balanced accuracy and its posterior
  distribution*, Proc. ICPR 2010.
- Journals [20 — bgm hardware rollout](../history/20_BGM_HARDWARE_ROLLOUT.md) (re-tests of elites) and
  [26 — pulse-count task, oscillation MAP-Elites](../history/26_PULSECOUNT_TASK.md) (validation of a noisy archive).
- J. Lehman et al. (2020), *The surprising creativity of digital evolution*, Artificial Life 26(2) — many examples of
  evolution exploiting loopholes in a fitness function.
