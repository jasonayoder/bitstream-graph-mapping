# src/bgm — the bgm package: evolving circuits directly in an FPGA's bitstream

**What it is.** `bgm` ("bitstream graph mapping") is the Python package behind every experiment in this repository.
A search algorithm proposes **genomes** (bit strings); a **mode** turns each genome into a circuit on the iCE40 FPGA —
written straight into the configuration bits (the bitstream), with no synthesis or place-and-route tools; a
**backend** runs the circuit (in a software model, or on a real board through iCEFARM); a **task** scores what the
circuit did; the scores go back to the algorithm. The **runner** repeats this until the budget is spent and records
everything in a run directory. You start it with `bgm run <config.yaml>` (configs are explained in
[`configs/README.md`](../../configs/README.md)).

**Why it is built this way.** Each of the five roles (mode, task, algorithm, backend, descriptors) is a plug-in with a
name, chosen in the config file, so an experiment is a combination of parts rather than a new script. The layers below
the modes (chip tables, routing, bitstream writing, safety checks) are shared by every mode and were verified bit for
bit against the hardware-proven research code they replaced.

## How the parts fit together
```mermaid
flowchart TB
    CFG["config/<br/>YAML experiment file"] --> RUN["scheduler/<br/>Runner: the run loop"]
    RUN -- "ask: new genomes" --> ALG["algorithms/<br/>GA family, quality diversity"]
    ALG -- genomes --> RUN
    RUN -- "stimulus (train / held-out)" --> TASK["tasks/<br/>what the circuit must do"]
    RUN -- "genomes + stimulus" --> BE["backends/<br/>sim or hardware"]
    BE -- "decode / compile" --> MODE["modes/<br/>genome → circuit layout"]
    MODE --> PH["phenotype/<br/>circuit description,<br/>bitstream files, read-back"]
    MODE --> RT["route/<br/>wires between tiles and pins"]
    RT --> CHIP["chip/<br/>iCE40 tables, IO template,<br/>safety interlock"]
    PH --> CHIP
    BE -- "sim: circuit model" --> MOD["models/<br/>cycle-by-cycle simulation"]
    BE -- "outputs" --> TASK
    TASK -- "fitness" --> RUN
    RUN -- "behaviour" --> DESC["descriptors/<br/>QD behaviour measures"]
    RUN -- "tell: fitness (+ measures)" --> ALG
    RUN --> REC["recorder/<br/>run directory, checkpoints, reports"]
    CHIP -.-> DATA["data/<br/>fixed chip data (JSON)"]
```
A more detailed walk-through with flowcharts — genome to bitstream, one evaluation through iCEFARM to a board and
back, the run loop — is the [architecture overview](../../docs/reference/architecture.md).

## The subpackages
| Folder | Role | Start reading at |
|---|---|---|
| [`config/`](config/README.md) | the experiment file: YAML → validated settings | `schema.py` (`RunConfig`, `load_config`) |
| [`scheduler/`](scheduler/README.md) | the run loop that ties everything together | `runner.py` (`Runner`) |
| [`algorithms/`](algorithms/README.md) | search algorithms (ask/tell): genetic algorithms and quality diversity | `base.py` (`Algorithm`) |
| [`tasks/`](tasks/README.md) | what a circuit must do: stimuli, targets, scoring, "solved" | `base.py` (`Task`) |
| [`descriptors/`](descriptors/README.md) | behaviour measures for quality-diversity archives | `registry.py` |
| [`backends/`](backends/README.md) | where genomes are evaluated: the model or real boards via iCEFARM | `base.py` (`Evaluation`), `sim.py`, `icefarm.py` |
| [`modes/`](modes/README.md) | how a genome becomes a circuit on the chip (the fabric layouts) | `base.py` (`Mode`), `twoin.py` |
| [`phenotype/`](phenotype/README.md) | the circuit a genome describes; writing and reading bitstream files; read-back verification | `model.py` (`Phenotype`) |
| [`models/`](models/README.md) | software simulation of a phenotype, clock cycle by clock cycle | `step.py` |
| [`route/`](route/README.md) | routing: which switches connect a logic cell to its neighbours and to the pins | `nets.py`, `pins.py` |
| [`chip/`](chip/README.md) | what we know about the iCE40UP5K: bit positions, the IO template, the pin safety interlock | `tables.py`, `interlock.py` |
| [`recorder/`](recorder/README.md) | run directories, checkpoints, summaries | `run.py` (`Recorder`) |
| [`analysis/`](analysis/README.md) | studies of evolved circuits after a run (ablation: knock out parts, measure the effect) | `ablation.py` |
| [`data/`](data/README.md) | fixed chip data shipped with the package (JSON) | — |

| File | What it does |
|---|---|
| `__init__.py` | package version and short description |
| `cli.py` | the `bgm` command: `run`, `resume`, `validate`, `list`, `info`, `report` |
| `py.typed` | marks the package as typed (for type checkers) |

**Suggested reading order for newcomers:** `config/schema.py` → `scheduler/runner.py` → one task
(`tasks/digital.py`, `DelayLine`) → one algorithm (`algorithms/ga.py`, `MicrobialGA`) → `backends/sim.py` →
`modes/twoin.py` → `phenotype/model.py` → `models/step.py`. The chip and routing layers can be treated as a black box
("turn this circuit into bits") until you need them.
