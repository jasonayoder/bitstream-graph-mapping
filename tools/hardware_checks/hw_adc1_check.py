#!/usr/bin/env python3
"""ADC1 readout check for an analog-wired board (J3-9 ICE_27 -> J3-19 ADC1/GPIO41): pin 27 high, low and copying the
tone, through the `timed-analog-measurement` state; prints the per-segment ADC1 mean (adc1_01mv) and digital duty.
    python tools/hardware_checks/hw_adc1_check.py <serial>"""

import sys


def main():
    from bgm.backends import get_backend
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    serial = sys.argv[1]
    m = get_mode("thompson")
    t = get_task("tone-analog", blocks=1)
    stim = t.stimulus("train", 1, 0)
    designs = [("pin 27 HIGH (F = 0, inverting output)", m.constant_genome(0)),
               ("pin 27 LOW  (F = 1, inverting output)", m.constant_genome(1)),
               ("pin 27 = tone (wire)", m.wire_genome())]
    be = get_backend("timed-analog-measurement", mode=m, serials=[serial], clocked=True, health_check=False, workers=1)
    try:
        evs = be.evaluate([g for _, g in designs], stim)
    finally:
        be.close()
    for (name, _), e in zip(designs, evs):
        segs = e.info["segments"]
        duty = sum(s["high_us"] for s in segs) / sum(s["dur_us"] for s in segs)
        adc1 = [s.get("adc1_01mv") for s in segs]
        print(f"{name:40s} duty {duty:6.3f}  ADC1 per segment (mV): {[round(a / 10) if a is not None else None for a in adc1]}"
              f"  tones {''.join(s['tone'] for s in segs)}")
    print("segment keys:", sorted(evs[0].info["segments"][0]))


if __name__ == "__main__":
    main()
