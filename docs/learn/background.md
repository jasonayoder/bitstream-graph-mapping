# The evolvable-hardware background: Thompson and after

**In one sentence.** *Evolvable hardware* uses evolution to design electronic circuits; its most famous experiment,
Thompson's 1996 tone discriminator, showed that evolution on a real chip can find circuits no engineer would draw —
and this project rebuilds that possibility on a modern, open FPGA.

## The idea
Engineers design circuits by abstraction: digital logic, a clock, components that behave the same on every chip. Evolution
needs none of that. It only needs a way to try a circuit and a score. When the circuits are tried **on the real chip**
(*intrinsic* evolution, as opposed to evolving in a simulator), evolution may use anything the silicon offers —
timing, analog effects, even parts that are not logically connected.

![Vertical timeline of milestones: 1993 Higuchi et al., evolvable hardware on reconfigurable chips; 1996 Thompson, a tone discriminator evolved intrinsically on a Xilinx XC6200; 1999 Thompson, Layzell and Zebulum, unconventional circuits from evolution; 2000 Miller and Thomson, Cartesian genetic programming; 2002 Bird and Layzell, the evolved radio; 2015 Mouret and Clune, MAP-Elites; 2026 this project, graphs written straight into iCE40 bitstreams](figures/eh_timeline.png)

## Thompson's experiment (1996)
Adrian Thompson evolved the configuration of a 10 × 10 corner of a Xilinx **XC6200** FPGA to tell two tones apart
(1 kHz and 10 kHz): output high for one, low for the other — with **no clock**, a population of 50 and 1,800-bit
genomes; the behaviour was perfect after about 4,100 generations. The final circuit worked, but:

- it used only part of the 100 cells, and some cells that were *not* logically connected to the output still could
  not be removed without breaking it;
- it worked best at the temperature it was evolved at, and less well on another chip of the same type.

Evolution had exploited the physics of that particular piece of silicon. This was both the exciting result (evolution
explores designs beyond digital abstraction) and the warning (such circuits may not transfer).

## What happened next
- **Explaining and extending** (Thompson, Layzell, Zebulum 1999): why evolved circuits look so strange, and how far
  evolution can go beyond conventional design.
- **The evolved radio** (Bird & Layzell 2002): asked to build an oscillator, evolution produced a circuit that picked
  up a radio signal from nearby equipment — evolution uses the *environment*, too.
- **Representations** (Miller & Thomson 2000): Cartesian genetic programming describes circuits as graphs of nodes,
  the idea behind bgm's graph-based modes.
- **Quality diversity** (Mouret & Clune 2015): searching for many different good solutions at once.

## Why it stalled, and why it is possible again
The XC6200 was unusual: its configuration format was published, and no configuration could make two outputs drive
one wire, so random bits were safe. Its successors kept their bitstreams secret and *can* be damaged by bad bits, so
intrinsic evolution at the bit level became nearly impossible.

The **iCE40** changed that: Project IceStorm documented its bitstream completely. It is not safe by design, so bgm
adds the safety itself — fabric modes that only expose safe choices, and two independent checks that no design drives
the pins the microcontroller drives ([measurement path](measurement.md)). The `thompson` mode recreates the XC6200
cell on this chip ([fabric modes](fabric-modes.md)), and the knock-out experiments of December 2026 found the same
kind of effect Thompson saw: logically dead parts that still change a clockless circuit, on all nine boards
([results](../../results/2026-12-07_cross_board/README.md)).

## Where it appears in bgm
- The `thompson` mode (`src/bgm/modes/thompson.py`), Thompson's GA (`algorithm: thompson_ga`), the `tone-analog` task.
- The knock-out (ablation) studies: `tools/studies/ablation.py` and journals 23–25.

## Further reading
- T. Higuchi, T. Niwa, T. Tanaka, H. Iba, H. de Garis, T. Furuya (1993), *Evolving hardware with genetic learning: a
  first step towards building a Darwin machine*, Proc. 2nd Int. Conf. on Simulation of Adaptive Behavior, MIT Press.
- A. Thompson (1996), *An evolved circuit, intrinsic in silicon, entwined with physics*, Proc. ICES 1996, LNCS 1259,
  Springer.
- A. Thompson, P. Layzell, R. S. Zebulum (1999), *Explorations in design space: unconventional electronics design
  through artificial evolution*, IEEE Transactions on Evolutionary Computation 3(3).
- J. F. Miller, P. Thomson (2000), *Cartesian genetic programming*, Proc. EuroGP 2000, LNCS 1802, Springer.
- J. Bird, P. Layzell (2002), *The evolved radio and its implications for modelling the evolution of novel sensors*,
  Proc. Congress on Evolutionary Computation 2002.
- J.-B. Mouret, J. Clune (2015), *Illuminating search spaces by mapping elites*, arXiv:1504.04909.
- Journals [09 — tone discrimination plan](../history/09_TONE_DISCRIMINATION_PLAN.md) and
  [23 — ablation of the varmax circuit](../history/23_ABLATION_VARMAX.md); the project's reading list:
  [references index](../history/REFERENCES_INDEX.md).
