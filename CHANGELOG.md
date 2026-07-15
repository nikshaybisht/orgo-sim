# Changelog

## [0.1.0] (2026-07-16)

First public-ready packaging of ChemResolve (repo name: orgo-sim).

### Added
- MIT license
- `pyproject.toml` package `chemresolve` with console script `chemresolve`
- CI (Ubuntu, Python 3.11/3.12, Java 17 for OPSIN)
- Pinned dependency ranges; pytest in requirements

### Changed
- Package layout: `src/chemresolve/` (was flat `src/`)
- Design notes moved to `docs/design/`
- Cache path defaults to `./cache` under the working directory (`CHEMRESOLVE_CACHE` override)
- Outputs default to `./outputs` under the working directory

### Science (already in tree)
- Name/SMILES resolution (OPSIN + PubChem)
- Independent InChIKey verification and confidence verdicts
- Descriptors, PNG/SVG/grid rendering, SQLite cache
