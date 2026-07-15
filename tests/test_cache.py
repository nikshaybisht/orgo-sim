"""pytest suite for the SQLite cache (Chunk 6)."""

import os

from chemresolve import cache


def test_cache_roundtrip_and_case_insensitive(tmp_path):
    db = os.path.join(str(tmp_path), "molecules.sqlite")
    assert cache.get("ethanol", db) is None  # miss

    cache.put("Ethanol", "CCO", "C2H6O", 702, "PASS", db)

    rec = cache.get("ethanol", db)  # lookup is case-insensitive
    assert rec is not None
    assert rec["smiles"] == "CCO"
    assert rec["cid"] == 702
    assert rec["verification_status"] == "PASS"
    assert rec["timestamp"]
