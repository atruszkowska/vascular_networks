#ifndef GRAPH_TYPE_POLICY_H
#define GRAPH_TYPE_POLICY_H

#include "../common.h"
#include "../test_utils.h"

/************************************************************** 
 * 
 * Class: Graph_type_policy
 * 
 **************************************************************/

class Graph_type_policy 
{

public:

	Graph_type_policy() = default;

	// Return as void*, must cast later
    virtual void* create() = 0; 

	// For saving the data
	virtual void save(void* obj) = 0;

    virtual ~Graph_type_policy() = default;

};

#endif
