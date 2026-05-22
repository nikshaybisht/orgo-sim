# ChemResolve

Turn a chemical **name or SMILES** into a **verified structure**, **chemical
descriptors**, **2D + interactive 3D** views, and **estimated spectroscopy** —
with an independent cross-database verification step, so you don't just trust the
drawing. Use it from a **desktop GUI** or the **command line**.

> **"A molecule was drawn" is not the same as "the structure is correct."**
> ChemResolve resolves every input through two independent sources and compares
> them, returning a confidence verdict instead of blind trust.

---

## Pipeline

```
input -> detect type -> resolve -> verify -> descriptors -> render (2D/3D) -> report + spectroscopy
                        (OPSIN,     (OPSIN vs
                         PubChem)     PubChem)
```

## Features

- **Input**: IUPAC or trivial names, SMILES, or common lab **abbreviations**
  (DCM, THF, DMSO, DMF, MeOH, …).
- **Resolution**: SMILES parsed directly; names go to **OPSIN** first (offline),
  then fall back to **PubChem**. One OPSIN + one PubChem call per molecule, with
  a **SQLite cache** for instant repeats.
- **Verification**: an *independent* OPSIN-vs-PubChem crosscheck via **InChIKeys**
  (not raw canonical SMILES — different toolkits canonicalize differently). Verdicts:
  | Verdict | Meaning |
  |---|---|
  | `PASS` (100) | OPSIN and PubChem agree exactly (full InChIKey match) |
  | `REVIEW` (75) | Same formula but differs in stereo / charge / tautomer / connectivity; or only one source resolved it; or a direct SMILES input |
  | `FAIL` (0) | Molecular-formula mismatch between the two sources |
  | `SPECIAL_HANDLING_REQUIRED` | Metal present (organometallic); InChI identity unreliable, so flagged rather than force-failed |
  | `ERROR` | Neither source could resolve the name |
- **Descriptors**: formula, molecular weight, exact mass, formal charge,
  H-bond donors/acceptors, TPSA, rotatable bonds, ring count, logP, Lipinski.
- **2D / 3D**: 2D PNG/SVG/grid; interactive **in-window 3D** (ball-and-stick /
  wireframe / spacefill, drag to rotate) and an optional browser 3D view.
- **Estimated spectroscopy** *(not measured/QM-predicted — see limitations)*:
  MS (monoisotopic mass, adducts, isotope hints, DoU — computed), IR & NMR
  (reference ranges for detected groups), UV-Vis (qualitative + suggested
  solvent), plus **schematic MS / IR / ¹H-NMR graphs**.
- **Interfaces**: a **Tkinter GUI** and a **CLI** (interactive / one-shot / batch).

> **Status:** the planned scope (CHEMRESOLVE.md Chunks 1–6) is **complete**, plus
> GUI, 3D, spectroscopy, and speed work beyond spec. See
> [Project status](#project-status), [Known limitations](#known-limitations), and
> the full report in **[export.md](export.md)**.

---

## Requirements

- **Python 3.10+** (developed on 3.11)
- A **Java runtime (JRE 11+)** — OPSIN is a Java library (`py2opsin` shells out to
  `java`), so it must be on your `PATH`.
- Python packages in [`requirements.txt`](requirements.txt): `rdkit`, `py2opsin`,
  `requests`, `pytest`, `py3Dmol`, `Pillow`, `matplotlib`.

## Setup

```bash
git clone https://github.com/nikshaybisht/orgo-sim.git
cd orgo-sim
pip install -r requirements.txt
java -version          # confirm a JRE 11+ is installed
```

## Usage

**GUI** (easiest): double-click `run_gui.bat`, or:

```bash
python gui.py
```

Type a molecule, press **Resolve**, and browse the **2D / 3D** structure and the
**Report / Spectroscopy / Spectra** tabs.

**CLI:**

```bash
python chemresolve.py                 # interactive prompt loop
python chemresolve.py "morphine"      # one-shot single molecule
python chemresolve.py molecules.csv   # batch (first column = names) + grid image
```

---

## Project structure

```
orgo-sim/
├── gui.py                          # Tkinter GUI (2D/3D + report/spectroscopy/spectra)
├── run_gui.bat                     # double-click launcher
├── chemresolve.py                  # interactive CLI entry point
├── requirements.txt
├── conftest.py
├── src/
│   ├── resolver.py                 # name/SMILES -> standardized RDKit mol (+ abbreviations)
│   ├── pipeline.py                 # one-pass resolve + verify (+ cache)
│   ├── verify.py                   # independent OPSIN-vs-PubChem crosscheck
│   ├── descriptors.py              # formula, mass, logP, TPSA, Lipinski, ...
│   ├── spectroscopy.py             # MS / IR / NMR / UV-Vis estimates (text)
│   ├── spectra_plot.py             # schematic MS / IR / 1H-NMR matplotlib plots
│   ├── structure3d.py              # in-window 3D (matplotlib)
│   ├── viewer3d.py                 # browser 3D (py3Dmol)
│   ├── renderer.py                 # 2D PNG / SVG / grid
│   ├── report.py                   # the human-readable MOLECULE REPORT
│   └── cache.py                    # SQLite cache
├── tests/                          # 65 tests + reference_molecules.csv benchmark
└── conditions and markdownfiles/   # design specs (BUILD / CHEMRESOLVE / STRUCTURE_VERIFICATION)
```

## Testing

```bash
python -m pytest -q     # 65 passed
```

Covers: resolved formula vs a 21-molecule gold benchmark; **stereochemistry
preserved** (enantiomers and cis/trans get different InChIKeys); the crosscheck
never returns an outright `FAIL`; descriptor values; cache round-trip;
single-pass pipeline; spectroscopy values; spectra plots; 3D embedding;
abbreviation expansion.

---

## Project status

**Done — core tool complete:**

| Area | Status |
|---|---|
| Resolver (name/SMILES/abbreviations → structure) | ✅ |
| Two-source verification (InChIKey crosscheck, verdicts, organometallic policy) | ✅ |
| Descriptors (identity, structural, Lipinski) | ✅ |
| 2D rendering (PNG/SVG/grid) + interactive 3D (in-window + browser) | ✅ |
| Report + CLI (interactive / one-shot / batch) | ✅ |
| SQLite cache + single-pass speed pipeline | ✅ |
| Estimated spectroscopy (MS/IR/NMR/UV) + schematic plots | ✅ |
| Desktop GUI | ✅ |
| Test suite (65) + gold benchmark | ✅ |

**Remaining / roadmap** (mostly the specs' explicitly-parked "future expansion"):

- Third independent resolver (NCI CIR / ChEBI) so trivial names get crosschecked instead of single-source `REVIEW`.
- **Real** spectral prediction (NMR via ML/HOSE or DFT-GIAO; IR/UV via DFT/TD-DFT) — currently estimated only.
- Reaction objects, balancing, product & mechanism prediction (parked in BUILD.md / CHEMRESOLVE.md).
- QM/DFT-grounded verification of chemical feasibility (parked).
- GUI niceties: copy/save report, history, light/dark theme, batch in GUI.

## Known limitations

- **Spectroscopy is *estimated*, not measured or QM-predicted.** Only MS is computed exactly; IR/NMR are reference ranges from detected functional groups; UV-Vis is qualitative. The graphs are schematic.
- **Verification confirms structural *identity* across two sources, not chemical correctness/feasibility** (no QM ground truth).
- **Single-source gap:** names only one source knows (e.g. trivial drug names) can't be crosschecked → `REVIEW`, not `PASS`.
- **Organometallics:** ionic/disconnected representation; InChI identity unreliable (flagged `SPECIAL_HANDLING_REQUIRED`); 3D embedding often fails (e.g. ferrocene).
- **Name ambiguity:** ambiguous names resolve to PubChem's pick (e.g. bare "annulene" → cyclobutadiene); the tool can't disambiguate.
- **In-window 3D is functional but basic** (matplotlib scatter spheres, no true lighting/occlusion); the browser (py3Dmol) view is nicer.
- **Dependencies:** PubChem needs internet; OPSIN needs a JRE; first lookups are ~1–3 s (JVM startup + network). The test suite hits the network and is slow (~2 min).

See **[export.md](export.md)** for the full status report.

## Built with

[RDKit](https://www.rdkit.org/) · [OPSIN](https://github.com/dan2097/opsin)
(via [py2opsin](https://github.com/JacksonBurns/py2opsin)) ·
[PubChem PUG REST](https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest) ·
[py3Dmol](https://github.com/3dmol/3Dmol.js) · [matplotlib](https://matplotlib.org/)
