#include "../../include/reactions/AceticAnhydrideHydrolysis.h"

#include <cmath>
#include <stdexcept>

size_t AceticAnhydrideHydrolysis::number_of_species() const
{
    return 3;
}

std::string
AceticAnhydrideHydrolysis::species_name(size_t i) const
{
    switch(i)
    {
        case 0: return "Water";
        case 1: return "AceticAnhydride";
        case 2: return "AceticAcid";
        default:
            throw std::out_of_range("Invalid species index");
    }
}

double
AceticAnhydrideHydrolysis::molecular_weight(size_t i) const
{
    switch(i)
    {
        case 0: return MW_WATER_;
        case 1: return MW_AA_;
        case 2: return MW_ACID_;
        default:
            throw std::out_of_range("Invalid species index");
    }
}

double
AceticAnhydrideHydrolysis::density(
    size_t species,
    double temperature) const
{
    (void)temperature;

    switch(species)
    {
        case 0: return RHO_WATER_;
        case 1: return RHO_AA_;
        case 2: return RHO_ACID_;
        default:
            throw std::out_of_range("Invalid species index");
    }
}

double
AceticAnhydrideHydrolysis::viscosity(
    size_t species,
    double temperature) const
{
    (void)temperature;

    switch(species)
    {
        case 0: return MU_WATER_;
        case 1: return MU_AA_;
        case 2: return MU_ACID_;
        default:
            throw std::out_of_range("Invalid species index");
    }
}

double
AceticAnhydrideHydrolysis::heat_capacity(
    size_t species,
    double T) const
{
    double A, B, C, D;

    switch(species)
    {
        case 0:     // Water
            A = 92.053;
            B = -3.995e-2;
            C = -2.211e-4;
            D = 5.347e-7;
            break;

        case 1:     // Acetic Anhydride
            A = 71.831;
            B = 8.888e-1;
            C = -2.653e-3;
            D = 3.350e-6;
            break;

        case 2:     // Acetic Acid
            A = -18.944;
            B = 1.0971;
            C = -2.892e-3;
            D = 2.93e-6;
            break;

        default:
            throw std::out_of_range("Invalid species index");
    }

    return A
         + B*T
         + C*T*T
         + D*T*T*T;
}

std::vector<double>
AceticAnhydrideHydrolysis::mole_fractions(
    const std::vector<double>& C) const
{
    double Ctot = 0.0;

    for(double c : C)
        Ctot += c;

    std::vector<double> x(3);

    for(size_t i = 0; i < 3; ++i)
        x[i] = C[i] / Ctot;

    return x;
}

double
AceticAnhydrideHydrolysis::mixture_density(
    const std::vector<double>& C,
    double temperature,
    bool reuse_fractions) const
{
    (void)temperature;
    (void)reuse_fractions;

    auto x = mole_fractions(C);

    return x[0]*RHO_WATER_
         + x[1]*RHO_AA_
         + x[2]*RHO_ACID_;
}

double
AceticAnhydrideHydrolysis::mixture_viscosity(
    const std::vector<double>& C,
    double temperature,
    bool reuse_fractions) const
{
    (void)temperature;
    (void)reuse_fractions;

    auto x = mole_fractions(C);

    double ln_mu =
          x[0]*std::log(MU_WATER_)
        + x[1]*std::log(MU_AA_)
        + x[2]*std::log(MU_ACID_);

    return std::exp(ln_mu);
}

double
AceticAnhydrideHydrolysis::mixture_heat_capacity(
    const std::vector<double>& C,
    double T,
    bool reuse_fractions) const
{
    (void)reuse_fractions;

    auto x = mole_fractions(C);

    return x[0]*heat_capacity(0,T)
         + x[1]*heat_capacity(1,T)
         + x[2]*heat_capacity(2,T);
}

double
AceticAnhydrideHydrolysis::rate_constant(
    double T) const
{
    return k0_ * std::exp(-Ea_/(R_*T));
}

double
AceticAnhydrideHydrolysis::reaction_rate(
    const std::vector<double>& C,
    double T) const
{
    double CW  = C[0];
    double CAA = C[1];

    return rate_constant(T) * CW * CAA;
}

double
AceticAnhydrideHydrolysis::heat_of_reaction() const
{
    return -5.6e4;
}

std::vector<double>
AceticAnhydrideHydrolysis::stoichiometric_coefficients() const
{
    return {-1.0, -1.0, 2.0};
}
