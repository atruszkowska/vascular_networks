import os, shutil
import random
import sys
import subprocess, glob
import time

sys.path.insert(0, '../../../../scripts/')
import utils as ut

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

import pandas as pd

def process_pipe_file(filename, damaged_ids):
    # 1. Read the file upfront
    # sep='\s+' handles the scientific notation spacing perfectly
    try:
        df = pd.read_csv(filename, sep='\s+', header=None, 
                         names=['ParentID', 'ChildID', 'PipeID'])
    except FileNotFoundError:
        return "Error: File 'pipe_connections.txt' not found."

    # Normalize IDs: float -> str ensures '1.0000000e+00' becomes '1.0'
    df['ParentID'] = df['ParentID'].astype(float).astype(str)
    df['ChildID'] = df['ChildID'].astype(float).astype(str)
    df['PipeID'] = df['PipeID'].astype(int)

    # Ensure damaged_ids are also normalized strings
    damaged_ids = [str(float(i)) for i in damaged_ids]

    results = {}

    for d_id in damaged_ids:
        # Step 1: Find Parent ID (p1)
        row1 = df[df['ChildID'] == d_id]
        if row1.empty:
            results[d_id] = [None, None]
            continue
        p1 = row1.iloc[0]['ParentID']
        pid1 = row1.iloc[0]['PipeID'] 

        # Step 2: Find parent of parent (p2)
        row2 = df[df['ChildID'] == p1]
        if row2.empty:
            results[pid1] = [None, None]
            continue
        p2 = row2.iloc[0]['ParentID']

        # Step 3: Find parent of parent of parent (p3) 
        # Get the Pipe ID connecting p2 to p3
        row3 = df[df['ChildID'] == p2]
        pipe_2_to_3 = int(row3.iloc[0]['PipeID']) if not row3.empty else None

        # Step 4: Find all children of p2 and their children
        child_pipe_ids = []
        children_of_p2 = df[df['ParentID'] == p2]
        
        for _, row_c in children_of_p2.iterrows():
            c_id = row_c['ChildID']
            # Find the '4th child connection' (Grandchild of p2)
            grandchildren = df[df['ParentID'] == c_id]
            
            for _, row_gc in grandchildren.iterrows():
                gc_id = row_gc['ChildID']
                # Store pipe ID only if this child is not in damaged_ids
                if gc_id not in damaged_ids:
                    child_pipe_ids.append(int(row_gc['PipeID']))

        # Format sublist: if empty, put None
        sublist = child_pipe_ids if child_pipe_ids else None
        results[pid1] = [pipe_2_to_3, sublist]

    return results

# 1. Load the dimension files into dictionaries {pipe_id: radius}
def load_dims(fn):
    df = pd.read_csv(fn, sep='\s+', header=None, names=['id', 'rad', 'len'])
    return dict(zip(df['id'].astype(int), df['rad']))

# Percent microreactors that are malfunctioning
percent_malfunctioning = [x for x in range(10,100,10)]
# Percent of the original functionality  
functionality = [x for x in range(10,100,10)]

# Directory name template
dir_name_template = 'dir_'

# Number of layers in each group (includes the inlet and 
# reactor inlets - but not the outlets)
num_layers = [x for x in range(7, 16)]
  
# Root directory name
root_dir = os.path.abspath(os.getcwd())

# Max number of screens to launch
job_limit      =  40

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
    
            subdir_name = 'repair_' + dir_name_template + str(pct_mal) + '_' + str(pct_func)
            
            # Remove if exists 
            shutil.rmtree(subdir_name, ignore_errors=True)

            # Make the directory
            subprocess.run('mkdir ' + subdir_name, shell=True, check=True)

            # Move to the directory
            os.chdir(subdir_name)
        
            # Copy all the files from corresponding dir_ directory
            damage_dir_name = '../' + dir_name_template + str(pct_mal) + '_' + str(pct_func)        
            for f in os.listdir(damage_dir_name):
                shutil.copy(os.path.join(damage_dir_name, f), '.')
            # Copy and rename 'pipe_dimensions.txt' from one directory up
            shutil.copy('../pipe_dimensions.txt', './undamaged_pipe_dimensions.txt')
        
            # Upload IDs and compute numbers of damaged and all reactors
            with open('damaged_ids_file.txt', 'r') as f1, open('outlet_vertex_id.txt', 'r') as f2:              
                damaged_vtx_ids = f1.read().split()
                damaged_reactor_num = len(damaged_vtx_ids)          
                reactor_ids = f2.read().split()
                reactor_num = len(reactor_ids)          

            # Determine the neighbors and common pipes of each malfunctioning reactor        
            final_dict = process_pipe_file('pipe_connections.txt', damaged_vtx_ids)

            # Find the correction size for each common pipe 
            # pipe_id : [correction, set of undamaged reactor IDs sharing this pipe]
            undamaged_dims = load_dims('undamaged_pipe_dimensions.txt')
            damaged_dims = load_dims('pipe_dimensions.txt')
        
            # 2. Initialize the datastructure
            # Structure: {pipe_id: {'correction': float, 'undamaged_ids': set}}
            pipe_stats = {}

            # 3. Process final_dict
            for d_id, data in final_dict.items():
                p23_pipe = data[0]  # This is the pipe_2_to_3 ID
                sublist = data[1]   # This is the list of undamaged child pipe IDs
   
                if p23_pipe is not None:
                    # Initialize entry if not present
                    if p23_pipe not in pipe_stats:
                        pipe_stats[p23_pipe] = {'correction': 0.0, 'undamaged_ids': set()}
                        
                    # Compute difference in radius: (Undamaged - Damaged)
                    # Note: Using .get() to avoid crashes if a pipe ID is missing in a file
                    rad_diff =  undamaged_dims.get(int(float(d_id)), 0) - damaged_dims.get(int(float(d_id)), 0)
                    pipe_stats[p23_pipe]['correction'] += rad_diff
                    
                    # Add the sublist (undamaged reactor/pipe IDs) to the set
                    if sublist:
                        pipe_stats[p23_pipe]['undamaged_ids'].update(sublist)

            # --- Correction
            # 1. Load the full dataframe for pipe_dimensions to preserve length and structure for saving
            df_dim = pd.read_csv('pipe_dimensions.txt', sep='\s+', header=None, names=['id', 'rad', 'len'])
            df_dim['id'] = df_dim['id'].astype(int)

     
            # 2. Iterate through pipe_stats to apply logic
            for p_id, stats in pipe_stats.items():
                correction = stats['correction']
                u_set = stats['undamaged_ids']

                # Get index of the main pipe in the dataframe
                main_idx = df_dim[df_dim['id'] == p_id].index
                if main_idx.empty: continue
       
                current_rad = df_dim.loc[main_idx, 'rad'].values[0]
                          
                if not u_set:
                    # If set is empty: increase by correction
                    df_dim.loc[main_idx, 'rad'] = current_rad + correction
                else:
                    # If not empty: increase by correction * 2
                    df_dim.loc[main_idx, 'rad'] = current_rad + (correction * 2)

                    # Calculate decrease for the set
                    decrease_val = correction / len(u_set)
                   
                    for sub_id in u_set:
                        sub_idx = df_dim[df_dim['id'] == int(float(sub_id))].index
                        if sub_idx.empty: continue
                        
                        old_sub_rad = df_dim.loc[sub_idx, 'rad'].values[0]
                        new_sub_rad = old_sub_rad - decrease_val

                        
                        # Safety check: if <= 0, use original radius*pct/100
                        if new_sub_rad <= 0:
                            df_dim.loc[sub_idx, 'rad'] = old_sub_rad*pct_func/100
                        else:
                            df_dim.loc[sub_idx, 'rad'] = new_sub_rad
            
            # 3. Save and overwrite the original file
            # Using float format to maintain the scientific notation look if preferred, 
            # or just standard float. header=None to match your input style.
            df_dim.to_csv('pipe_dimensions.txt', sep='\t', header=False, index=False, float_format='%.7e')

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



