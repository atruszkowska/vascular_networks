import matplotlib.pyplot as plt
import os

root_dir = os.path.dirname(os.path.abspath(__file__))

def plot_all_sequences():
    # Define the range of directories
    start_dir = 7
    end_dir = 15
    dirs = [f"dir_{i}" for i in range(start_dir, end_dir + 1)]
    
    # Setup subplots grid (3 rows x 3 columns for 9 directories)
    fig, axes = plt.subplots(3, 3, figsize=(15, 12), sharey=True)
    axes = axes.flatten() # Flatten to 1D for easy iteration

    for i, dir_name in enumerate(dirs):
        file_path = os.path.join(dir_name, "pipe_dimensions.txt")
        radii = []
        
        if not os.path.exists(file_path):
            print(f"Warning: {file_path} not found.")
            axes[i].set_title(f"{dir_name} (Missing)")
            continue

        with open(file_path, 'r') as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        # Sequential read: grab Radius (index 1)
                        radius = float(parts[1])
                        radii.append(radius)
                    except ValueError:
                        continue

        # Plot the sequential dimensions
        x_indices = range(1, len(radii) + 1)
        axes[i].plot(x_indices, radii, marker='o', linestyle='-', markersize=4)
        axes[i].set_title(f"Sequence: {dir_name}")
        axes[i].set_xlabel("Entry Index")
        if i % 3 == 0:
            axes[i].set_ylabel("Radius")
        axes[i].grid(True, linestyle=':', alpha=0.6)

    plt.tight_layout()
    plt.show()
    outname = os.path.join(root_dir, "pipes_with_level.png")
    plt.savefig(outname, dpi=300)

if __name__ == "__main__":
    plot_all_sequences()

