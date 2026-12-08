#ifndef SOLVER_FACTORY_H
#define SOLVER_FACTORY_H

#include "common.h"
#include "solvers/armadillo_adapter.h"

class Solver_adapter;

/************************************************************** 
 * 
 * Class: Solver_factory
 *
 * Factory class for creating an existing solver backend 
 * 
 **************************************************************/

class Solver_factory 
{

public:

	std::unique_ptr<Solver_adapter> create(const std::string& name);

};

#endif
