#ifndef MICRO_NETWORKS_H
#define MICRO_NETWORKS_H

#include "io_operations/micro_io.h"
#include "parameter_loader.h"
#include "graphs/graph_api.h"
#include "solver_factory.h"
#include "configuration.h"
#include "dag.h"
#include "common.h"
#include "solvers/solver_adapter.h"
#include "solvers/armadillo_adapter.h"
#include "reactions/reaction.h"
#include "reactions/AceticAnhydrideHydrolysis.h"
#include "edgeODE.h"

/*************************************************************** 
 * class: Micro_networks
 *
 * Interface that provides low-level functionality for modeling
 * of microreactor networks represented as graphs 
 **************************************************************/

class Micro_networks
{
public:

	//
	// Constructors
	//
	
	/// Default constructor 
	Micro_networks() = default;

	//
	// Create the networks
	//

	/// Binary DAG with no further processing
	void binary_network();   
	/// Octagon DAG with no further processing
	void octagon_network();
    /// Lattice DAG with no further processing
	void lattice_network();
	/// MST-like algorithm applied to a dense DAG 
	void mst_network();

	//
	// Settings and parameter loading
	//	

	/// Make a solver
	void inline create_solver(const std::string& solver_type) 
		{ solver = sv_factory.create(solver_type); }

	/// Configure a solver (needs loaded configuration first)
	void inline configure_solver() { solver->setup(config); }	

	/// Load all of the configuration settings and data
	void configure_the_api(std::string& fname_pipes, std::string& fname_connections, 
							std::string& fname_vertices, std::string& fname_parameters, 
							std::string fname_topology = "");

	/// Load and store pipe IDs and dimensions (radius, length)
	inline void load_pipe_dimensions(std::string& fname) { pipe_dimensions = load.pipe_dimensions(fname); }

	/// Read IDs of connected vertices and pipe IDs that connect them from file fname, one connection per line
	/// The pipe with a lower ID points to the pipe with a higher ID  
	inline void load_pipe_connections(std::string& fname) { pipe_connections = load.vertex_connectivity(fname); }

	/// Include a reaction and thermo-physical properties 
	void add_reaction(const std::string& type); 

	//
	// Other functionality 
	// 

	/// Make a raw adjacency list of Vertex objects from a connectivity dict 
	/// The pipe with a lower ID points to IDs of pipes (higher ones) in the list
	inline void construct_raw_dag() { dag.construct_raw_dag(pipe_connections); }

	/// Solve the system of equations
	inline void solve() { solver->solve(); }

	/// Map every pipe ID to its calculated flow rate by traversing the graph topology levels
    std::map<int, double> map_pipe_flow_rates() const;

	/// Solve the mass and energy balances
	void solve_mass_and_energy_odes();

    /**
     * @brief Saves the calculated edge outlet states to a specified text file.
     * 
     * Iterates through the edge outlet states map and writes the pipe IDs along with 
     * their corresponding chemical concentrations (Water, Anhydride, Acid) and temperature 
     * using a cleanly aligned, column-based layout.
     * 
     * @param filename The relative or absolute path of the output file to create or overwrite.
     */
    void save_outlet_states_to_file(const std::string& filename) const;

	//
	// Getters
	//

	const std::map<int, std::vector<double>>& get_pipe_dimensions() { return pipe_dimensions; }
	const std::map<std::string, int>& get_pipe_connections() { return pipe_connections; }
	const std::map<int, std::vector<Vertex>>& get_raw_dag() { return dag.get_raw_dag(); };

	inline const std::map<std::string, double>& get_parameters() const 
		{ return config.get_parameters(); } 

	inline const std::map<int, std::vector<double>>& get_pipe_dimensions(bool) const 
		{ return config.get_pipe_dimensions(); }

	inline const std::map<std::string, int>& get_pipe_connections(bool) const 
		{ return config.get_pipe_connections(); }

	inline const std::unordered_set<int>& get_outlet_vertices() const 
		{ return config.get_outlet_vertices(); } 

	inline const arma::sp_mat arma_get_flow_rates() const 
		{ return solver->get_flow_rates(); }

	inline const arma::vec arma_get_reactor_flow_rates() const 
		{ return solver->get_reactor_flow_rates(); }

	inline const arma::vec arma_get_pressure_distribution() const 
		{ return solver->get_pressure_distribution(); }


	//
	// Destructor
	//
	
	~Micro_networks() = default;

private:

	//
	// Objects
	//

	Parameter_loader load;
	Dag dag;
	Solver_factory sv_factory;
	std::unique_ptr<Solver_adapter> solver;
	Configuration config;
	std::unique_ptr<Reaction> reaction;

	//
	// Data
	//

	// Pipe ID : (radius, length)
	std::map<int, std::vector<double>> pipe_dimensions;
	// Vertex with lower ID - vertex with higher ID : ID of the pipe that connects them 
	std::map<std::string, int> pipe_connections;
	// Map storing the integrated concentration and temperature outlet states for each pipe ID
	std::map<int, std::vector<double>> edge_outlet_states;
};

#endif
