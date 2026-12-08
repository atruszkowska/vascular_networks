#include "../../include/solvers/armadillo_adapter.h"

/************************************************************** 
 * 
 * Class: Armadillo_adapter
 *
 * Adapter for using Armadillo as a linear solver.  
 * 
 **************************************************************/

void Armadillo_adapter::setup(const Configuration& cfg)
{
	const std::map<std::string, double>& parameters = cfg.get_parameters();
	const std::map<int, std::vector<double>>& pipe_dimensions = cfg.get_pipe_dimensions(); 
    const std::map<std::string, int>& pipe_connections = cfg.get_pipe_connections();
	const std::unordered_set<int>& outlet_vertices = cfg.get_outlet_vertices();
	outlet_vertices_local = outlet_vertices; 
	const int inlet_vtx = static_cast<int>(parameters.at("Inlet vtx ID"));

    auto get_connection = [&](int iv, int jv) -> std::optional<int> {
        int lo = std::min(iv, jv);
        int hi = std::max(iv, jv);

        std::ostringstream key;
        key << lo << "-" << hi;

        auto it = pipe_connections.find(key.str());
        if (it != pipe_connections.end()) {
            return it->second;
        }
        return std::nullopt; // no connection
    };

	n_vtx = static_cast<int>(parameters.at("Number of vertices"));
	mu = parameters.at("Dynamic viscosity of the fluid");

	// --- Conductance matrix G, kg/(m^4s)
	// Flags for being an inlet or an outlet vertex
	bool is_inlet = false, is_outlet = false, con_is_outlet = false;
	double g_connection = 0.0;
	std::vector<double> this_pipe = {};
 	G.set_size(n_vtx, n_vtx);
	G.zeros();

	for (int iv = 0; iv < n_vtx; ++iv)
	{
		if (iv == inlet_vtx)
		{
			is_inlet = true;
		}

		if (outlet_vertices.find(iv) != outlet_vertices.end())
		{
			is_outlet = true;
		}

		for (int jv = 0; jv < n_vtx; ++jv)
		{
			if (iv == jv) { continue; }

            if (auto pID = get_connection(iv, jv)) 
			{

				// Compute g_ij
				this_pipe = pipe_dimensions.at(*pID);
			
				g_connection = MICRO_PI*std::pow(this_pipe.at(0), 4)/(128*mu*this_pipe.at(1));
				if (outlet_vertices.find(jv) != outlet_vertices.end())
				{
					con_is_outlet = true;
				}

				// Assign the entries
				if (is_inlet || is_outlet)
				{
					G(jv, iv) = g_connection; 
				} else if (con_is_outlet) {
					G(iv, jv) = g_connection; 
				} else {
					G(iv, jv) = g_connection;
					G(jv, iv) = g_connection; 
				}
			}	
			con_is_outlet = false;
		}
	
		is_inlet = false;
		is_outlet = false;
	}

	// --- Degree matrix
	arma::SpMat<double> D = arma::sp_mat(n_vtx, n_vtx);
	for (int iv = 0; iv < n_vtx; ++iv)
	{
		if ((iv == inlet_vtx) || (outlet_vertices.find(iv) != outlet_vertices.end()))
		{
			continue;
		}

		for (int jv = 0; jv < n_vtx; ++jv)
		{
			if ((iv == jv) || (equal_floats<double>(G(iv, jv), 0.0, tol))) 
			{ 
				continue; 
			}
			D(iv, iv) += G(iv, jv);
		}
	}

	// --- Final matrix
	L = D - G;

	// --- Final RHS
	p = arma::zeros<arma::vec>(n_vtx);
	p_in = parameters.at("Inlet pressure");
	p_out = parameters.at("Outlet pressure");
	// Insert boundary elements into RHS and corresponding entries in L
	for (int iv = 0; iv < n_vtx; ++iv)
	{
		if (iv == inlet_vtx) 
		{
			L(iv, iv) = 1;
			p(iv) = p_in;
			continue;
		}
		if (outlet_vertices.find(iv) != outlet_vertices.end())
		{
			L(iv, iv) = 1;
			p(iv) = p_out;
			continue;
		}
	}
}

void Armadillo_adapter::solve()
{
	// Find the pressure distribution (solve Lx = p)
	x = arma::spsolve(L, p, "superlu");
	// Compute flow rates and collect outlet flow rates
	Q.set_size(n_vtx, n_vtx);
	Q_out.set_size(outlet_vertices_local.size());
	Q_out.zeros();
	// Rows are from and columns are to
	// e.g. 1, 2 is from 1 to 2 
	int v_out_i = 0;
	for (int iv = 0; iv < n_vtx; ++iv)
	{
		for (int jv = 0; jv < n_vtx; ++jv)
		{
			if (!equal_floats<double>(G(iv, jv), 0.0, tol))
			{
				if (x(iv) > x(jv)) 
				{ 
					Q(iv, jv) = -G(iv, jv)*(x(jv) - x(iv));
 					if (outlet_vertices_local.find(jv) != outlet_vertices_local.end())
					{
						Q_out(v_out_i) = Q(iv, jv);
						++v_out_i;	
					}
				} else {
					Q(jv, iv) = -G(iv, jv)*(x(iv) - x(jv));
				}
			} 
		}
	}
}
