#include "../../include/graphs/lattice.h"

/************************************************************** * * Class: Lattice
 * * Graph with a single source vertex connecting to an n x 2000 grid.
 * Includes full level detection and reactor appending.
 **************************************************************/

void* Lattice::create() 
{
    Parameter_loader load;
    std::string fname{"graph_metadata.txt"};	
    const std::map<std::string, double> parameters = load.parameters_data(fname);

    const int n_rows = static_cast<int>(parameters.at("Number of levels"));
    const int n_cols = 2000;
    
    double l_min = parameters.at("Shortest pipe");
    double l_max = parameters.at("Longest pipe");
    bool equal_size = float_equality<double>(l_min, l_max, 1e-8);

    Graph* g = new Graph();

    // 1. Create Source Vertex (Index 0)
    int source_node = boost::add_vertex(*g);

    // 2. Create Grid Vertices (Indices 1 to N*2000)
    int grid_offset = 1;
    for (int i = 0; i < (n_rows * n_cols); ++i) {
        boost::add_vertex(*g);
    }

    auto weight_map = boost::get(boost::edge_weight, *g);
    auto get_idx = [&](int r, int c) { return grid_offset + (r * n_cols + c); };

    // 3. Connect Source to Grid Origin (0,0)
    auto e_src = boost::add_edge(source_node, get_idx(0, 0), *g).first;
    weight_map[e_src] = equal_size ? l_min : rng.get_random(l_min, l_max);

    // 4. Build Unidirectional Grid
    for (int r = 0; r < n_rows; ++r) {
        for (int c = 0; c < n_cols; ++c) {
            int u = get_idx(r, c);

            // Horizontal (Right)
            if (c + 1 < n_cols) {
                int v_horiz = get_idx(r, c + 1);
                auto e = boost::add_edge(u, v_horiz, *g).first;
                weight_map[e] = equal_size ? l_min : rng.get_random(l_min, l_max);
            }

            // Vertical (Down)
            if (r + 1 < n_rows) {
                int v_vert = get_idx(r + 1, c);
                auto e = boost::add_edge(u, v_vert, *g).first;
                weight_map[e] = equal_size ? l_min : rng.get_random(l_min, l_max);
            }
        }
    }

   return g;
}

void Lattice::save(void* obj)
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
    std::string fname{"graph_metadata.txt"};	
    const std::map<std::string, double> parameters = load.parameters_data(fname);

    const std::string filename_pipes{"pipe_dimensions.txt"};
    const std::string filename_con{"pipe_connections.txt"};
    const std::string filename_level{"vertex_level_data.txt"};

    std::ofstream out_pipes(filename_pipes);
    std::ofstream out_con(filename_con);
    std::ofstream out_levels(filename_level);

    int edge_id = 0;
    auto [ei, ei_end] = edges(*g);
    for (; ei != ei_end; ++ei, ++edge_id) {
        auto u = source(*ei, *g);
        auto v = target(*ei, *g);
        
        // Save Dimensions
        out_pipes << edge_id << " 0.0 " << weight_map[*ei] << "\n";
        
        // Save Connectivity
        out_con << u << " " << v << " " << edge_id << "\n";
        
        // Save Level Data (vtx_id, edge_id, level #)
        out_levels << v << " " << edge_id << " " << (levels[v] + 1) << "\n";
    }
    out_pipes.close();
    out_con.close();
    out_levels.close();

    // 2. Identify Leaf Boundary Vertices (Last Row and Last Column)
    const int n_rows = static_cast<int>(parameters.at("Number of levels"));
    const int n_cols = 2000;
    std::set<int> leaf_set;
    for (int r = 0; r < n_rows; ++r) leaf_set.insert(1 + (r * n_cols + (n_cols - 1)));
    for (int c = 0; c < n_cols; ++c) leaf_set.insert(1 + ((n_rows - 1) * n_cols + c));

    // 3. Append Reactors
    std::vector<int> new_vertices;
    std::ofstream out_vtx("outlet_vertex_id.txt");
    std::ofstream out_con_app(filename_con, std::ios::app);
    std::ofstream out_pipes_app(filename_pipes, std::ios::app);

    for (int leaf : leaf_set) {
        int new_vtx = add_vertex(*g);
        new_vertices.push_back(new_vtx);

        add_edge(leaf, new_vtx, *g);
        double rand_rad = rng.get_random(parameters.at("Reactor min radius"), parameters.at("Reactor max radius"));
        
        out_con_app << leaf << " " << new_vtx << " " << edge_id << "\n";
        out_pipes_app << edge_id << " " << rand_rad << " " << parameters.at("Reactor length") << "\n";
        
        ++edge_id;
    }

    for (size_t i = 0; i < new_vertices.size(); ++i) {
        out_vtx << new_vertices[i] << (i + 1 < new_vertices.size() ? " " : "");
    }
    out_vtx << "\n";
}
