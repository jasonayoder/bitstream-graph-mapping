# Pulse-ring trials: summary

2,880 sweep trials. Fates: none 180, died 840, saturated 1,860, running 0.

## Lap time and pulse widths

| Ring | Stages | Placement | Lap time | Per stage |
|---|---|---|---|---|
| n3c | 3 | compact | 5.44 ns | 1.81 ns |
| n5c | 5 | compact | 8.85 ns | 1.77 ns |
| n9c | 9 | compact | 15.19 ns | 1.69 ns |
| n17c | 17 | compact | 29.75 ns | 1.75 ns |
| n33c | 33 | compact | 56.39 ns | 1.71 ns |
| n9s | 9 | spread | 42.60 ns | 4.73 ns |

Delay chain: 1.79 ns per stage; constant of the calibration loop 5.78 ns.

| Width step (stages) | 1 | 2 | 3 | 4 | 6 | 9 | 14 | 20 |
|---|---|---|---|---|---|---|---|---|
| Half period measured (ns) | 7.1 | 8.9 | 12.3 | 13.8 | 15.9 | 21.2 | 31.2 | 41.7 |
| Pulse width estimate (ns) | 1.3 | 3.1 | 6.5 | 8.0 | 10.1 | 15.4 | 25.4 | 35.9 |

## Fate and laps per condition (30 trials each)

D = died, S = saturated (grew until the ring was full), N = nothing circulated; the number is the lap count (a range if the trials differ); * = more than one fate among the 30 trials.

| Ring | Pulse | 1 st (1.3 ns) | 2 st (3.1 ns) | 3 st (6.5 ns) | 4 st (8.0 ns) | 6 st (10.1 ns) | 9 st (15.4 ns) | 14 st (25.4 ns) | 20 st (35.9 ns) |
|---|---|---|---|---|---|---|---|---|---|
| n3c | high | D1 | D3 | S1 | S1 | S1 | S1 | S1 | S1 |
| n3c | low | S2–3 | S1 | S0 | S0 | S0 | S0 | S0 | S0 |
| n5c | high | D1 | D2 | D3 | D4–5 | S1 | S1 | S1 | S1 |
| n5c | low | S4 | S3 | S1 | S0 | S0 | S0 | S0 | S0 |
| n9c | high | N0 | D1 | D2 | D2 | D3–4 | S1 | S1 | S1 |
| n9c | low | S4 | S3 | S3 | S2 | S1 | S0 | S0 | S0 |
| n17c | high | N0 | D1 | D1 | D1 | D2 | D3 | D5 | S1 |
| n17c | low | S5 | S5 | S4 | S4 | S3 | S2 | S0 | S0 |
| n33c | high | N0 | N0 | N0 | D1 | D1 | D2 | D3 | D4 |
| n33c | low | S5 | S5 | S5 | S4 | S4 | S3–4 | S3 | S1 |
| n9s | high | S23–25 | S23–24 | S21–23 | S21–22 | S19–20 | S15–16 | S10 | S3 |
| n9s | low | N0 | D1–2 | D3 | D3–4 | D6–7 | D9–10 | D15–17 | D22–23 |

Conditions in which all 30 trials gave the same lap count and fate: 80 of 96.

## Width change per lap (from the slope of laps against width)

| Ring | Pulse | Direction | Per lap | Per stage | Share of the stage delay |
|---|---|---|---|---|---|
| n3c | high | shrinks | 0.87 ns | 0.29 ns | 16 % |
| n3c | low | grows | 1.14 ns | 0.38 ns | 21 % |
| n5c | high | shrinks | 1.99 ns | 0.40 ns | 22 % |
| n5c | low | grows | 1.71 ns | 0.34 ns | 19 % |
| n9c | high | shrinks | 2.60 ns | 0.29 ns | 17 % |
| n9c | low | grows | 3.35 ns | 0.37 ns | 22 % |
| n17c | high | shrinks | 5.09 ns | 0.30 ns | 17 % |
| n17c | low | grows | 4.39 ns | 0.26 ns | 15 % |
| n33c | high | shrinks | 8.96 ns | 0.27 ns | 16 % |
| n33c | low | grows | 9.01 ns | 0.27 ns | 16 % |
| n9s | high | grows | 1.56 ns | 0.17 ns | 4 % |
| n9s | low | shrinks | 1.50 ns | 0.17 ns | 4 % |
