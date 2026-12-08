import os, sys
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict
import math

sys.path.insert(0, '../../../../scripts/')
import utils as ut
from colors import *

root_dir = os.path.dirname(os.path.abspath(__file__))

def load_flowrates(path):
    """Load single-column numeric file. Returns 1D numpy array or None."""
    try:
        arr = np.loadtxt(path)
    except Exception:
        return None
    # handle single-value files: np.loadtxt returns scalar in that case
    if np.isscalar(arr):
        arr = np.array([arr], dtype=float)
    arr = np.atleast_1d(arr).astype(float)
    if arr.size == 0:
        return None
    return arr

def compute_nu(values):
    """Return std(values)/mean(values) or None if invalid (mean==0 or empty)."""
    if values is None or values.size == 0:
        return None
    mean = values.mean()
    if mean == 0 or np.isnan(mean):
        return None
    std = values.std()  # population std (ddof=0)
    return std / mean

# collect list of nu values for each (malf, orig)
nu_values = defaultdict(list)

# For testing
directories = {}

# Walk top-level dir_* directories
for top_entry in sorted(os.listdir(root_dir)):
    top_path = os.path.join(root_dir, top_entry)
    if not (os.path.isdir(top_path) and top_entry.startswith("dir_")):
        continue

    # Inside each top-level dir, look for subdirectories named dir_a_b
    for sub_entry in sorted(os.listdir(top_path)):
        sub_path = os.path.join(top_path, sub_entry)
        if not (os.path.isdir(sub_path) and sub_entry.startswith("dir_")):
            continue

        parts = sub_entry.split("_")
        if len(parts) != 3:
            continue
        try:
            malf = int(parts[1])
            orig = int(parts[2])

            # For testing
            if str(malf) not in directories:
                directories[str(malf)] = [str(orig)]
            else:
                directories[str(malf)].append(str(orig))

        except ValueError:
            continue

        file_path = os.path.join(sub_path, "damaged_results_flowrates.txt")
        if not os.path.exists(file_path):
            ut.msg('Warning: missing data in ' + file_path, MAGENTA)                                       
            continue

        vals = load_flowrates(file_path)
        nu = compute_nu(vals)
        if nu is not None and not math.isnan(nu):
            nu_values[(malf, orig)].append(nu)
        else:
            ut.msg('Warning: nu not numeric in ' + file_path, MAGENTA)

# Compute average nu per pair
if not nu_values:
    print("No valid results_flowrates.txt files found under subdirectories.")
    raise SystemExit(1)

avg_nu = {k: np.mean(v) for k, v in nu_values.items() if v}

# Sorted unique axes
malfunctions = sorted({m for m, _ in avg_nu})
functionalities = sorted({f for _, f in avg_nu})

# Build grid with NaN for missing entries
grid = np.full((len(malfunctions), len(functionalities)), np.nan, dtype=float)
m_idx = {m: i for i, m in enumerate(malfunctions)}
f_idx = {f: j for j, f in enumerate(functionalities)}

for (m, f), val in avg_nu.items():
    grid[m_idx[m], f_idx[f]] = val

# --- User Configuration ---
contour_level = 0.2  # User-specified contour value
# --------------------------

# ... (after building the grid) ...

# Plot
plt.rcParams.update({'font.size': 18}) 
fig, ax = plt.subplots(figsize=(9, 7))

# Mask NaNs
masked = np.ma.masked_invalid(grid)
vmin, vmax = np.nanmin(grid), np.nanmax(grid)

# Ensure the colormap limits correspond exactly to the data range
im = ax.imshow(masked, origin='lower', cmap='coolwarm',
               interpolation='nearest', aspect='auto', vmin=vmin, vmax=vmax)

# Create colorbar
cbar = fig.colorbar(im, ax=ax)
cbar.set_label(r'$\eta$', fontsize=18)

# Calculate ticks: include default linear ticks plus the actual min/max
default_ticks = cbar.get_ticks().tolist()
# Filter out ticks that fall outside the [vmin, vmax] range if any, then add min/max
actual_ticks = [t for t in default_ticks if vmin < t < vmax]
actual_ticks = sorted(list(set([vmin] + actual_ticks + [vmax])))

cbar.set_ticks(actual_ticks)
cbar.set_ticklabels([f"{t:.3f}" for t in actual_ticks])

# User-defined contour levels
contour_levels = [0.083, 0.087, 0.094]

# Keep only levels inside data range
valid_levels = [c for c in contour_levels if vmin <= c <= vmax]

if valid_levels:
    cs = ax.contour(masked,
                    levels=valid_levels,
                    colors='black',
                    linewidths=2)

    ax.clabel(cs,
              inline=True,
              fontsize=14,
              fmt=lambda x: f'{x:.2f}')


# Formatting
ax.set_xlabel('% original functionality', fontsize=18)
ax.set_ylabel('% malfunctioning', fontsize=18)
ax.set_xticks(np.arange(len(functionalities)))
ax.set_yticks(np.arange(len(malfunctions)))
ax.set_xticklabels(functionalities)
ax.set_yticklabels(malfunctions)
ax.tick_params(axis='both', which='major', labelsize=18)

plt.tight_layout()
outname = os.path.join(root_dir, "heatmap_damage.svg")
plt.savefig(outname, dpi=300)
