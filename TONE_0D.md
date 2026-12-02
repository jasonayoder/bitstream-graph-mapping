# Stage 0d: tone input path (offline)

Pin 26 input settings learned from arachne-pnr: IOB_0 PINTYPE_0 @(18, 31), IoCtrl IE_1 @(18, 31), IoCtrl REN_1 @(18, 31)

| design | nodes | input route | output route sw | contention | stray | S3 firmware | S4 client | pin sim vs model | result |
|---|---|---|---|---|---|---|---|---|---|
| tone_pass | 1 | in_0, 2 sw | 2 | 0 | 0 | ok | ok | match (lag 0) | PASS |
| tone_inv | 1 | in_0, 2 sw | 2 | 0 | 0 | ok | ok | match (lag 0) | PASS |
| tone_reg | 2 | in_0, 2 sw | 2 | 0 | 0 | ok | ok | match (lag 0) | PASS |
| tone_const1 | 1 | - | 2 | 0 | 0 | ok | ok | match (lag 0) | PASS |
| tone_const0 | 1 | - | 2 | 0 | 0 | ok | ok | match (lag 0) | PASS |

All pass offline: True (5/5)
