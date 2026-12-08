#include "../include/dag.h"

/*************************************************************** 
 * class: Dag
 *
 * Class for constructing and maintaining a directed acyclic
 * graph 
 *
 **************************************************************/

// Make a raw adjacenct list of Vertex objects from a connectivity dict
void Dag::construct_raw_dag(std::map<std::string, int>& connections)
{
	// Position of the "-" delimiter
	std::string::size_type hpos = 0;
	// Key 
	std::string key;
	// IDs of the two connected vertices
	int vID_1 = 0, vID_2 = 0;

	for (const auto& vtx_pair : connections) 
	{
		key = vtx_pair.first;
		hpos = key.find("-");
		if (hpos == std::string::npos)
		{
			throw std::invalid_argument("Ill formatted entry in connections map - missing hyphen");
		}
		vID_1 = std::stoi(key.substr(0, hpos));		
		vID_2 = std::stoi(key.substr(hpos+1));

		// Key is the current vertex ID and values is a vector of Vertex object for each 
		// connection; key is the pointing vertex and values are pointed to
		if (raw_dag.count(vID_1) == 0) 
		{	
			raw_dag.emplace(std::make_pair(vID_1, std::vector<Vertex>{Vertex(vID_2)}));
		} else {
			raw_dag.at(vID_1).push_back(Vertex(vID_2));
		}		
	} 			
}
