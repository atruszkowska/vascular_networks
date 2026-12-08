#include <iostream>

#include "../../../../../../include/micro_networks.h"

// Required files:
// pipe_dimensions.txt
// pipe_connections.txt
// parameters.txt
// outlet_vertices.txt

int main()
{
	// All the settings and information
	std::string parameters_file{"parameters.txt"};
	std::string pipe_sizes_file{"pipe_dimensions.txt"};
	std::string pipe_connections_file{"pipe_connections.txt"};
	std::string outlets_file{"outlet_vertex_id.txt"};

	// Results - reactor flowrates
	std::string res_file{"damaged_results_flowrates.txt"};

    Micro_networks mu_networks;	
	 
	// Configuration and solver
	mu_networks.configure_the_api(pipe_sizes_file, pipe_connections_file,
		outlets_file, parameters_file);

	// Construct the solver
	mu_networks.create_solver("Armadillo");	
	mu_networks.configure_solver();
	
	// Solve
	mu_networks.solve();	

	// Collect and save the outlet flowrates
	arma::vec Q_out  = mu_networks.arma_get_reactor_flow_rates();
	Q_out.save(res_file, arma::raw_ascii);

	return 0;
}


