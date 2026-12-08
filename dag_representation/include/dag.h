#ifndef DAG_H
#define DAG_H

#include "dag.h"
#include "vertex.h"
#include "common.h"

/*************************************************************** 
 * class: Dag
 *
 * Class for constructing and maintaining a directed acyclic
 * graph 
 *
 **************************************************************/

class Dag 
{
public:

	//
	// Constructors
	//
	
	/// Default constructor 
	Dag() = default;

	//
	// Functionality 
	//	

	/// Make a raw adjacenct list of Vertex objects from a connectivity dict 
	void construct_raw_dag(std::map<std::string, int>&); 

	//
	// Getters
	//

	const std::map<int, std::vector<Vertex>>& get_raw_dag() { return raw_dag; };	
	//
	// Destructor
	//
	
	~Dag() = default;

private:

	// Unsorted DAG (adjacency list)
	std::map<int, std::vector<Vertex>> raw_dag;

};

#endif
