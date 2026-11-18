"""HEATREM plotting palette. Importing this module does not change Matplotlib.

Default curve order: blue, brick red, teal green, ochre, grey.
Use plt.rc_context(PLOT_STYLE) to apply the style to selected figures only.
"""
from cycler import cycler

INK = '#253441'
BLUE = '#17668a'
HEAT = '#b44927'
TEAL = '#218b79'
METAL = '#b98752'
GRAY = '#687985'
ORANGE = '#CF662A'
WATER = '#e3f0f5'
SAND = '#f0ddc6'

COLOR_CYCLE = (BLUE, HEAT, TEAL, METAL, GRAY)
REFERENCE_LENGTH_COLORS = {8.0: BLUE, 10.0: HEAT, 12.0: TEAL}

PLOT_STYLE = {
    'axes.prop_cycle': cycler(color=COLOR_CYCLE),
    'font.family': 'DejaVu Sans', 'mathtext.fontset': 'stix', 'font.size': 10.5,
    'text.color': INK, 'axes.edgecolor': GRAY, 'axes.labelcolor': INK,
    'axes.titlecolor': INK, 'xtick.color': GRAY, 'ytick.color': GRAY,
    'xtick.labelcolor': INK, 'ytick.labelcolor': INK,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
    'grid.color': '#dfe6ea', 'grid.linewidth': .8, 'axes.linewidth': .9,
    'legend.frameon': False, 'legend.fontsize': 10,
    'axes.titlelocation': 'center', 'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.labelsize': 10.5,
    'lines.linewidth': 2., 'svg.fonttype': 'none', 'pdf.fonttype': 42,
}


def length_colors(lengths):
    """Keep reference lengths consistent even if selected or reordered."""
    lengths = list(dict.fromkeys(float(length) for length in lengths))
    colors = {length: REFERENCE_LENGTH_COLORS[length] for length in lengths
              if length in REFERENCE_LENGTH_COLORS}
    unused = [color for color in COLOR_CYCLE if color not in colors.values()]
    index = 0
    for length in lengths:
        if length not in colors:
            colors[length] = (unused[index] if index < len(unused)
                              else COLOR_CYCLE[(index-len(unused)) % len(COLOR_CYCLE)])
            index += 1
    return colors
