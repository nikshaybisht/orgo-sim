\# CHEMRESOLVE.md

# Interactive CLI Mode

The program should run as an interactive chemistry assistant.

When launched:

```bash
python chemresolve.py
```

the program immediately prompts the user.

---

## Basic Workflow

Program start:

```text
====================================
CHEMRESOLVE
Molecule → Structure → Chemical Data
====================================

Enter molecule name / SMILES:

>
```

User enters:

```text
morphine
```

Program runs full pipeline.

---

## Processing Pipeline

After input:

```text
User Input
↓
Detect Input Type
↓
Resolve Structure
↓
Verification
↓
Descriptor Extraction
↓
Rendering
↓
Report Output
```

---

## Example Session

```text
====================================
CHEMRESOLVE
====================================

Enter molecule name / SMILES:

> caffeine

Resolving molecule...

[✓] Input detected: molecule name

[✓] OPSIN conversion successful

[✓] RDKit parsing successful

[✓] Verification: PASS

====================================
MOLECULE REPORT
====================================

Name:
Caffeine

Canonical SMILES:
Cn1cnc2n(C)c(=O)n(C)c(=O)c12

Formula:
C8H10N4O2

Molecular Weight:
194.19

Exact Mass:
194.080

Formal Charge:
0

PNG:
saved → outputs/caffeine.png
```

---

## Continue / Exit Loop

After report generation:

Prompt user again.

```text
------------------------------------

Search another molecule?

[y/n]

>
```

If:

```text
y
```

restart prompt.

If:

```text
n
```

terminate program.

---

## Optional Commands

Support simple commands.

### Exit

```text
> exit
```

or

```text
> quit
```

Program closes.

---

### Help

```text
> help
```

Display:

```text
Examples:

caffeine
morphine
aspirin
8-hydroxyquinoline
CCO
c1ccccc1
```

---

### Batch Mode

Future optional feature.

Input:

```text
> batch molecules.csv
```

Process multiple molecules automatically.

NOT required initially.

---

## Recommended Program Structure

Main file:

```text
chemresolve.py
```

Core loop:

```python
while True:

    query = input(
        "Enter molecule name / SMILES: "
    ).strip()

    if query.lower() in ["exit","quit"]:
        break

    if query.lower()=="help":
        show_help()
        continue

    process_molecule(query)
```

---

## Error Handling

Never crash silently.

Examples:

### Invalid molecule

```text
> abcxyz123

[ERROR]

Could not resolve molecule.

Try:

- valid molecule name
- valid SMILES
- "help"
```

---

### API failure

```text
PubChem unavailable.

Using local parser only.
```

---

### Verification mismatch

```text
WARNING:

OPSIN and PubChem disagree.

Verification confidence reduced.
```

---

## Acceptance Criteria

Program must:

✓ launch interactively

✓ prompt for molecule input

✓ accept molecule names

✓ accept SMILES

✓ generate report

✓ save structure image

✓ loop until user exits

✓ handle errors gracefully


\# ChemResolve — Molecule Name → Structure → Chemical Data Engine



A staged chemistry utility project for converting molecule names into verified molecular structures, chemical descriptors, and reaction-ready molecular objects.



Goal:



Build a \*\*reliable chemistry resolver tool\*\* first.



Not AI.



Not mechanisms.



Not quantum chemistry.



Just robust molecular understanding.



\---



\# Core Problem



Chemists constantly encounter:



\* IUPAC names

\* trivial names

\* abbreviations

\* stereochemical descriptors

\* formulas

\* unknown molecules in papers or reactions



We need a program that can:



```text

INPUT:

"morphine"



OUTPUT:

• Structure

• SMILES

• Formula

• Molecular weight

• Chemical descriptors

• Verification status

• Reaction-ready object

```



Eventually:



```text

Reactants

↓

Reaction object

↓

Product prediction

```



\---



\# Project Scope



Current scope:



\*\*single-molecule resolution and validation\*\*



Not reaction prediction yet.



\---



\# System Architecture



Pipeline:



```text

User Input

&#x20;   ↓

Name Resolver

&#x20;   ↓

Structure Parser

&#x20;   ↓

Verification Layer

&#x20;   ↓

Property Extraction

&#x20;   ↓

Renderer

&#x20;   ↓

Molecule Report

```



\---



\# Technology Stack



\## Core libraries



\### RDKit



Purpose:



\* molecule objects

\* SMILES handling

\* descriptors

\* structure rendering

\* stereochemistry

\* reaction support later



Install:



```bash

pip install rdkit

```



\---



\### OPSIN



Purpose:



IUPAC name → structure conversion.



Primary parser.



Install:



```bash

pip install py2opsin

```



Requires Java runtime.



\---



\### Requests



Purpose:



API communication.



Install:



```bash

pip install requests

```



\---



\# Module Design



Project structure:



```text

chemresolve/



│

├── CHEMRESOLVE.md

├── requirements.txt

│

├── src/

│   ├── resolver.py

│   ├── verify.py

│   ├── descriptors.py

│   ├── renderer.py

│   ├── report.py

│   └── cache.py

│

├── cache/

│   └── molecules.sqlite

│

├── outputs/

│

└── tests/

&#x20;   ├── test\_resolver.py

&#x20;   ├── test\_verification.py

&#x20;   └── reference\_molecules.csv

```



\---



\# Chunk 1 — Molecule Resolver



File:



```text

resolver.py

```



Purpose:



Convert user input into molecular structure.



\---



\## Input types



Accept:



\### Molecule names



Examples:



```text

morphine

caffeine

aspirin

8-hydroxyquinoline

```



\---



\### SMILES



Examples:



```text

CCO

c1ccccc1

```



\---



\### Optional future input



\* InChI

\* molecular formula

\* PubChem CID



Not required initially.



\---



\## Resolver Pipeline



\### Step 1



Detect SMILES.



If valid:



```text

RDKit parse directly.

```



\---



\### Step 2



Otherwise:



try OPSIN.



```text

name

↓

OPSIN

↓

SMILES

```



\---



\### Step 3



If OPSIN fails:



use PubChem lookup.



\---



\### Step 4



Standardize molecule.



Tasks:



\* sanitize

\* aromaticity perception

\* canonicalization

\* coordinate generation



\---



\### Step 5



Return RDKit molecule object.



\---



\# Chunk 2 — Verification Layer



File:



```text

verify.py

```



Purpose:



determine whether generated structure is trustworthy.



\---



\## Verification Strategy



Never trust one parser.



Use independent cross-checking.



Pipeline:



```text

OPSIN

↓

RDKit canonical smiles



compare against



PubChem canonical smiles

```



\---



\## Verification Cases



\### Exact match



PASS.



\---



\### Formula match but SMILES differ



Possible causes:



\* tautomerization

\* resonance

\* protonation

\* stereochemical notation



FLAG.



\---



\### Formula mismatch



FAIL.



\---



\## Data to compare



Compare:



\* formula

\* canonical smiles

\* isomeric smiles

\* molecular weight

\* charge



\---



\# Chunk 3 — Descriptor Extraction



File:



```text

descriptors.py

```



Purpose:



extract chemistry data.



\---



Generate:



\### Basic properties



\* molecular formula

\* molecular weight

\* exact mass

\* formal charge



\---



\### Structural properties



\* H-bond donors

\* H-bond acceptors

\* TPSA

\* rotatable bonds

\* ring count



\---



\### Lipinski data



\* logP

\* MW

\* HBA

\* HBD



\---



\# Chunk 4 — Rendering



File:



```text

renderer.py

```



Purpose:



draw structures.



\---



Generate:



\### PNG



single molecule render.



\---



\### SVG



publication-friendly.



\---



\### Grid rendering



Batch visualization.



Useful for:



\* benchmark inspection

\* debugging



\---



\# Chunk 5 — Report Generator



File:



```text

report.py

```



Purpose:



generate human-readable output.



\---



Example CLI:



```bash

python chemresolve.py "morphine"

```



Example output:



```text

==================================



MOLECULE REPORT



==================================



Name:

Morphine



Canonical SMILES:

CN1CCC23...



Formula:

C17H19NO3



MW:

285.34



Exact Mass:

285.1365



Formal Charge:

0



Verification:

PASS



PNG:

saved → outputs/morphine.png

```



\---



\# Chunk 6 — Local Cache



File:



```text

cache.py

```



Purpose:



avoid repeated API calls.



\---



Use SQLite.



Store:



\* name

\* smiles

\* formula

\* CID

\* verification status

\* timestamp



Workflow:



first lookup:



```text

API request

```



later:



```text

local cache hit

```



\---



\# Benchmark Dataset



File:



```text

tests/reference\_molecules.csv

```



Purpose:



automated validation.



\---



Initial dataset:



\## Basic organic



\* methane

\* ethanol

\* benzene

\* toluene

\* aspirin

\* caffeine



\---



\## Heterocycles



\* pyridine

\* quinoline

\* 8-hydroxyquinoline



\---



\## Stereochemistry



\* L-alanine

\* D-alanine

\* cis-2-butene

\* trans-2-butene



\---



\## Natural products



\* morphine

\* glucose



\---



\## Charged molecules



\* acetate

\* ammonium

\* pyridinium



\---



\## Organometallics



\* ferrocene

\* cisplatin



\---



\# Organometallic Policy



Important.



RDKit and OPSIN can struggle with:



\* metal-ligand bonding

\* η5 coordination

\* ferrocene

\* coordination complexes



These are special cases.



Do not force normal organic validation rules.



Mark:



```text

SPECIAL\_HANDLING\_REQUIRED

```



\---



\# CLI Interface



Target usage:



Single molecule:



```bash

python chemresolve.py "caffeine"

```



Batch mode:



```bash

python chemresolve.py molecules.csv

```



\---



\# Future Expansion (NOT NOW)



After stable molecule resolution:



Possible additions:



\* reaction objects

\* reaction balancing

\* product prediction

\* mechanism generation

\* spectroscopy prediction



These are future stages.



Not current scope.



\---



\# HARD RULES



Do NOT:



\* build a giant chemistry DBMS first

\* manually curate thousands of molecules

\* add web frameworks

\* add databases beyond SQLite cache

\* start reaction prediction early

\* trust visual rendering alone



Do:



\* build resolver first

\* automate verification

\* expand benchmark dataset gradually

\* prefer deterministic validation



\---



\# Definition of Success



Minimum success:



```text

Input molecule name

↓

Verified structure

↓

Chemical descriptors

↓

PNG render

↓

Reliable report

```



That alone is already a useful chemistry tool.



