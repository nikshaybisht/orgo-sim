"""ChemResolve - Chunk 2: structure verification (independent crosscheck).

A drawn molecule is NOT a verified molecule. This module resolves a name through
TWO independent sources - OPSIN (offline parser) and PubChem (curated database) -
and checks whether they agree, returning a confidence verdict instead of trusting
a single parser.

Why not compare canonical SMILES strings directly? Because OPSIN and PubChem use
*different* canonicalisation algorithms, so the same molecule yields different
canonical-SMILES text. The reliable identity test is to parse BOTH through RDKit
and compare **InChIKeys** - a hash designed for "are these the same molecule,"
with separate layers for connectivity vs stereochemistry/charge. That lets us tell:
    - identical                       (full InChIKey match)         -> PASS
    - same skeleton, different stereo/charge/tautomer (block match) -> REVIEW
    - different connectivity / formula                             -> FAIL
"""

from __future__ import annotations

from dataclasses import dataclass

from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors

from src.resolver import _from_opsin, pubchem_lookup

# Atomic numbers of non-metals + metalloids. Anything outside this set we treat
# as a metal, so organometallics route to special handling instead of being
# force-failed by organic identity rules (InChI is unreliable for metals).
_NONMETAL_ATOMIC_NUMS = {
    1, 2, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18,
    32, 33, 34, 35, 36, 52, 53, 54, 85, 86,
}

# Verdict labels.
PASS = "PASS"
REVIEW = "REVIEW"
FAIL = "FAIL"
SPECIAL = "SPECIAL_HANDLING_REQUIRED"
ERROR = "ERROR"


@dataclass
class Identity:
    """Everything we can derive from one SMILES, normalized through RDKit."""

    smiles: str
    canonical: str
    formula: str
    inchikey: str | None
    has_metal: bool

    @property
    def skeleton(self) -> str | None:
        """First InChIKey block = connectivity only (ignores stereo/charge)."""
        return self.inchikey.split("-")[0] if self.inchikey else None


@dataclass
class VerificationResult:
    name: str
    status: str
    score: object  # int 0-100, or "review"
    notes: str
    opsin: Identity | None = None
    pubchem: Identity | None = None
    cid: int | None = None

    def line(self) -> str:
        o = self.opsin.formula if self.opsin else "-"
        p = self.pubchem.formula if self.pubchem else "-"
        return f"[{self.status:<25}] {self.name:<22} score={self.score!s:<6} OPSIN={o} PubChem={p}  {self.notes}"


def _identity(smiles: str | None) -> Identity | None:
    """Parse a SMILES through RDKit into a comparable Identity, or None."""
    if not smiles:
        return None
    with rdBase.BlockLogs():  # hush expected parse/InChI chatter
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        try:
            inchikey = Chem.MolToInchiKey(mol) or None
        except Exception:
            inchikey = None  # InChI can fail (e.g. some organometallics)
    has_metal = any(
        a.GetAtomicNum() not in _NONMETAL_ATOMIC_NUMS for a in mol.GetAtoms()
    )
    return Identity(
        smiles=smiles,
        canonical=Chem.MolToSmiles(mol),
        formula=rdMolDescriptors.CalcMolFormula(mol),
        inchikey=inchikey,
        has_metal=has_metal,
    )


def verify(name: str) -> VerificationResult:
    """Crosscheck `name` across OPSIN and PubChem (fetches both, then compares)."""
    return verdict(name, _from_opsin(name), pubchem_lookup(name))


def verdict(name: str, opsin_smiles, pubchem_record) -> VerificationResult:
    """Build a verdict from ALREADY-FETCHED OPSIN SMILES + PubChem record.

    Separated from verify() so callers that already resolved the molecule (the
    pipeline) don't pay for a second OPSIN/PubChem round-trip.
    """
    opsin = _identity(opsin_smiles)
    pubchem = _identity(pubchem_record["smiles"]) if pubchem_record else None
    cid = pubchem_record["cid"] if pubchem_record else None

    # Couldn't resolve from either source.
    if opsin is None and pubchem is None:
        return VerificationResult(name, ERROR, 0, "no source could resolve this name")

    # Organometallic on either side: don't apply organic identity rules.
    if (opsin and opsin.has_metal) or (pubchem and pubchem.has_metal):
        note = "metal present; InChI identity unreliable - needs chemist review"
        if opsin and pubchem:
            agree = "formulas agree" if opsin.formula == pubchem.formula else "FORMULAS DIFFER"
            note = f"{note} ({agree})"
        return VerificationResult(name, SPECIAL, "review", note, opsin, pubchem, cid)

    # Only one source resolved: can't crosscheck, so it's unverified.
    if opsin is None or pubchem is None:
        present = "OPSIN" if opsin else "PubChem"
        return VerificationResult(
            name, REVIEW, "review",
            f"only {present} resolved it - no independent crosscheck",
            opsin, pubchem, cid,
        )

    # Both resolved: the real comparison.
    if opsin.inchikey and pubchem.inchikey and opsin.inchikey == pubchem.inchikey:
        return VerificationResult(name, PASS, 100, "OPSIN and PubChem agree exactly", opsin, pubchem, cid)

    if opsin.formula == pubchem.formula:
        if opsin.skeleton and opsin.skeleton == pubchem.skeleton:
            note = "same connectivity; differs in stereochemistry / charge / tautomer"
        else:
            note = "same formula but different connectivity (isomers?)"
        return VerificationResult(name, REVIEW, 75, note, opsin, pubchem, cid)

    return VerificationResult(
        name, FAIL, 0,
        f"formula mismatch: OPSIN {opsin.formula} vs PubChem {pubchem.formula}",
        opsin, pubchem, cid,
    )


if __name__ == "__main__":
    import sys

    names = sys.argv[1:] or ["caffeine", "morphine", "ferrocene", "aspirin"]
    for n in names:
        print(verify(n).line())
