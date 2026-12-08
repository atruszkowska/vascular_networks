#include "../../include/graphs/mst.h"

/************************************************************** 
 * 
 * Class: Mst 
 *
 * Modifies the graph using the minimum spanning tree 
 *	algorithm
 *
 * Uses BGL 
 * 
 **************************************************************/

void Mst::process(void* obj) const {
    Graph* g = static_cast<Graph*>(obj);

    // 1. Standard Dijkstra to find shortest paths from Source 0
    int original_v = boost::num_vertices(*g);
    std::vector<Graph::vertex_descriptor> pred(original_v);
    std::vector<double> dist(original_v);
    boost::dijkstra_shortest_paths(*g, 0,
        boost::predecessor_map(&pred[0]).distance_map(&dist[0]));

    // 2. Identify all vertices actually used in the MST
    std::set<Graph::vertex_descriptor> active_vertices;
    for (auto v : boost::make_iterator_range(boost::vertices(*g))) {
        // Only consider nodes that are endpoints (out_degree 0) and reachable
        if (boost::out_degree(v, *g) == 0 && v != 0 && dist[v] != std::numeric_limits<double>::max()) {
            Graph::vertex_descriptor u = v;
            while (u != 0) {
                active_vertices.insert(u);
                u = pred[u];
            }
        }
    }
    active_vertices.insert(0); // Ensure root is included

    // 3. Sort vertices by their distance (level) to ensure Parent ID < Child ID
    std::vector<Graph::vertex_descriptor> sorted_v(active_vertices.begin(), active_vertices.end());
    std::sort(sorted_v.begin(), sorted_v.end(), [&](int a, int b) {
        return dist[a] < dist[b];
    });

    // 4. Rebuild graph with contiguous IDs following the sorted order
    Graph new_g;
    std::map<Graph::vertex_descriptor, Graph::vertex_descriptor> old_to_new;

    for (auto old_v : sorted_v) {
        old_to_new[old_v] = boost::add_vertex(new_g);
    }

    // 5. Add edges using the new remapped contiguous IDs
    auto edge_id = 0;
	auto edge_index = get(boost::edge_index, new_g);
    for (auto old_u : sorted_v) {
        if (old_u == 0) continue;
        Graph::vertex_descriptor old_p = pred[old_u];
        
        Graph::vertex_descriptor new_u = old_to_new[old_u];
        Graph::vertex_descriptor new_p = old_to_new[old_p];

        auto e_orig = boost::edge(old_p, old_u, *g).first;
        double w = boost::get(boost::edge_weight, *g, e_orig);
		auto e = boost::add_edge(new_p, new_u, w, new_g).first;
		edge_index[e] = edge_id++;
    }

    *g = std::move(new_g);
}
