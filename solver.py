"""Geometry, conservative balances and transient integration.

State: circuit and pool-layer enthalpies, pool mass, evaporated mass and energy,
cumulative convective/radiative energies, and both wall-node temperatures."""
import math
from functools import lru_cache
import numpy as np
from scipy.integrate import solve_ivp
import config
from correlations import (Table, liquid_water, saturation_temperature, vapor,
                          gnielinski_2013_nusselt, external_heat_transfer, evaporation, evaporation_model,
                          zuber_saturated_chf_W_m2, air_property_table, atmospheric_heat_transfer,
                          onb_threshold, natural_convection_flux, correlation_checks, shah_input_checks,
                          condensation_check, film_check, ambient_saturation_pressure, AIR_T_MIN_C,
                          GNIELINSKI_TRANSITION_RE, SHAH_BASED_EVAPORATION)
from pool import prepare_pool, geometry, integrate_layers, shortwave_heating


class CorrelationValidityError(ValueError):
    """The initial state lies outside a checked empirical range in stop mode."""


# Atmospheric inputs that an hourly profile may override.
AMBIENT_FIELDS = ('T_a_C', 'relative_humidity', 'u_m_s', 'T_r_C', 'p_a_Pa')


class AmbientConfig:
    """The configuration c with one hour's atmospheric values substituted."""

    def __init__(self, base, **hourly_values):
        self._base = base
        self.__dict__.update(hourly_values)

    def __getattr__(self, name):
        return getattr(self._base, name)


def shortwave_model(c):
    """Resolve the configured model, including inputs saved before the selector."""
    model = getattr(c, 'solar_model', 'surface')
    if model not in ('volumetric', 'surface', 'hybrid', 'bottom', 'spectral'):
        raise ValueError('Solar model: choose volumetric, surface, hybrid, bottom or spectral')
    if getattr(c, 'solar_absorptance', None) is None:
        return 'spectral'
    return model


def validate_input(c, L):
    """Essential input checks; physical limits cannot be disabled."""
    evaporation_model(c)
    positive = [L, c.duration_h, c.output_interval_s, c.dt_max_s, c.rtol,
                c.atol_h_Jkg, c.atol_Tw_K, c.property_table_step_C,
                c.m_dot_kg_s, c.p_c_bar_abs, c.p_a_Pa,
                c.L_m_m, c.L_r_m, c.L_H_m,
                c.b_m, c.l_m, c.H_tank_m,
                c.rho_w_kg_m3, c.cp_w_J_kgK, c.k_w_W_mK,
                c.L_f_m]
    if not all(math.isfinite(v) and v > 0 for v in positive):
        raise ValueError('Geometry, properties and steps must be finite and positive')
    if not 0 < c.D_i_m < c.D_o_m:
        raise ValueError('Invalid diameters')
    if not c.z_b_m+c.D_o_m < c.H0_m <= c.H_tank_m:
        raise ValueError('Uncovered coil or water level above the rim')
    if c.L_H_m > c.L_m_m:
        raise ValueError('Heated section extends beyond the supply leg')
    cells = [c.N_m, c.N_s, c.N_r]
    if any(not isinstance(n, int) or n < 2 for n in cells):
        raise ValueError('Each circuit segment requires at least two integer cells')
    if not math.isfinite(c.T_p0_C) or not 0 <= c.relative_humidity <= 1:
        raise ValueError('Pool temperature or relative humidity outside domain')
    if getattr(c, 'correlation_validity', 'stop') not in ('warn', 'stop'):
        raise ValueError('correlation_validity: choose warn or stop')
    if c.Q_H_kW < 0 or c.u_m_s < 0 or c.z_b_m < 0:
        raise ValueError('Power, wind speed and bottom clearance cannot be negative')
    if not 0.001 <= c.C_sf <= 0.1 or not 0.7 <= c.n_R <= 2:
        raise ValueError('Implausible Rohsenow parameters')
    if c.pool_saturation_margin_K < 0.6:
        raise ValueError('Minimum pool saturation margin: 0.6 K')
    if c.mixed_convection_model not in ('combined', 'maximum'):
        raise ValueError('Mixed convection: choose combined or maximum')
    if not 0 <= c.epsilon <= 1:
        raise ValueError('Water emissivity outside [0, 1]')
    irradiance = getattr(c, 'solar_irradiance_W_m2', 0.0)
    if not math.isfinite(irradiance) or irradiance < 0:
        raise ValueError('Solar irradiance must be finite and nonnegative')
    for name, default in (('solar_albedo', 0.06), ('solar_floor_heat_fraction', 0.0)):
        if not 0 <= getattr(c, name, default) <= 1:
            raise ValueError(f'{name} outside [0, 1]')
    if shortwave_model(c) != 'spectral':
        absorptance = c.solar_absorptance
        if not 0 <= absorptance <= 1-getattr(c, 'solar_albedo', 0.06):
            raise ValueError('Solar absorptance must lie between zero and one minus albedo')
        if getattr(c, 'solar_floor_heat_fraction', 0.0) != 0:
            raise ValueError('Constant solar absorptance requires zero floor heat return')
    if not math.isfinite(c.T_r_C) or c.T_r_C <= -273.15:
        raise ValueError('Invalid radiative temperature')
    if not AIR_T_MIN_C <= c.T_a_C <= 200 or not math.isfinite(c.u_m_s):
        raise ValueError('Air outside property domain or nonfinite wind speed')
    if getattr(c, 'pool_model', 'uniform') not in ('uniform', 'stratified'):
        raise ValueError('Pool: choose uniform or stratified')
    if getattr(c, 'pool_model', 'uniform') == 'stratified':
        for n in (c.N_b, c.N_u):
            if not isinstance(n, int) or isinstance(n, bool) or n < 1:
                raise ValueError('At least one layer is required below and above the coil')
        if c.z_b_m <= 0 or not math.isfinite(c.dt_strat_max_s) or c.dt_strat_max_s <= 0:
            raise ValueError('Stratification requires positive bottom clearance and time step')


def simulate(L, c=config, *, solar_hourly_W_m2=None, ambient_hourly=None, rain_hourly_mm_h=None,
             solar_heating=shortwave_heating):
    """Simulate a coil of length L [m] using the parameters in c.

    For a stratified pool, solar_hourly_W_m2 can override the scalar irradiance
    with one value for each hour (including the final partial hour).
    ambient_hourly likewise maps any of AMBIENT_FIELDS to one value per hour;
    fields left out keep their value in c.
    With rain_enabled, rain_hourly_mm_h can override the scalar rain intensity.
    solar_heating maps face elevations and entry power to layer and floor powers.

    State-vector order:
    - n_circuit circuit-fluid specific enthalpies [J/kg];
    - n_layers pool enthalpies [J/kg], total pool mass [kg];
    - cumulative evaporated mass [kg] and outgoing vapor energy [J];
    - cumulative outgoing convective and radiative energies [J];
    - cumulative absorbed solar energy [J], when solar irradiance is nonzero;
    - cumulative collected rain mass [kg] and enthalpy [J], when collecting rain;
    - N_s inner-wall and N_s outer-wall temperatures [C].

    Circuit vectors follow supply -> coil -> return.
    Cell powers are in W; wall heat fluxes are in W/m2."""
    validate_input(c, L)
    evap_model = evaporation_model(c)
    strict_validity = getattr(c, 'correlation_validity', 'stop') == 'stop'

    # 1. Properties and geometry. Preserve the original IAPWS tabulation.

    # Convert internal absolute pressure from bar to Pa.
    p_c = c.p_c_bar_abs*1e5

    # Tabulate circuit properties within the permitted liquid domain.
    circuit_table = Table.construct(
        p_c, 0.05,
        min(350, saturation_temperature(p_c)-0.36),
        c.property_table_step_C,
    )

    # Cell counts for the three circuit segments.
    N_m, N_s, N_r = c.N_m, c.N_s, c.N_r
    n_circuit = N_m+N_s+N_r

    solar_irradiance = getattr(c, 'solar_irradiance_W_m2', 0.0)
    solar_albedo = getattr(c, 'solar_albedo', 0.06)
    floor_heat_fraction = getattr(c, 'solar_floor_heat_fraction', 0.0)
    model = shortwave_model(c)
    hours = math.ceil(c.duration_h)
    stratified = getattr(c, 'pool_model', 'uniform') == 'stratified'
    hourly = None
    if solar_hourly_W_m2 is not None:
        if not stratified:
            raise ValueError('Hourly solar forcing requires the stratified pool')
        hourly = np.asarray(solar_hourly_W_m2, dtype=float)
        if hourly.shape != (hours,) or not np.all(np.isfinite(hourly) & (hourly >= 0)):
            raise ValueError('Provide one finite, nonnegative solar irradiance per hour')
    solar_active = bool(np.any(hourly)) if hourly is not None else solar_irradiance > 0

    rain_enabled = getattr(c, 'rain_enabled', False)
    rain = None
    rain_constant = 0.
    if rain_enabled:
        if rain_hourly_mm_h is None:
            rain_constant = getattr(c, 'rain_mm_h', 0.)
            if not math.isfinite(rain_constant) or rain_constant < 0:
                raise ValueError('Rain intensity must be finite and nonnegative')
        else:
            if not stratified:
                raise ValueError('Hourly rainfall requires the stratified pool')
            rain = np.asarray(rain_hourly_mm_h, dtype=float)
            if rain.shape != (hours,) or not np.all(np.isfinite(rain) & (rain >= 0)):
                raise ValueError('Provide one finite, nonnegative rain intensity per hour')

    ambient_hourly = {} if ambient_hourly is None else dict(ambient_hourly)
    if ambient_hourly:
        if not stratified:
            raise ValueError('Hourly ambient forcing requires the stratified pool')
        unknown = set(ambient_hourly)-set(AMBIENT_FIELDS)
        if unknown:
            raise ValueError(f'Hourly ambient fields: choose among {AMBIENT_FIELDS}, not {sorted(unknown)}')
        ambient_hourly = {name: np.asarray(values, dtype=float)
                          for name, values in ambient_hourly.items()}
        if any(values.shape != (hours,) for values in ambient_hourly.values()):
            raise ValueError('Provide one ambient value per hour')
    # One atmospheric configuration per forcing interval; a single one when constant.
    n_forcing = hours if (hourly is not None or ambient_hourly or rain is not None) else 1
    rain_by_interval = np.full(n_forcing, rain_constant) if rain is None else rain
    rain_active = bool(np.any(rain_by_interval > 0.))
    # 'constant': the evaporated mass is replaced at the top-layer enthalpy, so the pool
    # loses only the latent part m_ev*(h_v - h_top) and its mass stays fixed.
    level_model = getattr(c, 'level_model', 'falling')
    if level_model not in ('falling', 'constant'):
        raise ValueError("Level: choose 'falling' or 'constant'")
    constant_level = level_model == 'constant'
    ambient = [AmbientConfig(c, **{name: float(values[k]) for name, values in ambient_hourly.items()})
               for k in range(n_forcing)]
    if ambient_hourly:
        for i, hourly_config in enumerate(ambient, 1):
            try:
                validate_input(hourly_config, L)
            except ValueError as error:
                raise ValueError(f'Weather hour {i}: {error}') from error

    @lru_cache(maxsize=None)
    def pool_at_pressure(pressure):
        table = Table.construct(pressure, 0.05, saturation_temperature(pressure)-0.1,
                                c.property_table_step_C)
        return prepare_pool(AmbientConfig(c, p_a_Pa=pressure), L, table)

    pools = [pool_at_pressure(a.p_a_Pa) for a in ambient]
    pool = pools[0]
    pool_table = pool['table']
    n_layers = pool['n']

    if model != 'spectral':
        if solar_heating is not shortwave_heating:
            raise ValueError('Choose constant solar absorptance or a custom solar heating model')
        fraction_of_entering = c.solar_absorptance/(1-solar_albedo) if solar_albedo < 1 else 0.
        volume_fraction = {'volumetric': 1., 'hybrid': .5}.get(model, 0.) if n_layers > 1 else 0.
        receiving_layer = 0 if model == 'bottom' else -1

        def solar_heating(z_faces_m, entering_W, _floor_heat_fraction):
            absorbed_W = fraction_of_entering*entering_W
            if volume_fraction:
                # Trial states at the uncovering event can extend above the free surface.
                volumes_m3 = pool['area']*np.maximum(np.diff(z_faces_m), 0.)
                volumes_m3[pool['tube_index']] -= pool['tube_volume']
                powers = absorbed_W*volume_fraction*(volumes_m3/volumes_m3.sum())
            else:
                powers = np.zeros(n_layers)
            powers[receiving_layer] += absorbed_W*(1.-volume_fraction)
            return powers, entering_W-absorbed_W

    # Pool enthalpies, total mass and the cumulative states follow the circuit.
    pool_enthalpy_indices = slice(n_circuit, n_circuit+n_layers)
    pool_mass_index = n_circuit+n_layers
    evaporated_mass_index = pool_mass_index+1
    vapor_energy_index = pool_mass_index+2
    convection_energy_index = pool_mass_index+3
    radiation_energy_index = pool_mass_index+4
    solar_energy_index = radiation_energy_index+1
    rain_mass_index = solar_energy_index+solar_active
    rain_energy_index = rain_mass_index+1
    makeup_mass_index = rain_mass_index+2*rain_active
    makeup_energy_index = makeup_mass_index+1
    cumulative_indices = slice(evaporated_mass_index, makeup_mass_index+2*constant_level)

    # Select fluid cells located in the coil.
    coil_cells = slice(N_m, N_m+N_s)

    # Locate both wall-node temperature arrays in the state vector.
    wall_start = cumulative_indices.stop
    inner_wall_indices = slice(wall_start, wall_start+N_s)
    outer_wall_indices = slice(wall_start+N_s, wall_start+2*N_s)

    # Assign each cell's axial length in the three segments [m].
    cell_lengths_m = np.concatenate((
        np.full(N_m, c.L_m_m/N_m),
        np.full(N_s, L/N_s),
        np.full(N_r, c.L_r_m/N_r),
    ))

    # Axial positions of coil-cell centers [m].
    coil_positions_m = (np.arange(N_s)+0.5)*L/N_s

    # Use reference density to fix the stored mass in each circuit cell.
    rho_ref = liquid_water(c.T_ref_C, p_c).rho
    masses = np.pi*c.D_i_m**2/4*cell_lengths_m*rho_ref

    # Pool free-surface area [m2].
    area = c.b_m*c.l_m
    incident_by_interval_W = (np.full(n_forcing, area*solar_irradiance) if hourly is None
                              else area*hourly)
    # One mm of precipitation is one kg of water per square metre.
    rain_mass_by_interval = area*rain_by_interval/3600.
    rain_power_by_interval = np.zeros(n_forcing)
    rain_temperature = getattr(c, 'rain_temperature_C', None)
    for k in np.flatnonzero(rain_by_interval):
        a = ambient[k]
        temperature = a.T_a_C if rain_temperature is None else rain_temperature
        if (not math.isfinite(temperature) or
                not 0.01 <= temperature < pools[k]['table'].tsat-0.01):
            raise ValueError(f'Rain hour {k+1}: temperature outside the liquid-water domain')
        rain_power_by_interval[k] = rain_mass_by_interval[k]*liquid_water(temperature, a.p_a_Pa).h

    def hour_index(t):
        return min(int(t/3600), n_forcing-1)

    # Forcing interval in effect for the step being solved; events use it too.
    current = dict(k=0)

    # Submerged tube displacement, excluded from the water volume [m3].
    tube_volume = math.pi*c.D_o_m**2/4*L

    # Initial water mass from available volume and density [kg].
    M_p0 = (
        float(pool_table.at_t(c.T_p0_C)['rho'])
        * (area*c.H0_m-tube_volume)
    )
    if M_p0 <= 0:
        raise ValueError('Nonpositive initial water volume')

    # Ambient vapor partial pressure from relative humidity [Pa], per forcing interval.
    p_v_a = [a.relative_humidity*ambient_saturation_pressure(a.T_a_C) for a in ambient]

    # Vapor pressures must lie below total pressure; condensation is a validity check.
    evaporation(c.T_p0_C, ambient[0], area, p_v_a[0])

    @lru_cache(maxsize=None)
    def interval_air_properties(temperature, pressure, vapor_pressure):
        table = pool_at_pressure(pressure)['table']
        air = AmbientConfig(c, T_a_C=temperature, p_a_Pa=pressure)
        return air_property_table(air, vapor_pressure, (table.t[0], table.t[-1]))

    air_properties = [interval_air_properties(a.T_a_C, a.p_a_Pa, pv)
                      for a, pv in zip(ambient, p_v_a)]
    input_checks = [tuple(shah_input_checks(a, area)) if evap_model in SHAH_BASED_EVAPORATION
                    else () for a in ambient]

    # Wall radial resistance per unit length [m K/W].
    R_w = math.log(c.D_o_m/c.D_i_m)/(2*math.pi*c.k_w_W_mK)

    # Metal mass in each coil cell [kg].
    M_w = (
        c.rho_w_kg_m3*math.pi/4
        * (c.D_o_m**2-c.D_i_m**2)
        * cell_lengths_m[coil_cells]
    )

    # Assign half the wall heat capacity to each radial node [J/K].
    C_w_node = 0.5*M_w*c.cp_w_J_kgK

    # Supply-cell faces used to distribute heater power.
    cell_ends = np.cumsum(cell_lengths_m[:N_m])
    cell_starts = np.concatenate(([0], cell_ends[:-1]))

    # Heated overlap within each cell [m].
    weights = np.maximum(0, np.minimum(cell_ends, c.L_H_m)-cell_starts)

    # Distribute total heater power over the heated cells only [W].
    Q_H = np.zeros(n_circuit)
    Q_H[:N_m] = c.Q_H_kW*1000*(weights/weights.sum())

    def pool_water(y, trial=False, k=0):
        return geometry(y[pool_enthalpy_indices], y[pool_mass_index],
                        pools[k], trial)

    @lru_cache(maxsize=2000)
    def pool_onb(T, pressure, atmospheric_pressure):
        # The ONB threshold does not depend on wall temperature. Reuse only results
        # at exactly identical inputs, without rounding properties.
        return onb_threshold(T, pressure, c.D_o_m, pool_at_pressure(atmospheric_pressure)['table'])

    def coil_flow(T):
        props = circuit_table.at_t(T)
        re = 4*c.m_dot_kg_s/(np.pi*c.D_i_m*props['mu'])
        pr = props['cp']*props['mu']/props['k']
        return props, re, pr

    # 2. Keep fluid-to-wall, radial conduction and wall-to-pool powers distinct.
    def heat_transfer(y, trial=False, assigned_onb_branch=None, assigned_onb_threshold=None,
                      *, k=0, current_water=None):
        """Three cell powers: fluid -> inner wall -> outer wall -> pool.

        trial=True permits only provisional integrator evaluations needed
        to locate terminal events; output uses False."""
        # Convert circuit-fluid enthalpies into temperatures [C].
        T_c = circuit_table.at_h(y[:n_circuit], solver_trial=trial)

        # The coil exchanges heat with the layer containing its full circumference.
        if current_water is None:
            current_water = pool_water(y, trial, k)
        T_b = float(current_water['T'][pool['tube_index']])

        fluid_properties, re, pr = coil_flow(T_c[coil_cells])

        # Internal HTC from Nusselt (Gnielinski and laminar limit) [W/(m2 K)].
        h_i = (
            gnielinski_2013_nusselt(re, pr, 3.66)
            * fluid_properties['k'] / c.D_i_m
        )

        # Head above the tube top accounts for individual layer densities.
        pressure = ambient[k].p_a_Pa
        p_ext = current_water['p_ext']+(pressure-current_water['p_a_Pa'])

        # External heat flux [W/m2], boiling increment and ONB threshold.
        q_o, extra, onb_active, onb, ra, sat = external_heat_transfer(
            y[outer_wall_indices], T_b,
            p_ext, c, pools[k]['table'],
            onset=(pool_onb(T_b, p_ext, pressure)
                   if assigned_onb_threshold is None else assigned_onb_threshold),
            assigned_onb_branch=assigned_onb_branch,
        )

        # Cell heat rate from circuit fluid to inner wall [W].
        Q_i = (
            h_i*math.pi*c.D_i_m
            * (T_c[coil_cells] - y[inner_wall_indices])
            * cell_lengths_m[coil_cells]
        )

        # Cell radial conduction from inner to outer wall [W].
        Q_cond = (
            (y[inner_wall_indices] - y[outer_wall_indices])
            / R_w * cell_lengths_m[coil_cells]
        )

        # Multiply external flux by cell surface area: power into the pool [W].
        Q_o = (
            q_o*math.pi*c.D_o_m
            * cell_lengths_m[coil_cells]
        )
        return dict(
            T_b=T_b,
            p_ext_Pa=p_ext,
            T_s=float(current_water['T'][-1]), liquid_water=current_water,
            Q_i=Q_i,
            Q_cond=Q_cond,
            Q_p=Q_o,
            extra=extra, onb_active=onb_active, T_ONB=onb, Ra=ra, sat=sat, Re=re,
        )

    # 3. Energy and mass balances.
    def sources(y, assigned_onb_branch=None, assigned_onb_threshold=None, k=0):
        """Source powers shared by both integrators, without duplicating correlations.

        k selects the forcing interval (always 0 for constant forcing)."""
        # Evaluate heat transfer at the current trial-state temperatures.
        current_heat_transfer = heat_transfer(y, trial=True, assigned_onb_branch=assigned_onb_branch,
                                assigned_onb_threshold=assigned_onb_threshold, k=k)

        # Fluid releases heat only in the coil cells.
        Q_i = np.zeros(n_circuit)
        Q_i[coil_cells] = current_heat_transfer['Q_i']

        # Fluid balance: upstream enthalpy transport + heater - wall heat transfer.
        # np.roll also connects the last return cell to the first supply cell.
        circuit_power = (
            c.m_dot_kg_s*(np.roll(y[:n_circuit], 1)-y[:n_circuit])
            + Q_H - Q_i
        )

        # The selected law gives outgoing mass [kg/s] and vapor enthalpy power [W].
        m_dot_ev, Q_v, h_v = evaporation(
            current_heat_transfer['T_s'], ambient[k], area, p_v_a[k], solver_trial=True
        )
        atmosphere = atmospheric_heat_transfer(current_heat_transfer['T_s'], ambient[k], area,
                                               p_v_a[k], m_dot_ev, air_properties[k])
        # d(M*h)/dt includes the enthalpy of both incoming rain and outgoing vapor.

        # M*h balances: tube heating in its band; atmospheric losses at the surface.
        pool_power = np.zeros(n_layers)
        pool_power[pool['tube_index']] += float(sum(current_heat_transfer['Q_p']))
        pool_power[-1] -= (atmosphere['Q_conv']+atmosphere['Q_rad']
                               + Q_v)
        cumulative = [m_dot_ev, Q_v, atmosphere['Q_conv'], atmosphere['Q_rad']]
        if solar_active:
            solar_layers_W, _ = solar_heating(
                current_heat_transfer['liquid_water']['z_faces'],
                incident_by_interval_W[k]*(1-solar_albedo), floor_heat_fraction,
            )
            pool_power += solar_layers_W
            cumulative.append(float(solar_layers_W.sum()))
        if rain_active:
            pool_power[-1] += rain_power_by_interval[k]
            cumulative.extend((rain_mass_by_interval[k], rain_power_by_interval[k]))
        m_dot_makeup = 0.
        if constant_level:
            # Makeup keeps the mass fixed: evaporation minus rain, entering (or, if negative,
            # overflowing) with the top-layer enthalpy.
            m_dot_makeup = m_dot_ev-rain_mass_by_interval[k]
            makeup_power = m_dot_makeup*float(np.atleast_1d(y[pool_enthalpy_indices])[-1])
            pool_power[-1] += makeup_power
            cumulative.extend((m_dot_makeup, makeup_power))

        # The inner wall accumulates received power minus radial conduction.
        inner_wall_power = (
            current_heat_transfer['Q_i'] - current_heat_transfer['Q_cond']
        )

        # The outer wall accumulates radial conduction minus heat released to the pool.
        outer_wall_power = (
            current_heat_transfer['Q_cond'] - current_heat_transfer['Q_p']
        )
        return dict(circuit=circuit_power, pool=pool_power,
                    walls=np.concatenate((inner_wall_power, outer_wall_power)),
                    m_dot_ev=m_dot_ev,
                    m_dot_rain=rain_mass_by_interval[k],
                    m_dot_makeup=m_dot_makeup,
                    cumulative=np.array(cumulative))

    def step_sources(previous, k=0):
        # Only the discontinuous ONB selector is explicit. Solve temperatures, fluxes,
        # geometry and mixing at the new state within the same implicit step.
        # Avoid an implicit equation with no root across the heat-flux branch jump.
        previous_heat_transfer = heat_transfer(previous, trial=True, k=k)
        return lambda y: sources(y, assigned_onb_branch=previous_heat_transfer['onb_active'],
                                 assigned_onb_threshold=previous_heat_transfer['T_ONB'], k=k)

    sources.prepare_step = step_sources

    def sources_at_time(t):
        hour = hour_index(t)
        current['k'] = hour

        def hourly_sources(y):
            return sources(y, k=hour)

        hourly_sources.prepare_step = lambda previous: step_sources(previous, hour)
        return hourly_sources, (hour+1)*3600, pools[hour]

    def balances(t, y):
        """Original uniform-pool model integrated with LSODA."""
        q = sources(y)
        dm = q['m_dot_rain']+q['m_dot_makeup']-q['m_dot_ev']
        dh = (q['pool'][0]-dm*y[pool_enthalpy_indices][0])/y[pool_mass_index]
        return np.concatenate((
            q['circuit']/masses, [dh, dm], q['cumulative'],
            q['walls']/np.tile(C_w_node, 2),
        ))

    # 4. Model-limit events remain active without hidden switches.

    # Stop when any pool layer approaches saturation.
    def saturation_limit(t, y):
        k = current['k']
        return (
            pools[k]['table'].tsat - c.pool_saturation_margin_K
            - float(np.max(pool_water(y, True, k)['T']))
        )


    # Stop when a circuit cell reaches the liquid-property table ceiling.
    def internal_limit(t, y):
        return float(circuit_table.h[-1])-max(y[:n_circuit])


    def liquid_table_lower_limit(t, y):
        return min(float(np.min(y[:n_circuit])-circuit_table.h[0]),
                   float(np.min(y[pool_enthalpy_indices])-pools[current['k']]['table'].h[0]))


    # Stop at the rim; overflow is not modeled.
    def rim(t, y):
        return c.H_tank_m-pool_water(y, True, current['k'])['H']


    # Stop when the free surface reaches the tube top.
    def tube_uncovering(t, y):
        return pool_water(y, True, current['k'])['H']-(c.z_b_m+c.D_o_m)

    events = [saturation_limit, internal_limit, rim, tube_uncovering,
              liquid_table_lower_limit]
    names = ['POOL_APPROACHING_SATURATED_BOILING: NOT_IMPLEMENTED',
             'INTERNAL_FLUID_APPROACHING_SATURATION', 'POOL_RIM: OVERFLOW_NOT_MODELED',
             'TUBE_UNCOVERED', 'LIQUID_PROPERTY_TABLE_LOWER_LIMIT']

    def state_checks(y, k):
        yield from input_checks[k]
        T_c = circuit_table.at_h(y[coil_cells], solver_trial=True)
        _, re, pr = coil_flow(T_c)
        T = pool_water(y, True, k)['T']
        _, _, ra, _ = natural_convection_flux(y[outer_wall_indices], T[pool['tube_index']],
                                                c.D_o_m, pools[k]['table'])
        T_s = float(T[-1])
        yield from condensation_check(T_s, p_v_a[k])
        yield from film_check(T_s, ambient[k].T_a_C)
        # Dimensionless numbers are independent of the Ackermann correction.
        atmosphere = atmospheric_heat_transfer(T_s, ambient[k], area, p_v_a[k], 0.0,
                                                air_properties[k])
        yield from correlation_checks(T_s, re, pr, ra, atmosphere, evap_model)

    validity_tolerance = 1e-10  # inclusive published bounds, with round-off allowance

    def correlation_limit(t, y):
        return min(check.margin for check in state_checks(y, current['k'])) + validity_tolerance

    if strict_validity:
        events.append(correlation_limit)
        names.append('CORRELATION_VALIDITY_LIMIT')

    # Every event stops integration when its margin crosses zero downwards.
    for event in events:
        event.terminal = True
        event.direction = -1

    # 5. Initial state and integration: uniform LSODA or stratified backward Euler.

    # Convert initial temperatures to enthalpies and zero cumulative quantities.
    h_pool0 = pool_table.h_from_t(c.T_p0_C)
    y0 = np.concatenate((np.full(n_circuit, circuit_table.h_from_t(c.T_c0_C)),
                          np.full(n_layers, h_pool0),
                          [M_p0], np.zeros(wall_start-evaporated_mass_index),
                          np.full(2*N_s, c.T_p0_C)))

    if saturation_limit(0, y0) < 0:
        raise ValueError('Initial pool temperature exceeds the liquid-model saturation margin')

    validity_warnings = {}

    def report_checks(t, checks):
        for check in checks:
            if check.margin < -validity_tolerance:
                message = f'{check.describe()} at t={t:.6g} s'
                if strict_validity:
                    raise CorrelationValidityError(f'CORRELATION_VALIDITY_LIMIT: {message}')
                validity_warnings.setdefault(check.quantity, f'{message}; {check.action}')

    def observe_step(t, y):
        report_checks(t, state_checks(y, current['k']))

    observe_step(0, y0)

    # Separate absolute tolerances for enthalpies, mass, energy and temperatures.
    atol = np.concatenate((np.full(n_circuit+n_layers, c.atol_h_Jkg), [1e-4, 1e-7],
                            np.full(wall_start-vapor_energy_index, 1e-1),
                            np.full(2*N_s, c.atol_Tw_K)))

    # Convert the requested duration from hours to seconds.
    end = c.duration_h*3600

    # Integrate the same heat-transfer laws and locate terminal events.
    if not stratified:
        solution = solve_ivp(balances, (0, end), y0, method='LSODA', dense_output=True,
                        events=events, rtol=c.rtol, atol=atol, max_step=c.dt_max_s)
        if not solution.success:
            raise RuntimeError('Integration failed: '+solution.message)
        if not strict_validity:
            for t, state in zip(solution.t[1:], solution.y.T[1:]):
                observe_step(t, state)
        times = np.append(np.arange(0, end, c.output_interval_s), end)
        times = np.append(times[times < solution.t[-1]-1e-8], solution.t[-1])
        y = solution.sol(times)
        saved_pools = [pool]*len(times)
    else:
        indices = dict(layers=pool_enthalpy_indices, mass=pool_mass_index,
                      walls=slice(wall_start, wall_start+2*N_s), cumulative=cumulative_indices)
        solution = integrate_layers(sources, y0, pool, indices, masses,
                                  np.tile(C_w_node, 2), events, c,
                                  observe_step=None if strict_validity else observe_step,
                                  sources_at_time=sources_at_time if n_forcing > 1 else None)
        times, y = solution.t, solution.y
        saved_pools = solution.pools
    event = next((name for name, ts in zip(names, solution.t_events) if len(ts)), 'DURATION_COMPLETED')
    if event == 'CORRELATION_VALIDITY_LIMIT':
        limiting_check = min(state_checks(y[:, -1], current['k']), key=lambda check: check.margin)
        event += f': {limiting_check.describe()}'
    intervals = [hour_index(t) for t in times]
    if event != 'DURATION_COMPLETED' and n_forcing > 1:
        # A discontinuous forcing can terminate the run exactly at a boundary.
        # Export the final valid fluxes in the last interval that was integrated.
        intervals[-1] = int(solution.last_step_boundary/3600)-1
    T_c = circuit_table.at_h(y[:n_circuit])
    geometries = [geometry(state[pool_enthalpy_indices], state[pool_mass_index], saved_pool)
                  for state, saved_pool in zip(y.T, saved_pools)]
    T_b = np.array([g['T_mean'] for g in geometries])
    T_layers = np.array([g['T'] for g in geometries]).T
    layer_masses = np.array([g['masses'] for g in geometries]).T
    T_s = T_layers[-1]
    Mp = y[pool_mass_index]

    # Change in energy stored by the circuit fluid [J].
    E_c = np.dot(masses, y[:n_circuit]-y[:n_circuit, [0]])

    # Change in pool M*h, accounting for variable water mass [J].
    E_pool = np.sum(layer_masses*y[pool_enthalpy_indices], axis=0)-M_p0*h_pool0

    # Energy accumulated in both metal nodes relative to the initial state [J].
    E_w = C_w_node @ (
        (y[inner_wall_indices]-y[inner_wall_indices, 0][:, None])
        + (y[outer_wall_indices]-y[outer_wall_indices, 0][:, None])
    )

    # Audit: stored energy - heater and absorbed solar energy + outgoing energies = 0.
    R_E = (E_c+E_w+E_pool-c.Q_H_kW*1000*times
               + y[vapor_energy_index]+y[convection_energy_index]
               + y[radiation_energy_index])
    M_rain_kg = y[rain_mass_index] if rain_active else np.zeros_like(times)
    E_rain_J = y[rain_energy_index] if rain_active else np.zeros_like(times)
    R_E -= E_rain_J
    M_makeup_kg = y[makeup_mass_index] if constant_level else np.zeros_like(times)
    E_makeup_J = y[makeup_energy_index] if constant_level else np.zeros_like(times)
    R_E -= E_makeup_J
    E_solar_J = np.zeros_like(times)
    solar_layers_W = np.zeros_like(T_layers)
    solar_floor_W = np.zeros_like(times)
    incident_W = incident_by_interval_W[intervals]
    if solar_active:
        E_solar_J = y[solar_energy_index]
        R_E -= E_solar_J
        layer_powers, floor_powers = zip(*(
            solar_heating(g['z_faces'], incident*(1-solar_albedo), floor_heat_fraction)
            for g, incident in zip(geometries, incident_W)
        ))
        solar_layers_W = np.array(layer_powers).T
        solar_floor_W = np.array(floor_powers)
    # 6. Results, conservation audits and diagnostics.

    # Recompute exchanges at saved states without provisional extensions.
    data = [heat_transfer(state, k=k, current_water=water)
            for state, k, water in zip(y.T, intervals, geometries)]
    evaporation_rates = [evaporation(float(T), ambient[k], area, p_v_a[k])
                         for T, k in zip(T_s, intervals)]
    atmosphere = [atmospheric_heat_transfer(float(T), ambient[k], area, p_v_a[k], e[0],
                                            air_properties[k])
                  for T, k, e in zip(T_s, intervals, evaporation_rates)]
    Q_pool = np.array([float(sum(current_heat_transfer['Q_p'])) for current_heat_transfer in data])
    Q_i = np.array([float(np.sum(current_heat_transfer['Q_i'])) for current_heat_transfer in data])

    # Fluid-to-wall minus wall-to-pool power is stored in the metal [W].
    Q_w_storage = np.array([float(np.sum(current_heat_transfer['Q_i']-current_heat_transfer['Q_p'])) for current_heat_transfer in data])

    # Convert the boiling heat-flux increment to power per unit length [W/m].
    extra = np.array([current_heat_transfer['extra']*math.pi*c.D_o_m for current_heat_transfer in data]).T

    # Record cells above the ONB threshold at each saved time.
    onb_branches = np.array([current_heat_transfer['onb_active'] for current_heat_transfer in data]).T
    warnings = list(validity_warnings.values())
    re_lower, re_upper = GNIELINSKI_TRANSITION_RE
    if any(np.any((d['Re'] > re_lower) & (d['Re'] < re_upper)) for d in data):
        warnings.append('Reynolds transition: Gnielinski 2013 interpolation')

    # Compare peak local heat flux with Zuber: diagnostic reference only.
    chf = np.array([float(np.max(current_heat_transfer['Q_p']/cell_lengths_m[coil_cells]/(math.pi*c.D_o_m))/
                          zuber_saturated_chf_W_m2(current_heat_transfer['sat'])) for current_heat_transfer in data])
    if np.any(chf >= 1):
        warnings.append('Zuber CHF exceeded: diagnostic only, not a validated limit')
    if pool['model'] == 'stratified' and np.any(onb_branches):
        warnings.append('ONB active: PRHR retained; bubble transport and mixing are not modeled')
    # Output identifiers follow the manual; see docs/model/08-operation-and-verification.md, Section 8.3.
    return dict(
        L=L, time_s=times,
        T_c_C=T_c, T_p_C=T_b, M_p_kg=Mp,
        H_m=np.array([g['H'] for g in geometries]),
        pool_model=pool['model'], T_layers_C=T_layers,
        T_s_C=T_s, T_b_C=T_layers[pool['tube_index']],
        M_layers_kg=layer_masses, h_layers_Jkg=y[pool_enthalpy_indices],
        z_faces_m=np.array([g['z_faces'] for g in geometries]).T,
        tube_layer_index=pool['tube_index'], E_p_J=E_pool,
        R_M_kg=Mp+y[evaporated_mass_index]-M_p0-M_rain_kg-M_makeup_kg,
        Phi_mix_W=(np.array([d['mixing'] for d in solution.diagnostics]).T
                          if pool['model'] == 'stratified' else np.zeros((0, len(times)))),
        Phi_cond_W=(np.array([d['conduction'] for d in solution.diagnostics]).T
                               if pool['model'] == 'stratified' else np.zeros((0, len(times)))),
        F_kg_s=(np.array([d['F'] for d in solution.diagnostics]).T
                             if pool['model'] == 'stratified' else np.zeros((0, len(times)))),
        n_evaluations=solution.nfev,
        M_ev_kg=y[evaporated_mass_index],
        rain_mm_h=rain_by_interval[intervals],
        m_dot_rain_kg_s=rain_mass_by_interval[intervals],
        M_rain_kg=M_rain_kg,
        Q_rain_W=rain_power_by_interval[intervals],
        E_rain_J=E_rain_J,
        level_model=level_model,
        M_makeup_kg=M_makeup_kg,
        E_makeup_J=E_makeup_J,
        evaporation_model=evap_model,
        E_v_J=y[vapor_energy_index],
        E_conv_J=y[convection_energy_index],
        E_rad_J=y[radiation_energy_index],
        E_solar_J=E_solar_J,
        Q_solar_W=solar_layers_W.sum(axis=0),
        Q_solar_layers_W=solar_layers_W,
        Q_solar_incident_W=incident_W,
        Q_solar_reflected_W=incident_W*solar_albedo,
        Q_solar_floor_W=solar_floor_W,
        Q_solar_floor_return_W=solar_floor_W*floor_heat_fraction,
        Q_v_W=np.array([e[1] for e in evaporation_rates]),
        m_dot_ev_kg_s=np.array([e[0] for e in evaporation_rates]),
        Q_conv_W=np.array([a['Q_conv'] for a in atmosphere]),
        Q_rad_W=np.array([a['Q_rad'] for a in atmosphere]),
        h_n_W_m2K=np.array([a['h_n'] for a in atmosphere]),
        h_f_W_m2K=np.array([a['h_f'] for a in atmosphere]),
        h0_W_m2K=np.array([a['h0'] for a in atmosphere]),
        h_eff_W_m2K=np.array([a['h'] for a in atmosphere]),
        phi=np.array([a['phi'] for a in atmosphere]),
        F_A=np.array([a['F_A'] for a in atmosphere]),
        Ra_n=np.array([a['Ra'] for a in atmosphere]),
        Re_f=np.array([a['Re'] for a in atmosphere]),
        mixed_convection_model=c.mixed_convection_model,
        u_m_s=c.u_m_s,
        weather={name: np.array([getattr(ambient[k], name) for k in intervals])
                 for name in AMBIENT_FIELDS},
        p_ext_Pa=np.array([sample['p_ext_Pa'] for sample in data]),
        Q_p_W=Q_pool, Q_i_W=Q_i,
        Q_w_storage_W=Q_w_storage, E_w_J=E_w,
        R_E_J=R_E, x_m=coil_positions_m,
        T_coil_C=T_c[coil_cells],
        T_w_i_C=y[inner_wall_indices],
        T_w_o_C=y[outer_wall_indices],
        q_line_W_m=np.array([
            current_heat_transfer['Q_p']/cell_lengths_m[coil_cells]
            for current_heat_transfer in data
        ]).T,
        extra_W_m=extra, onb_active=onb_branches,
        onb_length_m=cell_lengths_m[coil_cells]@onb_branches,
        T_ONB_C=np.array([current_heat_transfer['T_ONB'] for current_heat_transfer in data]),
        chi_CHF=chf,
        inlet_C=T_c[N_m-1],
        outlet_C=T_c[N_m+N_s-1],
        event=event, warnings=warnings,
    )
