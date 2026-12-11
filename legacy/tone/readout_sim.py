#!/usr/bin/env python3
"""
Digital vs analog readout for the tone task: what would the measured values look like? (docs/11)

For each output-waveform PROFILE (one tone period per tone, repeated through a 500 ms segment) compute:
  digital locked   : pin + trace low-pass (tau_pad), RP2350 Schmitt input (VT+ / VT-), sampled at 75 MHz
                     phase-locked to the tone (true on our board: PWM tone and PIO sampler share a crystal)
  digital dithered : same, but averaged over random sampling phases (= a sampler NOT locked to the tone)
  analog           : mean voltage / 3.3 V (an RC integrator preserves the mean), plus ADC noise
Then Thompson's fitness |mean(1 kHz) - mean(10 kHz)| (k1 = k2 = 1, 5 + 5 segments of 500 ms).
ASSUMPTIONS (rough, to be checked on hardware): tau_pad = 1.5 ns (~100 MHz), Schmitt VT+ = 1.85 V,
VT- = 1.35 V, VDD = 3.3 V, ADC noise 2 LSB rms per sample (12 bit), 125k samples per segment at 250 kS/s,
optional slow drift 1e-4 of full scale between segments ("bad analog" case).
"""
import numpy as np

DT = 0.25                       # ns
TAU_PAD, VTP, VTM, VDD = 1.5, 1.85, 1.35, 3.3
TS = 40.0 / 3.0                 # 75 MHz sample period, ns
SEG_S, NSEG = 0.5, 5
ADC_SIGMA = 2 / 4096            # per sample, fraction of full scale
ADC_N = 125_000
DRIFT = 1e-4


def lowpass(x):
    """First-order low-pass (tau_pad), periodic: run two periods, keep the second. Blockwise closed form."""
    a = np.exp(-DT / TAU_PAD)
    xx = np.concatenate([x, x])
    y = np.empty_like(xx)
    y0, L = xx[0], 1500
    for s in range(0, len(xx), L):
        blk = xx[s:s + L]
        k = np.arange(len(blk))
        w = a ** (-k)
        yy = a ** k * (y0 * a + (1 - a) * np.cumsum(blk * w))
        y[s:s + len(blk)] = yy
        y0 = yy[-1]
    return y[len(x):]


def schmitt(v, start):
    ev = np.where(v > VTP, 1, np.where(v < VTM, 0, -1))
    idx = np.where(ev >= 0, np.arange(len(v)), 0)
    np.maximum.accumulate(idx, out=idx)
    st = ev[idx]
    st[(idx == 0) & (ev[0] < 0)] = start
    return st


def readouts(v, rng, dithers=24):
    """v: output voltage over one tone period. Returns (digital_locked, digital_dithered, analog_true)."""
    y = lowpass(v)
    st = schmitt(y, 1 if v[0] > VDD / 2 else 0)
    st = schmitt(y, st[-1])                     # periodic steady state of the hysteresis
    n = len(v)
    T = n * DT
    ks = np.arange(int(round(T / TS)))
    locked = st[np.minimum((ks * TS / DT).round().astype(int), n - 1)].mean()
    dith = np.mean([st[np.minimum(((ks * TS + rng.uniform(0, TS)) / DT).astype(int), n - 1)].mean()
                    for _ in range(dithers)])
    return locked, dith, v.mean() / VDD


def square(f_hz):
    n = int(round(1e9 / f_hz / DT))
    x = np.zeros(n); x[: n // 2] = 1
    return x, n


def add_pulse(v, t0_ns, w_ns, amp):
    i0, i1 = int(t0_ns / DT), int((t0_ns + w_ns) / DT)
    v[i0:max(i1, i0 + 1)] = amp


# ------------------------------------------------------------------ profiles: f -> output voltage, one period
def p1_edge_asym(f, d_rise=8.0, d_fall=3.0):
    """Early: output copies the input with unequal rise/fall delays (duty shift = (d_rise-d_fall)*f)."""
    x, n = square(f)
    v = np.zeros(n)
    half = n // 2
    v[int(d_rise / DT): half + int(d_fall / DT)] = VDD
    return v


def p2_edge_glitch(f, w=4.0, amp=VDD):
    """Early: output low, short pulse after every input edge (10 kHz has 10x more pulses)."""
    x, n = square(f)
    v = np.zeros(n)
    add_pulse(v, 5, w, amp)
    add_pulse(v, n // 2 * DT + 5, w, amp)
    return v


def p3_fast_osc(f, osc_mhz=600.0):
    """Analog-ish: low for 1 kHz; for 10 kHz the output oscillates very fast (mean ~ VDD/2)."""
    x, n = square(f)
    if f < 5000:
        return np.zeros(n)
    t = np.arange(n) * DT
    return VDD * ((t * osc_mhz * 1e-3) % 1.0 < 0.5)


def p4_partial(f):
    """Middle: clean edges, output high for the last 68 % of each 1 kHz half-period, last 5 % at 10 kHz."""
    x, n = square(f)
    half = n // 2
    frac = 0.68 if f < 5000 else 0.05
    v = np.zeros(n)
    for h0 in (0, half):
        v[h0 + int(half * (1 - frac)): h0 + half] = VDD
    return v


def p5_glitchy_late(f, w=3.0, every_ns=500.0):
    """Late (Thompson gen ~2800): high for 1 kHz; low for 10 kHz with rapid 3 ns glitches every 500 ns."""
    x, n = square(f)
    if f < 5000:
        return np.full(n, VDD)
    v = np.zeros(n)
    for t0 in np.arange(7.0, n * DT - w, every_ns):
        add_pulse(v, t0, w, VDD)
    return v


def p6_solved(f):
    x, n = square(f)
    return np.full(n, VDD) if f < 5000 else np.zeros(n)


def fitness_table(profile, rng, **kw):
    la, da, aa = readouts(profile(1000, **kw), rng)
    lb, db, ab = readouts(profile(10000, **kw), rng)
    return (la, lb, abs(la - lb)), (da, db, abs(da - db)), (aa, ab, abs(aa - ab))


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    sig_an = ADC_SIGMA / np.sqrt(ADC_N) * np.sqrt(2 / NSEG)
    sig_drift = DRIFT * np.sqrt(2 / NSEG)
    step_1k, step_10k = TS * 1e-9 * 1000, TS * 1e-9 * 10000
    print(f"Noise/resolution floors on Thompson fitness: analog (ADC noise) {sig_an:.1e}; analog + drift "
          f"{sig_drift:.1e}; digital locked = quantisation steps of {step_1k:.1e} (1 kHz) / {step_10k:.1e} "
          f"(10 kHz) per edge, no averaging; digital dithered ~1e-6 statistical\n")
    profs = [("P1 early: edge-delay asymmetry 8/3 ns", p1_edge_asym, {}),
             ("P2 early: 4 ns glitch per input edge", p2_edge_glitch, {}),
             ("P2' early: runt glitch 1.5 V, 4 ns", p2_edge_glitch, {"amp": 1.5}),
             ("P3 fast 600 MHz oscillation @10 kHz", p3_fast_osc, {}),
             ("P3' same at 150 MHz", p3_fast_osc, {"osc_mhz": 150.0}),
             ("P4 middle: partial, clean edges", p4_partial, {}),
             ("P5 late: 3 ns glitches @10 kHz", p5_glitchy_late, {}),
             ("P6 solved, clean", p6_solved, {})]
    print(f"{'profile':40s} | {'digital locked: 1k / 10k -> fit':34s} | {'dithered fit':12s} | {'analog: 1k / 10k -> fit':30s} | fit/floor: dig, an, an+drift")
    rows = []
    for name, fn, kw in profs:
        (la, lb, lf), (da, db, df), (aa, ab, af) = fitness_table(fn, rng, **kw)
        dig_floor = step_10k
        print(f"{name:40s} | {la:9.6f} / {lb:9.6f} -> {lf:9.2e} | {df:12.2e} | {aa:9.6f} / {ab:9.6f} -> {af:8.2e} | "
              f"{lf / dig_floor:7.2f}, {af / sig_an:9.0f}, {af / sig_drift:7.1f}")
        rows.append((name, la, lb, lf, df, aa, ab, af))
    print("\nMutation sweep (P1): rise-minus-fall delay asymmetry grows 0..40 ns in 2 ns steps")
    print(" asym ns | digital locked fit | dithered fit | analog fit")
    for d in range(0, 41, 4):
        (la, lb, lf), (da, db, df), (aa, ab, af) = fitness_table(p1_edge_asym, rng, d_rise=3.0 + d, d_fall=3.0)
        print(f"  {d:5d}  | {lf:16.2e}  | {df:11.2e}  | {af:9.2e}")
    print("\nMutation sweep (P2): glitch width 0.5..12 ns")
    print(" width ns | digital locked fit | dithered fit | analog fit")
    for w in (0.5, 1, 2, 3, 4, 6, 8, 10, 12):
        (la, lb, lf), (da, db, df), (aa, ab, af) = fitness_table(p2_edge_glitch, rng, w=w)
        print(f"  {w:6.1f}  | {lf:16.2e}  | {df:11.2e}  | {af:9.2e}")


def readout_phases(v, nphase):
    """Digital readout averaged over nphase equally spaced sampling phases (2 = sysclk-grid dither,
    16 = GPOUT tone with odd half-periods of 48 MHz cycles vs the 150 MHz/2 sampler)."""
    y = lowpass(v)
    st = schmitt(y, 1 if v[0] > VDD / 2 else 0)
    st = schmitt(y, st[-1])
    n = len(v); T = n * DT
    ks = np.arange(int(round(T / TS)))
    return np.mean([st[np.minimum(((ks * TS + p * TS / nphase) / DT).astype(int), n - 1)].mean() for p in range(nphase)])


def edge_pulse(f, w):
    """Test circuit for the hardware comparison: a full-swing pulse of width w at every tone edge."""
    return p2_edge_glitch(f, w=w)


if __name__ == "__main__":
    print("\nRealistic dithering options, edge-pulse width sweep at 10 kHz (20,000 pulses/s):")
    print("measured pulse width (ns) = high fraction / (2 * f) ; true width in the first column")
    print(" true w | locked(1 phase) | sysclk dither (2) | GPOUT dither (16) | analog")
    for w in (1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 20):
        v = edge_pulse(10000, w)
        conv = lambda frac: frac / (2 * 10000) * 1e9
        print(f"  {w:5.1f} | {conv(readout_phases(v, 1)):14.2f} | {conv(readout_phases(v, 2)):16.2f} | "
              f"{conv(readout_phases(v, 16)):16.2f} | {conv(v.mean() / VDD):6.2f}")
