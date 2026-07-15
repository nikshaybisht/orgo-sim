"""pytest suite for descriptor extraction (Chunk 3)."""

from chemresolve import descriptors
from chemresolve.resolver import to_mol


def test_caffeine_descriptors():
    d = descriptors.compute(to_mol("caffeine"))
    assert d.formula == "C8H10N4O2"
    assert d.molecular_weight is not None and abs(d.molecular_weight - 194.19) < 0.5
    assert d.ring_count == 2          # fused bicyclic purine
    assert d.formal_charge == 0


def test_charged_species_formal_charge():
    assert descriptors.compute(to_mol("ammonium")).formal_charge == 1
    assert descriptors.compute(to_mol("acetate")).formal_charge == -1
