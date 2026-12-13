# <Title: what was done, in words> (<date>)

<!-- For a bgm run, `bgm results runs/<run> results/<date>_<what>` writes this README for you (only the
     Conclusion is left to a person). For other studies copy this file to results/<date>_<what>/README.md and
     replace every <...>. Rule 6 in
     docs/guide/contributing.md. Readers: someone who was not there, on a phone. Name boards by letter. -->

**Question.** <What did we want to know, and why does it matter? One short paragraph.>

**Setup.** <Board(s) by letter (lab/yatima/boards.yaml), firmware / iCEFARM state, mode, task, algorithm, budget,
seed(s); the config file (`config.yaml` here) and the command that ran it; when and how long.>

## Result
![<what the figure shows, in words>](<figure>.png)

<The key numbers, in a small table if there are several. Say what is surprising.>

**Conclusion.** <What the result means — and what it does not show (one seed, one board, noise ...). What comes
next, if anything.> Full story: [journal NN — <title>](../../docs/history/NN_<NAME>.md).

## Files
| File | What |
|---|---|
| `config.yaml` | the resolved configuration of the run |
| `summary.json` | final numbers (generations, evaluations, best training and held-out fitness, solved) |
| `<...>` | <...> |
