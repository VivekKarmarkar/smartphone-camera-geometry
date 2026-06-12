# MESHLESS_NOTES — flat in-plane rasterizer: API research + depth-convention confirmation (Wave B.3 Phase 4)

Module: `samples/meshless.py` (NEW, additive; no Genesis import, no 3D camera).
Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

## 1. PyVista 0.48.4 interpolation semantics (uncertainty gate, resolved before coding)

The mandated `/niche-library-research` pass ran BEFORE the interpolation code
was written. Primary source: the installed package's own signatures/docstrings
(`.venv/bin/python` + `inspect`, version-exact for the pinned 0.48.4), verified
EMPIRICALLY on the real cached mesh `samples/cache/model1_shallow_mesh.npz`.
Secondary: pyvista GitHub PR #4648 / issue #4571 (probe -> sample
consolidation), docs.pyvista.org (0.48.x).

Findings (all verified on this box):

- `cell_data_to_point_data(pass_cell_data=False, progress_bar=False)` —
  averages "the data values of all cells using a particular point" (adjacent-
  cell averaging). Per-tet E (two distinct values) becomes a vertex field
  spanning [1e5, 1e6] Pa: the C0 field that renders without facet edges.
- `sample()` — direction is `probe_geometry.sample(data_source)`; docstring:
  "For mesh1.sample(mesh2), the arrays from mesh2 are sampled onto the points
  of mesh1", "interpolates within an enclosing cell" (vtkResampleWithDataSet).
  0.48.4 kwargs: `tolerance=None` (auto), `pass_cell_data=True`,
  `pass_point_data=True`, `categorical=False`, `locator='static_cell'`,
  `pass_field_data=True`, `mark_blank=True`, `snap_to_closest_point=False`
  (VTK >= 9.3 required; installed VTK is 9.6.2). Validity mask: point array
  `'vtkValidPointMask'`, int8, 1 = inside-domain.
- Empirical: POINT data is barycentrically interpolated inside the containing
  tet (542 strictly intermediate values on a 64x64 probe raster — proof of C0
  smoothness); CELL data passes through as piecewise containing-cell lookup
  (only the two original values — would reproduce the jagged tet staircase,
  hence the ctp-then-sample order).
- `DataSetFilters.probe()` is REMOVED in 0.48.4 (`hasattr` False; deprecated
  v0.41, PR #4648). Guessing the older API would have crashed.
- `find_containing_cell(points (n,3)) -> int array, -1 outside` exists as a
  batch fallback; not needed.
- GOTCHA (load-bearing, verified): probe points lying exactly ON the max-side
  domain boundary (x = L, y = L raster rows) return mask 0 — the cache
  vertices are float32, so the true max bound is 0.009999999776 m < 0.01 m.
  Mitigations adopted: (a) probe at PIXEL CENTERS, `g_ij = ((j+0.5)du,
  (i+0.5)dv)` — exactly the METRIC_SPEC_B3 Step-4 grid convention, half-pixel
  (~1.2e-5 m at 420 px) clear of the boundary; (b) the plane coordinate is
  clamped `EPS_M = 1e-6` m inside `[lo, hi]`, which keeps the d = 0 top-face
  tiles renderable.
- scipy Delaunay/barycentric fallback: NOT used. The pyvista path is verified
  working and deterministic, and it interpolates on the mesh's OWN stored
  tets (the grid built by the frozen `knife.build_grid` with its A-I1/A-I3
  assertions); a scipy re-Delaunay would not guarantee the same tetrahedra.

## 2. Depth convention — CONFIRMED: z_plane = L_z - d

Working hypothesis (METRIC_SPEC_B3 per-atom-depth rule): the printed depth
label d measures DOWN from the top contact face, so the spec-frame plane is
z = L_z - d (L_z = 1 cm for the unit-cube phantoms).

Confirmation protocol: full d = 0–0.9 cm sweeps rendered for both phantoms
with `samples/meshless.py` (plane z, `--depth`), composed depth-by-depth
against the printed gt tiles (`perceptual_loss/crops_b3/`), and inspected
visually.

Evidence sheets (top row printed tile, bottom row render):

- `perceptual_loss/pilot_b3/meshless_depth_sweep/confirm_sheet_m1.png`
- `perceptual_loss/pilot_b3/meshless_depth_sweep/confirm_sheet_m2.png`
- per-depth renders: `perceptual_loss/pilot_b3/meshless_depth_sweep/m{1,2}_d*.png`

Observed structure bands (interior inclusion visible):

| phantom | printed band | rendered band (z = L - d) | opposite convention (z = d) would predict |
|---|---|---|---|
| model1_shallow (center 0.25 cm deep, r 0.2) | d = 0–0.4, peak ~0.1–0.2 | d = 0.1–0.5, peak ~0.2–0.3 | d = 0.55–0.95 — contradicts print |
| model2_deep (center 0.7 cm deep, r 0.2) | d = 0.5–0.8(0.9 faint), peak ~0.6–0.7 | d = 0.5–0.9, peak 0.7 | d = 0.1–0.5 — contradicts print |

model2 aligns exactly (peak at d = 0.7 in both). model1 shows a +0.1 cm band
shift (printed peak ~0.15, rendered ~0.25): this is the DOCUMENTED entry-spec
placement decision, not a convention error — `samples/specs/model1_shallow.json`
provenance records the inclusion center as chosen-not-cited and deliberately
sunk to 2.5 mm depth ("mesh-safe vs the figure-suggested surface-tangent
placement"), while the printed d = 0 tile indeed shows the inclusion touching
the surface. The OPPOSITE convention is contradicted by both stacks
simultaneously (bands would land in the complementary half of each stack), so
z = L_z - d is the only consistent reading. CONVENTION FROZEN.

## 3. Render contract (summary; full statement in the module docstring)

- Cache consumption via the byte-frozen `knife.load_npz` / `knife.build_grid`
  (keys `vertices`, `tets`, `emap`; A-I1/A-I3 asserted) — import-only reuse.
- Colors STRICTLY from `lut_gt_slices_shared.npy` (this directory; sibling
  LUT files accepted via `--lut`, anything outside the meta dir rejected).
- Modulus -> bar position: LINEAR in MPa, `t = (E - vmin)/(vmax - vmin)`;
  defaults vmin = 0.001 (printed bar floor), vmax = the entry's max applied
  modulus. Linearity check: the 0.1 MPa matrix prints blue (near-bottom of a
  0.001–1 MPa bar); a log axis would place it ~2/3 up (orange) — contradicted
  by every printed tile.
- SCORED frame: raster + plain white margin; no scalar bar, no title, no axis
  ink. `--display` writes the GUI variant (vertical LUT legend + caption).
- Square pixels over the full in-plane domain bounding rectangle; white
  outside the domain (vtkValidPointMask); content-bbox aspect = physical
  aspect, so `slice_prep_v2` registers it (verified: render preps clean and
  self-consistent through `slice_prep_v2.py score`).
- Orientation (METRIC_SPEC_B3 V9): plane z -> columns +x, rows top-down +y->0;
  plane y -> columns +x, rows +z->0; plane x -> columns +y, rows +z->0.
- Plane parameterization: `--depth` (cm below top face, the depth-stack rule),
  `--coord` (absolute spec-frame cm), `--coord-centered` (fig4 printed axis
  labels). Each fig7/fig8 atom renders at its OWN manifest depth — no preset
  reuse.

## 4. Smoke renders (Phase-4 requirement; inspected visually)

- `perceptual_loss/pilot_b3/meshless_smoke/m2_d0.7_scored.png` — fig7 depth
  atom idiom: flat, normal-on, blue matrix / red inclusion / gray-ring
  transition, clean white frame, no ink. 100% valid.
- `perceptual_loss/pilot_b3/meshless_smoke/m2_d0.7_display.png` — legend +
  caption variant.
- `perceptual_loss/pilot_b3/meshless_smoke/fig4a_z0.8_scored.png`,
  `fig4a_y0_scored.png`, `fig4a_y0_display.png` — fig4 slice idiom: the
  two-tier cross-section reads exactly as the spec's figure gloss (blob at
  upper-middle height, top tier crossing z = 0.8 cm).
- `perceptual_loss/pilot_b3/meshless_smoke/fig4g_z1.0_scored.png` — circular
  hemisphere cross-section, WHITE outside the domain (valid 73.6%).

Registration sanity (scoring is the NEXT phase; recorded here as observed):
matched m2-d0.7 render vs printed m2-z0.7 tile -> loss 0.7577; vs printed
m1-z0.2 tile (wrong phantom) -> 0.8544. Ranks correctly across phantoms.

## 5. Observations handed to the scoring/pilot stage (not renderer defects)

1. The render's inclusion boundary carries a ~10 px gray-ring transition (the
   C0 vertex-averaged field crossing the LUT's light-gray midpoint); the
   34-px printed tiles show a hard red/blue edge at print resolution. This
   inflates matched losses uniformly across a depth stack.
2. Printed m1/m2 blobs sit slightly off-center laterally; the entry specs
   place inclusions laterally centered (chosen-not-cited, documented in the
   spec provenance). Affects matched-tile SSIM, not the convention.
3. A BLANK printed tile (m2 z0.4) scored 0.7124 against the d = 0.7 blob
   render — lower than the matched 0.7577. Depth-stack rank separation will
   need the pilot's calibration row treatment; flagged, not hidden.
4. fig4 per-figure printed bar ranges (0.001–4 / 0.001–0.15 / 0.001–2 /
   0.001–1 MPa) and the E-ceiling clamp (e.g. fig4a inclusion requested 3e6,
   applied 1e6 Pa) mean per-figure `--vmax-mpa` calibration is a driver
   decision; the module exposes the flags and defaults to the entry's own
   applied range.
