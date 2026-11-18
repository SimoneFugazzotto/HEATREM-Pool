"""Two-panel spatial sensitivity against a declared finest-grid comparator."""
from ._refinement import read_wide,plot_study


def from_csv(path,output,spec):
    return from_runs(read_wide(path,spec['runs']),output,spec)


def from_runs(runs,output,spec):
    return plot_study(runs,spec['plot'],output)
