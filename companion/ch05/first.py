rated_mw = 60.0
hours = 8760
capacity_factor = 0.366
energy_mwh = rated_mw * hours * capacity_factor
energy_gwh = energy_mwh / 1000
print("annual energy:", round(energy_gwh, 1), "GWh")
