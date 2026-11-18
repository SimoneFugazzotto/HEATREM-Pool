"""Lightweight plot-only helpers; importing this module does not run HEATREM."""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

COLORS = ('#b44927', '#17668a', '#1b9280')
STYLE = {'font.family':'DejaVu Sans', 'font.size':13, 'text.color':'#253441',
         'axes.labelcolor':'#253441', 'xtick.color':'#253441', 'ytick.color':'#253441',
         'axes.edgecolor':'#9CADB7', 'axes.spines.top':False, 'axes.spines.right':False,
         'svg.fonttype':'none', 'pdf.fonttype':42}


def common_times(runs):
    times = next(iter(runs.values()))['time_s']
    if not all(np.array_equal(r['time_s'], times) for r in runs.values()):
        raise ValueError('Runs must have identical saved times; no silent interpolation')
    return times


def first_order_errors(values, steps):
    """Original time-plot model: fit differences from the largest step, p=1.

    The plotted 2:1 scaling is imposed, not independent convergence evidence.
    Return signed C, |C|*dt, and relative fit residual at each saved time.
    """
    values, steps = np.asarray(values), np.asarray(steps, dtype=float)
    if values.shape[0] != 3 or steps.shape != (3,) or not np.all(np.diff(steps) < 0):
        raise ValueError('Three runs with strictly decreasing time steps required')
    a = steps[0]-steps[1:]
    delta = values[0]-values[1:]
    coefficient = np.sum(a[:,None]*delta, axis=0)/np.dot(a,a)
    residual = np.linalg.norm(delta-a[:,None]*coefficient, axis=0)
    scale = np.linalg.norm(delta, axis=0)
    relative = np.divide(residual, scale, out=np.zeros_like(residual), where=scale>0)
    return coefficient, steps[:,None]*abs(coefficient), relative


def observed_order(values, ratio=2.):
    """Pointwise order diagnostic; sign reversals and zero differences give NaN."""
    values = np.asarray(values)
    a, b = values[0]-values[1], values[1]-values[2]
    valid = (a*b>0) & (abs(b)>100*np.finfo(float).eps*np.maximum(np.max(abs(values),axis=0),1.))
    order = np.full_like(a, np.nan, dtype=float)
    order[valid] = np.log(a[valid]/b[valid])/np.log(ratio)
    return order


def read_wide(path, aliases):
    data=np.genfromtxt(path,delimiter=',',names=True,ndmin=1)
    runs={}
    for name in aliases:
        arr=np.zeros(len(data),dtype=[('time_s',float),('T_s_C',float),('M_ev_kg',float)])
        arr['time_s']=data['time_s']
        arr['T_s_C']=data[f'Ts_{name}_C']
        arr['M_ev_kg']=data[f'Mev_{name}_kg']
        runs[name]=arr
    return runs


def save(fig, output, stem, tight=False):
    output.mkdir(parents=True, exist_ok=True)
    extra = dict(bbox_inches='tight',pad_inches=.04) if tight else {}
    for extension in ('png','svg'):
        fig.savefig(output/f'{stem}.{extension}',dpi=300,facecolor='white',**extra)
    plt.close(fig)


def plot_study(runs, plan, output):
    output = Path(output)
    times = common_times(runs)
    specs = plan['cases']
    temporal = plan['study'] == 'time'
    if temporal:
        style = STYLE | {'font.size':10.5,'mathtext.fontset':'stix','axes.titlesize':11,
                          'axes.titlelocation':'left','svg.fonttype':'path','axes.edgecolor':'#687985',
                          'xtick.color':'#687985','ytick.color':'#687985','axes.titlecolor':'#253441',
                          'xtick.labelcolor':'#253441','ytick.labelcolor':'#253441','axes.linewidth':.9,
                          'axes.labelsize':10.5,'lines.linewidth':2.,'savefig.dpi':300}
    else:
        style = STYLE
    diagnostics = {'time_s':times}
    with plt.rc_context(style):
        fig,axes = plt.subplots(1,2,figsize=(6.6,2.85) if temporal else (8,4.5),
                                gridspec_kw={'wspace':.42} if temporal else {})
        if temporal:
            fig.subplots_adjust(bottom=.29,top=.9)
        else:
            fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.25,wspace=.48)
        for ax,key,title,unit in zip(axes,('T_s_C','M_ev_kg'),
                                   ('Surface temperature','Evaporated mass'),('K','kg')):
            if temporal:
                steps = np.array([min(c['input']['dt_max_s'],c['input']['dt_strat_max_s']) for c in specs])
                values = np.array([runs[c['name']][key] for c in specs])
                _,errors,residual = first_order_errors(values,steps)
                diagnostics[key+'_fit_relative_residual'] = residual
                if np.allclose(steps[:-1]/steps[1:],2):
                    diagnostics[key+'_observed_order'] = observed_order(values)
                for step,error,color in zip(steps,errors,('#b44927','#17668a','#218b79')):
                    label = rf'$\Delta t$ = {step:g} s'+(' (base case)' if step==steps[0] else '')
                    ax.plot(times/3600,error,color=color,lw=1.5,label=label)
            else:
                reference = runs[plan['comparator']][key]
                displayed = [c for c in specs if c['name'] != plan['comparator']]
                for case,color in zip(displayed,COLORS):
                    c = case['input']
                    label = (f'{case["label"]} (N_b={c["N_b"]})' if plan['study']=='pool'
                             else case['label'] if plan['study']=='grid' else
                             f'{case["label"]} ({c["N_m"]}/{c["N_s"]}/{c["N_r"]})')
                    ax.plot(times/3600,abs(runs[case['name']][key]-reference),
                            color=color,lw=1.8,label=label)
            ax.set(title=title,xlabel='Time [h]',ylabel=f'{"Estimated error" if temporal else "Absolute difference"} [{unit}]',
                   xlim=(0,times[-1]/3600),ylim=(0,None))
            ax.title.set_weight('bold')
            if abs(times[-1]-28800)<1e-6:
                ax.set_xticks([0,2,4,6,8])
            ax.grid(color='#dfe6ea',linewidth=.8)
        handles,labels = axes[0].get_legend_handles_labels()
        fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,0) if temporal else (.52,.005),
                   ncol=len(labels),frameon=False,fontsize=9 if temporal else 10.5,
                   **(dict(handlelength=1.4,columnspacing=1.) if temporal else {}))
        stem = 'time_step_refinement' if temporal else 'grid_refinement'
        save(fig,output,stem,tight=temporal)
    if temporal:
        with (output/'time_diagnostics.csv').open('w',newline='',encoding='utf-8') as stream:
            writer=csv.writer(stream);writer.writerow(diagnostics)
            writer.writerows(zip(*diagnostics.values()))
    (output/f'{stem}_method.json').write_text(json.dumps(dict(study=plan['study'],
        cases=specs,comparator=plan['comparator'],
        method='Assumed first-order Richardson error model; inspect raw order and fit residuals.' if temporal else
               'Absolute differences against the finest saved run; no spatial Richardson extrapolation.',
        limitation='Numerical verification, not experimental validation.'),indent=2)+'\n',encoding='utf-8')
    print('Figures written to',output)
