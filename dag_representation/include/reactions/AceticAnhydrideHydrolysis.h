#ifndef ACETIC_ANHYDRIDE_HYDROLYSIS_H
#define ACETIC_ANHYDRIDE_HYDROLYSIS_H

#include "reaction.h"

class AceticAnhydrideHydrolysis : public Reaction
{
private:

    // Arrhenius parameters
    static constexpr double k0_ = 1.98e4;      // m^3/(mol*s)
    static constexpr double Ea_ = 7.10e4;      // J/mol
    static constexpr double R_  = 8.314;       // J/(mol*K)

    // Molecular weights (kg/kmol)
    static constexpr double MW_WATER_ = 18.015;
    static constexpr double MW_AA_    = 102.089;
    static constexpr double MW_ACID_  = 60.052;

    // Densities (kg/m^3)
    static constexpr double RHO_WATER_ = 1000.0;
    static constexpr double RHO_AA_    = 1082.0;
    static constexpr double RHO_ACID_  = 1049.0;

    // Viscosities (Pa*s)
    static constexpr double MU_WATER_ = 1.00e-3;
    static constexpr double MU_AA_    = 8.50e-4;
    static constexpr double MU_ACID_  = 1.22e-3;

public:

    size_t number_of_species() const override;

    std::string species_name(size_t i) const override;

    double molecular_weight(size_t i) const override;

    double density(size_t species,
                   double temperature) const override;

    double viscosity(size_t species,
                     double temperature) const override;

    double heat_capacity(size_t species,
                         double temperature) const override;

    std::vector<double> mole_fractions(
        const std::vector<double>& concentrations) const override;

    double mixture_density(
        const std::vector<double>& concentrations,
        double temperature,
        bool reuse_fractions) const override;

    double mixture_viscosity(
        const std::vector<double>& concentrations,
        double temperature,
        bool reuse_fractions) const override;

    double mixture_heat_capacity(
        const std::vector<double>& concentrations,
        double temperature,
        bool reuse_fractions) const override;

    double reaction_rate(
        const std::vector<double>& concentrations,
        double temperature) const override;

    double rate_constant(
        double temperature) const override;

    double heat_of_reaction() const override;

    std::vector<double> stoichiometric_coefficients()
        const override;
};

#endif
