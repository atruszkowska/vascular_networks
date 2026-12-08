#ifndef OPEN_OCTAGON_H
#define OPEN_OCTAGON_H

#include <boost/graph/adjacency_list.hpp>
#include <boost/graph/graph_traits.hpp>
#include <boost/range/iterator_range.hpp>
#include <boost/graph/breadth_first_search.hpp>
#include <boost/graph/visitors.hpp>

#include "../parameter_loader.h"
#include "../rng.h"
#include "graph_type_policy.h"

/************************************************************** 
 * 
 * Class: Open_octagon 
 *
 * Graph that bifurcates at every vertex, creating an open ring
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

class Open_octagon : public Graph_type_policy  {

public:

	void* create() override; 
	void save(void* obj) override;	

protected:

	// Random distribution generator
	RNG rng;

};

#endif
