"""ChemResolve - Chunk 1: the molecule resolver.

Turn a chemical NAME or a SMILES string into a standardized RDKit molecule.

Resolution order:
    1. Looks like SMILES?   -> parse directly with RDKit
    2. Otherwise it's a name -> OPSIN (offline, needs Java)
    3. OPSIN found nothing   -> PubChem REST lookup (needs internet)
Then standardize. We never round-trip through OpenBabel.
"""

from __future__ import annotations

import urllib.parse
import warnings

import requests
from rdkit import Chem, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize

# Common lab abbreviations -> a name OPSIN & PubChem know. Mapping to a NAME
# (not a SMILES) keeps the two-source crosscheck working. PubChem fails on bare
# "DCM" (too ambiguous an acronym), so this table fills that gap and makes the
# usual solvents/reagents fast and deterministic.
_ABBREVIATIONS = {
    "dcm": "dichloromethane",
    "dce": "1,2-dichloroethane",
    "chcl3": "chloroform",
    "ccl4": "tetrachloromethane",
    "thf": "tetrahydrofuran",
    "dmso": "dimethyl sulfoxide",
    "dmf": "N,N-dimethylformamide",
    "dmac": "N,N-dimethylacetamide",
    "nmp": "1-methylpyrrolidin-2-one",
    "meoh": "methanol",
    "etoh": "ethanol",
    "ipa": "propan-2-ol",
    "acn": "acetonitrile",
    "mecn": "acetonitrile",
    "acoh": "acetic acid",
    "ac2o": "acetic anhydride",
    "tfa": "trifluoroacetic acid",
    "et2o": "diethyl ether",
    "etoac": "ethyl acetate",
    "et3n": "triethylamine",
    "dipea": "N,N-diisopropylethylamine",
    "dme": "1,2-dimethoxyethane",
    "dioxane": "1,4-dioxane",
    "tol": "toluene",
}


def expand_abbreviation(query: str) -> str:
    """Map a common lab abbreviation (DCM, THF, ...) to its full name, or return
    `query` unchanged if it isn't a known abbreviation."""
    return _ABBREVIATIONS.get(query.strip().lower(), query)


def to_mol(text: str) -> Chem.Mol:
    """Resolve a name or SMILES string to a standardized RDKit molecule."""
    text = expand_abbreviation(text.strip())

    # Step 1: try SMILES first. If RDKit parses it, it WAS a SMILES.
    # BlockLogs hushes RDKit's "SMILES Parse Error" noise - a failed parse
    # here just means "not a SMILES", which is expected, not an error.
    with rdBase.BlockLogs():
        mol = Chem.MolFromSmiles(text)

    # Steps 2 & 3: not a SMILES, so treat it as a name. OPSIN first
    # (fast, offline), then PubChem as a network fallback.
    if mol is None:
        smiles = _from_opsin(text)
        if not smiles:
            record = pubchem_lookup(text)
            smiles = record["smiles"] if record else None
        if not smiles:
            raise ValueError(f"Could not resolve {text!r} to a structure.")
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"Resolved SMILES {smiles!r} did not parse.")

    # Step 4: standardize so the same molecule always looks the same.
    return _standardize(mol)


def _from_opsin(name: str) -> str | None:
    """Name -> SMILES via OPSIN. Returns None if OPSIN finds no match.

    OPSIN is a Java library; py2opsin shells out to `java`, so a JRE must be
    installed and on PATH. py2opsin returns an empty string on no-match.
    """
    from py2opsin import py2opsin

    # A no-match makes py2opsin emit a RuntimeWarning; that's a normal,
    # handled outcome here (we fall back to PubChem), so quiet it.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = py2opsin(name, output_format="SMILES")
    return result.strip() or None


def pubchem_lookup(name: str) -> dict | None:
    """Name -> {cid, smiles, formula} via PubChem REST, or None on failure.

    One call returns the CID alongside the requested properties. PubChem
    renamed `IsomericSMILES` -> `SMILES` in 2025, so we try the new property
    name first and fall back to the legacy one. We want a stereo-preserving
    SMILES, not the connectivity-only form.
    """
    encoded = urllib.parse.quote(name)
    for prop in ("SMILES", "IsomericSMILES"):
        url = (
            "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
            f"{encoded}/property/{prop},MolecularFormula/JSON"
        )
        try:
            resp = requests.get(url, timeout=15)
            resp.raise_for_status()
            record = resp.json()["PropertyTable"]["Properties"][0]
            smiles = record.get(prop)
            if smiles:
                return {
                    "cid": record.get("CID"),
                    "smiles": smiles,
                    "formula": record.get("MolecularFormula"),
                }
        except (requests.RequestException, KeyError, IndexError, ValueError):
            continue
    return None


def _from_pubchem(name: str) -> str | None:
    """Thin SMILES-only wrapper around pubchem_lookup (kept for convenience)."""
    record = pubchem_lookup(name)
    return record["smiles"] if record else None


def _standardize(mol: Chem.Mol) -> Chem.Mol:
    """Normalize aromaticity/charges so equivalent inputs converge.

    Cleanup can choke on organometallics (ferrocene), so if it raises we fall
    back to the merely-sanitized molecule rather than losing the structure.
    """
    try:
        return rdMolStandardize.Cleanup(mol)
    except Exception:
        Chem.SanitizeMol(mol)
        return mol
