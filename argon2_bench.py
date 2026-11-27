"""
Argon2 memory-cost vs CPU-cache benchmark.

Usage (one run per command; number the runs):
    python argon2_bench.py --label high-performance-1
    python argon2_bench.py --label battery-saver-1

Each run writes results_<label>.csv (summary per memory size) and
raw/raw_<label>.csv (every single timing). Run analyze.py afterwards; it reads
results_high-performance-*.csv and results_battery-saver-*.csv.

Note on the CSV column "energy_saver_on": it is Windows' battery-saver flag
(SystemStatusFlag from GetSystemPowerStatus). It does not detect Energy saver
while the laptop is plugged in. Use "effective_power_mode" instead.
"""
import argparse
import csv
import datetime
import importlib.metadata
import os
import platform
import statistics
import subprocess
import time

from argon2.low_level import Type, hash_secret_raw

# Ryzen 7 5800H cache sizes (per AMD spec sheet)
L1D_KIB = 32          # per core
L2_KIB = 512          # per core
L3_KIB = 16 * 1024    # shared by all 8 cores

# Memory costs to test, in KiB. Doubling steps, plus extra points
# right around the L2 (512 KiB) and L3 (16 MiB) limits.
MEMORY_KIB = [
    16, 32, 64, 128, 256, 384, 512, 768, 1024, 2048, 4096,
    8192, 12288, 16384, 24576, 32768, 65536, 131072, 262144,
]

TIME_COST = 3      # passes over the memory
PARALLELISM = 1    # one lane = one core, so only one L2 cache is involved
HASH_LEN = 32
PASSWORD = b"correct horse battery staple"
SALT = b"fixed-salt-16byt"  # fixed so every run does identical work


def repeats_for(m_kib):
    """More repeats for fast (small) sizes, fewer for slow (big) ones."""
    if m_kib <= 4096:
        return 30
    if m_kib <= 32768:
        return 15
    return 7


def one_hash(m_kib):
    start = time.perf_counter()
    hash_secret_raw(
        secret=PASSWORD,
        salt=SALT,
        time_cost=TIME_COST,
        memory_cost=m_kib,
        parallelism=PARALLELISM,
        hash_len=HASH_LEN,
        type=Type.ID,
    )
    return time.perf_counter() - start


def power_info():
    """Record what Windows says about power, so each CSV documents itself."""
    info = {"power_scheme": "unknown", "on_ac_power": "unknown"}
    try:
        out = subprocess.run(["powercfg", "/getactivescheme"],
                             capture_output=True, text=True).stdout
        if "(" in out:
            info["power_scheme"] = out.split("(")[-1].split(")")[0]
    except OSError:
        pass
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Battery).BatteryStatus"],
            capture_output=True, text=True).stdout.strip()
        # BatteryStatus 1 = discharging (on battery), 2 = on AC
        info["on_ac_power"] = {"1": "no", "2": "yes"}.get(out, out or "unknown")
    except OSError:
        pass
    info.update(power_mode_and_saver())
    return info


OVERLAYS = {
    "961cc777-2547-4f9d-8174-7d86181b8a7a": "Best power efficiency",
    "00000000-0000-0000-0000-000000000000": "Balanced",
    "ded574b5-45a0-4f42-8737-46345c09c238": "Best performance",
}


def power_mode_and_saver():
    """Reads the Windows 11 'Power mode' slider and whether Energy saver is on."""
    out = {"power_mode": "unknown", "energy_saver_on": "unknown",
           "battery_percent": "unknown"}
    try:
        import ctypes

        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte),
                        ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte),
                        ("SystemStatusFlag", ctypes.c_ubyte),
                        ("BatteryLifeTime", ctypes.c_ulong),
                        ("BatteryFullLifeTime", ctypes.c_ulong)]

        s = SYSTEM_POWER_STATUS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
            out["energy_saver_on"] = "yes" if s.SystemStatusFlag == 1 else "no"
            out["battery_percent"] = s.BatteryLifePercent
            on_ac = s.ACLineStatus == 1
        else:
            on_ac = False
    except (OSError, AttributeError):
        on_ac = False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes")
        name = "ActiveOverlayAcPowerScheme" if on_ac else "ActiveOverlayDcPowerScheme"
        guid = winreg.QueryValueEx(key, name)[0].lower()
        out["power_mode"] = OVERLAYS.get(guid, guid)
    except OSError:
        pass
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"SYSTEM\CurrentControlSet\Control\Power")
        out["energy_saver_state_reg"] = winreg.QueryValueEx(key, "EnergySaverState")[0]
    except OSError:
        out["energy_saver_state_reg"] = "unknown"
    out["effective_power_mode"] = effective_power_mode()
    return out


# Numbering from the Windows SDK header powersetting.h. Value 0 is also named
# EffectivePowerModeEnergySaverHighSavings and value 1 is also named
# EffectivePowerModeEnergySaverStandard.
EFFECTIVE_MODES = {0: "Battery saver", 1: "Better battery", 2: "Balanced",
                   3: "High performance", 4: "Max performance", 5: "Game mode",
                   6: "Mixed reality"}


def effective_power_mode():
    """The mode Windows is really applying after combining the power mode
    slider and Energy saver (Windows API PowerRegisterForEffectivePowerModeNotifications)."""
    try:
        import ctypes
        result = {}
        CB = ctypes.WINFUNCTYPE(None, ctypes.c_int, ctypes.c_void_p)
        cb = CB(lambda mode, ctx: result.setdefault("mode", mode))
        handle = ctypes.c_void_p()
        ctypes.windll.powrprof.PowerRegisterForEffectivePowerModeNotifications(
            2, cb, None, ctypes.byref(handle))
        for _ in range(50):
            if "mode" in result:
                break
            time.sleep(0.02)
        ctypes.windll.powrprof.PowerUnregisterFromEffectivePowerModeNotifications(handle)
        m = result.get("mode")
        return EFFECTIVE_MODES.get(m, "unknown")
    except (OSError, AttributeError):
        return "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True,
                    help="name for this run, e.g. high-performance or battery-saver")
    args = ap.parse_args()

    power = power_info()
    print(f"CPU: {platform.processor()}")
    print(f"Label: {args.label} | Windows scheme: {power['power_scheme']} "
          f"| On AC power: {power['on_ac_power']}")
    print(f"Power mode: {power['power_mode']} | Energy saver on: "
          f"{power['energy_saver_on']} | Battery: {power['battery_percent']}%")
    print(f"Effective mode Windows applies: {power['effective_power_mode']} "
          f"| EnergySaverState (registry): {power['energy_saver_state_reg']}")
    print(f"Argon2id, t={TIME_COST}, p={PARALLELISM}\n")

    # Warm-up: lets the CPU leave idle clocks before we start timing.
    for _ in range(20):
        one_hash(1024)

    started = datetime.datetime.now().isoformat(timespec="seconds")
    try:
        lib_version = importlib.metadata.version("argon2-cffi")
    except importlib.metadata.PackageNotFoundError:
        lib_version = "unknown"
    env = {
        "started_at": started,
        "python": platform.python_version(),
        "argon2_cffi": lib_version,
        "windows": platform.version(),
    }

    rows = []
    raw_rows = []
    header = f"{'memory':>10} {'median ms':>10} {'stdev ms':>9} {'ns/KiB/pass':>12}  cache level"
    print(header)
    print("-" * len(header))
    for m in MEMORY_KIB:
        one_hash(m)  # untimed run so the memory is already allocated once
        times = [one_hash(m) for _ in range(repeats_for(m))]
        for i, t in enumerate(times, 1):
            raw_rows.append({"label": args.label, "memory_kib": m,
                             "repeat": i, "seconds": t})
        med = statistics.median(times)
        sd = statistics.stdev(times)
        ns_per_kib = med * 1e9 / (m * TIME_COST)
        level = ("fits in L2" if m <= L2_KIB
                 else "fits in L3" if m <= L3_KIB
                 else "spills to RAM")
        rows.append({
            "label": args.label,
            "memory_kib": m,
            "repeats": len(times),
            "median_s": med,
            "stdev_s": sd,
            "min_s": min(times),
            "max_s": max(times),
            "ns_per_kib_per_pass": ns_per_kib,
            "cache_level": level,
            **power,
            **env,
        })
        print(f"{m:>7} KiB {med*1000:>10.3f} {sd*1000:>9.3f} {ns_per_kib:>12.1f}  {level}")

    out = f"results_{args.label}.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    os.makedirs("raw", exist_ok=True)
    raw_out = os.path.join("raw", f"raw_{args.label}.csv")
    with open(raw_out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=raw_rows[0].keys())
        w.writeheader()
        w.writerows(raw_rows)
    print(f"\nSaved summary: {os.path.abspath(out)}")
    print(f"Saved every single timing: {os.path.abspath(raw_out)}")


if __name__ == "__main__":
    main()
