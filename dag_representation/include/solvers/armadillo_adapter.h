#ifndef ARMADILLO_ADAPTER_H
#define ARMADILLO_ADAPTER_H

#include "../common.h"
#include <unordered_set>
#include <armadillo>

#include "solver_adapter.h"
#include "../utils.h"

/************************************************************** 
 * 
 * Class: Armadillo_adapter
 *
 * Adapter for using Armadillo as a linear solver.  
 *
 **************************************************************/

class Armadillo_adapter : public Solver_adapter 
{

public:

    void setup(const Configuration& cfg) override;
    void solve() override; 

	const arma::sp_mat& get_flow_rates() override { return Q; }
	const arma::vec& get_reactor_flow_rates() override { return Q_out; }
	const arma::vec& get_pressure_distribution() override { return x; }	

private:

	// Number of vertices
	int n_vtx = 0;

	// Pressure at the inlet to the network
	double p_in = 0.0;
	// Outlet pressure (exit of microreactors)
	double p_out = 0.0;

	// Fluid properties
	// Density
	double rho = 0.0;
	// Dynamic viscosity
	double mu = 0.0;

	// Float comparison tolerance
	const double tol = 1e-16;

	// IDs of outlet vertices
	std::unordered_set<int> outlet_vertices_local;

	// Matrices and vetors
	arma::sp_mat L;
	arma::sp_mat G;
	arma::vec p, x;
	arma::sp_mat Q;
	// Flow rates through the reactors
	// Index 0 - 1st reactor, 1 - 2nd etc.
	arma::vec Q_out;
};

#endif
