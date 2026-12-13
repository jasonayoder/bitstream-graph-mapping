# Task suite on hardware: delay line d = 8 (2026-12-04)

One setting of the [digital task suite on hardware](../README.md) (question, setup and conclusion there): board E,
microbial GA population 128, 2.5 hours. Result: 32 generations, 1,910 evaluations, best
training fitness 0.546, **held-out 0.488** (not solved); health check
passed.

![Best and median training fitness and held-out fitness per generation](fitness.png)

| File | What |
|---|---|
| `config.yaml` | the resolved configuration (backend written with its former name `stream`) |
| `summary.json` | final numbers, best genome, health result |
| `best.json` | the best genome with its training and held-out scores |
| `fitness.png` | the figure above |
