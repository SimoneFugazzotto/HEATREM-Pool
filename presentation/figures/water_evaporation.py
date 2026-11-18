"""Approved water evaporation: rate on the left, cumulative mass on the right."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from .pool_temperatures import STYLE

PALETTE=((8,'#17668a'),(10,'#b44927'),(12,'#218b79'))
GRAY='#687985'

def from_runs(runs, output, spec):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    RUNS = {L: runs[f'L{L}'] for L in (8, 10, 12)}
    UNIFORM = runs['uniform']
    for run in [*RUNS.values(), UNIFORM]:
        if not np.array_equal(run['time_s'], RUNS[8]['time_s']):
            raise ValueError('All four cases require identical saved times')
        if not np.isfinite(run['M_ev_kg']).all() or not np.isfinite(run['m_dot_ev_kg_s']).all():
            raise ValueError('Nonfinite evaporation data')
    if RUNS[8]['time_s'][0] > 4 * 3600 or RUNS[8]['time_s'][-1] < 4.1 * 3600:
        raise ValueError('Saved results must cover the 4.00–4.10 h zoom interval')
    with plt.rc_context(STYLE):
        fig, left = plt.subplots(figsize=(6.8, 5.4))
        fig.subplots_adjust(left=0.115, right=0.855, top=0.925, bottom=0.15)
        right = left.twinx()
        mass, rate = (right, left)
        mass_style = '--'
        rate_style = '-'
        mass.set(ylim=(0, 330), ylabel='Evaporated water [kg]')
        rate.set(ylim=(0, 80), ylabel='Evaporation rate [kg/h]')
        left.set(xlim=(0, 8), xlabel='Time [h]', title='Water evaporation')
        left.set_xticks(np.arange(0, 9))
        right.spines['right'].set_visible(True)
        right.spines['right'].set_color(GRAY)
        right.grid(False)
        right.yaxis.labelpad = 9
        mass_lines = []
        rate_lines = []
        for L, color in PALETTE:
            mass_lines += mass.plot(RUNS[L]['time_s'] / 3600, RUNS[L]['M_ev_kg'], color=color, ls=mass_style)
            rate_lines += rate.plot(RUNS[L]['time_s'] / 3600, RUNS[L]['m_dot_ev_kg_s'] * 3600, color=color, ls=rate_style, lw=1.4, alpha=0.9)
        mass_lines += mass.plot(UNIFORM['time_s'] / 3600, UNIFORM['M_ev_kg'], color=GRAY, ls=':', lw=1.8)
        handles = [Line2D([], [], color=color, ls=rate_style, label=f'stratified, L = {L} m') for L, color in PALETTE]
        handles += [Line2D([], [], color=GRAY, ls=':', lw=1.8, label=f"uniform, L = {spec['plot']['uniform_length_m']:g} m"), Line2D([], [], color=GRAY, ls=mass_style, lw=1.4, label='cumulative evaporation (right axis)')]
        legend = left.legend(handles=handles, loc='upper left', fontsize=9.5)
        positions = {'left': [0.13, 0.46, 0.2, 0.17], 'right': [0.64, 0.095, 0.24, 0.2]}
        sides = {'mass': 'right', 'rate': 'left'}
        panels = []
        for quantity, main_axis in (('mass', mass), ('rate', rate)):
            side = sides[quantity]
            position = [0.64, 0.075, 0.24, 0.18] if False and quantity == 'mass' else positions[side]
            zoom = left.inset_axes(position, zorder=5)
            for L, color in PALETTE:
                values = RUNS[L]['M_ev_kg'] if quantity == 'mass' else RUNS[L]['m_dot_ev_kg_s'] * 3600
                zoom.plot(RUNS[L]['time_s'] / 3600, values, color=color, ls=mass_style if quantity == 'mass' else rate_style, lw=1.6 if quantity == 'mass' else 1.4)
            bottom, top, ticks = (71, 80, [72, 75, 78]) if quantity == 'mass' else (44.65, 47.35, [45, 46, 47])
            zoom.set(xlim=(4, 4.1), ylim=(bottom, top), xticks=[4, 4.05, 4.1], yticks=ticks)
            zoom.set_xlabel('Time [h]', fontsize=8, labelpad=2)
            title = 'Cumulative evaporation [kg]' if quantity == 'mass' else 'Evaporation rate [kg/h]'
            zoom.set_ylabel('Evaporated water [kg]' if quantity == 'mass' else title, fontsize=8 if quantity == 'mass' else 7, labelpad=5)
            tick_side = side
            zoom.yaxis.set_label_position(tick_side)
            if tick_side == 'left':
                zoom.yaxis.set_label_coords(-0.34, 0.5)
            if tick_side == 'left':
                zoom.yaxis.tick_left()
            else:
                zoom.yaxis.tick_right()
            zoom.tick_params(labelsize=7.5, length=3, pad=2)
            for spine in zoom.spines.values():
                spine.set_visible(True)
                spine.set_color(GRAY)
                spine.set_linewidth(0.8)
            main_axis.add_patch(Rectangle((4, bottom), 0.1, top - bottom, fill=False, edgecolor=GRAY, lw=0.9, alpha=0.75, zorder=8, joinstyle='miter'))
            panels.append((quantity, side, main_axis, zoom, bottom, top))
        fig.canvas.draw()
        for quantity, side, main_axis, zoom, bottom, top in panels:
            source_x = 4 if side == 'left' else 4.1
            target_x = 1 if side == 'left' else 0
            for source_y, target_y in ((top, 1), (bottom, 0)):
                source = fig.transFigure.inverted().transform(main_axis.transData.transform((source_x, source_y)))
                target = fig.transFigure.inverted().transform(zoom.transAxes.transform((target_x, target_y)))
                points = [source]
                points.append(target)
                fig.add_artist(Line2D(*np.asarray(points).T, transform=fig.transFigure, color=GRAY, lw=0.9, alpha=0.75, zorder=4))
        renderer = fig.canvas.get_renderer()
        legend_box = legend.get_window_extent(renderer)
        for main_axis, lines in ((mass, mass_lines), (rate, rate_lines)):
            for line in lines:
                path = line.get_path().transformed(main_axis.transData)
                assert not path.intersects_bbox(legend_box, filled=False)
                for _, _, _, zoom, _, _ in panels:
                    assert not path.intersects_bbox(zoom.get_window_extent(renderer), filled=False)
        for _, _, _, zoom, _, _ in panels:
            for label in (zoom.xaxis.label, zoom.yaxis.label, zoom.title):
                if not label.get_text():
                    continue
                box = label.get_window_extent(renderer)
                assert not box.overlaps(legend_box)
                for main_axis, lines in ((mass, mass_lines), (rate, rate_lines)):
                    for line in lines:
                        assert not line.get_path().transformed(main_axis.transData).intersects_bbox(box, filled=False)
        for extension in ('png', 'svg'):
            fig.savefig(output / f'water_evaporation.{extension}', dpi=300, facecolor='white')
        plt.close(fig)
