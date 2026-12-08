#include "../include/micro_networks.h"

/*************************************************************** 
 * class: Micro_networks
 *
 * Interface that provides low-level functionality for modeling
 * of microreactor networks represented as graphs 
 **************************************************************/

void Micro_networks::binary_network()
{
    Graph_api api(std::make_unique<Binary_graph>(),
             std::make_unique<No_processing>());

    Graph* graph = static_cast<Graph*>(api.create());
    api.process(graph);
	api.save(graph);

	delete graph;		
}

void Micro_networks::mst_network()
{
    Graph_api api(std::make_unique<Dense_graph>(),
             std::make_unique<Mst>());

    Graph* graph = static_cast<Graph*>(api.create());
    api.process(graph);
	api.save(graph);

	delete graph;		
}

void Micro_networks::octagon_network()
{
    Graph_api api(std::make_unique<Open_octagon>(),
             std::make_unique<No_processing>());

    Graph* graph = static_cast<Graph*>(api.create());
    api.process(graph);
	api.save(graph);

	delete graph;		
}

void Micro_networks::lattice_network()
{
    Graph_api api(std::make_unique<Lattice>(),
             std::make_unique<No_processing>());

    Graph* graph = static_cast<Graph*>(api.create());
    api.process(graph);
	api.save(graph);

	delete graph;		
}

void Micro_networks::configure_the_api(std::string& fname_pipes, std::string& fname_connections, 
                            std::string& fname_vertices, std::string& fname_parameters, std::string fname_topology)
{
	config.load_configuration(fname_parameters);
	config.load_pipe_dimensions(fname_pipes); 
	config.load_pipe_connections(fname_connections);
	config.load_outlet_vtx_ids(fname_vertices);
	if (!fname_topology.empty())
	{   
		config.load_topology_data(fname_topology);
		config.compute_incoming_connections();
	}
}

// Map every pipe ID to its calculated flow rate by traversing the graph topology levels
std::map<int, double> Micro_networks::map_pipe_flow_rates() const
{
    std::map<int, double> pipe_flow_rates;
    const arma::sp_mat Q = arma_get_flow_rates();

    const auto& topology = config.get_topology_by_level();

    int u = 0;
    int v = 0;
    int pipe_id = 0;

    for (const auto& [level, edges] : topology)
    {
        for (const auto& edge : edges)
        {
            if (edge.size() >= 3)
            {
                u = edge[0];
                v = edge[1];
                pipe_id = edge[2];

                pipe_flow_rates[pipe_id] = Q(u, v);
            }
        }
    }

    return pipe_flow_rates;
}

/// Make a concrete reaction class
void Micro_networks::add_reaction(const std::string& type) 
{ 
	if (type == "AceticAnhydrideHydrolysis") { 
		reaction = std::make_unique<AceticAnhydrideHydrolysis>(); 
	} else {
		throw std::invalid_argument("Wrong type of reaction " + type);
	} 
} 

// Solve mass and energy balances
void Micro_networks::solve_mass_and_energy_odes()
{
	// Parameters
	const std::map<std::string, double>& parameters = config.get_parameters(); 
	// Volumetric flow rate in each pipe ID
	std::map<int, double> Q = map_pipe_flow_rates();
	// Pipe id : (radius, length)
	const std::map<int, std::vector<double>>& pipe_dims = config.get_pipe_dimensions();
	std::vector<double> this_pipe;
	// Level number : Nested vectors containing edge properties {u, v, pipe ID}
	const std::map<int, std::vector<std::vector<int>>>& topology_by_level = config.get_topology_by_level();
	// Target Vertex ID : List of incoming pairs {source vertex ID, connecting edge ID}
	const std::map<int, std::vector<std::vector<int>>>& incoming_connections = config.get_incoming_connections();

	// Solution per edge                                                        
	for (const auto& [level, edges] : topology_by_level) {                                     
	    for (const auto& edge : edges) {                                                       
	        int u       = edge.at(0);                                                          
	        int pipe_id = edge.at(2); 
	        
	        // 1. Compute mixed state directly on-the-fly for this step
	        std::vector<double> y{0.0, 0.0, 0.0, 0.0}; 
	
	        if (u == 0) {
	            // Primary inlet boundary condition
	            y = {parameters.at("Inlet concentration of water"), parameters.at("Inlet concentration of acetic anhydride"), 
						parameters.at("Inlet concentration of acetic acid"), parameters.at("Inlet temperature")}; 
	        } else {
	            double total_Q = 0.0;
	            for (const auto& conn : incoming_connections.at(u)) {
	                int edge_id   = conn.at(1);
	                double Q_edge = Q.at(edge_id);
	                const auto& edge_out = edge_outlet_states.at(edge_id);
	
	                y[0] += Q_edge * edge_out[0];
	                y[1] += Q_edge * edge_out[1];
	                y[2] += Q_edge * edge_out[2];
	                y[3] += Q_edge * edge_out[3];
	                total_Q += Q_edge;
	            }
	            for (double& val : y) {
	                val /= total_Q;
	            }
	        }

	        // 2. ODE Integration
	        this_pipe = pipe_dims.at(pipe_id);
	        double edge_vel = Q.at(pipe_id) / (MICRO_PI * this_pipe.at(0) * this_pipe.at(0));        
	        EdgeODE ode(*reaction, edge_vel);
	        double length = this_pipe.at(1);
	
	        boost::numeric::odeint::integrate_adaptive(
	            boost::numeric::odeint::make_controlled<boost::numeric::odeint::runge_kutta_dopri5<std::vector<double>>>(1e-6, 1e-6),
	            ode, y, 0.0, length, length / parameters.at("Number of intervals for one ODE")
	        );

			// Save outlet state for downstream nodes
	        edge_outlet_states[pipe_id] = y;

	    } 
	}	
}

void Micro_networks::save_outlet_states_to_file(const std::string& filename) const 
{
    std::ofstream out_file(filename);
    
    if (!out_file.is_open()) {
        std::cerr << "Error: Could not open file " << filename << " for writing.\n";
        return;
    }

    out_file << std::left << std::setw(10) << "Pipe_ID"
             << std::setw(15) << "C_Water"
             << std::setw(15) << "C_Anhydride"
             << std::setw(15) << "C_Acid"
             << std::setw(10) << "Temp_(K)" << "\n";
             
    out_file << std::string(65, '-') << "\n";

    for (const auto& [pipe_id, vec] : edge_outlet_states) {
        if (vec.size() >= 4) {
            out_file << std::left << std::setw(10) << pipe_id
                     << std::scientific << std::setprecision(4)
                     << std::setw(15) << std::abs(vec[0])
                     << std::setw(15) << std::abs(vec[1])
                     << std::setw(15) << std::abs(vec[2])
                     << std::fixed << std::setprecision(2)
                     << std::setw(10) << vec[3] << "\n";
        }
    }

    out_file.close();
}



