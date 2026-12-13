# Explorables: interactive pages for learning (plan, for review)

**What this is.** The plan for WORKLOG item 11: interactive "explorable explanations" — pages where the reader changes
a figure while reading — that teach the ideas behind evolving hardware, from basic computing and electronics up to
Thompson's experiments and the open questions (robustness, transferability, mortal computing, homeostasis). How
they are built follows the user's guide, kept here as [agent-guide.md](agent-guide.md). Nothing is built yet; this page
lists the proposed pages for the user's review.

## Proposed pages
Every page: one question about behaviour, one idea per section, predict-then-reveal, small goals the figure checks,
a sandbox at the end, readable on a phone. Toy models are labelled as toy models; measured sections use real data
(Thompson's published figures, or this project's results folders).

**Basics (no papers needed)**

| # | Page | The question | What the reader plays with |
|---|---|---|---|
| B1 | Truth tables are circuits | How can 16 bits be "any" logic gate? | build AND, XOR, … by clicking a truth table; see the gate it makes (a LUT) |
| B2 | Digital is analog underneath | What is a 0 or a 1, really? | a gate's voltage transfer curve, thresholds, noise; push a signal into the forbidden zone |
| B3 | Delays and feedback | Why does a loop of inverters ring? | chain length and gate delay → a ring oscillator's frequency; a latch that remembers |
| B4 | The clock as a discipline | What does a clock buy, and what does it hide? | the same circuit clocked and free-running; glitches that the clock hides |
| B5 | What an FPGA is | How do configuration bits become wires and gates? | flip bits of a tiny tile and watch the circuit change (links to the fabric-modes page) |
| B6 | Evolution as search | How can random changes plus selection design anything? | a small genetic algorithm evolving a circuit live; mutation rate, population |

**The framing (ideas, not tied to one paper)**

| # | Page | The question | Core idea |
|---|---|---|---|
| F1 | The timescale chasm | How can gates that switch in nanoseconds tell apart tones that last milliseconds — with no clock? | Thompson's tone discriminator: about a million-fold gap in timescale, bridged by evolution using the analog dynamics of the chip; compared with how biological circuits produce slow rhythms from fast parts |
| F2 | Digital hardware, used as analog | What happens when evolution is not told the digital rules? | intrinsic vs simulated evolution; "dead" cells that still matter (our ablation across nine boards) |
| F3 | Robustness | Does an evolved circuit still work when the temperature or supply changes? | the operational envelope: evaluating across conditions during evolution |
| F4 | Transferability | Does a circuit evolved on one chip work on another? | our boards A–I data: same bitstream, different speeds, ranking kept |
| F5 | Mortal computing | What if the computation cannot be copied off its hardware? | Hinton's "mortal computation" set against the evolved circuits that exploit one chip's physics |
| F6 | Homeostasis in hardware (later) | Can a circuit keep itself working as conditions drift? | Ashby's *Design for a Brain* and the ultrastable system (the BBE site has explorables on these), and what a hardware version could look like |

**Paper-specific pages (optional, after the framing pages):** Thompson 1996 (the tone discriminator step by step),
Thompson 1998 (robust electronics), and the group's own work (Whitley, Yoder, Carpenter 2021/2022: amplitude
maximisation and pulse oscillation on modern FPGAs).

## Open decisions (for the user)
See WORKLOG item 11: where the pages live and how they are built (reuse the BBE site's widgets and stack, or a new
site in this repository), where they are published, which pages first, and how faithful the toy models must be.
