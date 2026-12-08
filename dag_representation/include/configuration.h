#ifndef CONFIGURATION_H
#define CONFIGURATION_H

#include <unordered_set>
#include <string_view>
#include <charconv>

#include "io_operations/micro_io.h"
#include "parameter_loader.h"
#include "common.h"

/*************************************************************** 
 * class: Configuration
 *
 * Class that collects, stores, and provides access to 
 * various configuration data  
 *
 **************************************************************/

class Configuration 
{

public:

	Configuration() = default;

	//
	// Data loading
	//

	/// Load and store all the global simulation parameters	
	inline void load_configuration(const std::string& fname)  
	{
		Parameter_loader load;
		parameters = load.parameters_data(fname);
	}	

	/// Load and store pipe IDs and dimensions (radius, length)
	inline void load_pipe_dimensions(std::string& fname) { pipe_dimensions = load.pipe_dimensions(fname); }

	/// Read IDs of connected vertices and pipe IDs that connect them from file fname, one connection per line
	/// The vertex with a lower ID points to the pipe with a higher ID  
	inline void load_pipe_connections(std::string& fname) { pipe_connections = load.vertex_connectivity(fname); }

	/// Load IDs of outlet vertices
	inline void load_outlet_vtx_ids(std::string& fname) { outlet_vtx_ids = load.outlet_vertices(fname); }

	/// Read the graph topology file and group edges safely by level
	void load_topology_data(const std::string& fname) { topology_by_level = load.topology_data(fname); }

	// 
	// Getters
	//

	inline const std::map<std::string, double>& get_parameters() const { return parameters; } 
	inline const std::map<int, std::vector<double>>& get_pipe_dimensions() const { return pipe_dimensions; }
	inline const std::map<std::string, int>& get_pipe_connections() const { return pipe_connections; }
	inline const std::unordered_set<int>& get_outlet_vertices() const { return outlet_vtx_ids; } 
	inline const std::map<int, std::vector<std::vector<int>>>& get_topology_by_level() const { return topology_by_level; }
    inline const std::map<int, std::vector<std::vector<int>>>& get_incoming_connections() const { return incoming_connections; }

	//
	// Misc
	//

	/// Compute and cache all structurally incoming connections (source vertex and edge IDs)
    void compute_incoming_connections();

private:

	// Class for loading parameters as maps
	Parameter_loader load;
		
	// Global simulation settings	
	std::map<std::string, double> parameters;	
	// Pipe ID : (radius, length)
	std::map<int, std::vector<double>> pipe_dimensions;
	// Vertex with lower ID - vertex with higher ID : ID of the pipe that connects them 
	std::map<std::string, int> pipe_connections;
	// IDs of all outlet vertices
	std::unordered_set<int> outlet_vtx_ids;
	// Level number : Nested vectors containing edge properties {u, v, pipe ID}
	std::map<int, std::vector<std::vector<int>>> topology_by_level;
	// Target Vertex ID : List of incoming pairs {source vertex ID, connecting edge ID}
	std::map<int, std::vector<std::vector<int>>> incoming_connections;
};

#endif
