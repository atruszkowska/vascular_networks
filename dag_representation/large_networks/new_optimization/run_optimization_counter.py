import subprocess, os
import numpy as np
import scipy
import time
import math

# Script for running the optimization simulations
# Goal: find pipe radii that give the most uniform flow for each level

iter_count = 0

def cb(xk, state=None):
    global iter_count
    iter_count += 1
    with open("iterations.txt", "a") as f:
        f.write(f"Iteration {iter_count}\n")

def simulation_driver(x, count):

    # Update pipe dimensions
    lines = open('pipe_dimensions.txt').read().splitlines()
    # Replace second column for the first "count" lines
    for i in range(count):
        parts = lines[i].split()
        parts[1] = str(x[i])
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
x0 = np.ones(count)*5e-4;

# Constrained optimization 
lb, ub = 1e-4, 5e-3
results = scipy.optimize.minimize(simulation_driver, x0,
                                  method='trust-constr',
                                  bounds=[(lb, ub)]*len(x0),
                                  options={'maxiter': 100},
                                  args=(count,), 
                                  callback=cb)

# Save results to file
res_file = 'optimized_pipe_radii.txt'
with open(res_file, 'w') as fout:
    fout.write("Optimized radii:\n")
    fout.write(str(results.x) + "\n\n")
    fout.write("Full optimization output:\n")
    fout.write(str(results))


