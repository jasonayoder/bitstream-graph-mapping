#!/usr/bin/env python3
"""Hardware check of the pulsecount task path (timed-analog-measurement backend and firmware): known frequencies,
window lengths, dead circuits, repeatability. No AI agent; every number is printed and saved.
  python tools/hardware_checks/pulsecount_check.py <serial> --out runs/pulsecount_check [--genomes run1,run2]
A  known square waves (clocked synchronous counters, f = 48 MHz / div / 2^(k+1)) through the REAL task path
   (stimulus header, segments, window_freqs): relative error and window spread per frequency.
B  one frequency with window lengths 5 ms ... 1 s: the measured frequency must not depend on the window.
C  constants (dead windows) and the fitness of known-frequency circuits against several targets.
D  evolved genomes (best.json of run dirs): 5 repeats each (frequency, spread, temperature).
"""
import argparse
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "studies"))


def health(serial):
    hc = os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh")
    r = subprocess.run([hc, serial], capture_output=True, text=True)
    return "1/1 evaluations passed" in r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serial")
    ap.add_argument("--out", required=True)
    ap.add_argument("--genomes", default="")
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    from proxy_study import calib_genome

    from bgm.backends import get_backend
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome
    from bgm.tasks import get_task

    guard = os.path.join(ROOT, "tools", "host", "hw_guard.sh")
    assert subprocess.run([guard], capture_output=True).returncode == 0, "hw_guard"
    assert health(a.serial), "health before"
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    rows = {"A": [], "B": [], "C": [], "D": []}
    be = get_backend(
        "timed-analog-measurement", mode=m, serials=[a.serial], clocked=True, health_check=False, workers=1
    )
    try:
        # ---- A known frequencies
        print("A known frequencies (clocked counters)", flush=True)
        print(f"{'f_expected':>12} {'f_mean':>14} {'rel_err':>9} {'spread':>9}")
        for div, k in [(1, 0), (1, 2), (1, 4), (2, 3), (4, 4), (10, 3), (20, 4), (50, 4), (100, 4), (300, 4), (1000, 4)]:
            fexp = 48e6 / div / 2 ** (k + 1)
            task = get_task("pulsecount", target_hz=fexp, windows=5, window_us=200_000 if fexp >= 500 else 1_000_000)
            stim = task.stimulus("train", 1)
            stim.div = div
            g = calib_genome(m, k)
            for _ in range(a.reps):
                (e,) = be.evaluate([g], stim)
                s = task.score_evaluation(stim, e)
                rows["A"].append({"div": div, "k": k, "f_expected": fexp, **s.metrics, "fitness": s.fitness})
            r = rows["A"][-1]
            print(f"{fexp:12.1f} {r['f_mean_hz']:14.2f} {r['f_mean_hz'] / fexp - 1:+9.2e} {r['spread']:9.2e}", flush=True)
        # ---- B window length
        print("B window length (6 MHz counter, div 1)", flush=True)
        g = calib_genome(m, 2)
        for w in (5_000, 20_000, 100_000, 500_000, 1_000_000):
            task = get_task("pulsecount", target_hz=6e6, windows=4, window_us=w)
            stim = task.stimulus("train", 1)
            (e,) = be.evaluate([g], stim)
            s = task.score_evaluation(stim, e)
            rows["B"].append({"window_us": w, **s.metrics})
            print(f"  window {w / 1000:7.0f} ms: f_mean {s.metrics['f_mean_hz']:.1f} Hz (rel {s.metrics['f_mean_hz'] / 6e6 - 1:+.1e}), spread {s.metrics['spread']:.1e}", flush=True)
        # ---- C constants and fitness vs target
        print("C constants / fitness", flush=True)
        task = get_task("pulsecount", target_hz=1e6)
        stim = task.stimulus("train", 1)
        for name, gg in (("const0", m.constant_genome(0)), ("const1", m.constant_genome(1))):
            (e,) = be.evaluate([gg], stim)
            s = task.score_evaluation(stim, e)
            rows["C"].append({"design": name, "fitness": s.fitness, **s.metrics})
            print(f"  {name}: fitness {s.fitness:.2e}, dead windows {s.metrics['n_dead']}/{task.windows}", flush=True)
        g = calib_genome(m, 0)  # 24 MHz, then div via the stimulus: 1 MHz target circuits
        for div, target in ((48, 1e6), (48, 1.03e6), (48, 0.5e6), (24, 1e6)):
            t2 = get_task("pulsecount", target_hz=target)
            st = t2.stimulus("train", 1)
            st.div = div
            (e,) = be.evaluate([g], st)
            s = t2.score_evaluation(st, e)
            rows["C"].append({"design": f"k0 div{div}", "target": target, "fitness": s.fitness, **s.metrics})
            print(f"  24 MHz/{div}/2 = {24e6 / div / 1e6:.2f}x... target {target / 1e6:.2f} MHz: f {s.metrics['f_mean_hz'] / 1e6:.4f} MHz fitness {s.fitness:.4f} rel_err {s.metrics['rel_err_worst']:.4f}", flush=True)
    finally:
        be.close()
    # ---- D evolved genomes (clockless, the circuits' own layout)
    if a.genomes:
        print("D evolved circuits (clockless)", flush=True)
        be = get_backend(
            "timed-analog-measurement", mode=m, serials=[a.serial], clocked=False, health_check=False, workers=1
        )
        try:
            for run in a.genomes.split(","):
                g = hex_genome(json.load(open(os.path.join(run, "best.json")))["genome"])
                task = get_task("pulsecount", target_hz=1e6, windows=5)
                stim = task.stimulus("train", 1)
                for i in range(5):
                    (e,) = be.evaluate([g], stim)
                    s = task.score_evaluation(stim, e)
                    rows["D"].append({"run": run, "rep": i, **s.metrics, "windows_hz": [x["edges"] * 1e6 / x["dur_us"] for x in e.info["segments"][1:]]})
                    print(f"  {os.path.basename(run)[-30:]} rep {i}: f_mean {s.metrics['f_mean_hz'] / 1e6:.3f} MHz, min {s.metrics['f_min_hz'] / 1e6:.3f} max {s.metrics['f_max_hz'] / 1e6:.3f}", flush=True)
        finally:
            be.close()
    json.dump(rows, open(os.path.join(a.out, "check.json"), "w"), indent=1)
    print("health after:", health(a.serial))


if __name__ == "__main__":
    main()
