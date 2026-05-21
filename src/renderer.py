"""ChemResolve - Chunk 4: rendering.

Draw molecules to image files. PNG for everyday use, SVG for publication-quality
vector output, and a grid for inspecting many molecules at once (handy for
eyeballing a benchmark run).
"""

from __future__ import annotations

import os

from rdkit import Chem
from rdkit.Chem import Draw, rdCoordGen
from rdkit.Chem.Draw import rdMolDraw2D

DEFAULT_SIZE = (500, 400)


def _with_coords(mol: Chem.Mol) -> Chem.Mol:
    """Give the molecule clean 2D coordinates for drawing."""
    rdCoordGen.AddCoords(mol)  # template-based layout, nicer than the default
    return mol


def render_png(mol: Chem.Mol, path: str, size: tuple[int, int] = DEFAULT_SIZE) -> str:
    """Write a PNG depiction and return the path."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    drawer.DrawMolecule(_with_coords(mol))
    drawer.FinishDrawing()
    with open(path, "wb") as fh:
        fh.write(drawer.GetDrawingText())
    return path


def render_svg(mol: Chem.Mol, path: str, size: tuple[int, int] = DEFAULT_SIZE) -> str:
    """Write a publication-friendly SVG depiction and return the path."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    drawer = rdMolDraw2D.MolDraw2DSVG(*size)
    drawer.DrawMolecule(_with_coords(mol))
    drawer.FinishDrawing()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(drawer.GetDrawingText())
    return path


def render_grid(
    mols: list[Chem.Mol],
    path: str,
    legends: list[str] | None = None,
    mols_per_row: int = 4,
) -> str:
    """Write a grid image of several molecules (batch / benchmark inspection)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    for m in mols:
        _with_coords(m)
    img = Draw.MolsToGridImage(
        mols,
        molsPerRow=mols_per_row,
        subImgSize=DEFAULT_SIZE,
        legends=legends or [""] * len(mols),
        returnPNG=False,
    )
    img.save(path)
    return path
