"""Figures for the HEATREM weekly deck. python -I figures.py <pub.xlsx> <outdir>  (needs results.json, bam_points.csv, bench_points.csv in outdir)"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, openpyxl, evap
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
pub, out = sys.argv[1:3]
R = json.load(open(os.path.join(out, 'results.json')))
INK, BLUE, HEAT, TEAL, METAL, GRAY = '#253441', '#17668a', '#b44927', '#218b79', '#b98752', '#687985'
LIGHT = '#c9d1d8'
# style of the HEATREM template figures: DejaVu Sans, light grid, bold title, grey left/bottom spines
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12, 'axes.edgecolor': '#5f6f7f', 'axes.labelcolor': INK,
    'xtick.color': INK, 'ytick.color': INK, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 1.0,
    'axes.titlesize': 13, 'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'axes.grid': True, 'grid.color': '#dde3e8',
    'grid.linewidth': 0.8, 'axes.axisbelow': True, 'legend.frameon': False, 'savefig.dpi': 300, 'mathtext.fontset': 'dejavusans'})
def save(fig, name): fig.savefig(os.path.join(out, name), bbox_inches='tight', pad_inches=0.04, transparent=False, facecolor='white'); plt.close(fig)

# --- Shah 2023 Table 3 (pub workbook, sheet Confronti) ---
ws = openpyxl.load_workbook(pub, data_only=True)['Confronti']
rows = list(ws.iter_rows(values_only=True)); i0 = next(i for i, r in enumerate(rows) if r[0] == 'ID')
cf = pd.DataFrame(rows[i0+1:], columns=rows[i0]).set_index('ID')
meth = [c[:-8] for c in cf.columns if c.endswith(' MAD (%)')]
LBL = {'Smith (1993/1994)': 'Smith et al. 1993/94', 'Jodat modificata': 'Mod. Jodat et al. 2012', 'Himus–Hinchley': 'Himus–Hinchley 1924',
       'Lurie–Michailoff': 'Lurie–Michailoff 1936', 'Biasin–Krumme': 'Biasin–Krumme 1974', 'Song–Chen': 'Song–Chen 2020', 'ASHRAE': 'ASHRAE 2019'}
YEAR = {'Shah': 2018, 'Box': 1876, 'Carrier': 1918, 'Himus–Hinchley': 1924, 'Rohwer': 1931, 'Lurie–Michailoff': 1936, 'Meyer': 1942,
        'Boelter': 1946, 'Baturin': 1972, 'Biasin–Krumme': 1974, 'VDI': 1994, 'Hens': 2009, 'Jodat modificata': 2012,
        'Raimundo': 2014, 'Hugo': 2015, 'İnan': 2017, 'Song–Chen': 2020}
def lab(m): return LBL.get(m, m) if m in LBL else (f'{m} {YEAR[m]}' if m in YEAR else m)
tab3 = {m: {k: float(cf.loc[k, f'{m} MAD (%)']) for k in ['TOTALE', 'BER_A', 'BER_B']} for m in meth}
json.dump({lab(m): v for m, v in tab3.items()}, open(os.path.join(out, 'table3.json'), 'w'), ensure_ascii=False, indent=1)
json.dump({lab(m): {k: float(cf.loc[k, f'{m} bias (%)']) for k in ['TOTALE', 'BER_A', 'BER_B']} for m in meth}, open(os.path.join(out, 'table3_bias.json'), 'w'), ensure_ascii=False, indent=1)

# F1 overall MAD
v = sorted(((tab3[m]['TOTALE'], m) for m in meth), reverse=True)
fig, ax = plt.subplots(figsize=(6.2, 5.6))
y = np.arange(len(v))
cols = [HEAT if m == 'Shah' else LIGHT for _, m in v]
ax.barh(y, [a for a, _ in v], color=cols, height=0.72)
for yi, (a, m) in zip(y, v):
    ax.text(a + 1.2, yi, f'{a:.1f}', va='center', fontsize=11, color=HEAT if m == 'Shah' else INK, fontweight='bold' if m == 'Shah' else 'normal')
ax.set_yticks(y, [lab(m) for _, m in v], fontsize=10.5)
for t, (_, m) in zip(ax.get_yticklabels(), v):
    if m == 'Shah': t.set_color(HEAT); t.set_fontweight('bold')
ax.set_title('Shah (2023), all data: 537 points', loc='center'); ax.grid(axis='y', visible=False)
ax.set_xlabel('MAD [%]'); ax.set_xlim(0, 115); ax.tick_params(axis='y', length=0)
ax.spines['left'].set_visible(False)
save(fig, 'fig_mad_all.png')

# F2 outdoor-only MAD (Bernhard 2019a, 2019b)
sel = ['Shah', 'Raimundo', 'Carrier', 'Rohwer', 'Meyer', 'Lurie–Michailoff', 'Smith (1993/1994)', 'Jodat modificata', 'Hugo', 'İnan']
sel = sorted(sel, key=lambda m: -(tab3[m]['BER_A'] + tab3[m]['BER_B']))
fig, ax = plt.subplots(figsize=(6.0, 4.9))
y = np.arange(len(sel)); h = 0.38
a = [tab3[m]['BER_A'] for m in sel]; b = [tab3[m]['BER_B'] for m in sel]
ax.barh(y + h/2, a, h, color=BLUE, label='Bernhard et al. 2019a (N = 5)')
ax.barh(y - h/2, b, h, color=TEAL, label='Bernhard et al. 2019b (N = 4)')
for yi, ai, bi in zip(y, a, b):
    ax.text(ai + 0.6, yi + h/2, f'{ai:.1f}', va='center', fontsize=10, color=INK)
    ax.text(bi + 0.6, yi - h/2, f'{bi:.1f}', va='center', fontsize=10, color=INK)
ax.set_yticks(y, [lab(m) for m in sel], fontsize=10.5)
for t, m in zip(ax.get_yticklabels(), sel):
    if m == 'Shah': t.set_color(HEAT); t.set_fontweight('bold')
ax.grid(axis='y', visible=False)
ax.set_xlabel('MAD [%]'); ax.set_xlim(0, 48); ax.tick_params(axis='y', length=0)
ax.spines['left'].set_visible(False)
ax.legend(loc='lower center', bbox_to_anchor=(0.42, 1.0), ncol=2, fontsize=10.5, handlelength=1.2)
ax.set_title('Outdoor swimming pool only', pad=30)
save(fig, 'fig_mad_outdoor.png')

# F3 parity Bernhard 2019a (coordinates digitized from Shah 2023, Fig. 1)
ws = openpyxl.load_workbook(pub, data_only=True)['Punti grafici']
rows = list(ws.iter_rows(values_only=True)); i0 = next(i for i, r in enumerate(rows) if r[0] == 'ID campagna')
pg = pd.DataFrame(rows[i0+1:], columns=rows[i0]); ber = pg[pg['ID campagna'] == 'BER_A']
x = ber['E misurata (kg/m²/h)'].astype(float).values
fig, ax = plt.subplots(figsize=(5.6, 5.0))
L = np.array([0, 1.1])
ax.plot(L, L, color=INK, lw=1.2, zorder=1); ax.plot(L, 1.2*L, color=GRAY, lw=1, ls='--', zorder=1); ax.plot(L, 0.8*L, color=GRAY, lw=1, ls='--', zorder=1)
ax.text(0.86, 1.2*0.86 + 0.012, '+20 %', color=GRAY, fontsize=11, ha='right', va='bottom', rotation=0)
ax.text(1.0, 0.8*1.0 - 0.015, '−20 %', color=GRAY, fontsize=11, ha='left', va='top')
ser = [('E Shah', 'Shah 2018', HEAT, 'o', 70), ('E Smith (1993/1994)', 'Smith et al. 1993/94', METAL, 's', 45),
       ('E İnan', 'İnan et al. 2017', TEAL, '^', 50), ('E ASHRAE', 'ASHRAE 2019', BLUE, 'D', 40), ('E Hens', 'Hens 2009', GRAY, 'v', 45)]
for c, l, col, mk, s in ser:
    ax.scatter(x, ber[c].astype(float).values, s=s, marker=mk, color=col, label=l, zorder=3, edgecolor='white', linewidth=0.6)
ax.set_xlim(0, 1.1); ax.set_ylim(0, 1.1); ax.set_aspect('equal')
ax.set_xlabel(r'Measured evaporation $e$  [kg/(m$^2$ h)]'); ax.set_ylabel(r'Predicted evaporation $e$  [kg/(m$^2$ h)]')
ax.legend(loc='upper left', fontsize=10.5, handletextpad=0.3)
ax.set_title('Bernhard et al. (2019a), outdoor pool')
save(fig, 'fig_parity_bernhard.png')

# F4 internal benchmark, quiet vs wind
B = R['bench']; laws = ['Shah', 'Rohwer', 'Ryan–Harleman', 'Adams*']; colmap = {'Shah': HEAT, 'Rohwer': BLUE, 'Ryan–Harleman': TEAL, 'Adams*': METAL}
grp = ['Quiet air (u = 0)', 'Wind (u > 0)']
fig, ax = plt.subplots(figsize=(6.2, 4.4)); w = 0.19
for j, g in enumerate(grp):
    for k, law in enumerate(laws):
        val = B[g][law]['MAD']; xx = j + (k - 1.5)*w
        ax.bar(xx, val, w*0.92, color=colmap[law], label=law if j == 0 else None)
        ax.text(xx, val + 1.2, f'{val:.1f}', ha='center', fontsize=10.5, color=INK)
ax.set_xticks([0, 1], [f"Quiet air, u = 0\n(N = {B[grp[0]]['Shah']['N']})", f"Wind, u > 0\n(N = {B[grp[1]]['Shah']['N']})"])
ax.set_ylabel('MAD per point [%]'); ax.set_ylim(0, 78); ax.tick_params(axis='x', length=0); ax.grid(axis='x', visible=False)
ax.legend(ncol=4, loc='lower center', bbox_to_anchor=(0.5, 1.0), fontsize=10.5, handlelength=1.2, columnspacing=1.0)
ax.set_title('Internal benchmark: 401 points, 13 series', pad=28)
save(fig, 'fig_bench_regimes.png')

# F5 Shah MAD per series by overlap class
ov = R['overlap']; ps = R['per_series']
order = ['In Shah database', 'Uncertain', 'Not in Shah database']; ccol = {order[0]: LIGHT, order[1]: METAL, order[2]: BLUE}
SH = {'Sharpley-Boelter 1938': 'Sharpley–Boelter 1938', 'Boelter et al. 1946': 'Boelter et al. 1946', 'Inan-Atayilmaz 2017': 'İnan–Atayılmaz 2017',
      'Poós-Varju 2020': 'Poós–Varju 2020', 'Raimundo et al. 2014': 'Raimundo et al. 2014', 'Foncubierta Blázquez et al. 2023': 'Foncubierta B. et al. 2023',
      'Örvös-Szabó-Poós 2016': 'Örvös et al. 2016', 'Rohwer 1931': 'Rohwer 1931', 'Poós-Varju 2016 (EXPRES)': 'Poós–Varju 2016',
      'Yen-Landvatter 1970': 'Yen–Landvatter 1970', 'Varju-Poós 2024': 'Varju–Poós 2024', 'Habib-Schalau 2019 indoor': 'BAM 2019, indoor',
      'Habib-Schalau 2019 outdoor': 'BAM 2019, outdoor'}
items = []
for c in order:
    s_c = sorted([s for s in ov if ov[s][0] == c], key=lambda s: ps[s]['Shah']['MAD'])
    items += [(s, c) for s in s_c]
fig, ax = plt.subplots(figsize=(6.3, 5.4)); y = np.arange(len(items))[::-1]
for yi, (s, c) in zip(y, items):
    v_ = ps[s]['Shah']['MAD']; ax.barh(yi, v_, 0.7, color=ccol[c])
    ax.text(v_ + 0.8, yi, f"{v_:.1f}  (N = {ps[s]['Shah']['N']})", va='center', fontsize=10.5, color=INK)
ax.set_yticks(y, [SH[s] for s, _ in items], fontsize=10.5); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Shah MAD per series [%]'); ax.set_xlim(0, 92); ax.grid(axis='y', visible=False); ax.set_title('Shah error by series')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=ccol[c], label=c) for c in order], loc='upper right', fontsize=11)
save(fig, 'fig_overlap.png')

# F6 parity BAM outdoor
bp = pd.read_csv(os.path.join(out, 'bam_points.csv'))
fig, ax = plt.subplots(figsize=(5.6, 5.0)); L = np.array([0, 32])
ax.plot(L, L, color=INK, lw=1.2, zorder=1); ax.plot(L, 1.2*L, color=GRAY, lw=1, ls='--', zorder=1); ax.plot(L, 0.8*L, color=GRAY, lw=1, ls='--', zorder=1)
ax.text(24.6, 28.6, '+20 %', color=GRAY, fontsize=11, ha='left', va='center')
ax.text(27, 0.8*27 - 0.5, '−20 %', color=GRAY, fontsize=11, ha='left', va='top')
for c, l, col, mk, s in [('E_shah', 'Shah 2018, $u$ at 0.3 m by Eq. (8)', HEAT, 'o', 60), ('E_bam1000', 'BAM model ×1000, $u$ at 10 m', BLUE, 's', 45)]:
    ax.scatter(bp['E_meas'], bp[c], s=s, marker=mk, color=col, label=l, zorder=3, edgecolor='white', linewidth=0.6)
ax.set_xlim(0, 32); ax.set_ylim(0, 32); ax.set_aspect('equal')
ax.set_xlabel(r'Measured evaporation $e$  [kg/(m$^2$ h)]'); ax.set_ylabel(r'Predicted evaporation $e$  [kg/(m$^2$ h)]')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=2, fontsize=10, handletextpad=0.3, columnspacing=1.0)
ax.set_title('BAM outdoor data, heated water')
save(fig, 'fig_parity_bam.png')

# F7 wind-height sensitivity (Shah on BAM outdoor)
Tw, Ta, phi, u10, Em = (bp[c].values for c in ['Tw', 'Ta', 'phi', 'u10', 'E_meas'])
pvs = evap.psat(Tw); pva = phi*evap.psat(Ta)
f = np.linspace(0.1, 1.0, 181); mad = []; bias = []
for fi in f:
    e = evap.shah(Tw, Ta, pvs, pva, u10*fi); dd = (e - Em)/Em; mad.append(100*np.mean(np.abs(dd))); bias.append(100*np.mean(dd))
fig, ax = plt.subplots(figsize=(6.3, 4.3))
ax.axhline(0, color=GRAY, lw=0.8)
ax.plot(f, mad, color=HEAT, lw=2, label='MAD'); ax.plot(f, bias, color=BLUE, lw=2, ls='--', label=r'$d_\mathrm{avg}$')
mk = {'AS 3634: u = 0.15 u10': ('AS 3634', 'below'), 'Delgado n = 0.43 (forest)': ('$n$ = 0.43', 'belowright'),
      'Shah Eq. (8), n = 1/7': ('Eq. (8), $n$ = 1/7', 'left'), 'Delgado n = 0.10 (open water)': ('$n$ = 0.10', 'left'),
      'No reduction (10 m)': ('no reduction', 'right')}
for k, (t, ha) in mk.items():
    s = R['bam_wind_sensitivity'][k]; ax.plot(s['factor'], s['MAD'], 'o', color=HEAT, ms=7, zorder=4)
    off = {'left': (-10, 6), 'right': (-8, 6), 'below': (0, 12), 'belowright': (6, 18)}[ha]
    ax.annotate(t, (s['factor'], s['MAD']), xytext=off, textcoords='offset points', ha={'left': 'right', 'right': 'right', 'below': 'center', 'belowright': 'left'}[ha], fontsize=11, color=INK)
ax.set_xlabel(r'Velocity ratio $u_{0.3}/u_{10}$ applied to the measured wind'); ax.set_ylabel('Deviation of Shah [%]'); ax.set_title('Shah on BAM outdoor data vs wind scaling')
ax.set_xlim(0.08, 1.02); ax.set_ylim(-40, 150); ax.legend(loc='upper left', fontsize=10.5)
save(fig, 'fig_wind_sens.png')
print('ok')
