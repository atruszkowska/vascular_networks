import os, shutil
import random
import sys
import subprocess, glob
import time

from itertools import zip_longest
from math import isclose

sys.path.insert(0, '../../../../scripts/')
import utils as ut
from colors import *

# For testing
def lines_equal(l1, l2, rel_tol=1e-5, abs_tol=0.0):
    for a, b in zip(l1.split(), l2.split()):
        try:
            if not isclose(float(a), float(b), rel_tol=rel_tol, abs_tol=abs_tol):
                return False
        except ValueError:
            if a != b:
                return False
    return True

def lines_equal_damaged(l1, l2, rel_tol=1e-5, abs_tol=0.0):
    n1 = l1.split()
    n2 = l2.split()
    if not (isclose(float(n1[0]), float(n2[0]), rel_tol=rel_tol, abs_tol=abs_tol) and
       not isclose(float(n1[1]), float(n2[1]), rel_tol=rel_tol, abs_tol=abs_tol) and
       isclose(float(n1[2]), float(n2[2]), rel_tol=rel_tol, abs_tol=abs_tol)):
        return False
    return True


### Configuration 
py_version       = 'python3'
exe_name         = 'dm_exe'
sim_script       = 'damaged_flow.cpp'
compile_script   = 'dm_compilation.py'
graph_param_file = 'graph_metadata.txt'
damaged_ids_file = 'damaged_ids_file.txt'
damaged_pipes_file = 'damaged_pipes_file.txt'
pipe_dimensions_file = 'pipe_dimensions.txt'

file_copy = [sim_script, compile_script]

# Percent microreactors that are malfunctioning
percent_malfunctioning = [x for x in range(10,100,10)]
# Percent of the original functionality  
functionality = [x for x in range(10,100,10)]

# Directory name template
dir_name_template = 'dir_'

# Number of layers in each group (includes the inlet and 
# reactor inlets - but not the outlets)
#num_layers = [x for x in range(7, 16)]
num_layers = [15] 
 
# Root directory name
root_dir = os.path.abspath(os.getcwd())

# Max number of screens to launch
job_limit      =  5

# Number of active screens
job_number = 0
for ind, nl in enumerate(num_layers):
    
    # Directory with nl layers
    dir_name = dir_name_template + str(int(nl))
    print('Processing ' + dir_name)

    # Move to target and record it  
    os.chdir(dir_name)
    second_root_dir = os.path.abspath(os.getcwd())

    for pct_mal in percent_malfunctioning:
        for pct_func in functionality:
    
            subdir_name = dir_name_template + str(pct_mal) + '_' + str(pct_func)
          
            # Optionally: delete subdirectory if already there
            shutil.rmtree(subdir_name, ignore_errors=True)

            # Make the directory
            subprocess.run('mkdir ' + subdir_name, shell=True, check=True)
            # Move to the newly created directory
            os.chdir(subdir_name)
                
            # Copy the select files from templates and all files from subroot
            subprocess.run('cp ../*.* .', shell=True, check=True)
            for fname in file_copy:
                subprocess.run('cp ' + '../../templates/' + fname + ' . ', shell=True, check=True)
   
            # Randomly select outlet vertex IDs of the malfunctioning reactors IDs 
            # Determining how many reactors malfunction
            with open('outlet_vertex_id.txt', 'r') as f:
                reactor_ids = f.read().split()
                reactor_num = len(reactor_ids)
            n_malfunctioning = round(pct_mal/100*reactor_num)
            damaged_ids = random.sample(reactor_ids, n_malfunctioning)                        

            # Save the IDs to a separate file
            with open(damaged_ids_file, "w") as f:
                f.write(" ".join(map(str, damaged_ids)))
          
            # Load pipe conections and identify the pipes with those outlet vertices
            damaged_pipes = []
            with open('pipe_connections.txt', 'r') as f:
                for line in f:
                    temp = line.strip().split()
                    if str(int(float(temp[1]))) in damaged_ids:
                        damaged_pipes.append(temp[2])

            # Save the pipe (actual reactor) IDs to a separate file
            with open(damaged_pipes_file, "w") as f:
                f.write(" ".join(map(str, damaged_pipes)))

            # Reduce their radius by percent of original functionality         
            with open(pipe_dimensions_file, 'r') as f:
                lines = [line.split() for line in f if line.strip()]
            for line in lines:
                if line[0] in damaged_pipes:
                    line[1] = str(float(line[1])*pct_func/100)
            
            # Overwrite the file with new dimensions            
            with open(pipe_dimensions_file, 'w') as f:      
                f.write("\n".join(" ".join(row) for row in lines))
       
            # Increase active job counter
            job_number += 1
            # Pause if more jobs than max allowable
            while job_number > job_limit:
                # Wait 10 minutes 
                time.sleep(600)
                # Check again       
                subprocess.call(['screen -ls | wc -wl > screen_number.txt'], shell=True)
                with open('screen_number.txt') as fin:
                    job_number = int(fin.readline().strip().split()[0]) - 2
   
            # Compile and run 
            subprocess.run(
                f"screen -d -m bash -c '{py_version} {compile_script} && ./{exe_name}'",
                shell=True,
                check=True
            )
  
            # One back
            os.chdir(second_root_dir)
 
    # Go back to root
    os.chdir(root_dir)



