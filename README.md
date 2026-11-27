# Argon2 memory cost vs CPU cache on a Ryzen 7 5800H, under two Windows power modes

Reproducibility package for the paper *"Does Argon2 Slow Down When Its Memory
No Longer Fits in the CPU Cache? A Measurement on a Ryzen 7 5800H Laptop under
Two Windows Power Modes"*, by Tsogtpurev Ganbaatar.
Architecture of Computers, Vistula University, 2026/27.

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
| Power | charger connected for all reported runs |

## Files

| File | What it is |
|---|---|
| `argon2_bench.py` | Benchmark. Argon2id, t=3, p=1, 19 memory sizes from 16 KiB to 256 MiB. Records the power source, power mode and the effective power mode Windows applies. |
| `analyze.py` | Combines the 3 runs per mode, writes the summary tables and figures. |
| `results_high-performance-{2,3,4}.csv` | Summary per size for the Best performance runs. |
| `results_battery-saver-{1,2,3}.csv` | Summary per size for the Energy saver runs. |
| `raw/raw_*.csv` | Every single timing measurement. |
| `summary_by_size.csv`, `summary_regions.csv` | Combined results used in the paper. |
| `fig1_cost_per_kib.png`, `fig2_total_time.png`, `fig3_slowdown.png` | Figures. |
| `excluded/` | Best performance run 1, excluded because its real power mode could not be confirmed (see the paper, Section 3.4). Kept for transparency. |
| `paper/` | Paper source (HTML) and the submitted PDF. |

## How to reproduce

```
pip install -r requirements.txt
python argon2_bench.py --label high-performance-1
python argon2_bench.py --label battery-saver-1
...
python analyze.py
```

Before each run: plug in the charger, close other programs, and set
Settings → System → Power & battery. Power mode = Best performance for both
conditions; turn Energy saver on only for the battery-saver runs. Check the
line "Effective mode Windows applies" printed by the script: it should say
"Max performance" or "Better battery" (Energy saver).
Run order used: BP, ES, ES, BP, BP, ES.

## Main results (mean of 3 runs, ns per KiB per pass)

| Region | Best performance | Energy saver |
|---|---|---|
| L2 (256–512 KiB) | 481 ± 15 | 1054 ± 118 |
| L3 (2–8 MiB) | 594 ± 18 (+23%) | 1077 ± 41 (+2%) |
| RAM (64–256 MiB) | 731 ± 19 (+52%) | 1226 ± 26 (+16%) |

## Limitations

- One laptop, one CPU model, p = 1 only.
- 3 runs per condition.
- CPU frequency and temperature were not recorded.
- Windows background activity and Python call overhead add noise. The overhead
  mostly affects the smallest sizes.
- One run excluded (see `excluded/`).
