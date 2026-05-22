"""pytest suite for the estimated-spectroscopy module."""

from src import spectroscopy
from src.resolver import to_mol


def test_ms_and_dou_caffeine():
    spec = spectroscopy.analyze(to_mol("caffeine"))
    assert abs(spec.ms["monoisotopic_mass"] - 194.0804) < 0.01
    assert abs(spec.ms["[M+H]+"] - 195.0877) < 0.01
    assert spec.ms["degrees_of_unsaturation"] == 6.0


def test_ir_detects_groups_aspirin():
    labels = [x[0] for x in spectroscopy.analyze(to_mol("aspirin")).ir]
    assert any("C=O" in label for label in labels)
    assert any("aromatic" in label for label in labels)


def test_nmr_environment_counts_benzene():
    # Benzene is fully symmetric: one 1H environment, one 13C environment.
    spec = spectroscopy.analyze(to_mol("benzene"))
    assert spec.nmr["c_environments"] == 1
    assert spec.nmr["h_environments"] == 1


def test_uv_chromophore_detected_for_aromatic():
    assert spectroscopy.analyze(to_mol("benzene")).uvvis["chromophores"]
