"""Figures for the solar slides, from verifica/radiazione_solare/results_summary.csv (commit 935fca4).

Usage (from any folder):  python figs.py [path/to/HEATREM repo]   (default: current folder)
Writes fig_solar_sensitivity.png and fig_solar_distributions.png in the current folder
and prints the numbers used in the slides.
"""
import csv, math, sys, os
REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, REPO)
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, FancyArrowPatch
from heatrem_style import PLOT_STYLE, INK, BLUE, HEAT, TEAL, METAL, GRAY, WATER

rows = list(csv.DictReader(open(os.path.join(REPO, 'verifica', 'radiazione_solare', 'results_summary.csv'))))
def get(G, a, mode, dt=2):
    for r in rows:
        if float(r['G_W_m2'])==G and abs(float(r['alpha'])-a)<1e-9 and r['mode']==mode and float(r['dt_s'])==dt:
            return {k: float(v) for k, v in r.items() if k!='mode'}
    raise KeyError((G,a,mode,dt))

M0 = get(0, .85, 'uniform')
MODES = [('surface','M1 – surface',BLUE), ('uniform','M2 – uniform',HEAT), ('half','M3 – hybrid',TEAL), ('bottom','M4 – bottom',METAL)]
GS = [200, 400, 800]

# ---------- sensitivity figure ----------
with plt.rc_context(PLOT_STYLE):
    fig, axs = plt.subplots(2, 1, figsize=(5.9, 4.55), sharex=True)
    w = 0.19
    for k, (mode, lab, col) in enumerate(MODES):
        xs = [i + (k-1.5)*w for i in range(3)]
        dm = [100*(get(G,.85,mode)['evaporated_kg']-M0['evaporated_kg'])/M0['evaporated_kg'] for G in GS]
        dt = [get(G,.85,mode)['T_bottom_C']-M0['T_bottom_C'] for G in GS]
        axs[0].bar(xs, dm, w*0.92, color=col, label=lab, zorder=3)
        axs[1].bar(xs, dt, w*0.92, color=col, zorder=3)
    axs[0].set_ylabel('Δ$m_{ev}$ / $m_{ev,M0}$ [%]')
    axs[1].set_ylabel('Δ$T_{bottom}$ [°C]')
    axs[0].set_title('Extra evaporated mass after 8 h, relative to no sun', pad=6)
    axs[1].set_title('Bottom-layer temperature rise after 8 h', pad=6)
    axs[1].set_xticks(range(3)); axs[1].set_xticklabels([f'{g}' for g in GS])
    axs[1].set_xlabel('Global horizontal irradiance $G$ [W/m²]')
    for a in axs: a.grid(axis='x', visible=False); a.set_axisbelow(True)
    axs[0].set_ylim(0, 20); axs[1].set_ylim(0, 25)
    fig.legend(loc='upper center', ncol=4, bbox_to_anchor=(0.53, 1.0), fontsize=9.5, handlelength=1.2, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=1.2)
    fig.savefig('fig_solar_sensitivity.png', dpi=300, transparent=True)

# ---------- schematic of the distributions ----------
H0, zt = 0.30, 0.1103
layers = [(0,.0125),(.0125,.025),(.025,.0375),(.0375,.05),(.05,zt),(zt,H0)]
with plt.rc_context(PLOT_STYLE):
    fig, ax = plt.subplots(figsize=(5.6, 2.75))
    ax.set_axis_off(); ax.set_xlim(-0.08, 5.0); ax.set_ylim(-0.30, 0.70)
    W, S = 0.78, 1.0   # width of each pool, pitch
    zs = 1.5           # vertical exaggeration: drawn height = z*zs
    cases = [('M0','no sun',None), ('M1','surface','surface'), ('M2','uniform','uniform'),
             ('M3','hybrid','half'), ('M4','bottom','bottom')]
    for k,(tag,name,mode) in enumerate(cases):
        x0 = k*S
        for j,(za,zb) in enumerate(layers):
            if mode=='surface': share = 1.0 if j==5 else 0
            elif mode=='uniform': share = 0.45
            elif mode=='half': share = 0.45*0.5 + (0.75 if j==5 else 0)
            elif mode=='bottom': share = 1.0 if j==0 else 0
            else: share = 0
            ax.add_patch(Rectangle((x0, za*zs), W, (zb-za)*zs, facecolor=WATER, edgecolor='none', zorder=1))
            if share>0:
                ax.add_patch(Rectangle((x0, za*zs), W, (zb-za)*zs, facecolor=HEAT, alpha=min(share,1)*0.85, edgecolor='none', zorder=2))
            ax.plot([x0, x0+W], [zb*zs]*2, color=GRAY, lw=0.5 if j<5 else 0, zorder=3)
        # coil cross-sections in the tube band
        r = 0.0603/2*zs
        for cx in (0.15, 0.39, 0.63):
            kx = (5.08/5.6)/(1.0/2.75)
            ax.add_patch(Ellipse((x0+cx, 0.05*zs + r), 2*r*0.92*kx, 2*r*0.92, facecolor='white', edgecolor=INK, lw=0.7, zorder=4))
        ax.plot([x0, x0, x0+W, x0+W], [H0*zs+0.06, 0, 0, H0*zs+0.06], color=INK, lw=1.2, zorder=5)
        ax.plot([x0, x0+W], [H0*zs]*2, color=BLUE, lw=1.4, zorder=5)
        if mode:
            ax.add_patch(FancyArrowPatch((x0+W/2, 0.66), (x0+W/2, H0*zs+0.03), arrowstyle='-|>', mutation_scale=10, color=METAL, lw=1.6, zorder=5))
        ax.text(x0+W/2, -0.07, tag, ha='center', va='top', fontsize=10.5, fontweight='bold', color=INK)
        ax.text(x0+W/2, -0.17, name, ha='center', va='top', fontsize=9.5, color=INK)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig('fig_solar_distributions.png', dpi=300, transparent=True)

# ---------- numbers used in the slides ----------
def p(*a): print(*a)
for G in GS:
    m1, m2 = get(G,.85,'surface'), get(G,.85,'uniform')
    p(G, 'M1-M2 evap kg %.2f (%.2f %%), level mm %.2f, Tb %.2f, Tm %.2f, Ts %.2f' % (
        m1['evaporated_kg']-m2['evaporated_kg'], 100*(m1['evaporated_kg']-m2['evaporated_kg'])/m2['evaporated_kg'],
        10*(m2['level_cm']-m1['level_cm']), m2['T_bottom_C']-m1['T_bottom_C'], m2['T_mean_C']-m1['T_mean_C'], m1['T_surface_C']-m2['T_surface_C']))
m2 = get(400,.85,'uniform')
p('M2-M0 400: %.2f kg, %.2f %%' % (m2['evaporated_kg']-M0['evaporated_kg'], 100*(m2['evaporated_kg']-M0['evaporated_kg'])/M0['evaporated_kg']))
p('alpha range M2 400: %.2f kg' % (get(400,1.0,'uniform')['evaporated_kg']-get(400,.6,'uniform')['evaporated_kg']))
p('dt check: %.4f kg' % max(abs(get(400,.85,m,1)['evaporated_kg']-get(400,.85,m)['evaporated_kg']) for m in ('uniform','surface')))
Vw = 8*0.30 - math.pi/4*0.0603**2*12
p('Vw %.4f m3, q %.1f W/m3, Qsol %s kW' % (Vw, .85*400*8/Vw, [.85*g*8/1000 for g in GS]))
