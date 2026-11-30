"""HEATREM weekly deck: all numbers. Run: python -I analysis.py <bench.xlsx> <pub.xlsx> <outdir>"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, openpyxl, evap
bench, pub, out = sys.argv[1:4]
R = {}
EQ8 = lambda H, Href: (H/Href)**(1/7)         # Shah 2023, Eq. (8)
R['eq8_10m_to_0.3m'] = EQ8(0.3, 10)
R['eq8_3m_to_0.3m'] = EQ8(0.3, 3)

# ---------- BAM outdoor (Habib & Schalau 2019, SI Tab. S1) from pub workbook ----------
ws = openpyxl.load_workbook(pub, data_only=True)['Punti grafici']
rows = list(ws.iter_rows(values_only=True))
i0 = next(i for i, r in enumerate(rows) if r[0] == 'ID campagna')
pg = pd.DataFrame(rows[i0+1:], columns=rows[i0])
bam = pg[pg['ID campagna'] == 'BAM_OUT'].copy()
for c in ['E misurata (kg/m²/h)','Tw (°C)','Ta (°C)','UR (%)','u misurata (m/s)','E Shah']: bam[c] = bam[c].astype(float)
Tw, Ta, phi, u10, Em = (bam[c].values for c in ['Tw (°C)','Ta (°C)','UR (%)','u misurata (m/s)','E misurata (kg/m²/h)'])
phi = phi/100; pvs = evap.psat(Tw); pva = phi*evap.psat(Ta)
def stats(Ep, Em):
    d = (Ep - Em)/Em; return dict(MAD=100*np.mean(np.abs(d)), bias=100*np.mean(d), N=int(len(d)))
Es = evap.shah(Tw, Ta, pvs, pva, u10*R['eq8_10m_to_0.3m'])
R['bam_check_maxrel_vs_workbook'] = float(np.max(np.abs(Es/bam['E Shah'].values - 1)))
R['bam_shah_eq8'] = stats(Es, Em)
sens = {}
for lab, fac in [('No reduction (10 m)', 1.0),
                 ('Delgado n = 0.10 (open water)', 0.03**0.10),
                 ('Shah Eq. (8), n = 1/7', R['eq8_10m_to_0.3m']),
                 ('Delgado n = 0.43 (forest)', 0.03**0.43),
                 ('AS 3634: u = 0.15 u10', 0.15)]:
    s = stats(evap.shah(Tw, Ta, pvs, pva, u10*fac), Em); s['factor'] = fac; sens[lab] = s
R['bam_wind_sensitivity'] = sens
e_all, enc, efc = evap.shah(Tw, Ta, pvs, pva, u10*R['eq8_10m_to_0.3m'], parts=True)
R['bam_forced_dominant_points'] = int(np.sum(efc > enc))
e_q = evap.shah(Tw, Ta, pvs, pva, np.zeros_like(u10))   # Shah with u <= 0.12 m/s
R['bam_shah_quiet_floor'] = stats(e_q, Em)
bam_tab = pd.DataFrame(dict(Tw=Tw, Ta=Ta, phi=phi, u10=u10, u03=u10*R['eq8_10m_to_0.3m'], E_meas=Em, E_shah=Es,
                            E_shah_nc=enc, E_shah_fc=efc, E_himus=bam['E Himus–Hinchley'].astype(float).values,
                            E_boelter=bam['E Boelter'].astype(float).values, E_box=bam['E Box'].astype(float).values))
bam_tab.to_csv(os.path.join(out, 'bam_points.csv'), index=False)
bam_tab['E_rohwer'] = evap.rohwer(pvs, pva, u10*R['eq8_10m_to_0.3m'])   # Rohwer with the same 0.3 m wind as Shah
bam_tab.to_csv(os.path.join(out, 'bam_points.csv'), index=False)
# BAM's own model (Habib & Schalau 2019, Eq. 6-7) from HEATREM_BAM_Shah_30_prove.xlsx (sheet Calcoli, cached values), x1000 variant
if len(sys.argv) > 4:
    wc = openpyxl.load_workbook(sys.argv[4], data_only=True)
    cr = list(wc['Calcoli'].iter_rows(values_only=True)); ch = cr[0]; dr = list(wc['Dati'].iter_rows(values_only=True))
    cal = pd.DataFrame(cr[1:], columns=ch); dat = pd.DataFrame(dr[1:], columns=dr[0])
    out_ = dat['Gruppo'] == 'Outdoor'
    tw_ok = np.allclose(dat.loc[out_, 'T acqua [°C]'].astype(float).values, bam_tab['Tw'].values) and np.allclose(cal.loc[out_.values, 'Exp [kg/m² h]'].astype(float).values, Em, rtol=1e-6)
    assert tw_ok, 'BAM 30-test workbook rows do not match the S1 outdoor points'
    bam_tab['E_bam1000'] = cal.loc[out_.values, 'BAM x1000 [kg/m² h]'].astype(float).values
    bam_tab['E_bamSI'] = cal.loc[out_.values, 'BAM SI [kg/m² h]'].astype(float).values
bam_tab.to_csv(os.path.join(out, 'bam_points.csv'), index=False)
for k in ['E_himus','E_boelter','E_box','E_rohwer','E_bam1000','E_bamSI']:
    if k in bam_tab: R['bam_'+k] = stats(bam_tab[k].values, Em)

# ---------- Internal benchmark (bench workbook, sheet Dati) ----------
ws = openpyxl.load_workbook(bench, data_only=True)['Dati']
hdr = next(ws.iter_rows(min_row=5, max_row=5, values_only=True))
d = pd.DataFrame(list(ws.iter_rows(min_row=6, values_only=True)), columns=hdr)
d = d[d['N°'].notna() & (d['Includi (1/0)'] == 1)].copy()
num = ['T_s [°C]','T_a [°C]','p [Pa]','u usato [m/s]','p_v,s usata [Pa]','p_v,a usata [Pa]','e sperim. [kg/(m²·h)]','u originale [m/s]']
for c in num: d[c] = pd.to_numeric(d[c])
# Wind for BAM outdoor: Shah 2023 Eq. (8) from 10 m (workbook used a log profile, z0 = 0.03 m)
m = d['Serie'] == 'Habib-Schalau 2019 outdoor'
d['u'] = d['u usato [m/s]']; d.loc[m, 'u'] = d.loc[m, 'u originale [m/s]']*R['eq8_10m_to_0.3m']
Ts, Ta, p, u, pvs, pva, E = (d[c].values for c in ['T_s [°C]','T_a [°C]','p [Pa]','u','p_v,s usata [Pa]','p_v,a usata [Pa]','e sperim. [kg/(m²·h)]'])
P = {'Shah': evap.shah(Ts, Ta, pvs, pva, u, p), 'Rohwer': evap.rohwer(pvs, pva, u),
     'Ryan–Harleman': evap.ryan_harleman(Ts, Ta, pvs, pva, u, p), 'Adams*': evap.adams_star(Ts, Ta, pvs, pva, u, p)}
for k, v in P.items(): d['E_'+k] = v
quiet = u == 0
groups = {'All points': np.ones_like(quiet), 'Quiet air (u = 0)': quiet, 'Wind (u > 0)': ~quiet}
R['bench'] = {g: {k: stats(P[k][mk], E[mk]) for k in P} for g, mk in groups.items()}
# Shah uncertainty by regime
r = P['Shah']/E
def band(mk):
    s = stats(P['Shah'][mk], E[mk]); s['P10'] = float(np.percentile(r[mk], 10)); s['P90'] = float(np.percentile(r[mk], 90))
    s['within30'] = float(100*np.mean(np.abs(r[mk]-1) <= 0.30)); return s
reg = {'All': np.ones_like(quiet), 'Quiet air': quiet, 'Wind 0–2 m/s': (~quiet) & (u <= 2), 'Wind > 2 m/s': u > 2,
       'Tw > 50 °C, quiet': quiet & (Ts > 50), 'Tw > 50 °C, wind': (~quiet) & (Ts > 50)}
R['shah_regimes'] = {k: band(v) for k, v in reg.items()}
R['per_series'] = {s: {k: stats(P[k][(d['Serie'] == s).values], E[(d['Serie'] == s).values]) for k in P}
                   | {'u_min': float(d.loc[d['Serie'] == s, 'u'].min()), 'u_max': float(d.loc[d['Serie'] == s, 'u'].max()),
                      'Ts_min': float(d.loc[d['Serie'] == s, 'T_s [°C]'].min()), 'Ts_max': float(d.loc[d['Serie'] == s, 'T_s [°C]'].max())}
                   for s in d['Serie'].unique()}
R['n_points'] = int(len(d)); R['n_series'] = int(d['Serie'].nunique())
d[['Serie','T_s [°C]','T_a [°C]','u','e sperim. [kg/(m²·h)]'] + ['E_'+k for k in P]].to_csv(os.path.join(out, 'bench_points.csv'), index=False)
json.dump(R, open(os.path.join(out, 'results.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(R, indent=1, ensure_ascii=False))

# ---------- Overlap with Shah's database (Shah 2022 Tab. 1 / Shah 2023 Tab. 3, via pub workbook 'Campagne') ----------
OVERLAP = {  # series -> (class, Shah-database entry used for the comparison)
 'Sharpley-Boelter 1938': ('In Shah database', 'Sharpley e Boelter (1938), 29 pts'),
 'Boelter et al. 1946': ('In Shah database', 'Boelter et al. (1946), 24 pts'),
 'Inan-Atayilmaz 2017': ('In Shah database', 'İnan et al. (2017), 9 pts'),
 'Poós-Varju 2020': ('In Shah database', 'Poós e Varju (2020), 9 pts'),
 'Raimundo et al. 2014': ('In Shah database', 'Raimundo et al. (2014), 28 pts'),
 'Foncubierta Blázquez et al. 2023': ('In Shah database', 'Gallero et al. (2020 online), 32 pts: same ranges'),
 'Örvös-Szabó-Poós 2016': ('In Shah database', 'Poós e Szabó (2014), 1+4 pts: same ranges'),
 'Rohwer 1931': ('Uncertain', 'Rohwer (1931), 40 pts: different ranges'),
 'Poós-Varju 2016 (EXPRES)': ('Uncertain', 'Poós e Varju (2017), forced: similar ranges'),
 'Yen-Landvatter 1970': ('Not in Shah database', '—'),
 'Varju-Poós 2024': ('Not in Shah database', 'published after Shah (2023)'),
 'Habib-Schalau 2019 indoor': ('Not in Shah database', '—'),
 'Habib-Schalau 2019 outdoor': ('Not in Shah database', '—'),
}
d['cls'] = d['Serie'].map(lambda s: OVERLAP[s][0])
R['overlap'] = {s: list(v) for s, v in OVERLAP.items()}
R['overlap_counts'] = d['cls'].value_counts().to_dict()
R['by_class'] = {c: {g: {k: stats(P[k][mk & (d['cls'] == c).values], E[mk & (d['cls'] == c).values]) for k in ['Shah','Rohwer']}
                     for g, mk in groups.items() if (mk & (d['cls'] == c).values).any()} for c in d['cls'].unique()}
json.dump(R, open(os.path.join(out, 'results.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: R[k] for k in ['overlap_counts','by_class']}, indent=1, ensure_ascii=False))
mk = (d['cls'] == 'Not in Shah database').values & (d['Serie'] != 'Habib-Schalau 2019 outdoor').values
R['indep_without_bam_out'] = {k: stats(P[k][mk], E[mk]) for k in ['Shah', 'Rohwer']}
R['ranges'] = {'Ts': [float(Ts.min()), float(Ts.max())], 'u': [float(u.min()), float(u.max())], 'Ta': [float(Ta.min()), float(Ta.max())]}
R['bam_ranges'] = {c: [float(bam_tab[c].min()), float(bam_tab[c].max())] for c in ['Tw', 'Ta', 'phi', 'u10', 'u03', 'E_meas']}
json.dump(R, open(os.path.join(out, 'results.json'), 'w'), indent=1, ensure_ascii=False)
print(R['indep_without_bam_out'], R['ranges'], R['bam_ranges'])
