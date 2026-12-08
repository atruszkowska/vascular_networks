#ifndef GRAPH_API_H
#define GRAPH_API_H

#include "graphs.h"

/************************************************************** 
 * 
 * Class: Graph_api
 *
 * Low-level interface for handling graphs and graph operations
 * 
 **************************************************************/

class Graph_api
{

public:

    Graph_api(std::unique_ptr<Graph_type_policy> objPolicy,
        std::unique_ptr<Processing_type_policy> algoPolicy)
        : objPolicy_(std::move(objPolicy)),
          algoPolicy_(std::move(algoPolicy)) {}

	// Make the graph (not const because of RNG class) 
    void* create()  
	{
        return objPolicy_->create();
    }

	// Additional processing
    void process(void* obj) const 
	{
        algoPolicy_->process(obj);
    }

	// Saving required data to file	
	void save(void* obj)
	{
		objPolicy_->save(obj);
	}

private:

    std::unique_ptr<Graph_type_policy> objPolicy_;
    std::unique_ptr<Processing_type_policy> algoPolicy_;

};

#endif
