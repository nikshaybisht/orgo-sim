"""pytest suite for the one-pass resolve+verify pipeline.

use_cache=False so these tests don't touch the on-disk cache.
"""

import pytest
from rdkit import Chem

from src import pipeline
from src.verify import PASS, REVIEW


def test_pipeline_name_pass():
    r = pipeline.resolve_and_verify("caffeine", use_cache=False)
    assert r.status == PASS
    assert r.cid is not None
    assert r.source == "OPSIN"
    assert Chem.MolToSmiles(r.mol)


def test_pipeline_smiles_is_review_no_crosscheck():
    r = pipeline.resolve_and_verify("CCO", use_cache=False)
    assert r.status == REVIEW
    assert r.source == "direct SMILES"


def test_pipeline_bogus_raises():
    with pytest.raises(ValueError):
        pipeline.resolve_and_verify("zzzznotreal123", use_cache=False)
