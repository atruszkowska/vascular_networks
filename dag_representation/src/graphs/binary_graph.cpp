#include "../../include/graphs/binary_graph.h"

/************************************************************** 
 * 
 * Class: Binary_graph
 *
 * Graph that bifurcates at every vertex 
 *
 * Uses BGL
 * 
 **************************************************************/

void* Binary_graph::create() 
{
	// Load the graph metadata
	Parameter_loader load;
	std::string fname{"graph_metadata.txt"};	
	const std::map<std::string, double> parameters = load.parameters_data(fname);

	// Graph-specific data
	const int n = static_cast<int>(parameters.at("Number of levels"));
	double l_min =  parameters.at("Shortest pipe");
	double l_max =  parameters.at("Longest pipe");
	bool equal_size = false;
	if (float_equality<double>(l_min, l_max, 1e-8))
	{
		equal_size = true;
	} 

	// Create the graph
   	Graph* g = new Graph();

    // Total vertices for a full binary tree = 2^n - 1
    int total_vertices = static_cast<int>(std::pow(2, n)) - 1;
    for (int i = 0; i < total_vertices; ++i) 
	{
        boost::add_vertex(*g);
    }

    auto weight_map = boost::get(boost::edge_weight, *g);
	auto edge_index = get(boost::edge_index, *g);

    // The last internal node is the parent of the last two leaves
    int last_internal = static_cast<int>(std::pow(2, n - 1)) - 2;

	int edge_ind = 0;
    for (int i = 0; i <= last_internal; ++i) {
        int left_child  = 2 * i + 1;
        int right_child = 2 * i + 2;

        if (left_child < total_vertices) {
            auto e = boost::add_edge(i, left_child, *g).first;
			edge_index[e] = edge_ind++;	

			if (equal_size)
			{
            	weight_map[e] = l_min; 
			} else {	
            	weight_map[e] = rng.get_random(l_min, l_max);
			}
   
     	}
       
	 	if (right_child < total_vertices) 
	 	{
            auto e = boost::add_edge(i, right_child, *g).first;
    		edge_index[e] = edge_ind++;
    			
			if (equal_size)
			{
            	weight_map[e] = l_min; 
			} else {	
            	weight_map[e] = rng.get_random(l_min, l_max);
			}
        }
    }

    return g;

}

void Binary_graph::save(void* obj)
{
	// Graph and graph data
	Graph* g = static_cast<Graph*>(obj);

    // Level detection 
    std::vector<int> levels(num_vertices(*g), 0);
    boost::breadth_first_search(*g, vertex(0, *g), 
        boost::visitor(boost::make_bfs_visitor(
            boost::record_distances(levels.data(), boost::on_tree_edge())
        ))
    );

    auto weight_map = get(boost::edge_weight, *g);
	auto edge_index = get(boost::edge_index, *g);
    auto [ei, ei_end] = edges(*g);

	// Filenames with data
	const std::string filename_pipes{"pipe_dimensions.txt"};
	const std::string filename_con{"pipe_connections.txt"};
	const std::string filename_level{"vertex_level_data.txt"};

	// Parameter file
	// Load the graph metadata
	Parameter_loader load;
	std::string fname{"graph_metadata.txt"};	
	const std::map<std::string, double> parameters = load.parameters_data(fname);

	// Save pipe and level data
    std::ofstream out_pipes(filename_pipes);
    if (!out_pipes) {
        std::cerr << "Error: could not open " << filename_pipes << "\n";
        return;
    }
 	std::ofstream out_levels(filename_level);
    if (!out_levels) {
        std::cerr << "Error: could not open " << filename_level << "\n";
        return;
    }
    int edge_id = 0;
    for (; ei != ei_end; ++ei, ++edge_id) 
	{
        auto v = target(*ei, *g); 
        int level = levels[v];   
 
        double length = weight_map[*ei];
        double radius = 0.0; 

		// 1. Save standard pipe data
        out_pipes << edge_id << " " << radius << " " << length << "\n";

		// 2. Save level data: vtx_id, edge_id, level #
        if (out_levels) {
            out_levels << v << " " << edge_id << " " << (level + 1) << "\n";
        }
    }
	out_pipes.close();
	out_levels.close();

	// Save connection data
	// Save edge connectivity (ID, source, target)
    std::ofstream out_con(filename_con);
    if (!out_con) {
        std::cerr << "Error: could not open " << filename_con << "\n";
        return;
    }

    for (edge_id = 0, ei = edges(*g).first; ei != ei_end; ++ei, ++edge_id) {
        auto u = source(*ei, *g);
        auto v = target(*ei, *g);
     	out_con << u << " "
                << v << " " 
				<< edge_id << "\n";
    }
	out_con.close();

	// Outlet vertices
 	std::vector<int> new_vertices;
    int total_vertices = num_vertices(*g);
    std::vector<int> leaves;

    // Identify leaves: vertices with out-degree 0
    for (int v = 0; v < total_vertices; ++v) {
        if (out_degree(v, *g) == 0) {
            leaves.push_back(v);
        }
    }

    std::ofstream out_vtx("outlet_vertex_id.txt");
    std::ofstream out_con_append(filename_con, std::ios::app);
    std::ofstream out_pipes_append(filename_pipes, std::ios::app);

	// Continue edge IDs
    edge_id = num_edges(*g);     

    for (int leaf : leaves) {
        int new_vtx = add_vertex(*g);
        new_vertices.push_back(new_vtx);

        auto e = add_edge(leaf, new_vtx, *g).first;
		edge_index[e] = edge_id;
        weight_map[e] = rng.get_random(parameters.at("Reactor min radius"), parameters.at("Reactor max radius"));

        // Append to connectivity
        out_con_append << leaf << " " << new_vtx << " " << edge_id  << "\n"; 
        // Append to edge properties
        out_pipes_append << edge_id << " " << weight_map[e] << " " << parameters.at("Reactor length") << "\n";

        ++edge_id;
    }

    // Save new vertices to a space-delimited single line
    if (out_vtx) {
        for (size_t i = 0; i < new_vertices.size(); ++i) {
            out_vtx << new_vertices[i];
            if (i + 1 < new_vertices.size()) out_vtx << " ";
        }
        out_vtx << "\n";
    }

	// Recompute levels on the final graph
	levels.assign(num_vertices(*g), 0);
	boost::breadth_first_search(
	    *g,
	    vertex(0, *g),
	    boost::visitor(
	        boost::make_bfs_visitor(
	            boost::record_distances(levels.data(), boost::on_tree_edge())
	        )
	    )
	);
	
	// Topologically sort the final graph
	std::vector<Graph::vertex_descriptor> topo;
	boost::topological_sort(*g, std::back_inserter(topo));
	std::reverse(topo.begin(), topo.end());
	std::ofstream out_topo("graph_topology.txt");
	
	for (auto u : topo)
	{
	    auto [ei, ei_end] = out_edges(u, *g);
	
	    for (; ei != ei_end; ++ei)
	    {
	        auto v = target(*ei, *g);
	
	        out_topo << u << " "
	                 << v << " "
	                 << edge_index[*ei] << " "  // <--- Use the actual ID, not edge_id++
	                 << levels.at(u) << "\n";
	    }
	}
}
