"""ChemResolve - interactive chemistry resolver.

Usage:
    python chemresolve.py                # interactive prompt loop
    python chemresolve.py "morphine"     # one-shot single molecule
    python chemresolve.py molecules.csv  # batch (first column = names)

Pipeline: input -> detect type -> resolve -> verify -> descriptors -> render -> report.
"""

from __future__ import annotations

import csv as _csv
import os
import sys

from rdkit import Chem, rdBase

from chemresolve import cache, descriptors, renderer, report, resolver, verify

OUTPUTS = os.path.join(os.getcwd(), "outputs")

BANNER = (
    "========================================\n"
    "CHEMRESOLVE\n"
    "Molecule -> Structure -> Chemical Data\n"
    "========================================\n"
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _strip_bom(s: str) -> str:
    # A UTF-8 BOM can arrive as U+FEFF, or (on Windows, via pipes/Excel CSVs read
    # as cp1252) as the three mojibake chars below. Strip either from the front.
    for bom in ("﻿", "\xef\xbb\xbf"):
        if s.startswith(bom):
            return s[len(bom):]
    return s


def _is_smiles(query: str) -> bool:
    with rdBase.BlockLogs():
        return Chem.MolFromSmiles(query.strip()) is not None


def _safe_name(query: str) -> str:
    cleaned = "".join(c if c.isalnum() else "_" for c in query.strip())[:60]
    return cleaned or "molecule"


def _print_error() -> None:
    print("\n[ERROR]\n")
    print("Could not resolve molecule.\n")
    print("Try:")
    print("  - a valid molecule name")
    print("  - a valid SMILES")
    print("  - 'help'")


def show_help() -> None:
    print("\nExamples:")
    for example in ("caffeine", "morphine", "aspirin", "8-hydroxyquinoline", "CCO", "c1ccccc1"):
        print(f"  {example}")
    print("\nCommands: help, exit, quit")


# --------------------------------------------------------------------------- #
# Core pipeline
# --------------------------------------------------------------------------- #
def process_molecule(query: str, want_svg: bool = False, use_cache: bool = True, verbose: bool = True):
    query = _strip_bom(query).strip()  # tolerate a BOM from piped / Excel-CSV input
    if not query:
        return None

    # Cache hit: rebuild from the stored SMILES, no network needed.
    cached = cache.get(query) if use_cache else None
    if cached and cached.get("smiles"):
        mol = Chem.MolFromSmiles(cached["smiles"])
        if mol is not None:
            desc = descriptors.compute(mol)
            png = renderer.render_png(mol, os.path.join(OUTPUTS, _safe_name(query) + ".png"))
            svg = renderer.render_svg(mol, os.path.join(OUTPUTS, _safe_name(query) + ".svg")) if want_svg else None
            print()
            print(report.format_report(
                query, Chem.MolToSmiles(mol), desc, cached["verification_status"],
                None, "loaded from local cache", cached.get("cid"), png, svg, from_cache=True,
            ))
            return cached["verification_status"]

    # Fresh resolution.
    is_smiles = _is_smiles(query)
    if verbose:
        print("\nResolving molecule...\n")
        print(f"[OK] Input detected: {'SMILES' if is_smiles else 'molecule name'}")

    try:
        mol = resolver.to_mol(query)
    except ValueError:
        _print_error()
        return None
    if verbose:
        print("[OK] RDKit parsing successful")

    # Verification only makes sense for names (a SMILES has no name to crosscheck).
    if is_smiles:
        status, score, note, cid, source = (
            verify.REVIEW, None, "direct SMILES input - no name to crosscheck", None, "direct SMILES",
        )
    else:
        result = verify.verify(query)
        status, score, note, cid = result.status, result.score, result.notes, result.cid
        source = "OPSIN" if result.opsin else ("PubChem" if result.pubchem else "unknown")
        if verbose and result.opsin is not None and result.pubchem is None:
            print("[--] PubChem returned no match (offline, or name not in PubChem)")
    if verbose:
        print(f"[OK] Resolved via: {source}")
        print(f"[OK] Verification: {status}")

    canonical = Chem.MolToSmiles(mol)
    desc = descriptors.compute(mol)
    png = renderer.render_png(mol, os.path.join(OUTPUTS, _safe_name(query) + ".png"))
    svg = renderer.render_svg(mol, os.path.join(OUTPUTS, _safe_name(query) + ".svg")) if want_svg else None

    if use_cache:
        cache.put(query, canonical, desc.formula, cid, status)

    print()
    print(report.format_report(query, canonical, desc, status, score, note, cid, png, svg))
    if status == verify.FAIL:
        print("\nWARNING: OPSIN and PubChem disagree - verification FAILED. Treat with caution.")
    return status


# --------------------------------------------------------------------------- #
# Modes
# --------------------------------------------------------------------------- #
def interactive() -> None:
    print(BANNER)
    while True:
        try:
            query = input("Enter molecule name / SMILES:\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return
        low = query.lower()
        if low in ("exit", "quit"):
            print("Goodbye.")
            return
        if low == "help":
            show_help()
            continue
        if not query:
            continue

        process_molecule(query)

        try:
            again = input("\n------------------------------------\nSearch another molecule? [y/n]\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return
        if again in ("n", "no", "exit", "quit"):
            print("Goodbye.")
            return


def batch(csv_path: str) -> None:
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        rows = list(_csv.reader(fh))
    names: list[str] = []
    start = 1 if rows and rows[0] and rows[0][0].strip().lower() in ("name", "molecule", "query") else 0
    for row in rows[start:]:
        if row and row[0].strip():
            names.append(row[0].strip())

    print(f"Batch: {len(names)} molecule(s)\n")
    mols, legends = [], []
    for name in names:
        status = process_molecule(name, verbose=False)
        try:
            with rdBase.BlockLogs():
                mols.append(resolver.to_mol(name))
            legends.append(f"{name} [{status}]")
        except ValueError:
            print(f"  (skipped {name!r} in grid - could not resolve)")

    if mols:
        grid = os.path.join(OUTPUTS, "batch_grid.png")
        renderer.render_grid(mols, grid, legends)
        print(f"\nGrid image saved -> {grid}")


def main(argv: list[str]) -> None:
    if not argv:
        interactive()
    elif len(argv) == 1 and argv[0].lower().endswith(".csv"):
        batch(argv[0])
    else:
        process_molecule(argv[0])


def entry() -> None:
    """Console script entry (setuptools)."""
    main(sys.argv[1:])


if __name__ == "__main__":
    entry()
