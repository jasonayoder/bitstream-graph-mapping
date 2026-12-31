# Channel equalisation, variant q1: symbol error rates

Symbols −3, −1, 1, 3 through the distorting channel of `channel.py`; recover the symbol 2 steps back. Fitted on 60 % of the stretches, tested on the rest (33,000 symbols per noise level; an error rate below about 1 in 10,000 cannot be told from zero).

| Equaliser | 16 dB | 24 dB | 32 dB |
|---|---|---|---|
| no equaliser (the channel output of that step) | 0.1335 | 0.0942 | 0.0876 |
| linear equaliser, real input (8 taps) | 0.0202 | 0.0031 | 0.0023 |
| linear equaliser, input quantised to 4 bits | 0.0299 | 0.0045 | 0.0021 |
| the input bits only (no combinations) | 0.0300 | 0.0046 | 0.0020 |
| software bound (any function of each sample) | 0.0277 | 0.0014 | 0.0001 |
| RESERVOIR, present state | 0.0353 | 0.0068 | 0.0039 |
