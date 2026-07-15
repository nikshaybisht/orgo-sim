"""ChemResolve - Chunk 5: human-readable report.

Turn the resolved structure + descriptors + verification verdict into the
MOLECULE REPORT block the user sees.
"""

from __future__ import annotations

from chemresolve.descriptors import MoleculeDescriptors

_BAR = "=" * 40


def _val(x, suffix: str = "") -> str:
    """Format a value, showing 'n/a' for anything missing."""
    return "n/a" if x is None else f"{x}{suffix}"


def format_report(
    name: str,
    canonical_smiles: str,
    desc: MoleculeDescriptors,
    status: str,
    score,
    note: str,
    cid: int | None,
    png_path: str | None = None,
    svg_path: str | None = None,
    from_cache: bool = False,
) -> str:
    score_str = f" (score {score})" if score not in (None, "review") else ""
    rows = [
        _BAR,
        "MOLECULE REPORT" + ("  [cache hit]" if from_cache else ""),
        _BAR,
        "",
        f"Name:             {name}",
        f"Canonical SMILES: {canonical_smiles}",
        f"Formula:          {_val(desc.formula)}",
        f"Molecular Weight: {_val(desc.molecular_weight)}",
        f"Exact Mass:       {_val(desc.exact_mass)}",
        f"Formal Charge:    {_val(desc.formal_charge)}",
        "",
        "-- Descriptors --",
        f"H-Bond Donors:    {_val(desc.h_bond_donors)}",
        f"H-Bond Acceptors: {_val(desc.h_bond_acceptors)}",
        f"TPSA:             {_val(desc.tpsa)}",
        f"Rotatable Bonds:  {_val(desc.rotatable_bonds)}",
        f"Ring Count:       {_val(desc.ring_count)}",
        f"LogP:             {_val(desc.logp)}",
        f"Lipinski Viol.:   {_val(desc.lipinski_violations)}",
        "",
        f"Verification:     {status}{score_str}",
        f"  -> {note}",
        f"PubChem CID:      {_val(cid)}",
    ]
    if png_path:
        rows.append(f"PNG:              saved -> {png_path}")
    if svg_path:
        rows.append(f"SVG:              saved -> {svg_path}")
    rows.append(_BAR)
    return "\n".join(rows)
