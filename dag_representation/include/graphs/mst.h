#ifndef MST_H
#define MST_H

#include <boost/graph/adjacency_list.hpp>
#include <boost/graph/dijkstra_shortest_paths.hpp>
#include <boost/range/iterator_range.hpp>
#include <vector>
#include <algorithm>

#include "processing_type_policy.h"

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

using Graph = boost::adjacency_list<
    boost::vecS,
    boost::vecS,
    boost::directedS,
    boost::no_property,
    boost::property<
        boost::edge_weight_t, double,
        boost::property<boost::edge_index_t, int>
    >
>;

class Mst : public Processing_type_policy  {

public:

	void process(void* obj) const override; 

};

#endif
