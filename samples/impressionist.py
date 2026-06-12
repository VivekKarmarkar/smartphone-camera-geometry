"""Impressionist — translucent volumetric scatter renderer (rung 3-vL Wave B.2).

One job: render an entry's per-element E-map as the translucent 3-D
point-cloud idiom used by the ground-truth 3-D panels of Xiang et al.,
IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024 (settled finding: those
panels are translucent scatter — soft inclusion cloud, near-invisible
matrix, thin grey body outline, white background, oblique 3/4 view).

Counterpart to knife.py (the honest faceted "Normal" mode, untouched):
consumes the IDENTICAL builder cache npz (samples/cache/<entry>_mesh.npz:
vertices, tets, emap) and never re-reads the solver. NO Genesis import.

Verified-in-0.48.4 facts this module relies on (probed empirically against
the installed package; see meta/build-rung-3-vl-wave-b-e6e8l8/
IMPRESSIONIST_NOTES.md):
  - style='points_gaussian' exists; selects PointGaussianMapper.
  - per-point opacity = opacity='<name of a point array>' (same length as
    scalars). A raw float is GLOBAL opacity; a raw ARRAY is a transfer
    function (n_colors or shorter), NOT per-point — classic trap.
  - point_size with points_gaussian feeds the WORLD-space splat scale:
    scale_factor = point_size * dataset.length / 1300 (size-relative).
  - emissive=True is additive light — invisible on white; keep False.
  - headless: Plotter(off_screen=True) + screenshot(), DISPLAY=:1
    (validated in-repo recipe; pv.start_xvfb removed in 0.48.0).

CLI:
  .venv/bin/python samples/impressionist.py <entry> \
      [--camera az,el,zoom] [-o out.png]
Python API:
  render_impressionist(entry, camera=None, out_path=None) -> Path
"""

from __future__ import annotations

import argparse
import math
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
CMAP = "viridis"           # library-wide display convention (matches knife.py)

# --- tuned idiom knobs (visual match against the fig6 model1_shallow 3-D panel;
# --- record of the tuning run lives in IMPRESSIONIST_NOTES.md) ----------------
POINT_SIZE = 11.0            # gaussian splat scale (world-relative, see header)
MATRIX_OPACITY = 0.002       # matrix cloud: barely-there haze
INCLUSION_OPACITY = 0.06     # inclusion cloud: soft translucent blob
HOMOGENEOUS_OPACITY = 0.03   # single-material bodies: faint uniform cloud
OUTLINE_OPACITY = 0.04       # whisper of the outer surface wireframe
EDGE_OPACITY = 0.8           # sharp feature edges (box silhouettes)

# default oblique 3/4 view (manifest camera_intent: az ~ -37.5, el ~ 30);
# zoom > 1 moves the camera closer
DEFAULT_CAMERA = (-37.5, 30.0, 1.0)


def load_npz(entry):
    """Load the builder cache npz (same single source of truth knife.py reads)."""
    npz_path = CACHE_DIR / f"{entry}_mesh.npz"
    if not npz_path.exists():
        sys.exit(f"[IMPRESSIONIST] cache not found: {npz_path} — run samples/builder.py first")
    data = np.load(npz_path)
    verts = np.asarray(data["vertices"], dtype=np.float64)
    tets = np.asarray(data["tets"], dtype=np.int64)
    emap = np.asarray(data["emap"])  # the IDENTICAL array Genesis consumed (A-C2)
    print(f"[IMPRESSIONIST] loaded {npz_path}: vertices={verts.shape}, "
          f"tets={tets.shape}, emap={emap.shape}")
    return verts, tets, emap


def build_cloud(verts, tets, emap):
    """Cell-centroid point cloud carrying the per-element E-map.

    Point i of the cloud is the centroid of stored tet i, so point_data
    arrays index the emap directly (insertion-order guarantee, A-I1/A-I2).
    Returns (cloud, opacity_kind) where opacity_kind labels the per-point
    opacity rule used ('matrix/inclusion' or 'homogeneous').
    """
    n_tets = tets.shape[0]
    assert emap.shape[0] == n_tets, (
        f"A-I1 violated: n_tets={n_tets}, len(emap)={emap.shape[0]}"
    )
    centroids = verts[tets].mean(axis=1)
    cloud = pv.PolyData(centroids)
    cloud.point_data["E_kPa"] = emap / 1e3  # DISPLAY-ONLY derived array (Contract N-C1)

    values, counts = np.unique(emap, return_counts=True)
    if values.size < 2:
        opac = np.full(n_tets, HOMOGENEOUS_OPACITY)
        kind = "homogeneous"
    else:
        matrix_E = values[np.argmax(counts)]
        opac = np.where(emap == matrix_E, MATRIX_OPACITY, INCLUSION_OPACITY)
        kind = "matrix/inclusion"
    cloud.point_data["opac"] = opac
    print(f"[IMPRESSIONIST] cloud: {cloud.n_points} centroids, opacity rule: {kind}")
    return cloud, kind


def build_outline(verts, tets):
    """Thin grey context outline of the outer body (wireframe + feature edges)."""
    n_tets = tets.shape[0]
    cells = np.hstack([np.full((n_tets, 1), 4, dtype=np.int64), tets]).ravel()
    celltypes = np.full(n_tets, pv.CellType.TETRA, dtype=np.uint8)
    grid = pv.UnstructuredGrid(cells, celltypes, verts)
    surface = grid.extract_surface()
    edges = surface.extract_feature_edges(feature_angle=40.0)
    return surface, edges


def camera_position(cloud, camera):
    """Deterministic spherical camera: (azimuth_deg, elevation_deg, zoom).

    Azimuth in the xy-plane from +x, elevation from the xy-plane, z up.
    The default reproduces the oblique 3/4 view of the source panels
    (x toward lower-left, y toward lower-right). Fully scriptable so the
    scoring stage can drive it.
    """
    az_deg, el_deg, zoom = camera
    if zoom <= 0:
        sys.exit(f"[IMPRESSIONIST] zoom must be > 0 (got {zoom})")
    center = np.asarray(cloud.center)
    distance = 2.4 * cloud.length / zoom
    az, el = math.radians(az_deg), math.radians(el_deg)
    pos = center + distance * np.array(
        [math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]
    )
    return [tuple(pos), tuple(center), (0.0, 0.0, 1.0)]


def render_impressionist(entry, camera=None, out_path=None):
    """Render the translucent volumetric scatter PNG for an entry.

    camera: (azimuth_deg, elevation_deg, zoom), default DEFAULT_CAMERA.
    out_path: defaults to samples/screenshots/<entry>_impressionist.png.
    Returns the output Path; raises SystemExit on missing cache, and
    RuntimeError if the PNG comes out blank (<= 10 KB).
    """
    camera = tuple(camera) if camera is not None else DEFAULT_CAMERA
    out_path = Path(out_path) if out_path is not None else (
        SCREENSHOT_DIR / f"{entry}_impressionist.png")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    verts, tets, emap = load_npz(entry)
    cloud, _ = build_cloud(verts, tets, emap)
    surface, edges = build_outline(verts, tets)
    clim = (float(emap.min()) / 1e3, float(emap.max()) / 1e3)  # fixed kPa span

    pl = pv.Plotter(off_screen=True, window_size=WINDOW_SIZE)
    pl.set_background("white")
    pl.add_mesh(
        cloud,
        style="points_gaussian",
        emissive=False,                  # additive splats wash out on white
        render_points_as_spheres=False,  # soft gaussian splats = the idiom
        point_size=POINT_SIZE,
        scalars="E_kPa",
        opacity="opac",                  # PER-POINT opacity (named point array)
        cmap=CMAP,
        clim=clim,
        show_scalar_bar=False,           # panel idiom: colorbar lives outside the box
    )
    pl.add_mesh(surface, style="wireframe", color="grey", opacity=OUTLINE_OPACITY)
    if edges.n_cells > 0:
        pl.add_mesh(edges, color="grey", line_width=1.5, opacity=EDGE_OPACITY)
    pl.camera_position = camera_position(cloud, camera)
    pl.screenshot(str(out_path))
    pl.close()

    size = out_path.stat().st_size if out_path.exists() else 0
    if size <= PNG_MIN_BYTES:
        raise RuntimeError(
            f"[IMPRESSIONIST] blank render: {out_path} ({size} bytes <= {PNG_MIN_BYTES})")
    print(f"[IMPRESSIONIST] OK   {out_path} ({size} bytes) "
          f"camera=({camera[0]:g},{camera[1]:g},{camera[2]:g})")
    return out_path


def parse_camera(text):
    """'az,el,zoom' -> (float, float, float); zoom optional (default 1.0)."""
    parts = [p.strip() for p in text.split(",")]
    if len(parts) not in (2, 3):
        raise argparse.ArgumentTypeError(
            f"--camera wants 'az,el[,zoom]' (got {text!r})")
    try:
        az, el = float(parts[0]), float(parts[1])
        zoom = float(parts[2]) if len(parts) == 3 else 1.0
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"--camera parse failure: {exc}") from exc
    return (az, el, zoom)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Translucent volumetric scatter renderer (Impressionist mode)")
    parser.add_argument("entry", help="library entry name, e.g. fig4a_cube_cake")
    parser.add_argument("--camera", type=parse_camera, default=DEFAULT_CAMERA,
                        metavar="AZ,EL[,ZOOM]",
                        help="azimuth_deg,elevation_deg[,zoom] "
                             f"(default {DEFAULT_CAMERA[0]:g},{DEFAULT_CAMERA[1]:g},"
                             f"{DEFAULT_CAMERA[2]:g})")
    parser.add_argument("-o", "--out", default=None,
                        help="output PNG path (default samples/screenshots/"
                             "<entry>_impressionist.png)")
    args = parser.parse_args(argv)
    try:
        render_impressionist(args.entry, camera=args.camera, out_path=args.out)
    except RuntimeError as exc:
        print(exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
