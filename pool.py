"""Stratified pool: moving geometry and conservative mixing.

Cadafalch et al. (2015), Section 2.4: re-solve the step with a common
temperature for inverted nodes. Sum their balances to implement the exact
algebraic infinite-conductivity limit, without a huge numerical conductivity.
Variable mass, IAPWS enthalpy and moving faces are HEATREM extensions."""
from types import SimpleNamespace
import math
import numpy as np
from scipy.optimize import root


# Paulson–Simpson nine-band fit, coefficients as tabulated by Yang et al. (2017).
_SHORTWAVE_WEIGHTS = np.array([.237, .360, .179, .087, .080, .0246, .025, .007, .0004])
_SHORTWAVE_ABSORPTION_M_INV = np.array([.02874, .4405, 31.75, 182.5, 1201., 7937., 3195., 12790., 69440.])


def shortwave_heating(z_faces_m, entering_W, floor_heat_fraction):
    """Return absorbed layer powers (bottom first) and power reaching the floor."""
    # Collapse any exposed faces reached by solver trials at the uncovering event.
    depth_m = np.maximum(z_faces_m[-1]-z_faces_m, 0.0)
    through_faces_W = entering_W * (
        np.exp(-depth_m[:, None]*_SHORTWAVE_ABSORPTION_M_INV) @ _SHORTWAVE_WEIGHTS
    )
    layer_power_W = np.diff(through_faces_W)
    floor_power_W = through_faces_W[0]
    layer_power_W[0] += floor_heat_fraction*floor_power_W
    return layer_power_W, floor_power_W


def prepare_pool(c, L, table):
    """Layers run from floor to surface; one layer contains the full tube diameter."""
    area = c.b_m*c.l_m
    tube_volume = math.pi*c.D_o_m**2/4*L
    model = getattr(c, 'pool_model', 'uniform')
    below = c.N_b if model == 'stratified' else 0
    above = c.N_u if model == 'stratified' else 0
    tube_top = c.z_b_m+c.D_o_m
    fixed_z_faces = np.append(np.linspace(0, c.z_b_m, below+1), tube_top)
    fixed_volumes = area*np.diff(fixed_z_faces)
    fixed_volumes[-1] -= tube_volume
    if model == 'stratified' and np.any(fixed_volumes <= 0):
        raise ValueError('Nonpositive water volume in the tube band')
    return dict(c=c, table=table, area=area, tube_volume=tube_volume,
                model=model, n=below+1+above, tube_index=below,
                below=below, above=above, tube_top=tube_top, fixed_z_faces=fixed_z_faces,
                fixed_volumes=fixed_volumes)


def geometry(enthalpies, mass, p, trial=False):
    """Derive volumes, elevations and tube head from layer masses and densities."""
    h = np.atleast_1d(enthalpies)
    T = np.asarray(p['table'].at_h(h, solver_trial=trial))
    rho = np.asarray(p['table'].at_t(T)['rho'])
    if p['model'] == 'uniform':
        masses = np.array([mass])
        z_faces = np.array([0., (mass/rho[0]+p['tube_volume'])/p['area']])
        head_mass_per_area = rho[0]*max(z_faces[-1]-p['tube_top'], 0)
    else:
        # Faces below the tube top are fixed; faces above move with H.
        nf = p['below']+1
        fixed_masses = rho[:nf]*p['fixed_volumes']
        upper_height = (mass-fixed_masses.sum())/(p['area']*rho[nf:].mean())
        z_faces = np.concatenate((p['fixed_z_faces'],
                                p['tube_top']+upper_height*np.arange(1, p['above']+1)/p['above']))
        masses = np.concatenate((fixed_masses,
                                rho[nf:]*p['area']*upper_height/p['above']))
        head_mass_per_area = masses[nf:].sum()/p['area']
    if not trial and (np.any(masses <= 0) or np.any(np.diff(z_faces) <= 0)):
        raise ValueError('Dry layers or uncovered coil')
    return dict(T=T, rho=rho, masses=masses, z_faces=z_faces,
                centers=(z_faces[:-1]+z_faces[1:])/2, H=z_faces[-1],
                p_ext=p['c'].p_a_Pa+9.80665*head_mass_per_area,
                p_a_Pa=p['c'].p_a_Pa,
                T_mean=float(p['table'].at_h(np.dot(masses, h)/mass,
                                               solver_trial=trial)))


def transport(enthalpies, current, previous, dt, p):
    """Molecular conduction and mass displacement required by continuity.

    Mass rates are relative to moving faces, not momentum-based circulation.
    They conserve mass and enthalpy as rho and H change."""
    T = current['T']
    distances = np.maximum(np.diff(current['z_faces']), 1e-10)/2
    k = p['table'].at_t(T)['k']
    Phi_cond = p['area']*(T[:-1]-T[1:])/(distances[:-1]/k[:-1]+distances[1:]/k[1:])
    F = -np.cumsum(current['masses']-previous['masses'])[:-1]/dt
    h_donor = np.where(F >= 0, enthalpies[:-1], enthalpies[1:])
    Phi_adv = F*h_donor
    net = np.zeros(len(T))
    net[:-1] -= Phi_cond+Phi_adv
    net[1:] += Phi_cond+Phi_adv
    return net, Phi_cond, F


def inverted_groups(enthalpies, masses, groups):
    """Find contiguous unstable groups; averages only select the constraints.

    Recompute the final solution from the original step balances.
    Above 7.1 C water density decreases monotonically with enthalpy."""
    blocks = []
    for g in range(int(groups.max())+1):
        indices = np.flatnonzero(groups == g)
        blocks.append([indices.tolist(), float(masses[indices].sum()),
                        float(np.dot(masses[indices], enthalpies[indices]))])
        while len(blocks) > 1 and blocks[-2][2]/blocks[-2][1] > blocks[-1][2]/blocks[-1][1]+1e-5:
            b = blocks.pop()
            a = blocks.pop()
            blocks.append([a[0]+b[0], a[1]+b[1], a[2]+b[2]])
    new = np.empty_like(groups)
    for g, (indices, _, _) in enumerate(blocks):
        new[indices] = g
    return new


def implicit_step(previous, dt, sources, p, indices, circuit_masses, wall_capacities,
                  *, previous_pool=None):
    """Implicit balances with explicit ONB selection and mixing in the same step."""
    ih, im, iw = indices['layers'], indices['mass'], indices['walls']
    if hasattr(sources, 'prepare_step'):
        sources = sources.prepare_step(previous)
    nc = len(circuit_masses)
    # At a pressure change the old energy uses the masses at the preceding pressure.
    previous_geometry = geometry(previous[ih], previous[im], previous_pool or p)
    old_energy = previous_geometry['masses']*previous[ih]
    groups = np.arange(p['n'])
    candidate = previous.copy()
    nfev = 0
    # Scale enthalpies to temperature-like unknowns to condition the system.
    cp_ref = 4200.
    mass_ref = previous[im]
    for iteration in range(p['n']):
        ng = int(groups.max())+1
        h_G = np.array([np.average(candidate[ih][groups == g],
                                       weights=previous_geometry['masses'][groups == g]) for g in range(ng)])
        x0 = np.concatenate((candidate[:nc]/cp_ref, h_G/cp_ref,
                             [candidate[im]/mass_ref], candidate[iw]))

        def reconstruct(x):
            y = previous.copy()
            y[:nc] = x[:nc]*cp_ref
            y[ih] = x[nc:nc+ng][groups]*cp_ref
            y[im] = x[nc+ng]*mass_ref
            y[iw] = x[nc+ng+1:]
            return y

        def residuals(x):
            y = reconstruct(x)
            current = geometry(y[ih], y[im], p, trial=True)
            q = sources(y)
            transported, _, _ = transport(y[ih], current, previous_geometry, dt, p)
            node_error = current['masses']*y[ih]-old_energy-dt*(q['pool']+transported)
            group_error = np.bincount(groups, weights=node_error, minlength=ng)
            group_masses = np.bincount(groups, weights=previous_geometry['masses'], minlength=ng)
            return np.concatenate((
                (circuit_masses*(y[:nc]-previous[:nc])-dt*q['circuit'])/(circuit_masses*cp_ref),
                group_error/(group_masses*cp_ref),
                [(y[im]-previous[im]+dt*(q['m_dot_ev']-q.get('m_dot_rain', 0.)-q.get('m_dot_makeup', 0.)))/mass_ref],
                (wall_capacities*(y[iw]-previous[iw])-dt*q['walls'])/wall_capacities,
            ))

        def jacobian(x):
            # Circuit and wall couplings are local. Perturb independent cells together;
            # only geometry and groups require full Jacobian columns.
            J = np.zeros((len(x), len(x)))
            rows = np.arange(nc)
            coeff = dt*getattr(p['c'], 'm_dot_kg_s', 0.)/circuit_masses
            J[rows, rows] = 1+coeff
            J[rows, (rows-1) % nc] -= coeff
            y = reconstruct(x)
            base = sources(y)
            eps = 1e-5
            trial_state = y.copy()
            trial_state[:nc] += cp_ref*eps
            q = sources(trial_state)
            J[rows, rows] -= dt*(q['circuit']-base['circuit'])/(circuit_masses*cp_ref*eps)
            nw = len(wall_capacities)//2
            if nw:
                cells = np.arange(p['c'].N_m, p['c'].N_m+nw)
                inner = nc+ng+1+np.arange(nw)
                outer = inner+nw
                J[inner, cells] = -dt*(q['walls'][:nw]-base['walls'][:nw])/(wall_capacities[:nw]*eps)
                for face, columns in [(0, inner), (nw, outer)]:
                    trial_state = y.copy()
                    trial_state[iw.start+face:iw.start+face+nw] += eps
                    q = sources(trial_state)
                    delta = q['walls']-base['walls']
                    J[inner, columns] = -dt*delta[:nw]/(wall_capacities[:nw]*eps)
                    J[outer, columns] = -dt*delta[nw:]/(wall_capacities[nw:]*eps)
                    J[columns, columns] += 1
                    J[cells, columns] = -dt*(q['circuit'][cells]-base['circuit'][cells])/(circuit_masses[cells]*cp_ref*eps)
                    if face == nw:
                        g = groups[p['tube_index']]
                        mg = previous_geometry['masses'][groups == g].sum()
                        J[nc+g, columns] = dt*(delta[:nw]+delta[nw:])/(mg*cp_ref*eps)
            r0 = residuals(x)
            for column in range(nc, nc+ng+1):
                trial_state = x.copy()
                trial_state[column] += eps
                J[:, column] = (residuals(trial_state)-r0)/eps
            return J

        solution = root(residuals, x0, jac=jacobian, method='hybr', options={'xtol': 1e-9})
        nfev += solution.nfev
        error = residuals(solution.x)
        if not np.all(np.isfinite(error)) or np.max(abs(error)) > 1e-7:
            # If the local Jacobian fails, retry from the latest candidate with full
            # finite differences. Keep the same residual acceptance thresholds.
            alternative = root(residuals, solution.x, method='hybr', options={'xtol': 1e-9})
            nfev += alternative.nfev
            other_error = residuals(alternative.x)
            if np.all(np.isfinite(other_error)) and (not np.all(np.isfinite(error))
                                                     or np.max(abs(other_error)) < np.max(abs(error))):
                solution, error = alternative, other_error
        # Termination for poor progress is acceptable only if balances converge.
        if not np.all(np.isfinite(error)) or np.max(abs(error)) > 1e-7:
            raise RuntimeError(f'Stratified step did not converge: residual {np.max(abs(error)):g}')
        candidate = reconstruct(solution.x)
        current = geometry(candidate[ih], candidate[im], p, trial=True)
        new_groups = inverted_groups(candidate[ih], current['masses'], groups)
        if np.array_equal(new_groups, groups):
            q = sources(candidate)
            candidate[indices['cumulative']] = previous[indices['cumulative']]+dt*q['cumulative']
            transported, Phi_cond, F = transport(candidate[ih], current, previous_geometry, dt, p)
            # Individual node residuals reconstruct the internal group mixing flux.
            node_residual = (current['masses']*candidate[ih]-old_energy)/dt-q['pool']-transported
            mixing = -np.cumsum(node_residual)[:-1]
            return candidate, dict(nfev=nfev, iterations=iteration+1, groups=groups,
                                   mixing=mixing, conduction=Phi_cond, F=F)
        groups = new_groups
    raise RuntimeError('Mixing did not converge')


def integrate_layers(sources, initial, p, indices, circuit_masses, wall_capacities, events, c,
                     observe_step=None, sources_at_time=None):
    """Advance implicit steps; save solved states without interpolating inversions."""
    end = c.duration_h*3600
    outputs = np.append(np.arange(0, end, c.output_interval_s), end)
    y = initial.copy()
    t = 0.
    times, states = [t], [y.copy()]
    diagnostics = [dict(mixing=np.zeros(p['n']-1), conduction=np.zeros(p['n']-1),
                         F=np.zeros(p['n']-1), groups=np.arange(p['n']))]
    saved_pools = [p]
    previous_pool, previous_boundary = p, None
    info = diagnostics[0]
    event_times = [[] for _ in events]
    nfev = steps = retries = 0
    stop = False
    for outlet in outputs[1:]:
        while t < outlet-1e-8:
            step_sources, boundary, step_pool = (
                (sources, outlet, p) if sources_at_time is None else sources_at_time(t)
            )
            if previous_boundary is not None and boundary != previous_boundary:
                # The new forcing can violate a limit immediately, before any step
                # under that forcing can be taken.
                for event_index, event in enumerate(events):
                    if event(t, y) < 0:
                        event_times[event_index].append(t)
                        stop = True
                        break
                if stop:
                    break
                if observe_step is not None:
                    observe_step(t, y)
            dt = min(c.dt_max_s, c.dt_strat_max_s, outlet-t, boundary-t)
            before = np.array([e(t, y) for e in events])
            while True:
                try:
                    next_state, info = implicit_step(y, dt, step_sources, step_pool, indices,
                                                     circuit_masses, wall_capacities,
                                                     previous_pool=previous_pool)
                    break
                except (RuntimeError, ValueError, FloatingPointError) as error:
                    dt /= 2
                    retries += 1
                    if dt < 1e-3:
                        failure = RuntimeError(f'Stratified step failed at t={t:g} s: {error}')
                        failure.y = y.copy()
                        failure.time_s = t
                        raise failure from error
            after = np.array([e(t+dt, next_state) for e in events])
            crossed = np.flatnonzero((before >= 0) & (after <= 0))
            if len(crossed):
                # Locate the first limit by re-solving steps from the same previous state.
                low, high = 0., dt
                for _ in range(36):
                    midpoint = (low+high)/2
                    trial_state, details = implicit_step(y, midpoint, step_sources, step_pool, indices,
                                                         circuit_masses, wall_capacities,
                                                         previous_pool=previous_pool)
                    margins = np.array([e(t+midpoint, trial_state) for e in events])
                    if np.any(margins[crossed] < 0):
                        high = midpoint
                    else:
                        low = midpoint
                        next_state, info = trial_state, details
                    if high-low < 1e-5:
                        break
                dt = low
                if dt <= 0:
                    next_state = y.copy()
                event_index = int(crossed[np.argmin(abs(
                    np.array([events[i](t+dt, next_state) for i in crossed])))])
                event_times[event_index].append(t+dt)
                stop = True
            t += dt
            y = next_state
            previous_pool = step_pool
            if sources_at_time is not None:
                previous_boundary = boundary
            if observe_step is not None:
                observe_step(t, y)
            nfev += info['nfev']
            steps += 1
            if stop:
                break
        if t > times[-1]:
            times.append(t)
            states.append(y.copy())
            diagnostics.append(info)
            saved_pools.append(previous_pool)
        if stop:
            break
    return SimpleNamespace(t=np.array(times), y=np.array(states).T,
                           t_events=event_times, diagnostics=diagnostics, pools=saved_pools,
                           last_step_boundary=previous_boundary,
                           nfev=nfev, steps=steps, retries=retries)
