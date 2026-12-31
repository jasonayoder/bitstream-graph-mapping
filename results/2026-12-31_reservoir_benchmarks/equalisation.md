# Channel equalisation, variant q2: symbol error rates

Symbols −3, −1, 1, 3 through the distorting channel of `channel.py`; recover the symbol 2 steps back. Fitted on 60 % of the stretches, tested on the rest (33,000 symbols per noise level; an error rate below about 1 in 10,000 cannot be told from zero).

| Equaliser | 16 dB | 20 dB | 24 dB | 28 dB | 32 dB |
|---|---|---|---|---|---|
| no equaliser (the channel output of that step) | 0.1377 | 0.1082 | 0.0942 | 0.0892 | 0.0873 |
| linear equaliser, real input (8 taps) | 0.0202 | 0.0055 | 0.0028 | 0.0022 | 0.0018 |
| linear equaliser, input quantised to 4 bits | 0.0319 | 0.0095 | 0.0037 | 0.0020 | 0.0018 |
| the input bits only (no combinations) | 0.0312 | 0.0091 | 0.0035 | 0.0018 | 0.0016 |
| software bound (any function of each sample) | 0.0283 | 0.0062 | 0.0014 | 0.0001 | 0.0000 |
| RESERVOIR, present state | 0.0287 | 0.0065 | 0.0014 | 0.0001 | 0.0000 |
