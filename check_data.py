"""
Simple integrity check for the reproducibility package. Run from the repository folder:

    python check_data.py

It checks that
  1. every results_*.csv has all 19 memory sizes and the expected number of repeats,
  2. every median / standard deviation / min / max / ns-per-KiB value in results_*.csv
     can be recomputed exactly from the single timings in raw/,
  3. the run metadata (power mode, effective power mode, AC power, versions) is the same
     on every row of a run,
  4. summary_by_size.csv matches a fresh recomputation from the results files.
It prints the conditions of every run and ends with ALL CHECKS PASSED or a list of problems.
"""
import csv
import glob
import os
import statistics as st

SIZES = [16, 32, 64, 128, 256, 384, 512, 768, 1024, 2048, 4096,
         8192, 12288, 16384, 24576, 32768, 65536, 131072, 262144]
TIME_COST = 3
problems = []


def repeats_for(m):
    return 30 if m <= 4096 else 15 if m <= 32768 else 7


def close(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(b))


runs = sorted(glob.glob("results_*.csv")) + sorted(glob.glob(os.path.join("excluded", "results_*.csv")))
for path in runs:
    label = os.path.basename(path)[len("results_"):-len(".csv")]
    raw_path = os.path.join(os.path.dirname(path), "raw", f"raw_{label}.csv")
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    with open(raw_path, newline="") as f:
        raw = list(csv.DictReader(f))

    if [int(r["memory_kib"]) for r in rows] != SIZES:
        problems.append(f"{label}: memory sizes differ from the expected 19 sizes")
    meta_keys = [k for k in ("on_ac_power", "power_mode", "effective_power_mode",
                             "battery_percent", "started_at", "python", "argon2_cffi") if k in rows[0]]
    for k in meta_keys:
        if len({r[k] for r in rows}) != 1:
            problems.append(f"{label}: column {k} changes within the run")
    print(f"{label:20} " + ", ".join(f"{k}={rows[0][k]}" for k in meta_keys))

    for r in rows:
        m = int(r["memory_kib"])
        t = [float(x["seconds"]) for x in raw if int(x["memory_kib"]) == m]
        if len(t) != repeats_for(m) or int(r["repeats"]) != len(t):
            problems.append(f"{label} {m} KiB: {len(t)} raw timings, expected {repeats_for(m)}")
            continue
        expected = {"median_s": st.median(t), "stdev_s": st.stdev(t), "min_s": min(t),
                    "max_s": max(t), "ns_per_kib_per_pass": st.median(t) * 1e9 / (m * TIME_COST)}
        for k, v in expected.items():
            if not close(float(r[k]), v):
                problems.append(f"{label} {m} KiB: {k} = {r[k]} but raw data gives {v}")

with open("summary_by_size.csv", newline="") as f:
    summary = list(csv.DictReader(f))
for s in summary:
    mode, m = s["mode"], int(s["memory_kib"])
    vals = []
    for p in sorted(glob.glob(f"results_{mode}-*.csv")):
        with open(p, newline="") as f:
            vals += [float(r["ns_per_kib_per_pass"]) for r in csv.DictReader(f) if int(r["memory_kib"]) == m]
    if not (close(st.mean(vals), float(s["ns_per_kib_mean"])) and close(st.stdev(vals), float(s["ns_per_kib_sd"]))):
        problems.append(f"summary_by_size.csv: {mode} {m} KiB does not match the results files")

print()
if problems:
    print("PROBLEMS FOUND:")
    for p in problems:
        print("  -", p)
else:
    print(f"ALL CHECKS PASSED ({len(runs)} runs, {len(summary)} summary rows)")
