#ifndef REACTION_H
#define REACTION_H

#include "../common.h"
#include "../configuration.h"
#include <string>

/**************************************************************
 *
 * Class: Reaction
 *
 * Abstract base class defining the thermophysical properties,
 * reaction kinetics, and mixture-property models required by
 * the reactive transport solver.
 *
 * Derived classes represent specific chemical reactions
 * (e.g. acetic anhydride hydrolysis, Haber-Bosch synthesis).
 *
 **************************************************************/

class Reaction
{
public:

    virtual ~Reaction() = default;

    /**********************************************************
     * Species information
     **********************************************************/

    virtual size_t number_of_species() const = 0;

	// Map Fixed species index number as size_t : name
    virtual std::string species_name(size_t i) const = 0;

	// Map Fixed species index number as size_t : molecular weight
    virtual double molecular_weight(size_t i) const = 0;

    /**********************************************************
     * Pure-species properties
     **********************************************************/

    virtual double density(size_t species,
                           double temperature) const = 0;

    virtual double viscosity(size_t species,
                             double temperature) const = 0;

    virtual double heat_capacity(size_t species,
                                 double temperature) const = 0;

    /**********************************************************
     * Mixture properties
     **********************************************************/

    virtual std::vector<double> mole_fractions(
            const std::vector<double>& concentrations) const = 0;

    virtual double mixture_density(
            const std::vector<double>& concentrations,
            const double temperature, const bool reuse_fractions) const = 0;

    virtual double mixture_viscosity(
            const std::vector<double>& concentrations,
            const double temperature, const bool reuse_fractions) const = 0;

    virtual double mixture_heat_capacity(
            const std::vector<double>& concentrations,
            const double temperature, const bool reuse_fractions) const = 0;

    /**********************************************************
     * Reaction kinetics
     **********************************************************/

    virtual double reaction_rate(
            const std::vector<double>& concentrations,
            double temperature) const = 0;

    virtual double rate_constant(
            double temperature) const = 0;

    virtual double heat_of_reaction() const = 0;

    /**********************************************************
     * Stoichiometry
     **********************************************************/

    virtual std::vector<double> stoichiometric_coefficients() const = 0;

};

#endif
