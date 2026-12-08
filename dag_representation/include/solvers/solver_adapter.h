#ifndef SOLVER_ADAPTER_H
#define SOLVER_ADAPTER_H

#include "../common.h"
#include "../configuration.h"
#include <armadillo>

/************************************************************** 
 * 
 * Class: Solver_adapter
 *
 * Abstract base adapter for using different
 * linear solver backends
 * 
 **************************************************************/

class Solver_adapter
{

public:
	
    virtual void setup(const Configuration& cfg) = 0;
    virtual void solve() = 0;
    virtual ~Solver_adapter() = default;

	// Armadillo getters
	virtual const arma::sp_mat& get_flow_rates() = 0;
    virtual const arma::vec& get_reactor_flow_rates() = 0; 
	virtual const arma::vec& get_pressure_distribution() = 0;

};  
#endif
