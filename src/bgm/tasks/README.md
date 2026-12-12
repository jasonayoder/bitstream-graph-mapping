# bgm/tasks — what a circuit must do, and how well it did it

**What it does.** A task supplies the **stimulus** (what the circuit's input sees; for analog and frequency tasks, the
measurement plan the board firmware runs) and **scores** what the circuit produced. Every task has two stimuli: a
**training** one used for selection, and a **held-out** one the algorithm never sees, used to decide whether the task
is really solved (so a circuit cannot pass by memorising one input sequence).

| Task | Kind | The circuit must … |
|---|---|---|
| `delay-line` | digital | output its input delayed by `d` clock cycles |
| `seq-detect` | digital | output 1 right after a given input sequence (e.g. `1101`) |
| `pulse-counter` | digital | count the 1s on its input and output bit `k` of that count (a binary counter) |
| `debounce` | digital | follow the input only once it has been stable for `m` cycles (a glitch filter) |
| `tone-discrim` | digital | output 1 only while the input is a square wave of the target period (a clocked version of Thompson's task) |
| `tone-analog` | analog | Thompson's 1996 tone discriminator: output high for one tone, low for the other, measured in real time |
| `pulsecount` | frequency, no input | oscillate at a target frequency |
| `oscillation` | frequency, no input | oscillate at any steady frequency (for quality diversity over frequencies) |
| `varmax` | analog, no input | make the output voltage vary as much as possible |

**Why it matters.** The task is the definition of success; keeping it separate from modes and backends means the same
task runs in simulation and on boards, on any fabric layout, with any algorithm.

**How it connects.** `scheduler.Runner` calls `task.stimulus(split, seed, generation)`, passes it to the backend, then
`task.score_evaluation(stimulus, evaluation)` → a `Score` (fitness + metrics) and `task.solved(score)` on held-out
results. Parameters: [`configs/README.md#task`](../../../configs/README.md#task).

| File | What it does |
|---|---|
| `base.py` | the `Task` interface, `Episode` (input stream, target, which cycles are scored), `Score`, the registry, shared scoring helpers (balanced accuracy) |
| `digital.py` | the digital task suite (delay line, sequence detection, pulse counter, debounce, tone discrimination) and its random input streams |
| `tone_analog.py` | the analog tone task: tone sequences, Thompson's fitness and a noise-aware variant |
| `pulsecount.py` | the frequency tasks `pulsecount` and `oscillation`: measurement windows, frequency from edge counts, fitness |
| `varmax.py` | variance maximisation: the ADC measurement plan and its fitness |
| `references.py` | hand-built reference circuits (genomes known to solve a task in a mode) — controls that show a setup *can* represent a solution |
| `__init__.py` | exports `get_task`, `TASKS` |
