import os
import numpy as np
import matplotlib.pyplot as plt

root_dir = os.path.dirname(os.path.abspath(__file__))

def load_radii(path):
    try:
        # Load the 2nd column (index 1) which is the radius
        arr = np.loadtxt(path, usecols=1)
        if arr.size == 0: return None
        return np.atleast_1d(arr).astype(float)
    except:
        return None

plt.rcParams.update({'font.size': 18})
plt.figure(figsize=(9, 7))

# Identify and sort dir_# directories
subdirs = sorted([d for d in os.listdir(root_dir)
                  if d.startswith("dir_") and os.path.isdir(os.path.join(root_dir, d))],
                  key=lambda x: int(x.split('_')[1]) if x.split('_')[1].isdigit() else x)

colors = plt.cm.plasma(np.linspace(0, 1, len(subdirs)))

for i, entry in enumerate(subdirs):
    top_path = os.path.join(root_dir, entry)
    file_dims = os.path.join(top_path, "pipe_dimensions.txt")

    # 1. Missing file check
    if not os.path.exists(file_dims):
        print(f"Warning: {file_dims} not found. Skipping {entry}.")
        continue

    radii = load_radii(file_dims)

    # 2. Threshold check (optional, matching your flow rate logic)
    if radii is not None:
        if not np.all(radii > 0):
            print(f"Note: {entry} contains internal pipes with 0.0 radius.")

        # Plotting the distribution of radii
        if radii.size > 1:
            bins = 30
            counts, bin_edges = np.histogram(radii, bins=bins, density=True)
            bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
            
            plt.plot(bin_centers, counts, label=f"{entry}", color=colors[i], linewidth=2)

plt.xlabel('Pipe Radius', fontsize=18)
plt.ylabel('Probability Density', fontsize=18)
plt.grid(True, which="both", linestyle='--', alpha=0.5)

if len(subdirs) > 0:
    plt.legend(fontsize=12, loc='best', frameon=False)

plt.tight_layout()
outname = os.path.join(root_dir, "pipe_radius_distribution.png")
plt.savefig(outname, dpi=300)
print(f"Plot saved to: {outname}")
