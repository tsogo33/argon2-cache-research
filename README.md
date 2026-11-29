# Argon2 memory cost vs CPU cache on a Ryzen 7 5800H, under two Windows power modes

Reproducibility package for the paper *"Does Argon2 Slow Down When Its Memory
No Longer Fits in the CPU Cache? A Measurement on a Ryzen 7 5800H Laptop under
Two Windows Power Modes"*, by Tsogtpurev Ganbaatar.
Architecture of Computers, Vistula University, 2026/27. The paper itself is
submitted through the course platform and is not part of this repository.

## Research questions

1. Does Argon2id time per KiB per pass rise when the memory cost exceeds the
   L2 (512 KiB per core) and L3 (16 MiB) cache of the Ryzen 7 5800H?
2. Does Windows 11 Energy saver change the hashing time and the size of
   this cache effect?

## Hardware and software

| Item | Value |
|---|---|
| Laptop | Dell G15 5515, BIOS 1.32.0 |
| CPU | AMD Ryzen 7 5800H (Zen 3, 8 cores, 3.2 / 4.4 GHz, L2 4 MB total = 512 KiB per core, L3 16 MB) |
| RAM | 16 GB DDR4-3200 (2 × 8 GB) |
| OS | Windows 11 Pro, build 26300 |
| Python | 3.12.10 |
| Libraries | see `requirements.txt` (argon2-cffi 25.1.0, matplotlib 3.11.2) |
| Power | charger connected for all reported runs (battery charging, 28–34%) |

## Files

| File | What it is |
|---|---|
| `argon2_bench.py` | Benchmark. Argon2id, t=3, p=1, 19 memory sizes from 16 KiB to 256 MiB. Records the power source, power mode and the effective power mode Windows applies. |
| `analyze.py` | Combines the 3 runs per mode and writes the summary tables and figures. |
| `check_data.py` | Simple check: recomputes every value in the result and summary files from the raw timings and prints the conditions of each run. |
| `SOURCES.md` | Evidence trail: for every reference, the source type and the exact claim it supports. |
| `results_high-performance-{2,3,4}.csv` | Summary per size for the Best performance runs. |
| `results_battery-saver-{1,2,3}.csv` | Summary per size for the Energy saver runs. |
| `raw/raw_*.csv` | Every single timing measurement (seconds). |
| `summary_by_size.csv`, `summary_regions.csv` | Combined results used in the paper. |
| `fig1_cost_per_kib.png` | Fig. 1 in the paper. |
| `fig2_slowdown.png` | Fig. 2 in the paper. |
| `extra_total_time.png` | Extra figure (total time per hash), not in the paper. |
| `excluded/results_high-performance-1.csv`, `excluded/raw/` | Best performance run 1, excluded because its real power mode could not be confirmed. It was made before the effective-mode check was added to the script (paper, Section 3.4). Kept for transparency. |
| `excluded/trial_run_2026-11-23_balanced.txt` | Printed output of a trial run of an early script version (Balanced mode), used only to test the script. |

### Columns in `results_*.csv`

- `median_s`, `stdev_s`, `min_s`, `max_s`: statistics of the timed repeats, in seconds.
- `ns_per_kib_per_pass` = median_s × 10⁹ / (memory_kib × 3).
- `effective_power_mode`: the mode Windows really applied, read with
  `PowerRegisterForEffectivePowerModeNotifications`. "Max performance" means
  Best performance without Energy saver. "Better battery" is value 1
  (`EffectivePowerModeBetterBattery` = `EffectivePowerModeEnergySaverStandard`),
  which means Energy saver was on.
- `energy_saver_on`: Windows' battery-saver flag (`SystemStatusFlag`). **It does
  not detect Energy saver while the laptop is plugged in**, so it shows "no" in
  every run. Use `effective_power_mode` instead.
- `power_mode`: position of the Windows power mode slider (Best performance in all runs).
- `started_at`, `battery_percent`, `on_ac_power`, `python`, `argon2_cffi`, `windows`: run conditions.

## How to reproduce

Input data: none is needed. The benchmark hashes a fixed dummy password and salt
defined at the top of `argon2_bench.py` (no real passwords or personal data).

To check the published data without running anything new:

```
python check_data.py
python analyze.py
```

To repeat the experiment:

```
pip install -r requirements.txt
python argon2_bench.py --label high-performance-1
python argon2_bench.py --label battery-saver-1
...
python analyze.py
```

Before each run: plug in the charger and set Settings → System → Power &
battery. Power mode = Best performance for both conditions; turn Energy saver
on only for the battery-saver runs. Check the line "Effective mode Windows
applies" printed by the script: it should say "Max performance" or
"Better battery" (Energy saver). `analyze.py` reads every
`results_high-performance-*.csv` and `results_battery-saver-*.csv` in the folder.

Run order used on 25 November 2026 (11:55–12:02): Best performance 1
(excluded), Energy saver 1, Energy saver 2, Best performance 2,
Best performance 3, Energy saver 3, Best performance 4. One run took about
13 s (Best performance) or 22 s (Energy saver).

## Main results (mean of 3 runs, ns per KiB per pass, ± SD between runs)

| Region | Best performance | Energy saver |
|---|---|---|
| L2 (256–512 KiB) | 481 ± 15 | 1054 ± 118 |
| L3 (2–8 MiB) | 594 ± 18 (+23%) | 1077 ± 41 (+2%) |
| RAM (64–256 MiB) | 731 ± 19 (+52%) | 1226 ± 26 (+16%) |

## Limitations

- One laptop, one CPU model, p = 1 only.
- 3 runs per condition.
- CPU frequency and temperature were not recorded.
- Background programs were not specially controlled (the Claude desktop app
  was open), and the benchmark was not pinned to one CPU core.
- Python call overhead adds a fixed cost per hash. It mostly affects the
  smallest sizes.
- One run excluded (see `excluded/`).
