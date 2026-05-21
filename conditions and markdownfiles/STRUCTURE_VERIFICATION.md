# STRUCTURE_VERIFICATION.md

# MechPredict — Structure Verification Strategy

## Problem

The current molecule conversion pipeline successfully generates structures and PNG renders.

However:

**"A molecule was drawn" ≠ "the structure is correct."**

Recent testing exposed failures and edge cases:

* Ferrocene → incorrect organometallic representation.
* Morphine → stereochemistry verification needed.
* Stereo cyclopropane → possible stereochemical ambiguity.
* Some molecules render correctly visually but still require formal validation.

We need a scalable verification system.

Not manual inspection.

Not blind trust.

---

# Goal

Build an automated structure verification pipeline for:

* small molecule names
* SMILES
* stereochemical compounds
* organometallic edge cases
* molecules encountered from school chemistry → MSc chemistry.

---

# Architectural Decision

## DO NOT BUILD A MASSIVE LOCAL DB FIRST

Rejected approach:

"Create a giant offline database of every molecule from class 9 → MSc."

Reasons:

* huge manual effort
* continuous maintenance burden
* duplicates existing chemistry databases
* impossible to exhaustively curate alone
* delays actual project progress

Not justified for Chunk 1.

---

## Adopt Hybrid Verification Architecture

Use:

```text
INPUT
  ↓
OPSIN conversion
  ↓
RDKit parsing
  ↓
ONLINE CHEM DATABASE CROSSCHECK
  ↓
LOCAL CACHE
  ↓
LOCAL GOLD TEST SUITE
```

Each layer provides independent verification.

---

# Verification Layers

## Layer 1 — OPSIN Primary Parser

First conversion attempt.

Input:

```text
molecule name
```

Output:

```text
SMILES
```

Record:

* raw OPSIN output
* canonical SMILES
* formula
* exact mass

Never silently discard outputs.

---

## Layer 2 — Independent Online Chemistry Crosscheck

Use external chemistry databases.

### PubChem API

Retrieve:

* CanonicalSMILES
* IsomericSMILES
* MolecularFormula
* MolecularWeight
* CID

### ChEBI API (optional)

Useful for:

* biologically relevant compounds
* curated nomenclature

### NCI CIR resolver (optional)

Extra independent resolver.

---

## Verification Rule

Compare:

```text
OPSIN canonical smiles
VS
PubChem canonical smiles
```

Cases:

### Case A — Exact Match

PASS.

High confidence.

---

### Case B — Formula matches, SMILES differ

Possible causes:

* tautomerization
* protonation state
* resonance convention
* stereochemical notation

Flag for review.

Do NOT auto-fail.

---

### Case C — Formula mismatch

FAIL.

Likely parser or naming problem.

---

# Layer 3 — Local Cache

Add caching.

Purpose:

reduce repeated API calls.

Example:

```text
cache.sqlite
```

Store:

* name
* OPSIN smiles
* PubChem smiles
* formula
* MW
* timestamp
* confidence flag

Workflow:

First lookup:

```text
API call
```

Later lookups:

```text
local cache hit
```

Benefits:

* faster
* offline reuse
* lower API dependence

---

# Layer 4 — Gold Standard Reference Dataset

Create:

```text
tests/reference_molecules.csv
```

This becomes the authoritative benchmark set.

Columns:

```csv
name,expected_formula,expected_smiles,category
```

---

## Initial Benchmark Categories

### Basic organic

* methane
* ethanol
* benzene
* toluene
* aspirin
* caffeine

### Heterocycles

* pyridine
* quinoline
* 8-hydroxyquinoline

### Stereochemistry

* L-alanine
* D-alanine
* cis-2-butene
* trans-2-butene

### Natural products

* morphine
* glucose

### Charged species

* acetate
* pyridinium
* ammonium

### Organometallics

* ferrocene
* cisplatin

### Coordination compounds

* hexaamminecobalt(III)

---

# Acceptance Criteria

Each molecule must produce:

1. Parsed RDKit molecule
2. Canonical SMILES
3. Isomeric SMILES
4. Formula
5. Molecular weight
6. PNG rendering
7. Verification status

---

# Confidence Scoring

Example:

| Condition                   | Score  |
| --------------------------- | ------ |
| OPSIN + PubChem match       | 100    |
| Formula match only          | 75     |
| Manual benchmark match      | +20    |
| Organometallic special case | review |
| Formula mismatch            | fail   |

---

# Organometallic Policy

Important:

RDKit + OPSIN can struggle with:

* ferrocene
* coordination complexes
* η5 bonding
* metal-ligand representations

Do NOT force normal organic validation rules onto these systems.

Mark as:

```text
SPECIAL_HANDLING_REQUIRED
```

---

# Testing Workflow

Run:

```bash
pytest -q
```

Test file:

```text
tests/test_verification.py
```

Goal:

> =95% pass rate on benchmark dataset.

---

# Implementation Priority

Phase 1:

* OPSIN
* PubChem API
* canonical comparison
* local cache

Phase 2:

* benchmark dataset
* pytest automation

Phase 3:

* ChEBI / CIR fallback
* confidence scoring

Phase 4:

* organometallic handling

---

# HARD RULES

Do NOT:

* manually curate thousands of molecules first
* build giant chemistry DBMS first
* trust visual rendering alone
* silently ignore mismatches

Prefer:

small benchmark set → automated verification → gradual expansion.

This is software engineering.

Not encyclopaedia building.
