# bgm/models — simulating a circuit cycle by cycle

**What it does.** Software models of a phenotype, used by the `sim` backend and as the reference that hardware
results are compared with. Each clock cycle the model applies the input, lets the combinational logic **settle**,
applies the clock **edge** to the registers, settles again and then samples the output — the same order as the
clocked-digital-stream firmware on the board. Loop-free circuits settle in one pass in topological order;
circuits with combinational feedback loops are iterated (and flagged if they never settle — real hardware would
oscillate there).

**Why it matters.** Fast, exact simulation makes algorithm development and large comparisons possible without boards,
and gives a precise prediction to test the hardware against: on the clocked-digital-stream backend, real boards match
these models bit for bit for converged circuits.

**How it connects.** `backends/sim.py` calls them; `descriptors` such as `node_activity` use the per-node traces of
`step.py`; tests compare `fast.py` against `step.py`.

| File | What it does |
|---|---|
| `step.py` | the reference cycle model (`simulate`): settle → edge → settle, topological order or iterative settling, per-node traces, convergence flag |
| `fast.py` | the fast model: compiles a phenotype's output cone (only the nodes that can affect the output) into straight-line Python code, about 14 ms for a 2,048-cycle evaluation on the 8×8 fabric |
| `__init__.py` | package description |
