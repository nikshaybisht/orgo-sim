"""pytest suite for the resolver + renderer (Chunk 1 / Chunk 4)."""

import os

import pytest
from rdkit import Chem

from src import renderer
from src.resolver import to_mol


def test_resolves_name():
    assert to_mol("caffeine") is not None


def test_resolves_smiles():
    assert to_mol("CCO") is not None  # ethanol as SMILES


def test_two_names_one_molecule():
    # Different names for the same molecule must give the same canonical SMILES.
    assert Chem.MolToSmiles(to_mol("caffeine")) == Chem.MolToSmiles(to_mol("1,3,7-trimethylxanthine"))


def test_stereo_preserved():
    mol = to_mol("C[C@@H]1C[C@H]1C(=O)O")
    centers = Chem.FindMolChiralCenters(mol, useLegacyImplementation=False)
    assert len(centers) >= 1


def test_bogus_input_raises():
    with pytest.raises(ValueError):
        to_mol("not_a_real_molecule_xyz")


def test_abbreviation_dcm():
    from rdkit.Chem import rdMolDescriptors

    from src.resolver import expand_abbreviation
    assert expand_abbreviation("DCM") == "dichloromethane"
    assert rdMolDescriptors.CalcMolFormula(to_mol("DCM")) == "CH2Cl2"


def test_render_png(tmp_path):
    out = os.path.join(str(tmp_path), "caffeine.png")
    renderer.render_png(to_mol("caffeine"), out)
    assert os.path.exists(out) and os.path.getsize(out) > 0


def test_render_svg(tmp_path):
    out = os.path.join(str(tmp_path), "caffeine.svg")
    renderer.render_svg(to_mol("caffeine"), out)
    assert os.path.exists(out) and "<svg" in open(out, encoding="utf-8").read()
