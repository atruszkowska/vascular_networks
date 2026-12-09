# Script for compiling the tests

import subprocess, glob, os

### Input 
# Path to the main directory
path = '../../../../../src/'
# Compiler options
cx = 'g++'
std = '-std=c++17'
opt = '-O3'
other = '-Wall'
# Common source files
src_files = path + 'utils.cpp'
src_files += ' ' + path + 'test_utils.cpp'
src_files += ' ' + path + 'io_operations/file_handler.cpp'
src_files += ' ' + path + 'parameter_loader.cpp'
src_files += ' ' + path + 'dag.cpp'
src_files += ' ' + path + 'micro_networks.cpp'
src_files += ' ' + path + 'graphs/binary_graph.cpp'
src_files += ' ' + path + 'graphs/dense_graph.cpp'
src_files += ' ' + path + 'graphs/lattice.cpp'
src_files += ' ' + path + 'graphs/open_octagon.cpp'
src_files += ' ' + path + 'graphs/mst.cpp'
src_files += ' ' + path + 'solvers/armadillo_adapter.cpp'
src_files += ' ' + path + 'solver_factory.cpp'
src_files += ' ' + path + 'reactions/AceticAnhydrideHydrolysis.cpp'
src_files += ' ' + path + 'edgeODE.cpp'
src_files += ' ' + path + 'configuration.cpp'
tst_files = ''

# Root of boost directory
#boost_dir = '~/Installs/boost/boost_1_88_0'
boost_dir = '~/Installs/boost/boost_1_89_0'
#boost_dir = 'usr/include/boost/'

# Solver flags
nlin = '-larmadillo -lsuperlu -larpack -llapack -lblas'

# Name of the executable
exe_name = 'opt_exe'
# Files needed only for this build
spec_files = 'solve_for_flow.cpp'
compile_command = ' '.join([cx, std, opt, other, '-I', boost_dir, spec_files, tst_files, src_files, '-o', exe_name, nlin])
print(compile_command)
subprocess.call([compile_command], shell=True)


