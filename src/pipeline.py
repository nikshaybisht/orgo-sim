"""ChemResolve - one-pass resolve + verify.

The naive flow resolved a name with OPSIN inside `to_mol`, then resolved it
AGAIN inside `verify` - two JVM startups + up to two PubChem calls per molecule,
which is what made the GUI feel slow. This module does it once: a single OPSIN
call and a single PubChem call, reused for both the structure and the verdict,
with the SQLite cache making repeats instant.
"""

from __future__ import annotations

from dataclasses import dataclass

from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors

from src import cache, resolver, verify


@dataclass
class Resolved:
    query: str
    mol: Chem.Mol
    smiles: str
    status: str
    score: object
    note: str
    cid: int | None
    source: str
    from_cache: bool = False


def _is_smiles(query: str) -> bool:
    with rdBase.BlockLogs():
        return Chem.MolFromSmiles(query.strip()) is not None


def resolve_and_verify(query: str, use_cache: bool = True) -> Resolved:
    """Resolve + verify a name/SMILES in a single pass. Raises ValueError if
    nothing resolves."""
    query = resolver.expand_abbreviation(query.strip())
    if not query:
        raise ValueError("empty input")

    # Cache hit: rebuild from the stored SMILES - no JVM, no network.
    if use_cache:
        cached = cache.get(query)
        if cached and cached.get("smiles"):
            mol = Chem.MolFromSmiles(cached["smiles"])
            if mol is not None:
                return Resolved(
                    query, mol, Chem.MolToSmiles(mol), cached["verification_status"],
                    None, "loaded from local cache", cached.get("cid"), "cache", True,
                )

    # Direct SMILES input: parse it, no name resolution or crosscheck.
    if _is_smiles(query):
        mol = resolver.to_mol(query)
        res = Resolved(
            query, mol, Chem.MolToSmiles(mol), verify.REVIEW, None,
            "direct SMILES input - no name to crosscheck", None, "direct SMILES",
        )
        if use_cache:
            cache.put(query, res.smiles, rdMolDescriptors.CalcMolFormula(mol), None, res.status)
        return res

    # Name: ONE OPSIN call + ONE PubChem call, reused for structure AND verdict.
    opsin_smiles = resolver._from_opsin(query)
    record = resolver.pubchem_lookup(query)
    chosen = opsin_smiles or (record["smiles"] if record else None)
    if not chosen:
        raise ValueError(f"Could not resolve {query!r} to a structure.")

    with rdBase.BlockLogs():
        mol = Chem.MolFromSmiles(chosen)
    if mol is None:
        raise ValueError(f"Resolved SMILES {chosen!r} did not parse.")
    mol = resolver._standardize(mol)

    v = verify.verdict(query, opsin_smiles, record)
    source = "OPSIN" if opsin_smiles else ("PubChem" if record else "unknown")
    smiles = Chem.MolToSmiles(mol)
    if use_cache:
        cache.put(query, smiles, rdMolDescriptors.CalcMolFormula(mol), v.cid, v.status)
    return Resolved(query, mol, smiles, v.status, v.score, v.notes, v.cid, source)
