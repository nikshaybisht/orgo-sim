"""In-window 3D structure drawing on a matplotlib 3D axes (no browser).

`embed()` generates 3D coordinates once (the slow step); `draw()` paints them
in a chosen style (ball-and-stick / wireframe / spacefill) onto a matplotlib
Axes3D, which the GUI hosts via FigureCanvasTkAgg.
"""

from __future__ import annotations

from rdkit import Chem, rdBase
from rdkit.Chem import AllChem

# CPK-ish atom colours.
_COLOR = {
    "H": "#e8e8e8", "C": "#404040", "N": "#3050f8", "O": "#ff2010",
    "S": "#e6c000", "P": "#ff8000", "F": "#50e050", "Cl": "#20d020",
    "Br": "#a05030", "I": "#9020b0", "Na": "#ab5cf2", "K": "#8f40d4",
    "Fe": "#e06633", "Pt": "#c0c0d0", "B": "#ffb5b5",
}
_DEFAULT_COLOR = "#ff60c0"

# Covalent radii (Angstrom) used for relative sphere sizes.
_RADIUS = {
    "H": 0.31, "C": 0.76, "N": 0.71, "O": 0.66, "S": 1.05, "P": 1.07,
    "F": 0.57, "Cl": 1.02, "Br": 1.20, "I": 1.39, "Na": 1.66, "K": 2.03,
    "Fe": 1.32, "Pt": 1.36, "B": 0.84,
}
_DEFAULT_RADIUS = 0.8


def embed(mol) -> Chem.Mol:
    """Return a copy of `mol` with explicit Hs and a 3D conformer.

    Raises ValueError if RDKit can't embed it (some organometallics).
    """
    with rdBase.BlockLogs():
        m = Chem.AddHs(Chem.Mol(mol))
        params = AllChem.ETKDGv3()
        params.randomSeed = 0xF00D
        if AllChem.EmbedMolecule(m, params) != 0:
            if AllChem.EmbedMolecule(m, useRandomCoords=True, randomSeed=0xF00D) != 0:
                raise ValueError("could not generate 3D coordinates for this structure")
        try:
            AllChem.MMFFOptimizeMolecule(m)
        except Exception:
            try:
                AllChem.UFFOptimizeMolecule(m)
            except Exception:
                pass
    return m


def draw(ax, mol, style: str = "ball-and-stick") -> None:
    """Draw a 3D-embedded molecule onto a matplotlib Axes3D."""
    conf = mol.GetConformer()
    xs, ys, zs, colors, sizes = [], [], [], [], []
    for atom in mol.GetAtoms():
        pos = conf.GetAtomPosition(atom.GetIdx())
        sym = atom.GetSymbol()
        xs.append(pos.x)
        ys.append(pos.y)
        zs.append(pos.z)
        colors.append(_COLOR.get(sym, _DEFAULT_COLOR))
        radius = _RADIUS.get(sym, _DEFAULT_RADIUS)
        if style == "spacefill":
            sizes.append((radius * 55) ** 2)
        elif style == "wireframe":
            sizes.append(0)
        else:  # ball-and-stick
            sizes.append((radius * 22) ** 2)

    # Bonds as grey sticks (thin lines in wireframe mode).
    line_width = 1.3 if style == "wireframe" else 3.0
    for bond in mol.GetBonds():
        a = conf.GetAtomPosition(bond.GetBeginAtomIdx())
        b = conf.GetAtomPosition(bond.GetEndAtomIdx())
        ax.plot([a.x, b.x], [a.y, b.y], [a.z, b.z],
                color="#888888", linewidth=line_width, zorder=1)

    if style != "wireframe":
        ax.scatter(xs, ys, zs, c=colors, s=sizes, depthshade=True,
                   edgecolors="black", linewidths=0.3, zorder=2)

    ax.set_axis_off()
    _equal_aspect(ax, xs, ys, zs)


def _equal_aspect(ax, xs, ys, zs) -> None:
    if not xs:
        return
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1.0)
    cx = (max(xs) + min(xs)) / 2
    cy = (max(ys) + min(ys)) / 2
    cz = (max(zs) + min(zs)) / 2
    ax.set_xlim(cx - span / 2, cx + span / 2)
    ax.set_ylim(cy - span / 2, cy + span / 2)
    ax.set_zlim(cz - span / 2, cz + span / 2)
    try:
        ax.set_box_aspect((1, 1, 1))
    except Exception:
        pass
