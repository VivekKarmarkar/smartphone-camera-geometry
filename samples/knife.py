"""Knife — PyVista clip-plane cross-section viewer (rung 3-vL Wave A).

One job: render the inside of a built phantom so the inclusion is visible.
Consumes ONLY the builder's single-source-of-truth npz
(samples/cache/<entry>_mesh.npz: vertices, tets, emap — the IDENTICAL
E-map array fed to Genesis; FORMAL_CONTRACT A-C2). The knife never
re-reads the solver, never recomputes centroid masks, never re-derives E.

Grid construction + ordering guarantee + headless recipe follow the
empirically validated notes in
meta/build-rung-3-vl-wave-a-lm7i03/PYVISTA_NOTES.md (pyvista 0.48.4):
  - cells = [4, i0,i1,i2,i3, ...] int64; celltypes uint8 TETRA; cell i IS
    input tet i (insertion order, verified) -> cell_data['E'] = emap maps
    emap[i] onto stored tet i (A-I1/A-I2).
  - A-I3 witness asserted: grid.cell_centers() == verts[tets].mean(axis=1).
  - scripted clips use mesh.clip(normal=..., origin=...) (cell_data
    survives); default invert=True keeps the side OPPOSITE the normal, so
    the cut face points toward the iso camera.
  - headless: Plotter(off_screen=True), pl.screenshot(), DISPLAY=:1; no
    pv.start_xvfb (removed in 0.48.0).

Presets clip through the inclusion center (derived from emap: matrix E is
the modal value, inclusion cells are everything else):
  axial    -> z-normal,  sagittal -> x-normal,  coronal -> y-normal.

CLI:
  .venv/bin/python samples/knife.py <entry>                # 3 PNGs, exit 1 if any <= 10 KB
  .venv/bin/python samples/knife.py <entry> --interactive  # drag-widget clip plane (human use)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("DISPLAY", ":1")  # live X server on this box (PYVISTA_NOTES section 4)

import numpy as np
import pyvista as pv

SAMPLES_DIR = Path(__file__).resolve().parent
CACHE_DIR = SAMPLES_DIR / "cache"
SCREENSHOT_DIR = SAMPLES_DIR / "screenshots"

WINDOW_SIZE = (1024, 768)
PNG_MIN_BYTES = 10 * 1024  # non-blank proxy (>10 KB); eyeball check is separate
CMAP = "viridis"

# preset name -> clip-plane normal (clip origin = inclusion center, all three)
PRESETS = {
    "axial": (0.0, 0.0, 1.0),     # z-normal
    "sagittal": (1.0, 0.0, 0.0),  # x-normal
    "coronal": (0.0, 1.0, 0.0),   # y-normal
}


def load_npz(entry):
    """Load the builder cache npz. Returns (verts f64 (n,3), tets i64 (m,4), emap f64 (m,))."""
    npz_path = CACHE_DIR / f"{entry}_mesh.npz"
    if not npz_path.exists():
        sys.exit(f"[KNIFE] cache not found: {npz_path} — run samples/builder.py first")
    data = np.load(npz_path)
    verts = np.asarray(data["vertices"], dtype=np.float64)
    tets = np.asarray(data["tets"], dtype=np.int64)
    emap = np.asarray(data["emap"])  # float64; the IDENTICAL array Genesis consumed (A-C2)
    print(f"[KNIFE] loaded {npz_path}: vertices={verts.shape}, tets={tets.shape}, emap={emap.shape}")
    return verts, tets, emap


def build_grid(verts, tets, emap):
    """UnstructuredGrid from stored tets in stored order (PYVISTA_NOTES sections 1-2).

    Asserts A-I1 (length agreement) and the A-I3 geometry witness, then
    assigns grid.cell_data['E'] = emap (cell i carries emap[i], A-I2).
    Returns (grid, centroids).
    """
    n_tets = tets.shape[0]
    cells = np.hstack([np.full((n_tets, 1), 4, dtype=np.int64), tets]).ravel()
    celltypes = np.full(n_tets, pv.CellType.TETRA, dtype=np.uint8)
    grid = pv.UnstructuredGrid(cells, celltypes, verts)

    assert grid.n_cells == n_tets == emap.shape[0], (
        f"A-I1 violated: n_cells={grid.n_cells}, n_tets={n_tets}, len(emap)={emap.shape[0]}"
    )
    centroids = verts[tets].mean(axis=1)
    assert np.allclose(grid.cell_centers().points, centroids), (
        "A-I3 violated: PyVista cell centers != stored-tet centroids — ordering broken"
    )

    grid.cell_data["E"] = emap  # the identical array, zero recomputation (A-C2)
    return grid, centroids


def inclusion_center(emap, centroids):
    """Clip-plane origin from the cache alone: matrix E = modal value, inclusion = the rest."""
    values, counts = np.unique(emap, return_counts=True)
    if values.size < 2:
        center = centroids.mean(axis=0)  # homogeneous body: clip through the mesh center
        print(f"[KNIFE] homogeneous emap ({values}); clipping through mesh center {center}")
        return center
    matrix_E = values[np.argmax(counts)]
    mask = emap != matrix_E
    center = centroids[mask].mean(axis=0)
    print(f"[KNIFE] matrix E={matrix_E:.3g} Pa ({int(counts.max())} tets), "
          f"inclusion tets={int(mask.sum())}, derived center={np.round(center, 6).tolist()} m")
    return center


def render_presets(entry, grid, surface, center, clim):
    """Three headless preset cross-sections (validated recipe, PYVISTA_NOTES section 4)."""
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    failures = []
    for name, normal in PRESETS.items():
        out_path = SCREENSHOT_DIR / f"{entry}_{name}.png"
        # default invert=True keeps the side opposite +normal -> cut face toward iso camera
        clipped = grid.clip(normal=normal, origin=tuple(center))
        pl = pv.Plotter(off_screen=True, window_size=WINDOW_SIZE)
        pl.add_mesh(
            clipped,
            scalars="E_kPa",  # DISPLAY-ONLY derived array (Contract N-C1); stored 'E' stays Pa
            cmap=CMAP,
            clim=clim,
            show_edges=True,
            # FROZEN P3b placement (WAVE_B1_CONTRACT N-C4): clear of mesh on 12/12 framings
            scalar_bar_args={"title": "E (kPa)", "vertical": True, "position_x": 0.88,
                             "position_y": 0.25, "width": 0.06, "height": 0.50},
        )
        pl.add_mesh(surface, style="wireframe", color="grey", opacity=0.3)
        pl.add_text(f"{entry} — {name}", font_size=12)
        pl.camera_position = "iso"
        pl.screenshot(str(out_path))
        pl.close()
        size = out_path.stat().st_size if out_path.exists() else 0
        ok = size > PNG_MIN_BYTES
        print(f"[KNIFE] {'OK  ' if ok else 'FAIL'} {out_path} ({size} bytes)")
        if not ok:
            failures.append(name)
    return failures


def run_interactive(grid, surface, center, clim):
    """Human-use drag-widget clip plane (NOT for scripted output; PYVISTA_NOTES section 3)."""
    pl = pv.Plotter(window_size=WINDOW_SIZE)
    pl.add_mesh_clip_plane(
        grid,
        normal=(0.0, 0.0, 1.0),
        origin=tuple(center),
        crinkle=True,  # whole cells + cell_data['cell_ids'] for traceability (A-I5)
        scalars="E_kPa",  # DISPLAY-ONLY derived array (Contract N-C1); stored 'E' stays Pa
        cmap=CMAP,
        clim=clim,
        show_edges=True,
        # FROZEN P3b placement (WAVE_B1_CONTRACT N-C4): clear of mesh on 12/12 framings
        scalar_bar_args={"title": "E (kPa)", "vertical": True, "position_x": 0.88,
                         "position_y": 0.25, "width": 0.06, "height": 0.50},
    )
    pl.add_mesh(surface, style="wireframe", color="grey", opacity=0.3)
    pl.show()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Phantom cross-section knife (rung 3-vL Wave A)")
    parser.add_argument("entry", help="library entry name, e.g. model1_shallow")
    parser.add_argument("--interactive", action="store_true",
                        help="open the drag-widget clip plane instead of writing preset PNGs")
    args = parser.parse_args(argv)

    verts, tets, emap = load_npz(args.entry)
    grid, centroids = build_grid(verts, tets, emap)
    center = inclusion_center(emap, centroids)

    # kPa is DISPLAY-ONLY (WAVE_B1_CONTRACT N-C1/N-C2): derived render-time array,
    # never written back to the npz; cell_data['E'] stays the identical Pa array (A-C2).
    grid.cell_data["E_kPa"] = emap / 1e3
    clim = (float(emap.min()) / 1e3, float(emap.max()) / 1e3)  # fixed span: matrix -> inclusion E, kPa

    surface = grid.extract_surface()  # context wireframe (FutureWarning on default algorithm: harmless)

    if args.interactive:
        run_interactive(grid, surface, center, clim)
        return 0

    failures = render_presets(args.entry, grid, surface, center, clim)
    if failures:
        print(f"[KNIFE] FAILED presets (<= {PNG_MIN_BYTES} bytes): {failures}")
        return 1
    print(f"[KNIFE] done: 3 preset PNGs for '{args.entry}' in {SCREENSHOT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
