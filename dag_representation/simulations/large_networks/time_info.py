#!/usr/bin/env python3

from pathlib import Path
import numpy as np

# ============================================================
# User settings
# ============================================================

file1 = "pipe_dimensions.txt"
file2 = "results_flowrates.txt"

realizations = [
    "new_optimization",
    "realization_2",
    "realization_3",
    "realization_4",
    "realization_5",
]

topologies = [
    "binary_fixed_len",
    "mst_fixed",
    "mst_narrow",
]

dirs = [f"dir_{i}" for i in range(7, 16)]

# ============================================================
# Collect data
# ============================================================

results = {}

for topo in topologies:

    print("\n" + "=" * 80)
    print(topo)
    print("=" * 80)

    results[topo] = {}

    for d in dirs:

        values = []

        print(f"\n{d}")
        print("-" * 60)

        for realization in realizations:

            p1 = Path(realization) / topo / d / file1
            p2 = Path(realization) / topo / d / file2

            if not p1.exists():
                print(f"{realization:18s} : missing {file1}")
                continue

            if not p2.exists():
                print(f"{realization:18s} : missing {file2}")
                continue

            t1 = p1.stat().st_mtime
            t2 = p2.stat().st_mtime

            dt = t2 - t1

            values.append(dt)

            print(f"{realization:18s} : {dt:12.2f} s")

        results[topo][d] = values

# ============================================================
# Summary statistics
# ============================================================

print("\n\n")
print("=" * 80)
print("SUMMARY")
print("=" * 80)

for topo in topologies:

    print("\n" + topo)
    print("-" * 60)

    for d in dirs:

        values = np.array(results[topo][d])

        if len(values) == 0:
            print(f"{d:8s} : no data")
            continue

        mean = np.mean(values)
        std = np.std(values, ddof=1) if len(values) > 1 else 0.0

        print(
            f"{d:8s} : "
            f"mean = {mean:10.2f} s, "
            f"std = {std:10.2f} s"
        )
