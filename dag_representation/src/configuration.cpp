#include "../include/configuration.h"

/*************************************************************** 
 * class: Configuration
 *
 * Class that collects, stores, and provides access to 
 * various configuration data  
 *
 **************************************************************/

// Compute and cache all structurally incoming connections (source vertex and edge IDs)
void Configuration::compute_incoming_connections()
{
    incoming_connections.clear();

    // Hoist variables out of the loop body to avoid re-allocation on the stack frame
    std::size_t dash_pos = 0;
    int source_vtx = 0;
    int target_vtx = 0;

    for (const auto& [key, edge_id] : pipe_connections)
    {
        std::string_view sv(key);
        dash_pos = sv.find('-');
        
        if (dash_pos != std::string_view::npos)
        {
            std::string_view source_sv = sv.substr(0, dash_pos);
            std::string_view target_sv = sv.substr(dash_pos + 1);

            std::from_chars(source_sv.data(), source_sv.data() + source_sv.size(), source_vtx);
            std::from_chars(target_sv.data(), target_sv.data() + target_sv.size(), target_vtx);

            // try_emplace avoids redundant map lookups during insertion
            auto [it, inserted] = incoming_connections.try_emplace(target_vtx);
            it->second.push_back(std::vector<int>{source_vtx, edge_id});
        }
    }
}
