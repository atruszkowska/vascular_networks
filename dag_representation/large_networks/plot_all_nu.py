import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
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
    "binary_fixed_len": {"x": (50, 2e4), "y": (0.075, 0.1)},
    "mst_fixed":        {"x": (50, 2e4), "y": (0.104, 0.116)},
    "mst_narrow":       {"x": (50, 2e4), "y": (0, 22.5)},
}

root_dir = os.getcwd()

# ---- helpers ----
def load_flowrates(path):
    try:
        arr = np.loadtxt(path)
    except Exception:
        return None
    if arr.size == 0:
        return None
    return np.atleast_1d(arr).astype(float)

def compute_nu(values):
    if values is None or values.size == 0:
        return None
    mean = values.mean()
    if mean == 0:
        return None
    std = values.std()
    return std / mean

def count_reactors(path):
    file_path = os.path.join(path, "outlet_vertex_id.txt")
    if not os.path.exists(file_path):
        return None
    with open(file_path) as f:
        line = f.readline().strip()
        if not line:
            return None
        return len(line.split())

# ---- MAIN ----
for inner in inner_dirs:

    plt.figure(figsize=(8, 6))

    curves = []  # store for averaging

    for outer in outer_dirs:
        base_path = os.path.join(root_dir, outer, inner)

        reactors = []
        nus = []

        if not os.path.exists(base_path):
            continue

        for entry in sorted(os.listdir(base_path)):
            if not entry.startswith("dir_"):
                continue

            top_path = os.path.join(base_path, entry)

            file_flow = os.path.join(top_path, "results_flowrates.txt")
            file_outlet = os.path.join(top_path, "outlet_vertex_id.txt")

            if not os.path.exists(file_flow) or not os.path.exists(file_outlet):
                continue

            values = load_flowrates(file_flow)
            nu = compute_nu(values)
            n_reactors = count_reactors(top_path)

            if nu is not None and n_reactors is not None:
                reactors.append(n_reactors)
                nus.append(nu)

        if not nus:
            continue

        # sort curve
        reactors, nus = zip(*sorted(zip(reactors, nus)))
        reactors = np.array(reactors)
        nus = np.array(nus)

        curves.append((reactors, nus))

        # ---- pale curve ----
        plt.plot(
            reactors,
            nus,
            marker='o',
            linewidth=1.5,
            color='lightsteelblue',
            alpha=0.8
        )

    # ---- AVERAGE CURVE ----
    if curves:
        # collect all unique reactor counts
        all_r = sorted(set(np.concatenate([c[0] for c in curves])))

        avg_nu = []

        for r in all_r:
            vals = []
            for reactors, nus in curves:
                idx = np.where(reactors == r)[0]
                if len(idx) > 0:
                    vals.append(nus[idx[0]])
            if vals:
                avg_nu.append(np.mean(vals))
            else:
                avg_nu.append(np.nan)

        avg_nu = np.array(avg_nu)

        # ---- dark curve ----
        plt.plot(
            all_r,
            avg_nu,
            marker='o',
            linewidth=3,
            color='navy',
            label='Average'
        )

    # ---- styling (same as yours) ----
    plt.grid(True, which="both", linestyle='--', alpha=0.6)
    plt.xscale('log')

    plt.xlabel('Number of endpoints', fontsize=18)
    plt.ylabel(r'$\nu$', fontsize=18)

    plt.xticks(fontsize=18)
    plt.yticks(fontsize=18)

    #plt.title(inner, fontsize=16)
    #plt.legend()

    plt.tight_layout()

    plt.xlim(*limits[inner]["x"])
    plt.ylim(*limits[inner]["y"])

    outname = f"nu_vs_reactors_{inner}_overlay.png"
   
    plt.savefig(
        f"nu_vs_reactors_{inner}_overlay.svg",
        format='svg',
        bbox_inches='tight'
    )

    print(f"Saved {outname}")

    plt.show()
