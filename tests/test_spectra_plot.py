"""pytest suite for the schematic spectra plots + in-window 3D drawing.

Uses the Agg backend so no window is needed.
"""

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402
from mpl_toolkits.mplot3d import Axes3D  # noqa: E402,F401

from src import spectra_plot, spectroscopy, structure3d  # noqa: E402
from src.resolver import to_mol  # noqa: E402


def test_draw_all_creates_three_axes():
    mol = to_mol("aspirin")
    spec = spectroscopy.analyze(mol)
    fig = Figure()
    spectra_plot.draw_all(fig, mol, spec)
    assert len(fig.axes) == 3


def test_ms_plot_uses_correct_molecular_ion():
    mol = to_mol("benzene")  # monoisotopic ~78
    fig = Figure()
    ax = fig.add_subplot()
    spectra_plot.plot_ms(ax, mol)
    assert "78" in ax.get_title()


def test_structure3d_embed_and_draw():
    m3d = structure3d.embed(to_mol("ethanol"))
    fig = Figure()
    ax = fig.add_subplot(projection="3d")
    structure3d.draw(ax, m3d, "ball-and-stick")  # must not raise
    assert ax.has_data()
