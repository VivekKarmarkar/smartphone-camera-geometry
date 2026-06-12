"""meshless — flat in-plane modulus cross-section rasterizer (rung 3-vL Wave B.3).

One job: render the prescribed elastic-modulus field of a built phantom as a
FLAT, normal-on, in-plane 2D map at an arbitrary axis-aligned plane — the
slice-panel idiom of the printed ground-truth grids in Xiang et al.,
IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024. Direct field rasterizer: no 3D
camera, no Plotter, no GL window; nothing oblique, no tet facet edges, no
wireframe.

Inputs (all read-only, single sources of truth):
  - samples/cache/<entry>_mesh.npz (vertices, tets, emap) — consumed via the
    byte-frozen samples/knife.py loaders (load_npz, build_grid), so cell i
    carries emap[i] with the validated A-I1/A-I3 assertions intact.
  - meta/build-rung-3-vl-wave-b-rkek7z/lut_gt_slices_shared.npy — the
    empirically sampled printed ramp ((256,3) float64 RGB in [0,1], index 0 =
    low modulus; determination: COLORMAP_EVIDENCE.md, same directory). Colors
    come ONLY from this file (or a sibling LUT file in that directory).

Field model (pyvista 0.48.4, semantics verified against the installed
package and an empirical probe run — see MESHLESS_NOTES.md):
  1. grid.cell_data_to_point_data(): per-tet E averaged onto vertices
     (adjacent-cell averaging) — the C0 "meshless" field.
  2. pv.PolyData(pixel_center_points).sample(point_grid): barycentric
     interpolation inside the containing tet; 'vtkValidPointMask' (int8,
     1 = valid) marks probe points inside the domain. NOTE: probe() was
     REMOVED in pyvista 0.48 — sample() is the supported path.
  3. Probe points sit at PIXEL CENTERS (g_ij = ((j+0.5)du, (i+0.5)dv)), the
     METRIC_SPEC_B3 Step-4 grid convention; this also avoids the verified
     0.48.4 gotcha that points exactly ON the max-side domain boundary are
     marked invalid (float32 cache vertices).

Physical scaling: the raster covers the full in-plane domain bounding
rectangle with square pixels, so the content bbox aspect equals the physical
aspect and samples/slice_prep_v2.py can register it (edge-correspondence,
METRIC_SPEC_B3 C1/C2). Outside-domain pixels are white.

Orientation contract (METRIC_SPEC_B3 V9 — top-down, no flips):
  plane z: columns = +x (right), rows top->bottom = +y -> 0  (y up the page)
  plane y: columns = +x (right), rows top->bottom = +z -> 0  (z up the page)
  plane x: columns = +y (right), rows top->bottom = +z -> 0  (z up the page)

Plane parameterization (exactly one of the three, all in cm):
  --depth d          coordinate = (axis max) - d   — depth below the indented
                     (top) contact face; the fig7/fig8 depth-stack convention
                     z = L_z - d (METRIC_SPEC_B3 per-atom-depth rule).
  --coord c          absolute spec-frame coordinate (axis floor = 0).
  --coord-centered c centered-frame coordinate (the fig4 printed axis labels,
                     e.g. 'z = 0.8 cm' on a [-1, 1] cm axis).

Modulus -> bar-position normalization (render-driver decision, documented
out of scope in COLORMAP_EVIDENCE.md): linear in MPa, t = (E - vmin) /
(vmax - vmin) clipped to [0, 1]; vmin defaults to 0.001 MPa (the printed bar
floor), vmax defaults to the entry's own max applied modulus. A linear axis
is the only reading consistent with the printed panels: the 0.1 MPa matrix
prints blue (near-bottom), which a log axis would place orange (~2/3 up).

Frames:
  default    SCORED frame — content raster + plain white margin; NO scalar
             bar, NO title, NO axis ink (METRIC_SPEC_B3 C7: scoring-only).
  --display  GUI variant — adds a vertical LUT legend with numeric labels
             and a caption line. Never feed the display frame to the scorer.

CLI:
  .venv/bin/python samples/meshless.py --entry model2_deep --plane z \
      --depth 0.6 --out perceptual_loss/renders_b3/m2_d0.6.png [--display]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

SAMPLES_DIR = Path(__file__).resolve().parent
if str(SAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(SAMPLES_DIR))
import knife as _knife  # byte-frozen Wave-A module — imported, NEVER edited

META_DIR = SAMPLES_DIR.parent / "meta" / "build-rung-3-vl-wave-b-rkek7z"
LUT_DEFAULT = META_DIR / "lut_gt_slices_shared.npy"

# in-plane axes per plane normal: (u = columns ->right, v = rows, row 0 = v max)
AXES = {"z": ("x", "y"), "y": ("x", "z"), "x": ("y", "z")}
AXIS_IDX = {"x": 0, "y": 1, "z": 2}

EPS_M = 1e-6          # plane-coordinate clamp off exact boundary faces (metres)
VMIN_MPA_DEFAULT = 0.001  # printed colorbar floor (COLORMAP_EVIDENCE.md)
# Corrupt-write guard ONLY: a physically correct UNIFORM-matrix slice (e.g.
# any plane below a shallow inclusion) is a single-color square and compresses
# to ~900 bytes; emptiness/validity is enforced upstream by sample_plane's
# zero-valid-points error, not by file size.
PNG_MIN_BYTES = 256
WHITE = (255, 255, 255)


class MeshlessError(RuntimeError):
    """Input or sampling violates the rasterizer's model — fail loud."""


def load_lut(path):
    """Empirical printed ramp: (256, 3) float64 RGB in [0, 1] -> uint8 (256, 3)."""
    path = Path(path)
    if META_DIR not in path.resolve().parents and path.resolve().parent != META_DIR:
        raise MeshlessError(
            f"LUT {path} is outside {META_DIR} — colors must come from the "
            "empirically determined ramp files (COLORMAP_EVIDENCE.md)")
    lut = np.load(path)
    if lut.shape != (256, 3):
        raise MeshlessError(f"LUT {path} has shape {lut.shape}, expected (256, 3)")
    return np.clip(np.round(lut * 255.0), 0, 255).astype(np.uint8)


def point_field(entry):
    """Cache npz -> (point-data grid with vertex E, bounds (3,2) metres).

    Loading and grid construction are delegated to the frozen knife module
    (single source of truth: vertices/tets/emap keys, A-I1/A-I3 assertions).
    cell_data_to_point_data() averages each vertex's adjacent-tet moduli —
    the C0 field that renders without tet facet edges.
    """
    verts, tets, emap = _knife.load_npz(entry)
    grid, _centroids = _knife.build_grid(verts, tets, emap)
    gp = grid.cell_data_to_point_data()  # adjacent-cell averaging (0.48.4)
    bounds = np.array([[verts[:, k].min(), verts[:, k].max()] for k in range(3)])
    return gp, bounds, emap


def plane_coordinate(lo, hi, depth_cm=None, coord_cm=None, centered_cm=None):
    """Resolve the plane coordinate (metres) from exactly one cm-spec.

    depth_cm:    coordinate = hi - d/100   (depth below the top/max face —
                 the depth-stack rule z = L_z - d, METRIC_SPEC_B3)
    coord_cm:    coordinate = c/100        (absolute spec frame, floor = 0)
    centered_cm: coordinate = mid + c/100  (fig4 printed centered axes)
    The result is clamped EPS_M inside [lo, hi] (verified 0.48.4 gotcha:
    probe points exactly on the max-side boundary face sample as invalid).
    """
    given = [v for v in (depth_cm, coord_cm, centered_cm) if v is not None]
    if len(given) != 1:
        raise MeshlessError("specify exactly one of depth / coord / coord-centered")
    if depth_cm is not None:
        coord = hi - depth_cm / 100.0
    elif coord_cm is not None:
        coord = coord_cm / 100.0
    else:
        coord = 0.5 * (lo + hi) + centered_cm / 100.0
    if not (lo - 1e-9 <= coord <= hi + 1e-9):
        raise MeshlessError(
            f"plane coordinate {coord * 100:.4g} cm outside the domain extent "
            f"[{lo * 100:.4g}, {hi * 100:.4g}] cm")
    return float(np.clip(coord, lo + EPS_M, hi - EPS_M))


def raster_geometry(bounds, plane, px):
    """Pixel-center probe points for the in-plane domain rectangle.

    Returns (points (n,3) float64, (ny, nx)). Square pixels; the long
    physical side gets px pixels; row 0 = v max (orientation contract above).
    """
    u_name, v_name = AXES[plane]
    ulo, uhi = bounds[AXIS_IDX[u_name]]
    vlo, vhi = bounds[AXIS_IDX[v_name]]
    eu, ev = uhi - ulo, vhi - vlo
    if eu <= 0 or ev <= 0:
        raise MeshlessError(f"degenerate in-plane extents {eu} x {ev} m")
    if eu >= ev:
        nx, ny = px, max(1, round(px * ev / eu))
    else:
        ny, nx = px, max(1, round(px * eu / ev))
    us = ulo + (np.arange(nx) + 0.5) * (eu / nx)          # left -> right
    vs = vhi - (np.arange(ny) + 0.5) * (ev / ny)          # row 0 = v max
    U, V = np.meshgrid(us, vs)                            # (ny, nx)
    return U, V, (ny, nx)


def sample_plane(gp, plane, coord_m, U, V):
    """Probe the vertex field at the plane raster (pyvista 0.48.4 sample()).

    Returns (E_pa (ny, nx) float64, valid (ny, nx) bool). Barycentric
    interpolation inside containing tets; 'vtkValidPointMask' == 1 marks
    inside-domain points (verified semantics, MESHLESS_NOTES.md).
    """
    ny, nx = U.shape
    pts = np.empty((U.size, 3), dtype=np.float64)
    u_name, v_name = AXES[plane]
    pts[:, AXIS_IDX[u_name]] = U.ravel()
    pts[:, AXIS_IDX[v_name]] = V.ravel()
    pts[:, AXIS_IDX[plane]] = coord_m
    probe = pv.PolyData(pts)
    res = probe.sample(gp)  # tolerance auto, locator='static_cell' defaults
    valid = np.asarray(res.point_data["vtkValidPointMask"]).reshape(ny, nx) == 1
    e_pa = np.asarray(res.point_data["E"], dtype=np.float64).reshape(ny, nx)
    if not valid.any():
        raise MeshlessError(
            f"no probe point fell inside the domain on plane "
            f"{plane} = {coord_m * 100:.4g} cm — wrong plane or broken cache")
    return e_pa, valid


def colorize(e_pa, valid, lut8, vmin_mpa, vmax_mpa):
    """Linear bar-position normalization -> empirical LUT; white outside."""
    if vmax_mpa <= vmin_mpa:
        raise MeshlessError(f"vmax {vmax_mpa} <= vmin {vmin_mpa} (MPa)")
    t = (e_pa / 1e6 - vmin_mpa) / (vmax_mpa - vmin_mpa)
    idx = np.clip(np.round(t * 255.0), 0, 255).astype(np.intp)
    rgb = lut8[idx]                                       # (ny, nx, 3)
    rgb[~valid] = WHITE
    return rgb


def compose_scored(rgb, margin):
    """SCORED frame: raster + plain white margin. No bar, no title, no axes."""
    ny, nx, _ = rgb.shape
    canvas = np.full((ny + 2 * margin, nx + 2 * margin, 3), 255, dtype=np.uint8)
    canvas[margin:margin + ny, margin:margin + nx] = rgb
    return Image.fromarray(canvas)


def compose_display(rgb, margin, lut8, vmin_mpa, vmax_mpa, caption):
    """GUI variant: scored content + vertical LUT legend + caption line."""
    ny, nx, _ = rgb.shape
    bar_w, gap, label_w, foot_h = 22, 12, 64, 22
    W = margin + nx + gap + bar_w + 6 + label_w + margin
    H = margin + ny + foot_h + margin
    img = Image.new("RGB", (W, H), WHITE)
    img.paste(Image.fromarray(rgb), (margin, margin))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    x0 = margin + nx + gap
    rows = np.arange(ny)
    bar_idx = np.clip(np.round((1.0 - rows / max(ny - 1, 1)) * 255.0),
                      0, 255).astype(np.intp)             # row 0 = high E
    bar = np.repeat(lut8[bar_idx][:, None, :], bar_w, axis=1)
    img.paste(Image.fromarray(bar), (x0, margin))
    draw.rectangle([x0, margin, x0 + bar_w - 1, margin + ny - 1],
                   outline=(60, 60, 60))
    draw.text((x0 + bar_w + 6, margin - 4), f"{vmax_mpa:g}", fill=0, font=font)
    draw.text((x0 + bar_w + 6, margin + ny - 8), f"{vmin_mpa:g}", fill=0,
              font=font)
    draw.text((x0 + bar_w + 6, margin + ny // 2 - 5), "E (MPa)", fill=0,
              font=font)
    draw.text((margin, margin + ny + 6), caption, fill=0, font=font)
    return img


def render(entry, plane="z", depth_cm=None, coord_cm=None, centered_cm=None,
           px=420, margin=16, lut_path=LUT_DEFAULT, vmin_mpa=VMIN_MPA_DEFAULT,
           vmax_mpa=None, display=False):
    """Full pipeline -> (PIL.Image, info dict). Importable API for drivers."""
    lut8 = load_lut(lut_path)
    gp, bounds, emap = point_field(entry)
    lo, hi = bounds[AXIS_IDX[plane]]
    coord_m = plane_coordinate(lo, hi, depth_cm, coord_cm, centered_cm)
    U, V, (ny, nx) = raster_geometry(bounds, plane, px)
    e_pa, valid = sample_plane(gp, plane, coord_m, U, V)
    if vmax_mpa is None:
        vmax_mpa = float(emap.max()) / 1e6  # entry's own max applied modulus
    rgb = colorize(e_pa, valid, lut8, vmin_mpa, vmax_mpa)
    info = {"plane": plane, "coord_cm": coord_m * 100.0, "shape": (ny, nx),
            "valid_frac": float(valid.mean()),
            "e_range_mpa": (float(e_pa[valid].min()) / 1e6,
                            float(e_pa[valid].max()) / 1e6),
            "vmin_mpa": vmin_mpa, "vmax_mpa": vmax_mpa}
    if display:
        depth_part = (f", depth {depth_cm:g} cm" if depth_cm is not None else "")
        caption = (f"{entry} | plane {plane} = {coord_m * 100.0:.3g} cm"
                   f"{depth_part} | in-plane modulus map")
        img = compose_display(rgb, max(margin, 20), lut8, vmin_mpa, vmax_mpa,
                              caption)
    else:
        img = compose_scored(rgb, margin)
    return img, info


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Flat in-plane modulus cross-section rasterizer "
                    "(Wave B.3; no 3D camera). See module docstring for the "
                    "orientation contract and the depth convention z = L_z - d.")
    parser.add_argument("--entry", required=True,
                        help="library entry name, e.g. model1_shallow")
    parser.add_argument("--plane", choices=("x", "y", "z"), default="z",
                        help="plane NORMAL axis (default z: the depth-stack "
                             "top-down slice)")
    coord = parser.add_mutually_exclusive_group(required=True)
    coord.add_argument("--depth", type=float, default=None, metavar="CM",
                       help="depth below the top/max face along the plane "
                            "axis, in cm (fig7/fig8 rule: coordinate = "
                            "L - depth)")
    coord.add_argument("--coord", type=float, default=None, metavar="CM",
                       help="absolute spec-frame coordinate in cm (floor = 0)")
    coord.add_argument("--coord-centered", type=float, default=None,
                       metavar="CM",
                       help="centered-frame coordinate in cm (fig4 printed "
                            "axis labels, e.g. 0.8 for 'z = 0.8 cm')")
    parser.add_argument("--out", required=True, help="output PNG path")
    parser.add_argument("--display", action="store_true",
                        help="write the GUI variant (LUT legend + caption) "
                             "instead of the bare SCORED frame")
    parser.add_argument("--px", type=int, default=420,
                        help="pixels on the long in-plane side (default 420)")
    parser.add_argument("--margin", type=int, default=16,
                        help="white margin in px around the raster (default 16)")
    parser.add_argument("--lut", default=str(LUT_DEFAULT),
                        help="empirical LUT .npy under the wave meta dir "
                             "(default lut_gt_slices_shared.npy)")
    parser.add_argument("--vmin-mpa", type=float, default=VMIN_MPA_DEFAULT,
                        help="modulus at the bar bottom, MPa (default 0.001, "
                             "the printed bar floor)")
    parser.add_argument("--vmax-mpa", type=float, default=None,
                        help="modulus at the bar top, MPa (default: the "
                             "entry's max applied modulus)")
    args = parser.parse_args(argv)

    try:
        img, info = render(
            args.entry, plane=args.plane, depth_cm=args.depth,
            coord_cm=args.coord, centered_cm=args.coord_centered, px=args.px,
            margin=args.margin, lut_path=args.lut, vmin_mpa=args.vmin_mpa,
            vmax_mpa=args.vmax_mpa, display=args.display)
    except MeshlessError as exc:
        print(f"[MESHLESS] ERROR: {exc}")
        return 2

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    size = out.stat().st_size
    print(f"[MESHLESS] {args.entry} plane {info['plane']} = "
          f"{info['coord_cm']:.4g} cm | raster {info['shape'][1]}x"
          f"{info['shape'][0]} px | valid {info['valid_frac']:.1%} | "
          f"E [{info['e_range_mpa'][0]:.3g}, {info['e_range_mpa'][1]:.3g}] MPa "
          f"on bar [{info['vmin_mpa']:g}, {info['vmax_mpa']:g}] MPa")
    print(f"[MESHLESS] {'OK  ' if size > PNG_MIN_BYTES else 'FAIL'} {out} "
          f"({size} bytes){' [display]' if args.display else ' [scored]'}")
    return 0 if size > PNG_MIN_BYTES else 1


if __name__ == "__main__":
    sys.exit(main())
