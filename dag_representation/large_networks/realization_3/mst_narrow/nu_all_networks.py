import os
import sys
import subprocess
import time
import re

sys.path.insert(0, '../../../../scripts/')
import utils as ut

### Configuration 
py_version       = 'python3'
exe_name         = 'opt_exe'
compile_script   = 'compilation.py'
param_file       = 'parameters.txt'
graph_param_file = 'graph_metadata.txt'
opt_script = 'run_simulations.py'

# Collect the optimized values
# Path to your data file
file_path = "dir_7/optimized_pipe_radii.txt"

with open(file_path, "r") as f:
	content = f.read()

# Regex strictly looks for 'x: [' followed by two scientific notation numbers
# If this doesn't match exactly, .group() will crash the script
match = re.search(r"x:\s*\[\s*([0-9.e+-]+)\s+([0-9.e+-]+)", content)

# Forced crash if no match
Rmax = float(match.group(1))
slope = float(match.group(2))

print(f"Success: Rmax={Rmax}, slope={slope}")

# Pipe length (need to adjust this and p_in case based)
pipe_len = #0.1

# Directory name template
dir_name_template = 'dir_'

# Number of layers in each group (includes the inlet and 
# reactor inlets - but not the outlets)
num_layers = list(range(8, 16))
   
# Inlet pressure
p_in = [111125*x for x in [0.9, 0.8, 1, 1, 1, 2, 3, 4]]
    
# Root directory name
root_dir = os.path.abspath(os.getcwd())

# Temporary for current parameters to be changed
parameters = {}       
 
for ind, nl in enumerate(num_layers):
    
    # Directory with nl layers
    dir_name = dir_name_template + str(int(nl))
    print('Processing ' + dir_name)
    
    # Copy all the files from templates
    subprocess.run('cp -r templates/. ' + dir_name, shell=True, check=True)

    # Go to directory
    os.chdir(dir_name)

    # Build the graph (compile, run - separate C++ script)
    parameters['Number of levels'] = str(nl)
    R_max_reactor = Rmax + slope*pipe_len*nl
    parameters['Reactor max radius'] = str(R_max_reactor)
    parameters['Reactor min radius'] = str(R_max_reactor*0.80)

    ut.sub_parameters(parameters, graph_param_file)
    subprocess.run([py_version + ' dag_compilation.py'], shell=True)
    subprocess.run(['./mkdag'], shell=True)

    # Update parameter values for this run 
    parameters['Inlet pressure'] = str(p_in[ind])

    # Update the total number of vertices
    with open('outlet_vertex_id.txt') as f:
        last_id = int(f.read().split()[-1])
    parameters['Number of vertices'] = str(last_id+1) 
    
    # Substitute new parameters
    ut.sub_parameters(parameters, param_file)

    # Run the optimization in a screen       
    subprocess.run(['screen -d -m ' + py_version + ' ' + opt_script + ' ' + str(Rmax) + ' ' + str(slope)], shell=True, check=True)

    # Wait to make sure the screens won't start at the same time
    time.sleep(10) 

    # Go back to root
    os.chdir(root_dir)



