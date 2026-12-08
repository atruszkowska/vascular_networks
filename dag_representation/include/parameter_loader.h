#ifndef PARAMETER_LOADER_H
#define PARAMETER_LOADER_H

#include <unordered_set>

#include "io_operations/micro_io.h"
#include "common.h"

/*************************************************************** 
 * class: Parameter_loader
 *
 * Loads and packages various sets of settings needed by
 * the models 
 **************************************************************/

class Parameter_loader
{
public:

	//
	// Constructors
	//
	
	/// Default constructor 
	Parameter_loader() = default;

	//
	// Loading functionality
	//	

	/// Read paramter file as a map for files with a form // Description : Value
	std::map<std::string, double>  parameters_data(const std::string& infile);

	/// Read pipe IDs and dimensions from a file fname, one pipe per line
	std::map<int, std::vector<double>> pipe_dimensions(std::string& fname);

	/// Read IDs of connected vertices and pipe IDs that connect them from file fname, one connection per line  
	std::map<std::string, int> vertex_connectivity(std::string& fname);

	/// Read IDs of vertices that are outlets, all IDs on one line of file, whitespace separated
	std::unordered_set<int> outlet_vertices(std::string& fname);

	/// Read the graph topology file and group edges safely by level
	std::map<int, std::vector<std::vector<int>>> topology_data(const std::string& fname);

	//
	// Destructor
	//
	
	~Parameter_loader() = default;

private:

};

#endif
