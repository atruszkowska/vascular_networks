import subprocess, os, sys
import numpy as np
import scipy
import time
import math
from scipy.optimize import differential_evolution

# Script for running the optimization simulations
# Goal: find pipe radii that give the most uniform flow for each level

def simulation_driver(x, count):

    # Largest pipe size and slope
    Rmax, slope = x

    # Average pipe length
    L_ave = 0.1

    # Load level data: each entry is [vtx_id, edge_id, level]
    # Create dict: {"edge_id": level_int}
    pipe_levels = {p[1]: int(p[2]) for p in sorted([l.split() for l in open('vertex_level_data.txt')], 
            key=lambda x: int(x[2]), reverse=True)}

    # Update pipe dimensions
    lines = open('pipe_dimensions.txt').read().splitlines()
    # Replace second column for the first "count" lines
    for i in range(count):
        parts = lines[i].split()

        hi = pipe_levels[parts[0]]*L_ave
        # Compute the radius as 
        # Ri = Rmax + slope*level_number (starts with 1)*pipe_length
        Ri = Rmax + slope*hi
        if Ri <= 0:
            print('Negative pipe radius!')

        parts[1] = str(Ri)

        lines[i] = ' '.join(parts)

    # Write back to file
    with open('pipe_dimensions.txt', 'w') as f:
        f.write('\n'.join(lines) + '\n')

    # Run simulation
    subprocess.call(['./opt_exe'], shell = True)

    # Collect the flow rates
    reactor_outlet_Q = np.loadtxt("results_flowrates.txt")

    # Compute flow equality (nu)
    flow_equality = np.std(reactor_outlet_Q) / np.mean(reactor_outlet_Q)

    # Return nu
    return(flow_equality)

# Compile the code 
py_version       = 'python3'
subprocess.call([py_version + ' compilation.py'], shell=True)

# Read the number of pipes (entries with radii 0)
with open('pipe_dimensions.txt') as f:
    count = sum(float(line.split()[1]) == 0 for line in f)

# Run the simulation
nu = simulation_driver([float(sys.argv[1]), float(sys.argv[2])], count)


