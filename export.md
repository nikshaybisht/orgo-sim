# ChemResolve — Project Status Report

**Project:** ChemResolve (repo: `nikshaybisht/orgo-sim`)
**Date:** 2026-05-22
**What it is:** a desktop + CLI tool that turns a chemical name / SMILES into a
*verified* structure, descriptors, 2D/3D views, and estimated spectroscopy.

---

## 1. Summary

The **planned scope is complete.** Every chunk specified in `CHEMRESOLVE.md`
(Chunks 1–6: resolver → verification → descriptors → rendering → report → cache)
is built, tested, and working, and several features were added **beyond** the
original spec: a graphical interface, interactive 3D, an estimated-spectroscopy
module with plots, common-abbreviation handling, and a speed refactor.

What remains is, almost entirely, the work the design documents themselves marked
as **"future expansion / not now"** — reaction and mechanism prediction, and
*real* (QM/ML) spectral prediction. Those are genuinely large, separate projects.

**One-line verdict:** a reliable single-molecule "name → verified structure →
data" tool is finished; the parked research-scale features are not started (by
design).

---

## 2. Completed work

### Core (CHEMRESOLVE.md Chunks 1–6)
- **Resolver** (`src/resolver.py`) — name/SMILES → standardized RDKit molecule.
  SMILES parsed directly; names via OPSIN (offline) then PubChem; a curated
  **abbreviation table** (DCM, THF, DMSO, DMF, NMP, MeOH, EtOH, ACN, AcOH, TFA,
  Et2O, EtOAc, …). Never round-trips through OpenBabel.
- **Verification** (`src/verify.py`) — independent OPSIN-vs-PubChem crosscheck
  using **InChIKeys**; verdicts `PASS / REVIEW / FAIL / SPECIAL_HANDLING_REQUIRED
  / ERROR` with confidence scores; metals routed to special handling.
- **Descriptors** (`src/descriptors.py`) — formula, MW, exact mass, formal
  charge, HBD, HBA, TPSA, rotatable bonds, ring count, logP, Lipinski violations.
- **Rendering** (`src/renderer.py`) — 2D PNG, SVG, and multi-molecule grid.
- **Report + CLI** (`src/report.py`, `chemresolve.py`) — formatted MOLECULE
  REPORT; interactive loop, one-shot, and batch (CSV) modes; graceful errors.
- **Cache** (`src/cache.py`) — SQLite cache of resolved results.

### Beyond the original spec
- **Speed pipeline** (`src/pipeline.py`) — one OPSIN + one PubChem call per
  molecule (was two) plus caching; `verify()` split into a reusable `verdict()`.
- **Estimated spectroscopy** (`src/spectroscopy.py`) — MS (monoisotopic mass,
  [M+H]⁺/[M+Na]⁺/[M−H]⁻, isotope hints, degrees of unsaturation), IR & NMR
  (reference ranges from detected functional groups), UV-Vis (qualitative +
  suggested solvent).
- **Schematic spectra plots** (`src/spectra_plot.py`) — MS isotope pattern, IR
  transmittance, ¹H-NMR sticks (matplotlib).
- **3D** — in-window matplotlib (`src/structure3d.py`: ball-and-stick / wireframe
  / spacefill, rotatable) and browser py3Dmol (`src/viewer3d.py`).
- **GUI** (`gui.py`, `run_gui.bat`) — Tkinter; 2D/3D panels and
  Report / Spectroscopy / Spectra tabs; background-threaded so it stays responsive.

### Engineering
- **Tests** — 65 passing (`tests/`), incl. a 21-molecule gold benchmark and a
  test that enantiomers / geometric isomers get distinct InChIKeys.
- **Repo** — git history, README, `.gitignore`; this work is on branch
  `feature/gui-spectroscopy-3d` (PR #1 into `main`).

---

## 3. Test status

`python -m pytest -q` → **65 passed**. Coverage: formula vs gold benchmark;
stereochemistry preserved; crosscheck never `FAIL`; descriptor values; cache
round-trip; single-pass pipeline; spectroscopy values; spectra plots; 3D
embedding; abbreviation expansion.

---

## 4. Remaining work / roadmap

### Near-term, feasible enhancements
- **Third resolver (NCI CIR or ChEBI)** so single-source names (e.g. trivial drug
  names) can be crosschecked and reach `PASS` instead of `REVIEW`.
- **UV-Vis plot** and richer ¹³C-NMR schematic.
- **GUI niceties**: copy/save report, lookup history, light/dark theme, batch.
- **Packaging**: a one-file installer / entry point; persisted git identity.

### Parked by design (research-scale, per the spec docs)
- Reaction objects, **reaction balancing**, **product prediction**, **mechanism
  generation** (BUILD.md Chunks 2–6; CHEMRESOLVE.md "Future Expansion").
- **Real spectral prediction**: NMR shifts (ML/HOSE codes or DFT-GIAO), IR
  (DFT frequencies), UV-Vis (TD-DFT).
- **QM/DFT-grounded verification** of chemical feasibility (not just identity).

---

## 5. Shortcomings & limitations (honest)

1. **Spectroscopy is *estimated*, not measured or QM-predicted.** Only MS is
   computed exactly. IR/NMR are characteristic reference ranges from detected
   groups; UV-Vis is qualitative; the plots are schematic. They aid
   interpretation — they are not a substitute for a real or computed spectrum.
2. **Verification proves identity, not correctness.** A `PASS` means two
   independent sources agree on the molecule — strong evidence, not proof of
   chemical feasibility. True ground-truth would need QM (the parked work).
3. **Single-source gap.** When only OPSIN *or* only PubChem can resolve a name,
   there's no crosscheck → `REVIEW`. A third resolver would close this.
4. **Organometallics / coordination compounds.** Represented ionically /
   disconnected; InChI identity is unreliable (flagged, not failed); RDKit 3D
   embedding frequently fails (e.g. ferrocene).
5. **Name ambiguity.** Underspecified names resolve to PubChem's best match
   (bare "annulene" → cyclobutadiene). The tool cannot disambiguate intent.
6. **In-window 3D is basic.** matplotlib scatter spheres, no real lighting or
   depth occlusion; fine for orientation, not publication 3D (browser py3Dmol is
   nicer but was deprioritised for the in-window request).
7. **Hard dependencies.** PubChem requires internet; OPSIN requires a Java
   runtime; first lookups take ~1–3 s (JVM startup + network).
8. **Stereochemistry** is preserved and InChIKey-distinguished, but not
   explicitly *validated/assigned* beyond environment counts.
9. **Cache** is keyed on the raw query with no expiry/invalidation, and stores
   the verdict but not the full descriptor set.
10. **Tests hit the live network** (PubChem), so they can be flaky offline and
    are slow (~2 min) due to repeated JVM startups.
11. **Scope** is single-molecule only — no reactions or mechanisms (by design).

---

## 6. Dependencies & environment

- Python 3.10+ (developed on 3.11), Java JRE 11+ (for OPSIN).
- `rdkit, py2opsin, requests, pytest, py3Dmol, Pillow, matplotlib`.
- Internet access for PubChem lookups (OPSIN and the cache work offline).

## 7. How to run

```bash
pip install -r requirements.txt
python gui.py            # GUI  (or double-click run_gui.bat)
python chemresolve.py    # CLI  (interactive)
python -m pytest -q      # tests
```

## 8. Completion assessment

- **Defined product (CHEMRESOLVE.md):** ~100% — all six chunks done + extras.
- **"Reliable molecular-understanding tool" goal:** met.
- **Research-scale stretch goals (reactions, mechanisms, real spectroscopy, QM
  verification):** intentionally **not started** — correctly scoped out as future
  work, achievable only with more time and (for the QM parts) compute resources.
