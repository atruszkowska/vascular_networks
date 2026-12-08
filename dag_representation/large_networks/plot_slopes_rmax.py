#!/usr/bin/env python3

import re
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# Configuration
# ============================================================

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

styles = {
    "binary_fixed_len": {
        "color": "tab:red",
        "marker": "o",
        "label": "Binary tree",
    },
    "mst_fixed": {
        "color": "tab:blue",
        "marker": "s",
        "label": "MST fixed",
    },
    "mst_narrow": {
        "color": "tab:orange",
        "marker": "^",
        "label": "MST dist",
    },
}

# Matches:
# [ 5.03088051e-04 -4.38412116e-06]
pattern = re.compile(
    r"\[\s*([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+"
    r"([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s*\]"
)

# ============================================================
# Read data
# ============================================================

all_data = {}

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
            print(f"WARNING: could not parse {fname}")
            continue

        r0 = float(match.group(1))
        slope = float(match.group(2))

        values.append([r0, slope])

        print(
            f"{realization:16s}"
            f"{r0:14.6e}"
            f"{slope:14.6e}"
        )

    values = np.array(values)

    if len(values) == 0:
        continue

    all_data[topo] = values

    mean = np.mean(values, axis=0)
    std = np.std(values, axis=0, ddof=1)

    print("\nStatistics")
    print("-" * 48)
    print(f"r0 mean    = {mean[0]:.8e}")
    print(f"r0 std     = {std[0]:.8e}")
    print(f"slope mean = {mean[1]:.8e}")
    print(f"slope std  = {std[1]:.8e}")

# ============================================================
# Plot
# ============================================================

plt.rcParams.update({
    "font.size": 16,
    "axes.labelsize": 18,
    "axes.titlesize": 18,
    "xtick.labelsize": 14,
    "ytick.labelsize": 14,
    "legend.fontsize": 16,
})

fig, ax = plt.subplots(figsize=(7, 6))

for topo, values in all_data.items():

    r0_vals = values[:, 0]
    slope_vals = -values[:, 1]

    # Individual realizations
    ax.scatter(
        r0_vals,
        slope_vals,
        s=140,                    # larger than before
        color=styles[topo]["color"],
        marker=styles[topo]["marker"],
        alpha=0.25,
    )

    # Average values
    mean_r0 = np.mean(r0_vals)
    mean_slope = np.mean(slope_vals)

    ax.scatter(
        mean_r0,
        mean_slope,
        s=180,                    # smaller than before
        color=styles[topo]["color"],
        marker=styles[topo]["marker"],
        label=styles[topo]["label"],
        zorder=10,
    )

ax.set_xscale("log")
ax.set_yscale("log")

ax.set_xlabel(r"$R_{max}$")
ax.set_ylabel(r"$-\beta$")

ax.legend(
    frameon=False,
	loc="lower right",
    scatterpoints=1,
    markerscale=1.0,
    handletextpad=0.8,
    labelspacing=0.8,
    borderpad=0.3,
)

ax.grid(True, which="both", alpha=0.3)

plt.tight_layout()

plt.savefig("r0_vs_slope.png", dpi=300)
plt.savefig("r0_vs_slope.svg")

#plt.show()
