#ifndef EDGEODE_H
#define EDGEODE_H

#include <boost/numeric/odeint.hpp>

#include "common.h"
#include "reactions/reaction.h"
#include "reactions/AceticAnhydrideHydrolysis.h"

using namespace boost::numeric::odeint;

/*************************************************************** 
 * class: EdgeODE
 *
 * ODE for one edge 
 *
 **************************************************************/

class EdgeODE
{
public:
	// Type alias required by boost::numeric::odeint
    using state_type = std::vector<double>;

    EdgeODE(const Reaction& reaction, double velocity)
        : reaction_(reaction), u_(velocity)
    {}

    void operator()(const state_type &y,
                    state_type &dydx,
                    const double) const;
private:
    const Reaction& reaction_;
    double u_;
};

#endif
