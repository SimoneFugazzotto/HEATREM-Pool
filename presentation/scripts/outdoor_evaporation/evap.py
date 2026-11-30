"""Evaporation correlations (kg/(m2 h)) as in the HEATREM benchmark workbook
(sheet 'Correlazioni' / 'Parametri'); IAPWS-IF97 region-4 saturation pressure."""
import numpy as np
N = [None,0.11670521452767e4,-0.72421316703206e6,-0.17073846940092e2,0.12020824702470e5,
     -0.32325550322333e7,0.14915108613530e2,-0.48232657361591e4,0.40511340542057e6,
     -0.23855557567849,0.65017534844798e3]
def psat(Tc):
    T = np.asarray(Tc, float) + 273.15
    th = T + N[9]/(T - N[10])
    A = th**2 + N[1]*th + N[2]; B = N[3]*th**2 + N[4]*th + N[5]; C = N[6]*th**2 + N[7]*th + N[8]
    return (2*C/(-B + np.sqrt(B*B - 4*A*C)))**4 * 1e6
RD = 287.05
def _w(pv, p):  return 0.621945*pv/(p - pv)
def _rho_d(T, pv, p): return (p - pv)/(RD*(np.asarray(T)+273.15))
def shah(Ts, Ta, pvs, pva, u, p=101325.0, parts=False):
    ws, wa = _w(pvs, p), _w(pva, p)
    rs, ra = _rho_d(Ts, pvs, p), _rho_d(Ta, pva, p)
    enc = 35*rs*np.maximum(ra - rs, 0)**(1/3)*np.maximum(ws - wa, 0)
    efc = 5e-5*(pvs - pva)*(np.maximum(u, 0.12)/0.12)**0.8
    e = np.maximum(enc, efc)
    return (e, enc, efc) if parts else e
def rohwer(pvs, pva, u): return (1.37511e-4 + 8.24938e-5*u)*(pvs - pva)
def _rh_terms(Ts, Ta, pvs, pva, u, p):
    Tv = lambda T, pv: (np.asarray(T)+273.15)/(1 - 0.378*pv/p)
    dTv = np.maximum(Tv(Ts, pvs) - Tv(Ta, pva), 0)
    hfg = 2.501e6 - 2361*np.asarray(Ts)
    return 2.7*dTv**(1/3), 3.1*np.asarray(u), (pvs - pva)/100*3600/hfg
def ryan_harleman(Ts, Ta, pvs, pva, u, p=101325.0):
    a, b, f = _rh_terms(Ts, Ta, pvs, pva, u, p); return (a + b)*f
def adams_star(Ts, Ta, pvs, pva, u, p=101325.0):
    a, b, f = _rh_terms(Ts, Ta, pvs, pva, u, p); return np.sqrt(a*a + b*b)*f
