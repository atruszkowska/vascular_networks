import subprocess, os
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

    # Minimum allowable ever
    Rmin = 10e-6
    # Max number of levels (in terms of pipe labeling)
    max_lev = 15
    # Average pipe length
    pipe_len = 0.1
    # Pipe length x max_lev  = distance
    h_max = max_lev*pipe_len

    # Check for correctness
    if slope <= (Rmin - Rmax)/h_max:
        return 1e6

    # Max channel dimensions
    R_ch_max = 5e-4
    # Channel levele
    ch_lev = 7
    # Check for correctness
    if slope < (R_ch_max - Rmax)/(ch_lev*pipe_len):
        return 1e6

    # Load level data: each entry is [vtx_id, edge_id, level]
    # Create dict: {"edge_id": level_int}
    pipe_levels = {p[1]: int(p[2]) for p in sorted([l.split() for l in open('vertex_level_data.txt')], 
            key=lambda x: int(x[2]), reverse=True)}

    # Update pipe dimensions
    lines = open('pipe_dimensions.txt').read().splitlines()
    # Replace second column for the first "count" lines
    for i in range(count):
        parts = lines[i].split()

        # Based on average
        hi = pipe_levels[parts[0]]*pipe_len
        # Compute the radius as 
        # Ri = Rmax + slope*level_number (starts with 1)*pipe_length
        parts[1] = str(Rmax + slope*hi)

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

# Initial guesses (fixed number for each pipe) 
x0 = [5e-4, -0.01];

# Constrained optimization 
Rmax0, RmaxF = 1e-4, 1e-2
slope0, slopeF = -0.0332, -1e-3 

results = differential_evolution(
    simulation_driver, 
    bounds=[(Rmax0, RmaxF), (slope0, slopeF)], 
    args=(count,),
    strategy='best1bin', # Standard population strategy
    popsize=15,          # Adjust based on complexity
    mutation=(0.5, 1), 
    recombination=0.7
)

# Save results to file
res_file = 'optimized_pipe_radii.txt'
with open(res_file, 'w') as fout:
    fout.write("Optimized radii:\n")
    fout.write(str(results.x) + "\n\n")
    fout.write("Full optimization output:\n")
    fout.write(str(results))


