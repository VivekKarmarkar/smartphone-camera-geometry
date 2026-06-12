# Impressionist Mode Notes — translucent volumetric scatter (Wave B.2)

Module: `samples/impressionist.py` (NEW, lean, importable, NO Genesis import).
Counterpart of the untouched Normal mode (`samples/knife.py`, faceted element-wise
cross-sections). Target idiom: the ground-truth 3-D panels of Xiang et al.,
IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024 — settled finding: those panels are
translucent scatter (soft translucent inclusion cloud, near-invisible matrix,
thin grey body outline, white background, oblique 3/4 view).

## 1. PyVista 0.48.4 fact sheet (verified against the installed package)

One bounded /niche-library-research dispatch; every fact below was verified by
introspecting/running the pinned interpreter
`.venv/bin/python` (pyvista 0.48.4, VTK 9.6.2) — probe scripts and probe PNGs in
`/tmp/pv_probe_*`. The already-validated offscreen recipe
(`meta/build-rung-3-vl-wave-a-lm7i03/PYVISTA_NOTES.md`) was consumed, not re-derived.

1. **`style='points_gaussian'` exists in 0.48.4.**
   `add_points(points, style: Literal['points','points_gaussian']='points', **kwargs)`;
   `add_mesh(style='points_gaussian')` selects `PointGaussianMapper` instead of
   `DataSetMapper` (source-verified branch).
2. **Per-point opacity** = pass `opacity='<name of a point-data array>'` (string,
   array same length as the scalars). Verified working WITH `points_gaussian`
   (probe E: high-opacity subset pops out of a faint cloud).
   - `opacity=<float>` -> single global opacity.
   - `opacity='linear' | 'linear_r' | 'geom' | 'geom_r'` -> scalar-range transfer function.
   - `opacity=<raw array>` is a TRANSFER FUNCTION (`n_colors` long or shorter),
     NOT per-point — the classic trap. Use the named-array form for per-point.
   - `use_transparency=True` inverts the mapping (values become transparency).
3. **`emissive=True`** (valid only for `points_gaussian`): additive light splats —
   overlapping points sum brightness. GOTCHA: near-invisible on a white background
   (probe B rendered ~1 KB blank). Keep `emissive=False` for white-background panels.
4. **`render_points_as_spheres`**: with `points_gaussian` + `True`, pyvista calls
   `mapper.use_circular_splat(prop.opacity)` (opacity baked into a circular-splat
   fragment shader, actor opacity reset to 1.0) -> crisp discs. With
   `style='points'` it sets the actor property (round GL points). `False` keeps the
   soft gaussian footprint — that softness IS the idiom, so we use `False`.
5. **`point_size` semantics for gaussian splats** (source-verified):
   `mapper.scale_factor = point_size * dataset.length / 1300` where
   `dataset.length` = bounding-box diagonal -> WORLD-space splat scale, relative to
   body size (camera-independent, mesh-size-independent). For plain `style='points'`
   it is screen-space pixels (default 5.0).
6. **Off-screen interaction**: every combination above screenshots cleanly with
   `Plotter(off_screen=True)` on DISPLAY=:1 (probes A–F). One internal nicety:
   non-emissive, non-sphere gaussian splats with opacity >= 1.0 get clamped to
   0.9999 by pyvista ("otherwise, weird triangles") — irrelevant at our opacities.

## 2. Geometry -> point cloud

- Input: the builder cache npz (`samples/cache/<entry>_mesh.npz`: vertices, tets,
  emap) — the identical single source of truth knife.py reads. Zero recomputation
  of E (A-C2).
- Point i = centroid of stored tet i (`verts[tets].mean(axis=1)`), so
  `point_data` arrays index the emap directly (insertion-order guarantee A-I1/A-I2).
- Scalars: `E_kPa = emap / 1e3` — DISPLAY-ONLY derived array (Contract N-C1);
  `clim = (emap.min(), emap.max()) / 1e3`, cmap `viridis` (library-wide display
  convention, same as knife.py; the source panels use a different palette but the
  idiom being mimicked is the translucent-scatter rendering style, and the scoring
  stage owns any palette decisions).
- Per-point opacity rule (`point_data['opac']`):
  - multi-material: matrix = modal emap value -> `MATRIX_OPACITY`; every other
    element -> `INCLUSION_OPACITY`.
  - homogeneous: all points -> `HOMOGENEOUS_OPACITY` (faint uniform cloud).
- Context outline: surface wireframe at whisper opacity + feature edges
  (`feature_angle=40`) for sharp silhouettes (box edges); bodies without feature
  edges (sphere) still read via the whisper wireframe.

## 3. Tuned knobs (visual match against ONE figure crop)

Tuning target: `extracted_figures/tactile_elastography_fig6.png`, subplot
`a_gt_3d_scatter`, box_px [75, 52, 230, 195] (entry `model1_shallow`) — the
largest, clearest translucent-scatter panel; cross-checked once against the
fig4 `a_gt_3d` panel (box [147, 157, 236, 241], entry `fig4a_cube_cake`).

| iteration | MATRIX_OPACITY | INCLUSION_OPACITY | verdict (vs crop) |
|-----------|----------------|-------------------|-------------------|
| v1 | 0.012 | 0.28 | matrix fog far too strong; blob solid |
| v2 | 0.004 | 0.12 | close; residual haze; blob a bit hard |
| v3 | 0.002 | 0.09 | matrix right; blob still saturated |
| v4 | 0.002 | 0.05 | blob soft + see-through like the panel |
| FINAL | 0.002 | 0.06 | v4 softness with a touch more presence |

Final module constants (in `samples/impressionist.py`):

- `POINT_SIZE = 11.0` (gaussian splat scale; world-relative per fact 5)
- `MATRIX_OPACITY = 0.002`
- `INCLUSION_OPACITY = 0.06`
- `HOMOGENEOUS_OPACITY = 0.03`
- `OUTLINE_OPACITY = 0.04` (whisper surface wireframe)
- `EDGE_OPACITY = 0.8`, `line_width=1.5` (feature edges)
- `emissive=False`, `render_points_as_spheres=False`, `show_scalar_bar=False`
  (panel idiom: the colorbar is a separate subplot in the source figures)
- background white, window 1024x768
- density note: opacity values are tuned for the library's ~5e4-element meshes;
  splat stacking makes apparent opacity scale with local element density, so the
  scoring stage may refine per-entry.

## 4. Camera convention (scoring-stage drivable)

`--camera AZ,EL[,ZOOM]` / `render_impressionist(entry, camera=(az, el, zoom))`:
deterministic spherical camera around the cloud center, z up —
`pos = center + (2.4 * cloud.length / zoom) * (cos el cos az, cos el sin az, sin el)`.
Default `(-37.5, 30, 1.0)` reproduces the manifest `camera_intent` for the
3-D scatter panels (oblique 3/4 view, x toward lower-left, y toward lower-right);
verified visually against the fig6 panel. The perceptual-loss scoring stage can
sweep az/el/zoom numerically and write refined values back into the manifest.

## 5. GUI hook (the single additive edit, Wave B.2)

`samples/gui_sample_library.py` — greppable hook string: **`IMPRESSIONIST_DISPATCH`**.
Exactly three additive pieces, no existing path changed:
1. module constant `IMPRESSIONIST_DISPATCH = str(SAMPLES_DIR / "impressionist.py")`;
2. one `Gtk.CheckButton("Impressionist")` toggle in the existing view-button row
   (unchecked = Normal, all existing views);
3. one branch at the top of `show_view` (+ its `_show_impressionist` helper) that
   shells `[VENV_PY, IMPRESSIONIST_DISPATCH, entry]` and reuses the EXISTING single
   preview pane (`self.image` / img_stack "single"), with the same fresh-PNG
   mtime short-circuit pattern the Normal views use.
Post-edit: `--smoke-test` and `--smoke-default` both PASS (toggle defaults off, so
the smoke contracts exercise the unchanged Normal paths); the three shipped
verifiers sha256-match `SHIPPED_VERIFIER_SHAS_B2.txt`.

## 6. Both-mode evidence

`perceptual_loss/mode_evidence/` (paired, self-describing, all > 10 KB):
- `fig4a_cube_cake_normal_faceted_axial.png` (667,589 B; knife.py preset)
- `fig4a_cube_cake_impressionist_scatter.png` (282,223 B; new module)
- `sphere_demo_normal_faceted_axial.png` (356,533 B; knife.py preset)
- `sphere_demo_impressionist_scatter.png` (159,582 B; new module)
Eyeball check (fig4a pair read back): the Normal render is an opaque clipped solid
with faceted element-wise coloring, mesh edges, title and scalar bar; the
Impressionist render is a white-background translucent volumetric scatter — soft
inclusion cloud inside a thin grey wireframe box. Visibly distinct idioms.
Canonical live renders also at `samples/screenshots/<entry>_impressionist.png`
(fig4a_cube_cake, sphere_demo, model1_shallow).
