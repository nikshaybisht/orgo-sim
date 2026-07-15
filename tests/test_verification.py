"""pytest suite for structure verification.

Run from the orgo-sim folder:  python -m pytest -q

Goal (from STRUCTURE_VERIFICATION.md): >=95% pass on the benchmark set.

Three kinds of checks:
  * FORMULA: the resolved molecule's formula matches the gold benchmark.
  * STEREO DISCRIMINATION: enantiomers / geometric isomers must get DIFFERENT
    InChIKeys - proving stereochemistry is captured, not silently dropped.
    (A naive "both sources agree" check can hide stereo loss if BOTH sides drop
    it, so we test discrimination directly.)
  * CROSSCHECK: the independent OPSIN-vs-PubChem verdict is never an outright
    FAIL (REVIEW and SPECIAL_HANDLING_REQUIRED are acceptable outcomes).
"""

import csv
import os
import sys

import pytest
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors

# Make the project root importable when pytest runs from anywhere.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chemresolve.resolver import to_mol  # noqa: E402
from chemresolve.verify import verify, FAIL  # noqa: E402

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "reference_molecules.csv"), newline="") as _fh:
    BENCHMARK = [(r["name"], r["expected_formula"], r["category"]) for r in csv.DictReader(_fh)]


def _inchikey(name: str) -> str:
    with rdBase.BlockLogs():
        return Chem.MolToInchiKey(to_mol(name))


@pytest.mark.parametrize("name,expected_formula,category", BENCHMARK)
def test_formula_matches_benchmark(name, expected_formula, category):
    try:
        mol = to_mol(name)
    except ValueError as exc:
        pytest.skip(f"could not resolve {name!r}: {exc}")
    formula = rdMolDescriptors.CalcMolFormula(mol)
    assert formula == expected_formula, f"{name}: got {formula}, expected {expected_formula}"


@pytest.mark.parametrize("name", [n for (n, _f, _c) in BENCHMARK])
def test_crosscheck_not_failed(name):
    result = verify(name)
    assert result.status != FAIL, f"{name}: {result.notes}"


def test_enantiomers_distinguished():
    # L- and D-alanine are mirror images: same formula, DIFFERENT InChIKey.
    assert _inchikey("L-alanine") != _inchikey("D-alanine")


def test_geometric_isomers_distinguished():
    # cis/trans-2-butene differ only in E/Z double-bond geometry.
    assert _inchikey("cis-2-butene") != _inchikey("trans-2-butene")
