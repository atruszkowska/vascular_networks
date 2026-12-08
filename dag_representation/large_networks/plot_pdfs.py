import os
import re
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
from scipy.stats import gaussian_kde

# ---- SVG editable text ----
mpl.rcParams['svg.fonttype'] = 'none'
mpl.rcParams['font.family'] = 'DejaVu Sans'

# ---- CONFIG ----
outer_dirs = [
    "new_optimization",
    "realization_2",
    "realization_3",
    "realization_4",
    "realization_5",
]

inner_dirs = [
    "binary_fixed_len",
    "mst_fixed",
    "mst_narrow",
]

limits = {
    "binary_fixed_len": {"x": (0.7, 1.3), "y": (0, 5)},
    "mst_fixed":        {"x": (0.7, 1.3), "y": (0, 4)},
    "mst_narrow":       {"x": (0, 30), "y": (0, 2)},
}

root_dir = os.getcwd()

# ---- HELPERS ----
def load_flowrates(path):
    try:
        arr = np.loadtxt(path)
    except Exception:
        return None
    if arr.size == 0:
        return None
    return np.atleast_1d(arr).astype(float)

def extract_dir_number(name):
    m = re.search(r"dir_(\d+)", name)
    return int(m.group(1)) if m else None

# ---- MAIN ----
for outer in outer_dirs:
    for inner in inner_dirs:

        base_path = os.path.join(root_dir, outer, inner)
        if not os.path.exists(base_path):
            continue

        entries = []
        for entry in os.listdir(base_path):
            if entry.startswith("dir_"):
                num = extract_dir_number(entry)
                if num is not None:
                    entries.append((num, entry))

        if not entries:
            continue

        entries.sort(key=lambda x: x[0])
        dir_numbers = [e[0] for e in entries]
        min_d, max_d = min(dir_numbers), max(dir_numbers)

        plt.figure(figsize=(8, 6))

        cmap = plt.cm.Reds

        for dnum, entry in entries:
            path = os.path.join(base_path, entry)
            file_flow = os.path.join(path, "results_flowrates.txt")

            if not os.path.exists(file_flow):
                continue

            values = load_flowrates(file_flow)
            if values is None:
                continue

            # ---- NORMALIZATION ----
            mean_q = values.mean()
            if mean_q == 0:
                continue
            values_norm = values / mean_q

            # ---- KDE ----
            try:
                kde = gaussian_kde(values_norm)
            except Exception:
                continue

            x = np.linspace(values_norm.min(), values_norm.max(), 300)

            # ---- COLOR ----
            t = (dnum - min_d) / (max_d - min_d) if max_d > min_d else 0.5
            color = cmap(0.3 + 0.6 * t)

            plt.plot(
                x,
                kde(x),
                color=color,
                linewidth=1.5,
                alpha=0.95
            )

        # ---- styling ----
        plt.grid(True, linestyle='--', alpha=0.6)

        plt.xlabel(r'$Q_i / \overline{Q}$', fontsize=18)
        plt.ylabel('Probability Density', fontsize=18)

        plt.xticks(fontsize=18)
        plt.yticks(fontsize=18)

        plt.tight_layout()

        plt.xlim(*limits[inner]["x"])
        plt.ylim(*limits[inner]["y"])

        outname = f"pdf_normalized_flow_{outer}_{inner}.svg"
        plt.savefig(outname, format='svg', bbox_inches='tight')
        print(f"Saved {outname}")
        
        #plt.show()

