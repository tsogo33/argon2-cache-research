"""
Combines the repeated runs of each power mode and makes the figures and
summary tables used in the paper.

Reads:   results_high-performance-*.csv, results_battery-saver-*.csv
Writes:  summary_by_size.csv, summary_regions.csv,
         fig1_cost_per_kib.png  (Fig. 1 in the paper)
         fig2_slowdown.png      (Fig. 2 in the paper)
         extra_total_time.png   (extra figure, not in the paper)
"""
import csv
import glob
import statistics as st

import matplotlib.pyplot as plt

L2_KIB, L3_KIB = 512, 16 * 1024
MODES = {"high-performance": "Best performance (Max performance)",
         "battery-saver": "Energy saver (Better battery)"}
COLORS = {"high-performance": "#1f77b4", "battery-saver": "#d62728"}

# Size regions used for the headline numbers
REGIONS = {
    "L2 (256-512 KiB)": [256, 384, 512],
    "L3 (2-8 MiB)": [2048, 4096, 8192],
    "RAM (64-256 MiB)": [65536, 131072, 262144],
}


def load(mode):
    runs = []
    for path in sorted(glob.glob(f"results_{mode}-*.csv")):
        with open(path) as f:
            runs.append({int(r["memory_kib"]): r for r in csv.DictReader(f)})
    return runs


data = {m: load(m) for m in MODES}
sizes = sorted(data["high-performance"][0].keys())

# ---- per-size summary: mean and SD of the run medians -------------------
by_size = []
for m in MODES:
    for s in sizes:
        ns = [float(run[s]["ns_per_kib_per_pass"]) for run in data[m]]
        ms = [float(run[s]["median_s"]) * 1000 for run in data[m]]
        by_size.append({"mode": m, "memory_kib": s, "runs": len(ns),
                        "ns_per_kib_mean": st.mean(ns), "ns_per_kib_sd": st.stdev(ns),
                        "time_ms_mean": st.mean(ms), "time_ms_sd": st.stdev(ms)})

with open("summary_by_size.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=by_size[0].keys())
    w.writeheader()
    w.writerows(by_size)


def series(mode, key):
    return [r[key] for r in by_size if r["mode"] == mode]


# ---- region summary -----------------------------------------------------
print("Mean ns per KiB per pass (mean of runs, +/- SD between runs)\n")
regions_out = []
region_means = {}
for m in MODES:
    for name, ss in REGIONS.items():
        # one value per run: average over the sizes in this region
        per_run = [st.mean(float(run[s]["ns_per_kib_per_pass"]) for s in ss)
                   for run in data[m]]
        region_means[(m, name)] = st.mean(per_run)
        regions_out.append({"mode": m, "region": name,
                            "mean_ns_per_kib": st.mean(per_run),
                            "sd_between_runs": st.stdev(per_run),
                            "runs": len(per_run)})
        print(f"{m:17} {name:18} {st.mean(per_run):7.1f} +/- {st.stdev(per_run):5.1f}")

print("\nIncrease relative to the L2 region:")
for m in MODES:
    base = region_means[(m, "L2 (256-512 KiB)")]
    for name in list(REGIONS)[1:]:
        print(f"  {m:17} {name:18} +{(region_means[(m, name)] / base - 1) * 100:5.1f}%")

print("\nEnergy saver time / Best performance time:")
for name in REGIONS:
    r = region_means[("battery-saver", name)] / region_means[("high-performance", name)]
    print(f"  {name:18} x{r:.2f}")

with open("summary_regions.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=regions_out[0].keys())
    w.writeheader()
    w.writerows(regions_out)


# ---- figures ------------------------------------------------------------
def cache_lines(ax):
    ax.set_xscale("log", base=2)
    ax.axvline(L2_KIB, color="gray", linestyle="--", linewidth=1)
    ax.axvline(L3_KIB, color="gray", linestyle=":", linewidth=1)
    ax.text(L2_KIB, 0.98, " L2 512 KiB", transform=ax.get_xaxis_transform(),
            va="top", fontsize=9)
    ax.text(L3_KIB, 0.98, " L3 16 MiB", transform=ax.get_xaxis_transform(),
            va="top", fontsize=9)
    ax.set_xlabel("Argon2id memory cost m (KiB, log scale)")
    ax.grid(True, which="both", alpha=0.3)


fig, ax = plt.subplots(figsize=(8, 5))
for m, label in MODES.items():
    ax.errorbar(sizes, series(m, "ns_per_kib_mean"), yerr=series(m, "ns_per_kib_sd"),
                marker="o", capsize=3, label=label, color=COLORS[m])
cache_lines(ax)
ax.set_ylabel("Time per KiB per pass (ns)")
ax.set_ylim(bottom=0)
ax.set_title("Cost per KiB of memory (mean of 3 runs, error bar = SD)")
ax.legend(loc="lower right")
plt.tight_layout()
plt.savefig("fig1_cost_per_kib.png", dpi=200)

fig, ax = plt.subplots(figsize=(8, 5))
for m, label in MODES.items():
    ax.plot(sizes, series(m, "time_ms_mean"), marker="o", label=label, color=COLORS[m])
cache_lines(ax)
ax.set_yscale("log")
ax.set_ylabel("Median time per hash (ms, log scale)")
ax.set_title("Total hashing time (t = 3, p = 1), not used in the paper")
ax.legend(loc="lower right")
plt.tight_layout()
plt.savefig("extra_total_time.png", dpi=200)

fig, ax = plt.subplots(figsize=(8, 5))
ratio = [b / h for b, h in zip(series("battery-saver", "ns_per_kib_mean"),
                                series("high-performance", "ns_per_kib_mean"))]
ax.plot(sizes, ratio, marker="o", color="black")
cache_lines(ax)
ax.axhline(1, color="gray", linewidth=1)
ax.set_ylabel("Energy saver time / Best performance time")
ax.set_ylim(0, max(ratio) * 1.15)  # leave room above the data for the cache labels
ax.set_title("How much slower Energy saver is, by memory size")
plt.tight_layout()
plt.savefig("fig2_slowdown.png", dpi=200)

print("\nSaved summary_by_size.csv, summary_regions.csv, "
      "fig1_cost_per_kib.png, fig2_slowdown.png, extra_total_time.png")
