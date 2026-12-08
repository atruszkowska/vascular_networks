#ifndef VERTEX_H
#define VERTEX_H

#include <string>
#include "common.h"

/*************************************************************** 
 * class: Vertex
 *
 * A single vertex of a graph
 **************************************************************/

struct Vertex 
{
	//
	// Constructors
	//

	Vertex(const int _ID) : ID(_ID) { }	
	Vertex() = default;

	//
	// Attributes
	//

	int ID = -1;
/*	std::string color = "white"; 
	double dist = 1e10;
	int parent_ID = -1;
	double weight = 1.0;
	int f = -1;
*/
};

#endif
