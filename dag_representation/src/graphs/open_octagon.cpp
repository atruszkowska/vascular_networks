#include "../../include/graphs/open_octagon.h"

/************************************************************** * Class: Open_octagon
 * * Implements a 5-point "Potkovica" manifold unit that branches 
 * into a binary tree hierarchy with terminal reactors.
 * Includes full level detection and reactor appending.
 **************************************************************/

void* Open_octagon::create() 
{
    Parameter_loader load;
    std::string fname{"graph_metadata.txt"};	
    const std::map<std::string, double> parameters = load.parameters_data(fname);

    const int n = static_cast<int>(parameters.at("Number of levels"));
    double l_min = parameters.at("Shortest pipe");
    double l_max = parameters.at("Longest pipe");
    
    Graph* g = new Graph();
    auto weight_map = boost::get(boost::edge_weight, *g);

    int total_logical_units = static_cast<int>(std::pow(2, n)) - 1;

    // PHASE 1: Core Skeleton (5 points per logical unit)
    int core_vertices = total_logical_units * 5;
    for (int i = 0; i < core_vertices; ++i) {
        boost::add_vertex(*g);
    }

    auto get_core_v = [](int unit_idx, int internal_idx) { 
        return (unit_idx * 5) + internal_idx; 
    };

    for (int i = 0; i < total_logical_units; ++i) {
        // Manifold: 0(Inlet), 1&3(Shoulders), 2&4(Extensions)
        auto e1 = boost::add_edge(get_core_v(i, 0), get_core_v(i, 1), *g).first;
        auto e2 = boost::add_edge(get_core_v(i, 0), get_core_v(i, 3), *g).first;
        auto e3 = boost::add_edge(get_core_v(i, 1), get_core_v(i, 2), *g).first;
        auto e4 = boost::add_edge(get_core_v(i, 3), get_core_v(i, 4), *g).first;

        weight_map[e1] = weight_map[e2] = weight_map[e3] = weight_map[e4] = l_min;

        // Tree Linkages
        int left_child = 2 * i + 1;
        int right_child = 2 * i + 2;

        if (left_child < total_logical_units) {
            auto e_l = boost::add_edge(get_core_v(i, 2), get_core_v(left_child, 0), *g).first;
            weight_map[e_l] = rng.get_random(l_min, l_max);
        }
        if (right_child < total_logical_units) {
            auto e_r = boost::add_edge(get_core_v(i, 4), get_core_v(right_child, 0), *g).first;
            weight_map[e_r] = rng.get_random(l_min, l_max);
        }
    }

    return g;
}

void Open_octagon::save(void* obj)
{
    Graph* g = static_cast<Graph*>(obj);
    auto weight_map = get(boost::edge_weight, *g);

    // 1. Level Detection (Matching Binary_graph functionality)
    std::vector<int> levels(num_vertices(*g), 0);
    boost::breadth_first_search(*g, vertex(0, *g), 
        boost::visitor(boost::make_bfs_visitor(
            boost::record_distances(levels.data(), boost::on_tree_edge())
        ))
    );

    Parameter_loader load;
    const std::map<std::string, double> parameters = load.parameters_data("graph_metadata.txt");

    const std::string filename_pipes{"pipe_dimensions.txt"};
    const std::string filename_con{"pipe_connections.txt"};
    const std::string filename_level{"vertex_level_data.txt"};

    std::ofstream out_pipes(filename_pipes);
    std::ofstream out_con(filename_con);
    std::ofstream out_levels(filename_level);

    // 2. Save Core connections and Levels
    auto [ei, ei_end] = edges(*g);
    int edge_id = 0;
    for (; ei != ei_end; ++ei, ++edge_id) {
        auto u = source(*ei, *g);
        auto v = target(*ei, *g);
        
        // Save Connectivity
        out_con << u << " " << v << " " << edge_id << "\n";
        
        // Save Dimensions (ID, Radius, Length)
        out_pipes << edge_id << " 0.0 " << weight_map[*ei] << "\n";

        // Save Level Data (vtx_id, edge_id, level #)
        out_levels << v << " " << edge_id << " " << (levels[v] + 1) << "\n";
    }
    out_pipes.close();
    out_con.close();
    out_levels.close();

    // 3. Identify and Append Reactors
    int n = static_cast<int>(parameters.at("Number of levels"));
    int total_units = static_cast<int>(std::pow(2, n)) - 1;
    std::vector<int> reactor_ids;

    std::ofstream out_con_app(filename_con, std::ios::app);
    std::ofstream out_pipes_app(filename_pipes, std::ios::app);
    std::ofstream out_vtx("outlet_vertex_id.txt");

    for (int i = 0; i < total_units; ++i) {
        // Manifold units have out-degree 0 at points 1, 2, 3, and 4 if they are leaves
        int attachments[] = {1, 2, 3, 4};
        for (int j = 0; j < 4; ++j) {
            int leaf = (i * 5) + attachments[j];
            
            // Only add reactors to points that have no outgoing edges (actual leaves)
            if (out_degree(leaf, *g) == 0) {
                int new_vtx = add_vertex(*g);
                reactor_ids.push_back(new_vtx);

                add_edge(leaf, new_vtx, *g);
                double r_rand = rng.get_random(parameters.at("Reactor min radius"), 
                                               parameters.at("Reactor max radius"));
                
                out_con_app << leaf << " " << new_vtx << " " << edge_id << "\n";
                out_pipes_app << edge_id << " " << r_rand << " " << parameters.at("Reactor length") << "\n";
                edge_id++;
            }
        }
    }

    // 4. Save outlet list
    if (out_vtx) {
        for (size_t i = 0; i < reactor_ids.size(); ++i) {
            out_vtx << reactor_ids[i] << (i + 1 < reactor_ids.size() ? " " : "");
        }
        out_vtx << "\n";
    }
    out_vtx.close();
}
