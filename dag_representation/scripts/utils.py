# # # # # # # # # # # # # # # # # #
# Utility functions for Python code
# # # # # # # # # # # # # # # # # #

import sys, os, subprocess
from colors import *

def msg(text, clr):
	''' Print text with color defined as clr and style font '''
	print(clr + text + RESET)

def test_pass(res, name):
	''' Print results of running a test '''
	if res:
		msg('  - ' +  name + ' test passed', GREEN)
	else:
		msg('  ' + name + ' test failed', MAGENTA)

def float_equality(num1, num2, tol):
	''' Compare two floating point numbers for approximate equality '''
	
	max_num = max([1.0, abs(num1), abs(num2)])
	return abs(num1 - num2) <= tol*max_num
		
def sub_parameters(params_to_sub, fname):
    ''' Substitute specific parameter values 
       
        Assumes format // parameter name in one line and 
            the value in the next line. '''
    
    # Copy the file, substituting where requested
    with open(fname, 'r') as fin, open('temp.txt', 'w') as fout:
        for line in fin:
            if '//' in line:
                # This line contains parameter name
                # Write this line to file (parameter name)
                fout.write(line)
                # First element is //, then its the name
                param_name = (' ').join(line.strip().split()[1:])

                if param_name in params_to_sub:
                    # This parameter needs to be changed
                    # Value should be on the next line  
                    fout.write(str(params_to_sub[param_name]) +'\n')
                    next(fin)
            else:
                fout.write(line)    

    # Move temp to fname        
    subprocess.run(['mv temp.txt ' + fname], shell=True, check=True)



