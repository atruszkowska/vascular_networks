import os, sys
import numpy as np
import matplotlib.pyplot as plt

# --- Configuration ---
use_log_x = False  # Set to True to enable logarithmic x-axis (Q/<Q>)
# ---------------------

root_dir = os.path.dirname(os.path.abspath(__file__))

def load_flowrates(path):
    try:
        arr = np.loadtxt(path)
        if arr.size == 0: return None
        return np.atleast_1d(arr).astype(float)
    except:
        return None

plt.rcParams.update({'font.size': 18})
plt.figure(figsize=(9, 7))

# Identify dir_# directories and sort them numerically
subdirs = sorted([d for d in os.listdir(root_dir) 
                 if d.startswith("dir_") and os.path.isdir(os.path.join(root_dir, d))],
                 key=lambda x: int(x.split('_')[1]) if x.split('_')[1].isdigit() else x)

colors = plt.cm.viridis(np.linspace(0, 1, len(subdirs)))

for i, entry in enumerate(subdirs):
    top_path = os.path.join(root_dir, entry)
    file_flow = os.path.join(top_path, "results_flowrates.txt")
    
    if not os.path.exists(file_flow):
        print(f"Warning: Missing results in {entry}")
        continue

    vals = load_flowrates(file_flow)

    # 2. Threshold check
    threshold = 1e-10 
    if vals is not None and not np.all(vals > threshold):
        print(f"Note: {entry} has stagnant flows below {threshold}")

    # Check for valid data (need at least 2 points for a distribution)
    if vals is not None and vals.size > 1:
        mean_q = np.mean(vals)
        if mean_q <= 0: continue
        
        norm_vals = vals / mean_q
        n_endpoints = vals.size # Using #endpoints instead of level number
        
        # Define binning strategy based on axis scale
        if use_log_x:
            norm_vals = norm_vals[norm_vals > 0]
            if norm_vals.size < 2: continue
            bins = np.logspace(np.log10(norm_vals.min()), np.log10(norm_vals.max()), 50)
        else:
            bins = 50

        counts, bin_edges = np.histogram(norm_vals, bins=bins, density=True)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
        
        plt.plot(bin_centers, counts, label=f"{n_endpoints} endpoints", color=colors[i], linewidth=2)



plt.xlabel(r'$Q / \langle Q \rangle$', fontsize=18)
plt.ylabel('Probability Density', fontsize=18)
plt.grid(True, which="both", linestyle='--', alpha=0.5)

if use_log_x:
    plt.xscale('log')

if len(subdirs) > 0:
    plt.legend(fontsize=12, loc='best', frameon=False)

plt.tight_layout()
outname = os.path.join(root_dir, "flowrate_distribution_pdf.png")
plt.savefig(outname, dpi=300)
