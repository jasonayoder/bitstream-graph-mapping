# The measurement path: from a genome to a fitness on a real board

**In one sentence.** For every genome, bgm builds a bitstream, checks it is safe, sends it through iCEFARM to a
board, where the RP2350 microcontroller loads it into the FPGA, plays the stimulus into the circuit, measures the
output, and sends back one line of numbers that the task turns into a fitness.

## The idea, step by step
```mermaid
flowchart LR
    G[genome] --> C["compile:<br/>chip configuration"]
    C --> B["bitstream file<br/>(104,090 bytes;<br/>sent as a patch)"]
    B --> S{"safety checks:<br/>pins 26 and 35<br/>never driven?"}
    S -- refused --> X[run stops,<br/>nothing sent]
    S -- ok --> I["iCEFARM worker<br/>(the board server)"]
    I --> F["RP2350 firmware:<br/>check again, load FPGA"]
    F --> P["play the stimulus,<br/>measure the output"]
    P --> L["one result line"]
    L --> T["task: fitness"]
```

1. **Compile.** The mode writes the genome into a copy of its template: a chip configuration, saved as a bitstream.
2. **Check.** No design may drive FPGA pins 26 or 35 — the RP2350 drives them, and two outputs on one wire could damage
   the board. bgm decodes every bitstream on the PC and refuses an unsafe one (the *client verifier*); the firmware
   checks again before loading (the *firmware interlock*). [Safety rules](../guide/operations.md).
3. **Send.** Boards are never opened directly: bgm reserves them in iCEFARM, in a *state* named like the firmware it
   needs, and the worker flashes that firmware onto each board. Evaluations go round robin over the reserved boards.
   Digital runs (and analog runs with `upload: patch`) send each board the template's verified bitstream once and
   then only a *patch*: the ≈ 1 kB in which a circuit differs from it. The firmware rebuilds the full bitstream,
   refuses it unless its checksum matches the one bgm checked, and runs its own safety check on it — so the board
   loads exactly what was verified, in a fraction of the time ([BRAM writes and RP2350 loops](../../timing/bram/README.md)).
4. **Load and measure.** The firmware loads the bitstream into the FPGA, confirms it is configured, runs the stimulus
   and measures — how depends on the firmware (below).
5. **Score.** The result line goes back to bgm, and the task computes the fitness (and, for quality diversity, the
   behaviour descriptors).

## Two ways to measure
### Clocked digital stream — for digital tasks
![Timing diagram over 16 clock cycles: clock, input bits on pin 26, the sampled output on pin 27 and the target (the input two cycles earlier); the simulated output equals the target](figures/stream_timing.png)

The `clocked-digital-stream` firmware drives the FPGA's clock itself, one cycle at a time: it sets input bit *t* on
pin 26, makes rising clock edge *t*, then samples the output pin 27. A whole stimulus of up to 16,384 bits runs this
way, and the result line returns every sampled output bit. Because the timing is exact, the board's output can be
compared **bit for bit** with bgm's simulation — and for every circuit whose model settles, they agree.

*Worked example (the figure, simulated with bgm's model):* a delay line of 2 cycles must output at cycle *t* the input
of cycle *t* − 2. Since the output is sampled just after each edge, that needs three registered nodes in a chain — a
detail the timing diagram makes visible.

### Timed analog measurement — for analog and frequency tasks
![Eight tone segments in the order A B B A B A A B; below each, the fraction of time the output was high: about 90 % during tone A and about 10 % during tone B](figures/tone_segments.png)

The `timed-analog-measurement` firmware runs a list of **timed segments**. In each segment it can play a tone (a square
wave) into pin 26 and it measures pin 27 with hardware timers: how long it was high, how many rising edges it made,
and — on the analog-wired board I — the voltage through the ADC.

- **Tone discrimination** (Thompson's task): segments of tone A and tone B in a balanced order; a good circuit is high
  during one tone and low during the other. The fitness compares the average high time during A with that during B.
- **Frequency tasks** (no input at all): the circuit must oscillate by itself; the firmware counts its rising edges
  in back-to-back windows after a short settling time:

![A 100 ms lead segment (settling, not scored) followed by five 200 ms windows; in each window the rising edges are counted and divided by the window length to give the frequency](figures/edge_windows.png)

*Worked example:* 2,001,412 rising edges in a 200 ms window is 2,001,412 / 0.2 s = **10.007 MHz**. The `pulsecount`
task scores how close the worst window comes to its target frequency; the `oscillation` task scores how steady the
frequency is from window to window.

## Where it appears in bgm
- In a config: `backend: {name: clocked-digital-stream | timed-analog-measurement | sim}` and `boards: {serials:
  [I]}` (boards by letter) — see [configs/README.md](../../configs/README.md#backend).
- In the code: [`src/bgm/backends/icefarm.py`](../../src/bgm/backends/README.md) (reserve, build, check, send,
  parse), the safety checks in `src/bgm/chip/interlock.py`, the stimuli in each task (`src/bgm/tasks/`).
- The firmware: [`firmware/`](../../firmware/README.md) — one folder per family, each with its protocol.

## Further reading
- [Architecture overview](../reference/architecture.md), section "One evaluation on a board" (the same path as a
  sequence diagram).
- Journal entries [20 — bgm hardware rollout](../history/20_BGM_HARDWARE_ROLLOUT.md) (hardware = model),
  [24 — digital vs analog readout](../history/24_DIGITAL_VS_ANALOG_PROXY.md) (why edge counting is the exact measure),
  [28 — firmware hang: cause and fix](../history/28_FIRMWARE_HANG_ROOT_CAUSE.md) (what happens when the result line
  does not arrive).
