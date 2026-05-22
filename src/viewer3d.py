"""ChemResolve - interactive 3D viewer (py3Dmol, opens in the browser).

Generates 3D coordinates with RDKit, then renders an interactive (rotate/zoom)
view in the default web browser. Supports ball-and-stick, wireframe, and
spacefill styles.
"""

from __future__ import annotations

import os
import pathlib
import tempfile
import webbrowser

import py3Dmol
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem

STYLES = ("ball-and-stick", "wireframe", "spacefill")


def _embed_3d(mol) -> str:
    """Return a MolBlock with explicit Hs and 3D coordinates.

    Raises ValueError if RDKit can't embed the structure (common for some
    organometallics / disconnected metal complexes like ferrocene).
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
                pass  # an unoptimized geometry is still viewable
    return Chem.MolToMolBlock(m)


def _style_spec(style: str) -> dict:
    if style == "wireframe":
        return {"line": {"linewidth": 2}}
    if style == "spacefill":
        return {"sphere": {}}
    return {"stick": {"radius": 0.12}, "sphere": {"scale": 0.25}}  # ball-and-stick


def make_html(mol, label: str = "molecule", style: str = "ball-and-stick",
              width: int = 640, height: int = 520) -> str:
    """Build an interactive 3D HTML file and return its path."""
    molblock = _embed_3d(mol)
    view = py3Dmol.view(width=width, height=height)
    view.addModel(molblock, "mol")
    view.setStyle(_style_spec(style))
    view.setBackgroundColor("white")
    view.zoomTo()
    try:
        html = view._make_html()
    except AttributeError:  # newer py3Dmol
        html = view.write_html  # type: ignore[attr-defined]

    path = os.path.join(tempfile.gettempdir(), "chemresolve_3d.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return path


def open_in_browser(mol, label: str = "molecule", style: str = "ball-and-stick") -> str:
    """Render the molecule in the chosen style and open it in the browser."""
    path = make_html(mol, label=label, style=style)
    webbrowser.open(pathlib.Path(path).as_uri())
    return path
