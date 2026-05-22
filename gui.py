"""ChemResolve - desktop GUI.

Type a molecule name or SMILES, click Resolve (or press Enter), and see:
  - 2D structure and an interactive in-window 3D view (rotate with the mouse;
    ball-and-stick / wireframe / spacefill),
  - a colour-coded verification verdict,
  - a Report tab (formula, mass, descriptors, ...),
  - a Spectroscopy tab (MS/IR/NMR/UV-Vis estimates as text),
  - a Spectra tab (schematic MS / IR / 1H-NMR graphs).

Tkinter + matplotlib, no web framework, no browser. Resolution + 3D embedding
run on a background thread so the window stays responsive.

Run:  python gui.py   (or double-click run_gui.bat)
"""

from __future__ import annotations

import os
import threading

import tkinter as tk
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from mpl_toolkits.mplot3d import Axes3D  # noqa: E402,F401  (registers 3d projection)
from PIL import Image, ImageTk  # noqa: E402

from src import (  # noqa: E402
    descriptors, pipeline, renderer, report, spectra_plot, spectroscopy, structure3d, viewer3d,
)

OUTPUTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
GUI_PNG = os.path.join(OUTPUTS, "_gui_current.png")

STATUS_COLOR = {
    "PASS": "#1b7f3b", "REVIEW": "#b8860b", "FAIL": "#b00020",
    "SPECIAL_HANDLING_REQUIRED": "#5b3fa0", "ERROR": "#b00020",
}


def build_results(query: str) -> dict:
    """Resolve + verify + descriptors + spectroscopy + 2D render + 3D embed.

    Raises ValueError if the molecule can't be resolved. GUI-agnostic (the slow
    3D embedding happens here so it can run off the UI thread).
    """
    res = pipeline.resolve_and_verify(query)
    desc = descriptors.compute(res.mol)
    spec = spectroscopy.analyze(res.mol)
    renderer.render_png(res.mol, GUI_PNG)

    mol3d, embed_error = None, None
    try:
        mol3d = structure3d.embed(res.mol)
    except Exception as exc:  # noqa: BLE001
        embed_error = str(exc)

    return {
        "mol": res.mol,
        "status": res.status,
        "report": report.format_report(res.query, res.smiles, desc, res.status,
                                       res.score, res.note, res.cid),
        "spectro": spectroscopy.to_text(spec),
        "spec": spec,
        "png": GUI_PNG,
        "mol3d": mol3d,
        "embed_error": embed_error,
    }


def _scrolled_text(parent) -> tuple[ttk.Frame, tk.Text]:
    frame = ttk.Frame(parent)
    txt = tk.Text(frame, font=("Consolas", 10), wrap="none", state="disabled", borderwidth=0)
    ysb = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=ysb.set)
    txt.pack(side="left", fill="both", expand=True)
    ysb.pack(side="right", fill="y")
    return frame, txt


class ChemResolveApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.current_mol = None
        self.mol3d = None
        self.spec = None
        self.embed_error = None
        root.title("ChemResolve")
        root.geometry("1120x720")
        root.minsize(940, 620)

        # --- input row ---
        top = ttk.Frame(root, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="Molecule name or SMILES:").pack(side="left")
        self.entry = ttk.Entry(top, font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, padx=8)
        self.entry.bind("<Return>", lambda _e: self.on_resolve())
        self.button = ttk.Button(top, text="Resolve", command=self.on_resolve)
        self.button.pack(side="left")

        self.status_var = tk.StringVar(value="Enter a molecule and press Resolve.")
        ttk.Label(root, textvariable=self.status_var, padding=(10, 0)).pack(fill="x")

        self.badge = tk.Label(root, text="", font=("Segoe UI", 11, "bold"),
                             fg="white", pady=5)
        self.badge.pack(fill="x", padx=10, pady=(4, 0))

        body = ttk.Frame(root, padding=10)
        body.pack(fill="both", expand=True)

        # --- LEFT: 2D / 3D notebook ---
        left = ttk.Notebook(body)
        left.pack(side="left", fill="both")

        tab2d = ttk.Frame(left, padding=6)
        self.image_label = ttk.Label(tab2d, anchor="center")
        self.image_label.pack(fill="both", expand=True)
        left.add(tab2d, text="2D")

        tab3d = ttk.Frame(left, padding=4)
        ctl = ttk.Frame(tab3d)
        ctl.pack(fill="x")
        ttk.Label(ctl, text="style:").pack(side="left")
        self.style_var = tk.StringVar(value="ball-and-stick")
        style_combo = ttk.Combobox(ctl, textvariable=self.style_var, state="readonly",
                                   width=15, values=list(viewer3d.STYLES))
        style_combo.pack(side="left", padx=6)
        style_combo.bind("<<ComboboxSelected>>", lambda _e: self._draw_3d())
        ttk.Label(ctl, text="(drag to rotate)").pack(side="left", padx=6)
        self.fig3d = Figure(figsize=(4.4, 4.4))
        self.ax3d = self.fig3d.add_subplot(projection="3d")
        self.ax3d.set_axis_off()
        self.canvas3d = FigureCanvasTkAgg(self.fig3d, master=tab3d)
        self.canvas3d.get_tk_widget().pack(fill="both", expand=True)
        left.add(tab3d, text="3D")

        # --- RIGHT: Report / Spectroscopy / Spectra notebook ---
        right = ttk.Notebook(body)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))

        rep_frame, self.report = _scrolled_text(right)
        spec_frame, self.spectro = _scrolled_text(right)
        right.add(rep_frame, text="Report")
        right.add(spec_frame, text="Spectroscopy")

        spectra_frame = ttk.Frame(right)
        self.fig_spec = Figure(figsize=(5.2, 7.2))
        self.canvas_spec = FigureCanvasTkAgg(self.fig_spec, master=spectra_frame)
        NavigationToolbar2Tk(self.canvas_spec, spectra_frame)
        self.canvas_spec.get_tk_widget().pack(fill="both", expand=True)
        right.add(spectra_frame, text="Spectra")

        self.entry.focus_set()
        self._photo = None

    # --- resolve ---
    def on_resolve(self) -> None:
        query = self.entry.get().strip()
        if not query:
            return
        self.button.config(state="disabled")
        self.status_var.set(f"Resolving {query!r} ...")
        threading.Thread(target=self._worker, args=(query,), daemon=True).start()

    def _worker(self, query: str) -> None:
        try:
            data = build_results(query)
        except ValueError:
            data = {"error": "Could not resolve that. Check the name/SMILES, or try another."}
        except Exception as exc:  # noqa: BLE001
            data = {"error": f"Unexpected error: {exc}"}
        self.root.after(0, self._update, data)

    def _update(self, data: dict) -> None:
        self.button.config(state="normal")
        if "error" in data:
            self.status_var.set(data["error"])
            self.badge.config(text="", bg=self.root.cget("bg"))
            self._set(self.report, "")
            self._set(self.spectro, "")
            self.image_label.config(image="")
            self._photo = None
            self.current_mol = self.mol3d = self.spec = None
            self._draw_3d()
            self._draw_spectra()
            return

        self.current_mol = data["mol"]
        self.mol3d = data["mol3d"]
        self.embed_error = data["embed_error"]
        self.spec = data["spec"]
        status = data["status"]
        self.status_var.set("Done.")
        self.badge.config(text=f"Verification: {status}", bg=STATUS_COLOR.get(status, "#444"))
        self._set(self.report, data["report"])
        self._set(self.spectro, data["spectro"])

        img = Image.open(data["png"])
        img.thumbnail((380, 340))
        self._photo = ImageTk.PhotoImage(img)
        self.image_label.config(image=self._photo)

        self._draw_3d()
        self._draw_spectra()

    # --- drawing ---
    def _draw_3d(self) -> None:
        self.ax3d.clear()
        self.ax3d.set_axis_off()
        if self.mol3d is not None:
            structure3d.draw(self.ax3d, self.mol3d, self.style_var.get())
        elif self.embed_error:
            self.ax3d.text2D(0.5, 0.5, f"3D not available:\n{self.embed_error}",
                             ha="center", va="center", transform=self.ax3d.transAxes,
                             fontsize=9, color="#b00020")
        self.canvas3d.draw()

    def _draw_spectra(self) -> None:
        if self.spec is not None and self.current_mol is not None:
            spectra_plot.draw_all(self.fig_spec, self.current_mol, self.spec)
        else:
            self.fig_spec.clear()
        self.canvas_spec.draw()

    def _set(self, widget: tk.Text, text: str) -> None:
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.config(state="disabled")


def main() -> None:
    root = tk.Tk()
    ChemResolveApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
