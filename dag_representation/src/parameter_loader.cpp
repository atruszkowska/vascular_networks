#include "../include/parameter_loader.h"

/*************************************************************** 
 * class: Parameter_loader
 *
 * Loads and packages various sets of settings needed by
 * the models 
 **************************************************************/

//
// Loading functionality
//	

// Read paramter file as a map for files with a form // Description : Value
std::map<std::string, double> Parameter_loader::parameters_data(const std::string& infile)
{
	File_handler file(infile);
	std::fstream &in = file.get_stream();
	std::string line;

	std::map<std::string, double> parameters;

	std::string tag = {}, word = {};

	while (std::getline(in, line)){

		std::istringstream data_row(line);

		// If a comment with a tag, save all words
		if (line.find("//") != std::string::npos){
			// Skip the // entry and blank line,
			// then collect the rest
			data_row >> word;
			while (data_row >> word)
				tag += (word + " ");
			// Remove the extra blank character
			if (!tag.empty())
				tag.pop_back();
			continue;
		}

		// If not - collect the number, make a map entry,
		// and reset the tag
		data_row >> word;
		parameters[tag] = std::stod(word);
		tag.clear();

	}
	return parameters;
}

// Read pipe IDs and dimensions from a file fname, one pipe per line
std::map<int, std::vector<double>> Parameter_loader::pipe_dimensions(std::string& fname)
{
	// Key: pipe ID, value: radius and length
	std::map<int, std::vector<double>> dimensions;
	
	// Read the data as a nested vector of doubles	
	Micro_IO mu_io(fname);
	std::vector<std::vector<double>> file_content = mu_io.read_vector<double>();
	
	// Process the file content to form the map
	for (const auto& line : file_content)
	{
		// No repetitions
		dimensions.emplace(std::make_pair(static_cast<int>(line.at(0)), 
				std::vector<double>{line.at(1), line.at(2)}));	
	}

	return dimensions;	
}

// Read IDs of connected vertices and pipe IDs that connect them from file fname, one connection per line  
std::map<std::string, int> Parameter_loader::vertex_connectivity(std::string& fname)
{
	// Key: a string vertex with lower ID - vertex with higher ID (numeric comparison) 
	// value: ID of connecting pipe
	std::map<std::string, int> connections;
	
	// Read the data as a nested vector of doubles	
	Micro_IO mu_io(fname);
	std::vector<std::vector<double>> file_content = mu_io.read_vector<double>();
	
	// Process the file content to form the map
	int ID_1 = 0, ID_2 = 0;
	std::string key;
	for (const auto& line : file_content)
	{
		// Make the key
		ID_1 = static_cast<int>(line.at(0));
		ID_2 = static_cast<int>(line.at(1));
		
		key = ID_1 < ID_2 ? (std::to_string(ID_1) + "-" + std::to_string(ID_2)) : (std::to_string(ID_2) + "-" + std::to_string(ID_1));

		// No repetitions
		connections.emplace(std::make_pair(key, static_cast<int>(line.at(2))));	
	}

	return connections;
}

// Read IDs of vertices that are outlets, one ID per line of file
std::unordered_set<int> Parameter_loader::outlet_vertices(std::string& fname)
{
	std::unordered_set<int> outlet_vtx_ids;

	// Read the data as a nested vector	
	Micro_IO mu_io(fname);
	std::vector<std::vector<int>> file_content = mu_io.read_vector<int>();

	// Then convert to an unordered set
	outlet_vtx_ids.insert(file_content.at(0).begin(), file_content.at(0).end());

	return outlet_vtx_ids;
}

// Read the graph topology file and group edges safely by level
std::map<int, std::vector<std::vector<int>>> Parameter_loader::topology_data(const std::string& fname)
{
	std::map<int, std::vector<std::vector<int>>> topology_by_level;

	File_handler file(fname);
	std::fstream &in = file.get_stream();
	
	int u = 0, v = 0, edge_id = 0, level = 0;

	while (in >> u >> v >> edge_id >> level)
	{
		auto it = topology_by_level.find(level);
		
		if (it == topology_by_level.end())
		{
			// First occurrence of this level: insert new key with the first sub-vector
			topology_by_level.insert(std::make_pair(level, std::vector<std::vector<int>>{{u, v, edge_id}}));
		}
		else
		{
			// Level already exists: safely access via .at() and push back the edge data
			topology_by_level.at(level).push_back(std::vector<int>{u, v, edge_id});
		}
	}

	return topology_by_level;
}
