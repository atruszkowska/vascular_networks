#!/usr/bin/env python3

import re
import numpy as np
from pathlib import Path

# Top-level realization directories
realizations = [
    "new_optimization",
    "realization_2",
    "realization_3",
    "realization_4",
    "realization_5",
]

# Network categories
topologies = [
    "binary_fixed_len",
    "mst_fixed",
    "mst_narrow",
]

# Matches the first bracketed pair of numbers, e.g.
# [ 5.03088051e-04 -4.38412116e-06]
pattern = re.compile(
    r"\[\s*([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+"
    r"([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s*\]"
)

for topo in topologies:

    values = []

    print("\n" + "=" * 70)
    print(f"{topo}")
    print("=" * 70)

    print(f"{'realization':16s} {'r0':>14s} {'slope':>14s}")
    print("-" * 48)

    for realization in realizations:

        fname = (
            Path(realization)
            / topo
            / "dir_7"
            / "optimized_pipe_radii.txt"
        )

        if not fname.exists():
            print(f"WARNING: missing {fname}")
            continue

        with open(fname, "r") as f:
            text = f.read()

        match = pattern.search(text)
        if not match:
            print(f"WARNING: could not parse x from {fname}")
            continue

        r0 = float(match.group(1))
        slope = float(match.group(2))

        values.append([r0, slope])

        print(f"{realization:16s} {r0:14.6e} {slope:14.6e}")

    if len(values) == 0:
        print("\nNo valid data found.")
        continue

    values = np.array(values)

    mean = np.mean(values, axis=0)
    std = np.std(values, axis=0, ddof=1) if len(values) > 1 else np.zeros(2)

    print("\nStatistics")
    print("-" * 48)
    print(f"r0 mean    = {mean[0]:.8e}")
    print(f"r0 std     = {std[0]:.8e}")
    print(f"slope mean = {mean[1]:.8e}")
    print(f"slope std  = {std[1]:.8e}")
