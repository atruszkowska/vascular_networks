options = {'maxiter': 100, 'disp': True}

results = minimize(
    simulation_driver,
    x0,
    method='trust-constr',
    bounds=[(lb, ub)]*len(x0),
    args=(count,),
    options=options
)

print("Best objective after 100 iterations:", results.fun)
print("Termination message:", results.message)

