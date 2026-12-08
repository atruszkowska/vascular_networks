import os, sys
import numpy as np
import matplotlib.pyplot as plt
from math import isclose

root_dir = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, '../../../../scripts/')
import utils as ut
from colors import *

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

reactors = []
nus = []

for entry in sorted(os.listdir(root_dir)):
    if not entry.startswith("dir_"):
        continue
    top_path = os.path.join(root_dir, entry)
    if not os.path.isdir(top_path):
        continue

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
    print("No valid results found in top-level dirs.")
    raise SystemExit(1)

reactors, nus = zip(*sorted(zip(reactors, nus)))
print(min(nus))
print(sum(nus)/len(nus))
print(max(nus))
print(nus)

# --- Plot ---
plt.figure(figsize=(8, 6))
plt.plot(reactors, nus, marker='o', linewidth=2.5, color='navy')
plt.grid(True, which="both", linestyle='--', alpha=0.6)

# For log scale
plt.xscale('log')

plt.xlabel('Number of endpoints', fontsize=18)
plt.ylabel(r'$\nu$', fontsize=18)
#plt.title('Flowrate Variation vs. Number of Reactors', fontsize=18)

plt.xticks(fontsize=18)
plt.yticks(fontsize=18)

plt.tight_layout()

outname = os.path.join(root_dir, "nu_vs_reactors_logx.png")
plt.savefig(outname, dpi=300)
print(f"Saved plot to {outname}")
#plt.show()

