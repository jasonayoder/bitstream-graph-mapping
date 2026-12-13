# Agent prompt: analyse a results folder and propose next steps

**What this is.** A prompt you can give an AI agent (for example Claude Code in this repository) after
`bgm results` has written a results folder. The script fills in everything that follows from the data; this prompt
asks an agent for the part that needs judgement: a first draft of the **Conclusion** and ideas for **follow-on
experiments**. The agent's draft is a suggestion — a person decides what goes into the README and what is run next.
One shared template for all results (replace the `<…>` parts).

**How to use.** Copy the block below into the agent, with the folder name filled in.

---

```text
Analyse the results folder results/<folder>/ of the bgm repository and help me write its conclusion.

Read first:
- results/<folder>/README.md (written by `bgm results`: question, setup, numbers, figures, files),
- the data in that folder (summary.json, generations.jsonl, validation.jsonl, health.jsonl, elites.json if present,
  config.yaml and config.original.yaml),
- STATUS.md and the journal entries in docs/history/ about this line of work (docs/reference/glossary.md lists them
  with short titles), and results/README.md for related earlier results.

Then:
1. Restate the question of the run in one or two sentences, and say whether the data answers it.
2. Draft the Conclusion paragraph for the README (3-6 sentences): what the result means; what it does NOT show
   (one seed, one board, noisy measurements, a short budget, model vs hardware ...); how it compares with earlier
   related results. Every number you state must come from the files above — quote where it comes from.
3. Check the README's facts against the data and list anything that looks wrong or surprising.
4. Propose 2-4 follow-on experiments or next steps. For each: the question it answers, why it is the logical next
   step, the config change (as a YAML snippet or --set overrides), the expected cost (evaluations, hours, boards),
   and what result would change our plans.

Rules:
- Do not edit any file and do not start any run yet: show me the draft and the proposals, and wait.
- When I approve a run: first paraphrase its goal back to me in one or two sentences; after I confirm, put that
  paraphrase into the config's `notes:` field (it becomes the Question of the next results folder).
- Anything that uses boards (hardware runs, firmware or worker-image changes) needs my explicit go-ahead and follows
  docs/guide/operations.md (boards only via iCEFARM, health check after every hardware step, every bitstream through
  the safety checks).
- Never record or interpret the RP2350 die temperature (contaminated by FPGA activity).
- Name boards by letter (lab/yatima/boards.yaml) and use names, not bare codes, for safety rules, test stages,
  decisions and journal entries (docs/reference/glossary.md).
```
