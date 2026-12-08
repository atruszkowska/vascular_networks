#ifndef GRAPHS_H
#define GRAPHS_H

#include <queue>

#include "binary_graph.h"
#include "no_processing.h"
#include "dense_graph.h"
#include "open_octagon.h"
#include "lattice.h"
#include "mst.h"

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

#endif
