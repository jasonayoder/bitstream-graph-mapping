# Task suite on hardware: pulse counter k = 2 (pin scoring) (2026-12-04)

One setting of the [digital task suite on hardware](../README.md) (question, setup and conclusion there): board F,
microbial GA population 128, 2.5 hours. Result: 41 generations, 2,429 evaluations, best
training fitness 0.546, **held-out 0.492** (not solved); health check
passed.

![Best and median training fitness and held-out fitness per generation](fitness.png)

| File | What |
|---|---|
| `config.yaml` | the resolved configuration (backend written with its former name `stream`) |
| `summary.json` | final numbers, best genome, health result |
| `best.json` | the best genome with its training and held-out scores |
| `fitness.png` | the figure above |
