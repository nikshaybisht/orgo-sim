"""ChemResolve - Chunk 3: descriptor extraction.

Pull the chemical data a chemist actually wants from an RDKit molecule:
identity (formula, mass, charge), structure (H-bonding, TPSA, rings), and the
Lipinski "rule of five" druglikeness numbers.

Each field is computed defensively: if RDKit can't produce one (e.g. logP has no
parameters for an exotic metal), that field comes back as None instead of
crashing the whole report.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from rdkit import Chem, rdBase
from rdkit.Chem import Crippen, Descriptors, rdMolDescriptors


@dataclass
class MoleculeDescriptors:
    # Identity / basic
    formula: str | None
    molecular_weight: float | None
    exact_mass: float | None
    formal_charge: int | None
    # Structural
    h_bond_donors: int | None
    h_bond_acceptors: int | None
    tpsa: float | None
    rotatable_bonds: int | None
    ring_count: int | None
    # Druglikeness
    logp: float | None
    lipinski_violations: int | None

    def as_dict(self) -> dict:
        return asdict(self)


def _safe(fn, default=None):
    """Run a descriptor function, returning `default` if RDKit complains."""
    try:
        return fn()
    except Exception:
        return default


def compute(mol: Chem.Mol) -> MoleculeDescriptors:
    """Compute all descriptors for a molecule."""
    with rdBase.BlockLogs():  # some descriptors warn on unusual atoms
        formula = _safe(lambda: rdMolDescriptors.CalcMolFormula(mol))
        mw = _safe(lambda: round(Descriptors.MolWt(mol), 2))
        exact = _safe(lambda: round(Descriptors.ExactMolWt(mol), 4))
        charge = _safe(lambda: Chem.GetFormalCharge(mol))
        hbd = _safe(lambda: rdMolDescriptors.CalcNumHBD(mol))
        hba = _safe(lambda: rdMolDescriptors.CalcNumHBA(mol))
        tpsa = _safe(lambda: round(rdMolDescriptors.CalcTPSA(mol), 2))
        rot = _safe(lambda: rdMolDescriptors.CalcNumRotatableBonds(mol))
        rings = _safe(lambda: rdMolDescriptors.CalcNumRings(mol))
        logp = _safe(lambda: round(Crippen.MolLogP(mol), 2))

    violations = _lipinski_violations(mw, logp, hbd, hba)

    return MoleculeDescriptors(
        formula=formula,
        molecular_weight=mw,
        exact_mass=exact,
        formal_charge=charge,
        h_bond_donors=hbd,
        h_bond_acceptors=hba,
        tpsa=tpsa,
        rotatable_bonds=rot,
        ring_count=rings,
        logp=logp,
        lipinski_violations=violations,
    )


def _lipinski_violations(mw, logp, hbd, hba) -> int | None:
    """Count Lipinski rule-of-five violations (>1 suggests poor oral absorption)."""
    if None in (mw, logp, hbd, hba):
        return None
    return sum([mw > 500, logp > 5, hbd > 5, hba > 10])
