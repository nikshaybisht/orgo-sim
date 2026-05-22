"""Schematic spectra plots (matplotlib) from the estimated-spectroscopy data.

These are ILLUSTRATIVE schematics built from group frequencies / isotope
arithmetic - NOT measured or QM-predicted spectra. Titles say so.
"""

from __future__ import annotations

import re

import numpy as np
from rdkit.Chem import Descriptors

# IR dip depth (% transmittance) by the intensity label used in spectroscopy.py.
_IR_DEPTH = {
    "strong, very broad": 80, "strong, broad": 75, "strong (two bands)": 60,
    "strong": 70, "medium": 45, "variable": 35, "weak": 22,
}


def _midpoint(text: str):
    nums = [float(n) for n in re.findall(r"\d+\.?\d*", text)[:2]]
    return sum(nums) / len(nums) if nums else None


def plot_ms(ax, mol) -> None:
    """Molecular-ion isotope pattern (M, M+1, M+2). Schematic - no fragmentation."""
    mono = Descriptors.ExactMolWt(mol)
    M = round(mono)
    counts = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
    i_m1 = min(100.0, 1.1 * counts.get("C", 0))
    i_m2 = min(100.0, 32.0 * counts.get("Cl", 0) + 97.0 * counts.get("Br", 0)
               + 4.4 * counts.get("S", 0))

    mz = [M, M + 1]
    inten = [100.0, i_m1]
    labels = ["M", "M+1"]
    if i_m2 > 1.0:
        mz.append(M + 2)
        inten.append(i_m2)
        labels.append("M+2")

    ax.stem(mz, inten, basefmt=" ", linefmt="#1f5fbf", markerfmt=" ")
    for x, y, lab in zip(mz, inten, labels):
        ax.text(x, y + 3, lab, ha="center", fontsize=8)
    ax.set_xlim(M - 4, M + 6)
    ax.set_ylim(0, 115)
    ax.set_xlabel("m/z")
    ax.set_ylabel("rel. int. %")
    ax.set_title(f"MS - molecular-ion isotope pattern (schematic), M = {M}", fontsize=9)


def plot_ir(ax, spec) -> None:
    """Transmittance dips at characteristic group frequencies. Schematic."""
    x = np.linspace(400, 4000, 1500)
    transmittance = np.full_like(x, 100.0)
    for label, rng, intensity in spec.ir:
        center = _midpoint(rng)
        if center is None:
            continue
        depth = _IR_DEPTH.get(intensity, 40)
        width = 90 if "broad" in intensity else 35
        transmittance -= depth * np.exp(-(((x - center) / width) ** 2))
    transmittance = np.clip(transmittance, 0, 100)

    ax.plot(x, transmittance, color="#1f5fbf", linewidth=1.0)
    ax.set_xlim(4000, 400)  # IR convention: high wavenumber on the left
    ax.set_ylim(0, 108)
    for label, rng, _intensity in spec.ir:
        center = _midpoint(rng)
        if center is not None:
            ax.text(center, 102, label.split(",")[0], rotation=90,
                    va="bottom", ha="center", fontsize=6)
    ax.set_xlabel("wavenumber (cm$^{-1}$)")
    ax.set_ylabel("%T")
    ax.set_title("IR - characteristic group bands (schematic, not measured)", fontsize=9)


def plot_nmr(ax, spec) -> None:
    """1H NMR sticks at typical shift ranges for detected environments. Schematic."""
    for label, shift in spec.nmr["h_ranges"]:
        center = _midpoint(shift)
        if center is None:
            continue
        ax.vlines(center, 0, 1.0, color="#1f5fbf", linewidth=1.5)
        ax.text(center, 1.03, label, rotation=90, va="bottom", ha="center", fontsize=6)
    ax.set_xlim(12, 0)  # ppm, TMS (0) on the right
    ax.set_ylim(0, 1.6)
    ax.set_yticks([])
    ax.set_xlabel("chemical shift (ppm)")
    ax.set_title(f"1H NMR - typical shift ranges (schematic); "
                 f"{spec.nmr['h_environments']} environments", fontsize=9)


def draw_all(fig, mol, spec) -> None:
    """Populate a Figure with stacked MS / IR / 1H NMR schematic plots."""
    fig.clear()
    ax_ms = fig.add_subplot(3, 1, 1)
    ax_ir = fig.add_subplot(3, 1, 2)
    ax_nmr = fig.add_subplot(3, 1, 3)
    plot_ms(ax_ms, mol)
    plot_ir(ax_ir, spec)
    plot_nmr(ax_nmr, spec)
    fig.tight_layout()
