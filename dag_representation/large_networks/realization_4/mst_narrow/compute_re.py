import os, sys
import numpy as np
import matplotlib.pyplot as plt

from math import isclose

sys.path.insert(0, '../../../../scripts/')
import utils as ut
from colors import *

root_dir = os.path.dirname(os.path.abspath(__file__))

# Input
rho = 1e3
mu = 1e-3

def load_flowrates(path):
    try:
        arr = np.loadtxt(path)
    except Exception:
        return None
    if arr.size == 0:
        return None
    return np.atleast_1d(arr).astype(float)

def load_radiuses(path, Nr):
    arr = np.loadtxt(path)
    return arr[-Nr:, 1] 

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
all_res = []

for entry in sorted(os.listdir(root_dir)):

    if not entry.startswith("dir_"):
        continue
    top_path = os.path.join(root_dir, entry)
    if not os.path.isdir(top_path):
        continue

    file_flow = os.path.join(top_path, "results_flowrates.txt")
    file_outlet = os.path.join(top_path, "outlet_vertex_id.txt")
    file_dimensions = os.path.join(top_path, "pipe_dimensions.txt")

    if not os.path.exists(file_flow) or not os.path.exists(file_outlet):
        print(entry + ' missing files')    
        continue

    # Get the flow rates
    values = load_flowrates(file_flow)
    if values is None:
        continue
    # Get reactor radii
    n_reactors = count_reactors(top_path)
    radiuses = load_radiuses(file_dimensions, n_reactors)

    # Compute Re for this case/level
    this_re = rho*values*2/(mu*np.pi*radiuses) 
    reactors.append(n_reactors)
    all_res.append(np.mean(this_re))

if not all_res:
    print("No valid results found in top-level directories")
    raise SystemExit(1)

reactors, all_res = zip(*sorted(zip(reactors, all_res)))

print(list(zip(reactors, all_res)))
    
# --- Plot ---
plt.figure(figsize=(8, 6))
plt.plot(reactors, all_res, marker='o', linewidth=2.5, color='navy')
plt.grid(True, which="both", linestyle='--', alpha=0.6)

plt.xscale('log')

plt.xlabel('Number of reactors', fontsize=18)
plt.ylabel(r'$\nu$', fontsize=18)
#plt.title('Flowrate Variation vs. Number of Reactors', fontsize=18)

plt.xticks(fontsize=18)
plt.yticks(fontsize=18)

plt.tight_layout()

#outname = os.path.join(root_dir, "res_vs_reactors_logx.png")
#plt.savefig(outname, dpi=300)
#print(f"Saved plot to {outname}")
#plt.show()

