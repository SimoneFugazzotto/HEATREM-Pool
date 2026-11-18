"""Original supplied correlation-figure styling, with approved centered titles."""
import matplotlib.pyplot as plt
INK,GRAY,BLUE,HEAT,TEAL='#253441','#687985','#17668a','#b44927','#218b79'
METAL,ORANGE='#b98752','#CF662A'
LCOL={8.0:BLUE,10.0:HEAT,12.0:TEAL}
STYLE={'font.family': 'DejaVu Sans', 'mathtext.fontset': 'stix', 'font.size': 10.5, 'axes.edgecolor': '#687985', 'axes.labelcolor': '#253441', 'axes.titlecolor': '#253441', 'xtick.color': '#687985', 'ytick.color': '#687985', 'xtick.labelcolor': '#253441', 'ytick.labelcolor': '#253441', 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#dfe6ea', 'grid.linewidth': 0.8, 'axes.linewidth': 0.9, 'legend.frameon': False, 'legend.fontsize': 10, 'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.titlelocation': 'center', 'axes.labelsize': 10.5, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.04, 'lines.linewidth': 2.0, 'svg.fonttype': 'path', 'pdf.fonttype': 42}
def save(fig,folder,name):
    folder.mkdir(parents=True,exist_ok=True)
    try:
        for ext in ('png','svg'):
            fig.savefig(folder/f'{name}.{ext}',facecolor='white')
    finally:
        plt.close(fig)
