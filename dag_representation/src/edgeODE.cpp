#include "../include/edgeODE.h"

/*************************************************************** 
 * class: EdgeODE
 *
 * ODE for one edge 
 *
 **************************************************************/

void EdgeODE::operator()(const state_type &y,
                 state_type &dydx,
                 const double) const
{
    // State vector
    std::vector<double> C =
    {
	    std::max(0.0, y[0]),   // Water
	    std::max(0.0, y[1]),   // Acetic anhydride
	    std::max(0.0, y[2])    // Acetic acid
    };

    double T = y[3];

	bool reuse_fractions = false;
    double r   = reaction_.reaction_rate(C, T);
    double rho = reaction_.mixture_density(C, T, reuse_fractions);
    double Cp  = reaction_.mixture_heat_capacity(C, T, reuse_fractions);

    auto nu = reaction_.stoichiometric_coefficients();

    // Species equations
    for(size_t i = 0; i < 3; ++i)
	{
        dydx[i] = nu[i] * r / u_;
	}

    // Energy equation
    dydx[3] =
        (-reaction_.heat_of_reaction()) * r /
        (rho * Cp * u_);
}
