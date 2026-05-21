# ChemResolve

Turn a chemical **name or SMILES** into a **verified structure**, a set of
**chemical descriptors**, and a **rendered image** — with an independent
cross-database verification step, so you don't just trust the drawing.

> **"A molecule was drawn" is not the same as "the structure is correct."**
> ChemResolve resolves every input through two independent sources and compares
> them, returning a confidence verdict instead of blind trust.

---

## Pipeline

```
input  ->  detect type  ->  resolve  ->  verify  ->  descriptors  ->  render  ->  report
                            (OPSIN,        (OPSIN vs
                             PubChem)        PubChem)
```

## Features

- **Input**: chemical names (IUPAC or trivial) or SMILES strings.
- **Resolution**: SMILES parsed directly; names go to **OPSIN** first (offline),
  then fall back to **PubChem** — never round-tripping through OpenBabel.
- **Verification**: an *independent* OPSIN-vs-PubChem crosscheck. Identity is
  compared with **InChIKeys** (not raw canonical SMILES — different toolkits
  canonicalize differently, so their SMILES strings aren't comparable). Verdicts:
  | Verdict | Meaning |
  |---|---|
  | `PASS` (100) | OPSIN and PubChem agree exactly (full InChIKey match) |
  | `REVIEW` (75) | Same formula but differs in stereochemistry / charge / tautomer / connectivity, or only one source could resolve it, or a direct SMILES input (no name to crosscheck) |
  | `FAIL` (0) | Molecular formula mismatch between the two sources |
  | `SPECIAL_HANDLING_REQUIRED` | Metal present (organometallic); InChI identity is unreliable, so it's flagged for a chemist rather than force-failed |
  | `ERROR` | Neither source could resolve the name |
- **Descriptors**: molecular formula, molecular weight, exact mass, formal
  charge, H-bond donors/acceptors, TPSA, rotatable bonds, ring count, logP, and
  Lipinski rule-of-five violations.
- **Rendering**: PNG, publication-quality SVG, and a multi-molecule grid.
- **Caching**: a local SQLite cache so repeated lookups skip the network.
- **Modes**: interactive prompt loop, one-shot, and batch (CSV).

---

## Requirements

- **Python 3.10+** (developed on 3.11)
- A **Java runtime (JRE 11+)** — OPSIN is a Java library; `py2opsin` shells out
  to `java`, so it must be on your `PATH`.
- Python packages in [`requirements.txt`](requirements.txt): `rdkit`,
  `py2opsin`, `requests`, `pytest`.

## Setup

```bash
git clone https://github.com/nikshaybisht/orgo-sim.git
cd orgo-sim
pip install -r requirements.txt
java -version          # confirm a JRE 11+ is installed
```

---

## Usage

```bash
python chemresolve.py                 # interactive prompt loop
python chemresolve.py "morphine"      # one-shot single molecule
python chemresolve.py molecules.csv   # batch (first column = names) + grid image
```

Inside the interactive loop, type a molecule, or `help`, `exit`, or `quit`.

### Example

```
$ python chemresolve.py morphine

Resolving molecule...

[OK] Input detected: molecule name
[OK] RDKit parsing successful
[OK] Resolved via: OPSIN
[OK] Verification: PASS

========================================
MOLECULE REPORT
========================================

Name:             morphine
Canonical SMILES: CN1CC[C@]23c4c5ccc(O)c4O[C@H]2[C@@H](O)C=C[C@H]3[C@H]1C5
Formula:          C17H19NO3
Molecular Weight: 285.34
Exact Mass:       285.1365
Formal Charge:    0

-- Descriptors --
H-Bond Donors:    2
H-Bond Acceptors: 4
TPSA:             52.93
Rotatable Bonds:  0
Ring Count:       5
LogP:             1.2
Lipinski Viol.:   0

Verification:     PASS (score 100)
  -> OPSIN and PubChem agree exactly
PubChem CID:      5288826
PNG:              saved -> outputs/morphine.png
========================================
```

Images are written to `outputs/` (git-ignored).

---

## Project structure

```
orgo-sim/
├── chemresolve.py                  # interactive CLI entry point
├── requirements.txt
├── conftest.py                     # makes `src` importable in tests
├── src/
│   ├── resolver.py                 # name/SMILES -> standardized RDKit molecule
│   ├── verify.py                   # independent OPSIN-vs-PubChem crosscheck
│   ├── descriptors.py              # formula, mass, logP, TPSA, Lipinski, ...
│   ├── renderer.py                 # PNG / SVG / grid rendering
│   ├── report.py                   # the human-readable MOLECULE REPORT
│   └── cache.py                    # SQLite cache
├── tests/
│   ├── reference_molecules.csv     # gold benchmark set
│   ├── test_resolver.py
│   ├── test_verification.py
│   ├── test_descriptors.py
│   └── test_cache.py
└── conditions and markdownfiles/   # design specs that drove the build
    ├── BUILD.md
    ├── CHEMRESOLVE.md
    └── STRUCTURE_VERIFICATION.md
```

## Testing

```bash
python -m pytest -q
```

The suite (54 tests) checks: resolved formula vs a gold benchmark of 21
molecules; that **stereochemistry is preserved** (enantiomers and cis/trans
isomers get *different* InChIKeys); that the independent crosscheck never returns
an outright `FAIL`; descriptor values; and the cache round-trip.

---

## Scope

**Now:** single-molecule resolution, verification, descriptors, and reporting —
a reliable molecular-understanding tool.

**Parked (deliberately out of scope):** reaction balancing, product prediction,
mechanism generation, DFT/quantum verification, and spectroscopy prediction.
These are recorded in the spec docs as future ideas, not current goals.

## Built with

[RDKit](https://www.rdkit.org/) ·
[OPSIN](https://github.com/dan2097/opsin) (via
[py2opsin](https://github.com/JacksonBurns/py2opsin)) ·
[PubChem PUG REST](https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest)
