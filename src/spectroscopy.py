"""ChemResolve - estimated spectroscopy.

IMPORTANT - what this is and is NOT:
  * MS      : REAL computed values - monoisotopic mass, adduct m/z, isotope
              hints, degrees of unsaturation.
  * IR      : characteristic group frequencies for functional groups detected
              by SMARTS. A REFERENCE table, not a measured/predicted spectrum.
  * NMR     : count of distinct 1H / 13C environments (by molecular symmetry)
              plus typical shift RANGES for the groups present. Not per-atom
              predicted shifts.
  * UV-Vis  : chromophore detection + a qualitative note + a suggested
              measurement solvent. Quantitative lambda_max and solvent shifts
              need TD-DFT or experiment and are NOT predicted here.
"""

from __future__ import annotations

from dataclasses import dataclass

from rdkit import Chem, rdBase
from rdkit.Chem import Crippen, Descriptors

# Monoisotopic adduct deltas (Da). Electron mass folded into the cation values.
_PROTON = 1.007276
_SODIUM = 22.989218  # Na (22.989770) - e- (0.000549)

# (label, SMARTS, wavenumber range cm^-1, intensity)
_IR_GROUPS = [
    ("O-H, carboxylic acid", "[#6X3](=O)[OX2H1]", "2500-3300", "strong, very broad"),
    ("O-H, alcohol/phenol", "[OX2H]", "3200-3550", "strong, broad"),
    ("N-H, amine/amide", "[NX3;H1,H2]", "3300-3500", "medium"),
    ("C-H, aromatic", "[cH]", "3000-3100", "medium"),
    ("C-H, sp3", "[CX4;!H0]", "2850-2960", "strong"),
    ("C#N, nitrile", "[CX2]#[NX1]", "2210-2260", "medium"),
    ("C#C, alkyne", "[CX2]#[CX2]", "2100-2260", "weak"),
    ("C=O, carboxylic acid", "[#6X3](=O)[OX2H1]", "1700-1725", "strong"),
    ("C=O, ester", "[#6X3](=O)[OX2][#6]", "1735-1750", "strong"),
    ("C=O, amide", "[#6X3](=O)[#7]", "1630-1700", "strong"),
    ("C=O, ketone", "[#6][#6X3](=O)[#6]", "1705-1725", "strong"),
    ("C=O, aldehyde", "[#6X3H1]=O", "1720-1740", "strong"),
    ("C=C, alkene", "[CX3]=[CX3]", "1620-1680", "variable"),
    ("C=C, aromatic ring", "c1ccccc1", "1450-1600", "variable"),
    ("N=O, nitro", "[NX3](=O)=O", "1300-1570", "strong (two bands)"),
    ("C-O", "[#6][OX2H0,OX2H1]", "1000-1300", "strong"),
]

# (label, SMARTS, typical 1H shift)
_NMR_H = [
    ("carboxylic acid O-H", "[CX3](=O)[OX2H1]", "10-13 ppm (broad)"),
    ("aldehyde C-H", "[CX3H1]=O", "9.0-10.0 ppm"),
    ("aromatic H", "[cH]", "6.5-8.5 ppm"),
    ("vinyl H (C=C-H)", "[CX3H]=[CX3]", "4.5-6.5 ppm"),
    ("H-C-O", "[CX4;!H0][OX2]", "3.3-4.5 ppm"),
    ("H-C-N", "[CX4;!H0][#7]", "2.2-3.3 ppm"),
    ("H alpha to C=O", "[CX4;!H0][#6X3]=[OX1]", "2.0-2.7 ppm"),
    ("alkyl C-H", "[CX4;!H0]", "0.8-1.8 ppm"),
]

# (label, SMARTS, typical 13C shift)
_NMR_C = [
    ("ketone/aldehyde C=O", "[#6][#6X3]=[OX1]", "190-220 ppm"),
    ("acid/ester/amide C=O", "[#6X3](=[OX1])[#7,#8]", "160-185 ppm"),
    ("aromatic / alkene C", "[c,$([CX3]=[CX3])]", "100-150 ppm"),
    ("nitrile C", "[CX2]#[NX1]", "115-120 ppm"),
    ("C-O (sp3)", "[CX4][OX2]", "50-90 ppm"),
    ("aliphatic C", "[CX4]", "5-55 ppm"),
]

# (label, SMARTS) chromophores for a qualitative UV-Vis note.
_CHROMOPHORES = [
    ("aromatic system", "[a]"),
    ("carbonyl C=O", "[#6X3]=[OX1]"),
    ("alkene C=C", "[CX3]=[CX3]"),
    ("nitro", "[NX3](=O)=O"),
    ("azo N=N", "[NX2]=[NX2]"),
    ("conjugated diene", "[CX3]=[CX3][CX3]=[CX3]"),
]


@dataclass
class Spectroscopy:
    ms: dict
    ir: list
    nmr: dict
    uvvis: dict


def _matches(mol, smarts: str) -> bool:
    patt = Chem.MolFromSmarts(smarts)
    return patt is not None and mol.HasSubstructMatch(patt)


def _degrees_of_unsaturation(mol) -> float:
    nC = nN = nH = nX = 0
    for atom in mol.GetAtoms():
        z = atom.GetAtomicNum()
        nH += atom.GetTotalNumHs()
        if z == 6:
            nC += 1
        elif z == 7:
            nN += 1
        elif z in (9, 17, 35, 53):
            nX += 1
    return (2 * nC + 2 + nN - nH - nX) / 2


def _environment_counts(mol):
    with rdBase.BlockLogs():
        plain = Chem.RemoveHs(mol)
        ranks = list(Chem.CanonicalRankAtoms(plain, breakTies=False))
        c_env = len({ranks[a.GetIdx()] for a in plain.GetAtoms() if a.GetAtomicNum() == 6})
        with_h = Chem.AddHs(plain)
        ranks_h = list(Chem.CanonicalRankAtoms(with_h, breakTies=False))
        h_env = len({ranks_h[a.GetIdx()] for a in with_h.GetAtoms() if a.GetAtomicNum() == 1})
    return h_env, c_env


def analyze(mol) -> Spectroscopy:
    mono = Descriptors.ExactMolWt(mol)
    ms = {
        "monoisotopic_mass": round(mono, 4),
        "[M+H]+": round(mono + _PROTON, 4),
        "[M+Na]+": round(mono + _SODIUM, 4),
        "[M-H]-": round(mono - _PROTON, 4),
        "degrees_of_unsaturation": round(_degrees_of_unsaturation(mol), 1),
        "isotope_hints": _isotope_hints(mol),
    }

    ir = [(label, rng, intensity) for (label, sm, rng, intensity) in _IR_GROUPS if _matches(mol, sm)]

    h_env, c_env = _environment_counts(mol)
    nmr = {
        "h_environments": h_env,
        "c_environments": c_env,
        "h_ranges": [(label, shift) for (label, sm, shift) in _NMR_H if _matches(mol, sm)],
        "c_ranges": [(label, shift) for (label, sm, shift) in _NMR_C if _matches(mol, sm)],
    }

    uvvis = _uvvis(mol)
    return Spectroscopy(ms=ms, ir=ir, nmr=nmr, uvvis=uvvis)


def _isotope_hints(mol) -> list[str]:
    counts = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
    hints = []
    nC = counts.get("C", 0)
    if nC:
        hints.append(f"M+1 ~ {1.1 * nC:.1f}% of M (from {nC} x 13C)")
    if counts.get("Cl"):
        hints.append(f"Cl x{counts['Cl']}: strong M+2 (~32% per Cl)")
    if counts.get("Br"):
        hints.append(f"Br x{counts['Br']}: ~1:1 M/M+2 (per Br)")
    if counts.get("S"):
        hints.append(f"S x{counts['S']}: M+2 ~4.4% per S")
    return hints


def _uvvis(mol) -> dict:
    chromophores = [label for (label, sm) in _CHROMOPHORES if _matches(mol, sm)]
    conjugated = _matches(mol, "[CX3]=[CX3][CX3]=[CX3]") or _matches(mol, "[a]")
    if not chromophores:
        qualitative = "No classic chromophore detected; likely absorbs only in the far-UV (<200 nm)."
    elif conjugated:
        qualitative = ("Conjugated/aromatic chromophore present; expect absorption in the "
                       "~200-350 nm range, longer (possibly visible) with extended conjugation.")
    else:
        qualitative = ("Isolated chromophore(s) present; expect weak absorption near 200-300 nm "
                       "(e.g. carbonyl n->pi* ~270-300 nm).")

    logp = None
    with rdBase.BlockLogs():
        try:
            logp = Crippen.MolLogP(mol)
        except Exception:
            logp = None
    if logp is None:
        solvent = "choose a UV-transparent solvent appropriate to solubility"
    elif logp < 0:
        solvent = "water or methanol (polar; UV cutoff ~190-210 nm)"
    elif logp < 2.5:
        solvent = "ethanol, methanol, or acetonitrile (cutoff ~190-210 nm)"
    else:
        solvent = "hexane / cyclohexane or dichloromethane (cutoff ~200-235 nm)"

    return {
        "chromophores": chromophores,
        "qualitative": qualitative,
        "suggested_solvent": solvent,
        "note": "Quantitative lambda_max and solvent shifts require TD-DFT or measurement; not predicted.",
    }


def to_text(spec: Spectroscopy) -> str:
    lines = [
        "ESTIMATED SPECTROSCOPY",
        "(MS = computed; IR/NMR = reference ranges for detected groups;",
        " UV-Vis = qualitative. NOT a measured or QM-predicted spectrum.)",
        "",
        "-- Mass spectrometry --",
        f"Monoisotopic mass: {spec.ms['monoisotopic_mass']}",
        f"[M+H]+ : {spec.ms['[M+H]+']}      [M+Na]+ : {spec.ms['[M+Na]+']}      [M-H]- : {spec.ms['[M-H]-']}",
        f"Degrees of unsaturation: {spec.ms['degrees_of_unsaturation']}",
    ]
    for hint in spec.ms["isotope_hints"]:
        lines.append(f"  isotopes: {hint}")

    lines += ["", "-- IR (characteristic bands of detected groups, cm^-1) --"]
    if spec.ir:
        for label, rng, intensity in spec.ir:
            lines.append(f"  {rng:<12} {label} ({intensity})")
    else:
        lines.append("  no common functional-group bands detected")

    lines += ["", f"-- NMR (distinct environments by symmetry) --",
              f"  1H environments: {spec.nmr['h_environments']}    13C environments: {spec.nmr['c_environments']}"]
    if spec.nmr["h_ranges"]:
        lines.append("  typical 1H shifts:")
        for label, shift in spec.nmr["h_ranges"]:
            lines.append(f"    {shift:<18} {label}")
    if spec.nmr["c_ranges"]:
        lines.append("  typical 13C shifts:")
        for label, shift in spec.nmr["c_ranges"]:
            lines.append(f"    {shift:<18} {label}")

    uv = spec.uvvis
    lines += ["", "-- UV-Vis --",
              f"  chromophores: {', '.join(uv['chromophores']) or 'none'}",
              f"  {uv['qualitative']}",
              f"  suggested solvent: {uv['suggested_solvent']}",
              f"  note: {uv['note']}"]
    return "\n".join(lines)
