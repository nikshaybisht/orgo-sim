# ChemResolve

**Repo:** `orgo-sim` on GitHub · **Package / CLI:** `chemresolve`

Turn a chemical **name or SMILES** into a structure, descriptors, and a rendered image, then **cross-check** the identity so you are not trusting a single database blindly.

> "A molecule was drawn" is not the same as "the structure is correct."

---

## Pipeline

```
input → detect type → resolve → verify → descriptors → render → report
                      (OPSIN /           (OPSIN vs
                       PubChem)            PubChem InChIKey)
```

## What it does

- **Input:** IUPAC or trivial names, or SMILES
- **Resolve:** SMILES via RDKit; names via **OPSIN** first (offline, needs Java), then **PubChem** (network)
- **Verify:** independent OPSIN vs PubChem comparison using **InChIKeys** (not raw SMILES strings)

| Verdict | Meaning |
|---------|---------|
| `PASS` (100) | Full InChIKey match |
| `REVIEW` (75) | Same formula but stereo/charge/tautomer/connectivity differ, or only one source, or direct SMILES |
| `FAIL` (0) | Formula mismatch between sources |
| `SPECIAL_HANDLING_REQUIRED` | Metal present; InChI is unreliable for organometallics |
| `ERROR` | Neither source resolved the name |

- **Descriptors:** formula, MW, exact mass, charge, H-bond donors/acceptors, TPSA, rotatable bonds, rings, logP, Lipinski violations
- **Render:** PNG, SVG, batch grid
- **Cache:** local SQLite so repeats skip the network

## Requirements

- Python **3.10+** (3.11 or 3.12 recommended)
- **Java JRE 11+** on `PATH` for OPSIN name resolution offline  
  Without Java: SMILES still work; names fall back to PubChem (needs internet)
- Packages: see `requirements.txt` / `pyproject.toml`

## Install

```bash
git clone https://github.com/nikshaybisht/orgo-sim.git
cd orgo-sim
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python -m pip install -U pip
pip install -e ".[dev]"
java -version
```

Or:

```bash
pip install -r requirements.txt
```

## Usage

```bash
chemresolve                      # interactive loop
chemresolve morphine             # one-shot
chemresolve molecules.csv        # batch + grid image
python -m chemresolve aspirin    # same without relying on PATH
```

Commands inside the loop: molecule name/SMILES, `help`, `exit`, `quit`.

Images go to `./outputs/` (gitignored). Cache goes to `./cache/` (or `CHEMRESOLVE_CACHE`).

### Example

```
$ chemresolve morphine

Resolving molecule...
[OK] Input detected: molecule name
[OK] RDKit parsing successful
[OK] Resolved via: OPSIN
[OK] Verification: PASS
...
Formula:          C17H19NO3
Verification:     PASS (score 100)
```

## Tests

```bash
python -m pytest -q
```

About 54 tests: formula vs gold benchmark (~21 molecules), stereo discrimination (enantiomers get different InChIKeys), crosscheck never forced FAIL incorrectly, descriptors, cache.

CI runs on Ubuntu with Java 17 + Python 3.11/3.12.

## Project layout

```
src/chemresolve/     package (resolver, verify, descriptors, renderer, report, cache, cli)
chemresolve.py       thin root entry for `python chemresolve.py`
tests/
docs/design/         original build specs
molecules.csv        sample batch file
```

## Scope

**In:** single-molecule resolve, verify, descriptors, report.

**Out (on purpose):** reaction balancing, product prediction, mechanisms, DFT, spectra.

## License

[MIT](LICENSE)

## Built with

[RDKit](https://www.rdkit.org/) · [OPSIN](https://github.com/dan2097/opsin) via [py2opsin](https://github.com/JacksonBurns/py2opsin) · [PubChem PUG REST](https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest)
