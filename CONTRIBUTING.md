# Contributing

## Setup

```bash
git clone https://github.com/nikshaybisht/orgo-sim.git
cd orgo-sim
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
java -version               # JRE 11+ for OPSIN
python -m pytest -q
```

## Rules

1. Keep verification honest: do not hide OPSIN/PubChem disagreement.
2. Prefer InChIKey identity checks over raw SMILES string equality.
3. Add or update tests when behaviour changes.
4. No secrets in the repo.
5. Commit author: you, no third-party AI co-author trailers.

## Pull requests

One focused change per PR. Run `pytest` before opening.
