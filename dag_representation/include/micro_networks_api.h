#ifndef MICRO_NETWORKS_API_H
#define MICRO_NETWORKS_API_H

#include "micro_networks.h"

/*************************************************************** 
 * class: Micro_networks_api
 *
 * Application programming interface for modeling of 
 * microreactor networks represented as graphs
 **************************************************************/

class Micro_networks_api
{
public:

	//
	// Constructors
	//
	
	/// Default constructor 
	Micro_networks_api() = default;

	//
	// Create the networks
	//

	void binary_network_fixed_len(const size_t N_reactors, const size_t N_levels, const double pipe_len) { micro_net.binary_network_fixed_len(N_reactors, N_levels, pipe_len); }


	//
	// Settings and parameter loading
	//	

	/// Load and store pipe IDs and dimensions (radius, length)
	inline void load_pipe_dimensions(std::string& fname) { micro_net.load_pipe_dimensions(fname); }

	/// Read IDs of connected vertices and pipe IDs that connect them from file fname, one connection per line  
	inline void load_pipe_connections(std::string& fname) { micro_net.load_pipe_connections(fname); }

	//
	// Destructor
	//
	
	~Micro_networks_api() = default;

private:

	// Low-level interface
	Micro_networks micro_net;

	// Parameters
	const size_t N_reactors = 0;
	const size_t N_levels = 0; 
	const double pipe_len = 0;

};

#endif
