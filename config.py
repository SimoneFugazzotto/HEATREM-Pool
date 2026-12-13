"""Edit inputs here, then run main.py. SI units unless indicated.

Nominal supply and return geometry follows the preliminary reconstruction
of Bonifetto's technical documentation. Mass flow and pressure are imposed;
power and geometry describe an equivalent model, not a solution of natural
circulation or the actual CHX."""

# Duration and coil lengths to compare
duration_h = 8.0
coil_lengths_m = (8.0, 10.0, 12.0)
output_interval_s = 120.0

# Empirical correlation limits: 'warn' extrapolates; 'stop' ends the run.
correlation_validity = 'stop'

# Secondary circuit
Q_H_kW = 50.0
p_c_bar_abs = 80.0
m_dot_kg_s = 0.10
T_c0_C = 30.0
T_ref_C = 30.0
L_m_m = 15.0         # preliminary estimate from Bonifetto's documentation
L_r_m = 14.0         # preliminary estimate from Bonifetto's documentation
L_H_m = 1.0      # equivalent heater in the supply leg
D_i_m = 0.0525
D_o_m = 0.0603

# Coil wall: two thermal nodes per cell, no axial conduction
rho_w_kg_m3 = 7850.0      # provisional material properties
cp_w_J_kgK = 500.0
k_w_W_mK = 16.0

# Pool and surroundings. The wall starts at the initial pool temperature.
b_m = 2.0
l_m = 4.0
H_tank_m = 1.0
H0_m = 0.30
T_p0_C = 20.0
z_b_m = 0.05
pool_model = 'stratified'  # 'stratified' or 'uniform' (0D reference)
# 'falling': evaporation lowers the level. 'constant': the evaporated mass is replaced
# at the top-layer enthalpy (the pool loses only the latent part); used for CFD comparisons.
level_model = 'falling'
N_b = 4   # four volumes in the 5 cm clearance below the tubes
N_u = 1   # plus one full-diameter tube-band layer: six volumes in total
dt_strat_max_s = 30.0   # implicit balances, explicit ONB selector; check half the step

# 'constant' uses the scalar inputs below. 'hourly' reads a normalized weather CSV.
weather_mode = 'constant'
weather_csv = '../Meteo/tmy_hourly.csv'  # paths are relative to the HEATREM folder
weather_start = '2026-08-22T09:00:00+02:00'  # civil_start in the CSV, or None for its first row
rain_enabled = False  # collect rainfall on the open pool
rain_mm_h = 0.0      # intensity in constant weather mode
rain_temperature_C = None  # defaults to air temperature at the time of collection
T_a_C = 20.0
relative_humidity = 0.50
u_m_s = 0.0
p_a_Pa = 101325.0

# Free surface: T_s is the top-layer temperature; no rim sheltering.
# Uniform wind follows the long side; change L_f_m for another direction.
L_f_m = l_m
evaporation_model = 'shah'  # 'shah', 'sr-q', 'rohwer', 'sr', 'ryan-harleman', 'adams'
mixed_convection_model = 'combined'  # 'combined' or 'maximum'
T_r_C = 20.0     # effective temperature of the radiative surroundings
epsilon = 0.96

# Incident global horizontal shortwave below any external shading, held constant.
solar_irradiance_W_m2 = 0.0
# 'volumetric', 'surface' (top layer), 'hybrid' (half each), 'bottom', or 'spectral'
solar_model = 'volumetric'
solar_absorptance = 0.60    # provisional fraction of incident power; None selects the spectral reference
solar_albedo = 0.06          # effective broadband reflection at the air-water surface
solar_floor_heat_fraction = 0.0  # spectral model only: fraction of floor power returned to water

# Coil physics: natural convection, Bergles-Rohsenow ONB,
# and PRHR/Rohsenow subcooled boiling.
C_sf = 0.013               # provisional fluid/surface coefficient to be assessed
n_R = 1.0
pool_saturation_margin_K = 1.0

# Discretization; LSODA tolerances for the uniform reference
N_m = 12
N_s = 40
N_r = 12
property_table_step_C = 0.5
rtol = 3e-5
atol_h_Jkg = 0.15
atol_Tw_K = 1e-4
dt_max_s = 30.0
