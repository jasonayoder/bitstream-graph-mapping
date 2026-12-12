# Architecture: how bgm works, from the top

This page is the map of the `bgm` package (`src/bgm/`): what happens when you type `bgm run config.yaml`, how a
genome becomes a bitstream, and how one evaluation travels through iCEFARM to a board and back to a fitness. Each
package folder has its own README with the details ([code map](../../src/bgm/README.md)); the authoritative design
decisions are in [decisions/0001](../decisions/0001-bgm-v1.md).

## 1. The big picture
An **experiment** is a loop between a search algorithm and the hardware. The algorithm proposes genomes (bit
strings); each genome is turned into a circuit on the iCE40 FPGA by writing the chip's configuration bits directly; the
circuit is run (in a software model or on a real board) while the task's stimulus plays; the task scores what the
circuit did; the scores go back to the algorithm.

```mermaid
flowchart LR
    ALG["Algorithm<br/>proposes genomes"] -->|genomes| MODE["Mode<br/>genome → circuit"]
    MODE -->|"circuit (bitstream<br/>or model)"| BE["Backend<br/>runs the circuit"]
    TASK["Task<br/>stimulus + scoring"] -->|stimulus| BE
    BE -->|outputs / measurements| TASK
    TASK -->|fitness| ALG
```

Five roles are **plug-ins**, each chosen by name in the config file (`configs/README.md` lists them all):

| Role | Question it answers | Examples | Package |
|---|---|---|---|
| mode | how does a genome become a circuit on the chip? | `twoin`, `thompson`, `zigzag` | `bgm.modes` |
| task | what must the circuit do, and how well did it do it? | `delay-line`, `tone-analog`, `pulsecount` | `bgm.tasks` |
| algorithm | which genomes should be tried next? | `microbial`, `thompson_ga`, `map_elites` | `bgm.algorithms` |
| backend | where is the circuit run? | `sim`, `clocked-digital-stream`, `timed-analog-measurement` | `bgm.backends` |
| descriptors | how does a circuit behave (for quality diversity)? | `log_freq`, `cone_size` | `bgm.descriptors` |

Below the plug-ins, shared layers turn circuits into bits and keep the hardware safe:

```mermaid
flowchart TB
    subgraph run ["running an experiment"]
        CFG[config] --> RUN[scheduler: Runner] --> REC[recorder]
    end
    subgraph plug ["plug-ins (chosen in the config)"]
        ALG[algorithms]
        TASK[tasks]
        DESC[descriptors]
        BE[backends]
        MODE[modes]
    end
    subgraph circuit ["circuits and bits (shared)"]
        PH["phenotype<br/>abstract circuit, .bin files, read-back"]
        MOD["models<br/>cycle simulation"]
        RT["route<br/>wires and switches"]
        CHIP["chip<br/>bit positions, IO template, interlock"]
    end
    RUN --> ALG & TASK & DESC & BE
    BE --> MODE & MOD
    MODE --> PH & RT
    RT --> CHIP
    PH --> CHIP
    MOD --> PH
```

## 2. The run loop
`bgm run` loads and checks the config (`bgm.config`), creates the run directory (`bgm.recorder`), builds the mode,
task, algorithm and backend, and hands them to the `Runner` (`bgm.scheduler`). The runner repeats one generation
until the budget is spent:

```mermaid
flowchart TD
    START([bgm run config.yaml]) --> LOAD[load + validate config,<br/>create run directory]
    LOAD --> BUILD[build mode, task, algorithm,<br/>backend, descriptors]
    BUILD --> ASK["algorithm.ask() → batch of genomes"]
    ASK --> STIM["task.stimulus('train', seed, generation)"]
    STIM --> EVAL["backend.evaluate(genomes, stimulus)"]
    EVAL --> SCORE["task.score_evaluation → fitness + metrics"]
    SCORE --> DESC["descriptors → behaviour measures<br/>(quality-diversity runs only)"]
    DESC --> TELL["algorithm.tell(genomes, fitness, measures)"]
    TELL --> LOG["record: generations.jsonl, evaluations.jsonl;<br/>checkpoint"]
    LOG --> VAL{"every validate_every<br/>generations"}
    VAL -->|yes| HO["evaluate the best genome on the<br/>HELD-OUT stimulus → validation.jsonl"]
    VAL -->|no| BUD
    HO --> BUD{"budget spent, or<br/>solved + stop_when_solved?"}
    BUD -->|no| ASK
    BUD -->|yes| END["final held-out check, best.json, summary.json;<br/>hardware: release boards + health check"]
```

Two rules shape the loop:
- **Held-out validation.** Selection uses only the training stimulus; whether a task is *solved* is decided on a
  separate held-out stimulus the algorithm never sees, so a circuit cannot pass by memorising one input sequence.
- **Reproducibility.** Every random choice comes from the run's `seed`; the checkpoint stores the complete algorithm
  state, so `bgm resume` continues a run exactly where it stopped.

## 3. From a genome to a bitstream
A mode reads a genome as the settings of a fixed layout of nodes on the chip's grid of logic tiles. For mode `twoin`
on the standard 8×8 fabric, every node has 11 genome bits: two 3-bit input choices (north, south, east, west, its own
output, or constant 0), a 4-bit truth table (any function of two inputs) and one bit that says whether the output
passes through the node's flip-flop.

```mermaid
flowchart LR
    G["genome<br/>(e.g. 64 nodes × 11 bits<br/>+ 8-bit output-pin gene)"] -->|"mode.decode"| P["Phenotype<br/>nodes, sources, truth tables,<br/>registers, output node"]
    G -->|"mode.compile(template)"| IC["chip configuration<br/>(template + LUT, flip-flop<br/>and input-multiplexer bits)"]
    T["template (built once, cached):<br/>IO template, pin routes,<br/>RAM-column crossings,<br/>local track tables"] --> IC
    IC -->|"pack.write_bin (icepack)"| BIN[".bin bitstream<br/>104,090 bytes"]
    IC -.->|"netlist"| VER["read-back check<br/>(phenotype.verify)"]
    BIN --> SAFE{"client verifier<br/>chip.interlock.verify_file:<br/>pins 26/35 never driven?"}
    SAFE -->|pass| SEND[sent to a board]
    SAFE -->|refuse| STOP[SafetyError: run stops,<br/>nothing is sent]
    P --> SIM["sim backend:<br/>models.fast / models.step"]
```

- **No synthesis, no place-and-route.** The bits are written directly, so evolution explores the real chip,
  including timing and analog effects a design tool would never produce. The fixed parts of a layout (routes to the
  pins, wires across the chip's RAM columns, each node's local wiring) are computed once from the IceStorm chip
  database (`bgm.route`, `bgm.chip`) and cached as a template; compiling a genome only changes a few hundred bits.
- **Two independent descriptions of the same circuit.** `decode` gives the abstract circuit the simulator runs;
  `compile` gives the bits the board runs. The slow tests check that both agree (read-back verification), and the
  hardware tests check that boards match the model bit for bit.
- **Safety first.** Every bitstream passes the client verifier before it leaves the PC: no design may drive FPGA
  pins 26 or 35, which the RP2350 microcontroller drives. Our two main firmwares check the same rule again on the board.

## 4. One evaluation on a board
Hardware backends talk to the boards only through **iCEFARM** (the board server, running locally on yatima:
`lab/yatima/`). A run reserves its boards in an iCEFARM **state** — named like the firmware it needs — and the worker
flashes that firmware onto each board's RP2350 microcontroller.

```mermaid
sequenceDiagram
    participant R as Runner
    participant B as backend (e.g. clocked-digital-stream)
    participant C as iCEFARM control server
    participant W as iCEFARM worker
    participant F as RP2350 firmware
    participant P as FPGA
    R->>B: evaluate(batch of genomes, stimulus)
    B->>C: reserve boards in state (first batch only)
    C->>W: flash the state's firmware onto each board
    B->>B: compile + write .bin + client verifier (all genomes)
    B->>C: extend reservation (every batch)
    loop each genome, round robin over the boards
        B->>W: header line (stimulus) + bitstream
        W->>F: over USB serial
        F->>F: firmware interlock check
        F->>P: load the bitstream
        F->>P: drive input / clock, measure output pin(s)
        F-->>W: one result line
        W-->>B: result
    end
    B-->>R: one Evaluation per genome
```

What the firmware measures depends on the state (details in [`firmware/README.md`](../../firmware/README.md)):
`clocked-digital-stream` steps the FPGA clock one cycle at a time, one input bit per cycle, and returns the sampled
output bits (digital tasks); `timed-analog-measurement` runs timed segments, optionally with a tone into pin 26, and
returns high time, edge counts and ADC voltage of pin 27 (analog and frequency tasks).

At the end of a hardware run — and immediately after any unexpected error — the runner releases the boards and runs
the board health check (`tools/hardware_checks/health_check.py`); the results go into `health.jsonl`
(docs/guide/operations.md).

## 5. Where the code lives
| Package | Responsibility | README |
|---|---|---|
| `bgm.config` | the YAML experiment file → validated `RunConfig` | [config](../../src/bgm/config/README.md) |
| `bgm.scheduler` | the run loop (`Runner`) | [scheduler](../../src/bgm/scheduler/README.md) |
| `bgm.algorithms` | genetic algorithms (DEAP) and quality diversity (pyribs), ask/tell | [algorithms](../../src/bgm/algorithms/README.md) |
| `bgm.tasks` | stimuli, scoring, held-out validation, reference circuits | [tasks](../../src/bgm/tasks/README.md) |
| `bgm.descriptors` | behaviour measures for quality diversity | [descriptors](../../src/bgm/descriptors/README.md) |
| `bgm.backends` | `sim` and the hardware backends over iCEFARM | [backends](../../src/bgm/backends/README.md) |
| `bgm.modes` | fabric layouts and genome codecs, templates | [modes](../../src/bgm/modes/README.md) |
| `bgm.phenotype` | abstract circuits, `.asc`/`.bin` files, read-back verification | [phenotype](../../src/bgm/phenotype/README.md) |
| `bgm.models` | cycle-by-cycle simulation | [models](../../src/bgm/models/README.md) |
| `bgm.route` | routing graph, pin routes, PathFinder, local tracks, tracer | [route](../../src/bgm/route/README.md) |
| `bgm.chip` | chip tables, IO template, safety interlock | [chip](../../src/bgm/chip/README.md) |
| `bgm.recorder` | run directories, checkpoints, reports | [recorder](../../src/bgm/recorder/README.md) |
| `bgm.analysis` | ablation studies of evolved circuits | [analysis](../../src/bgm/analysis/README.md) |
| `bgm.data` | fixed chip data (JSON) | [data](../../src/bgm/data/README.md) |

How bgm was verified against the hardware-proven research code it replaced: [`tests/slow/README.md`](../../tests/slow/README.md).
