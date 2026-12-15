# The evolvable-hardware background: Thompson and after

**In one sentence.** *Evolvable hardware* uses evolution to design electronic circuits; its most famous experiment,
Thompson's 1996 tone discriminator, showed that evolution on a real chip can find circuits no engineer would draw —
and this project rebuilds that possibility on a modern, open FPGA.

## The idea
Engineers design circuits by abstraction: digital logic, a clock, components that behave the same on every chip. Evolution
needs none of that. It only needs a way to try a circuit and a score. When the circuits are tried **on the real chip**
(*intrinsic* evolution, as opposed to evolving in a simulator), evolution may use anything the silicon offers —
timing, analog effects, even parts that are not logically connected.

![Vertical timeline of milestones: 1993 Higuchi et al., evolvable hardware on reconfigurable chips; 1996 Thompson, a tone discriminator evolved intrinsically on a Xilinx XC6200; 1999 Thompson, Layzell and Zebulum, unconventional circuits from evolution; 2000 Miller and Thomson, Cartesian genetic programming; 2002 Bird and Layzell, the evolved radio; 2015 Mouret and Clune, MAP-Elites; 2021 Whitley, Yoder and Carpenter, FPGA intrinsic analog evolution resurrected; 2022 the same authors in Artificial Life; 2024 Whitley, neuroevolution with FPGA partial reconfiguration; 2025 Loyd, Whitley, Yoder and colleagues, the Bitstream Evolution toolkit; 2026 this project, graphs written straight into iCE40 bitstreams](figures/eh_timeline.png)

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

## Bringing intrinsic evolution back (2021–2025)
This project grows directly out of the work of Jason Yoder, Derek Whitley and their students
([evolvablehardware.github.io](https://evolvablehardware.github.io)):

- **Resurrecting FPGA intrinsic analog evolvable hardware** (Whitley, Yoder, Carpenter 2021): an open-source platform
  for evolving FPGA bitstreams on real chips, reproducing the seminal experiments with two tasks — **amplitude
  maximisation** and **pulse oscillation** — and testing the evolved circuits for robustness to temperature and to
  moving them across the chip.
- **Intrinsic evolution of analog circuits using FPGAs** (the same authors, *Artificial Life* 2022): the journal
  version, with evolved unclocked circuits that kept working under temperature changes and translation across the
  chip.
- **Neuroevolving electronic dynamical networks** (Whitley 2024): FPGA dynamic and partial reconfiguration to evaluate
  continuous-time recurrent neural networks in parallel, speeding neuroevolution by orders of magnitude.
- **Bitstream Evolution** (Loyd, Gaull, Manthey, Carpenter, Whitley, Yoder, *IEEE Access* 2025): the open-source
  toolkit for bitstream-level intrinsic evolution, with experiments on robustness and on whether evolved circuits keep
  working long-term and outside the environment they were evolved in.

bgm's `varmax` task is the amplitude-maximisation experiment and its `pulsecount` task the pulse-oscillation one, and
the board server iCEFARM, which runs all of bgm's hardware evaluations, is a project of the same group.

## Why it stalled, and why it is possible again
The XC6200 was unusual: its configuration format was published, and no configuration could make two outputs drive
one wire, so random bits were safe. Its successors kept their bitstreams secret and *can* be damaged by bad bits, so
intrinsic evolution at the bit level became nearly impossible.

The **iCE40** changed that: Project IceStorm documented its bitstream completely, and the work above showed that
intrinsic evolution on it works. It is not safe by design, so bgm
adds the safety itself — fabric modes that only expose safe choices, and two independent checks that no design drives
the pins the microcontroller drives ([measurement path](measurement.md)). The `thompson` mode recreates the XC6200
cell on this chip ([fabric modes](fabric-modes.md)), and the knock-out experiments of December 2026 found the same
kind of effect Thompson saw: logically dead parts that still change a clockless circuit, on all nine boards
([results](../../results/2026-12-07_cross_board/README.md)).

## Where it appears in bgm
- The `thompson` mode (`src/bgm/modes/thompson.py`), Thompson's GA (`algorithm: thompson_ga`), the `tone-analog` task.
- The knock-out (ablation) studies: `tools/studies/ablation.py` and journals 23–25; what each node carries and how much
  the wire that reads it changes the circuit: `tools/studies/node_probe.py` and journal 32.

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
- D. Whitley, J. Yoder, N. Carpenter (2021), *Resurrecting FPGA intrinsic analog evolvable hardware*, Proc. ALIFE 2021:
  The 2021 Conference on Artificial Life, MIT Press, doi:10.1162/isal_a_00448.
- D. Whitley, J. Yoder, N. Carpenter (2022), *Intrinsic evolution of analog circuits using field programmable gate
  arrays*, Artificial Life 28(4), doi:10.1162/artl_a_00377.
- D. Whitley (2024), *Neuroevolving electronic dynamical networks*, arXiv:2404.04587.
- A. Loyd, D. Gaull, L. Manthey, N. Carpenter, D. Whitley, J. A. Yoder (2025), *Bitstream Evolution: an open-source
  FPGA intrinsic evolvable hardware toolkit*, IEEE Access 13, 194896–194914, doi:10.1109/ACCESS.2025.3631393.
- A. Loyd, J. A. Yoder (2025), *Evolution of wavelets and hardware for satellite image compression*, Proc. IJCCI 2025,
  Springer, 442–457 — coevolving software and hardware components.
- Related independent work: J. Hoffmann, C. Fritzsch, M. Bogdan (2022), *CoBEA: framework for evolving hardware by
  direct manipulation of FPGA bitstreams*, GECCO '22 Companion, doi:10.1145/3520304.3528821.
- More papers, foundational works and surveys: [evolvablehardware.github.io](https://evolvablehardware.github.io).
- Journals [09 — tone discrimination plan](../history/09_TONE_DISCRIMINATION_PLAN.md) and
  [23 — ablation of the varmax circuit](../history/23_ABLATION_VARMAX.md); the project's reading list:
  [references index](../history/REFERENCES_INDEX.md).
