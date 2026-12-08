#include "../include/solver_factory.h"

std::unique_ptr<Solver_adapter> Solver_factory::create(const std::string& name) 
{
    if (name == "Armadillo") 
	{
        return std::make_unique<Armadillo_adapter>();
    }
    else 
	{
        throw std::invalid_argument("Unknown solver: " + name);
    }
}

