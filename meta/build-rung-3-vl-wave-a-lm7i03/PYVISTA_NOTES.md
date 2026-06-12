# PyVista API Notes — verified against installed pyvista 0.48.4 (VTK 9.6.2)

Scope: PyVista only. Genesis facts live in `research/genesis-*.md` and `hetero_tests/test3.py` — consume, don't re-derive.

**Validation:** every fact below was empirically verified by
`/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/pyvista_smoke_tets.py`
run with `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/.venv/bin/python`
(14/14 checks PASS, screenshot `/tmp/pyvista_smoke_tets.png`, 16,373 bytes, visually confirmed non-blank).
Sources: installed-package docstrings/signatures (authoritative for 0.48.4), official docs
(docs.pyvista.org UnstructuredGrid + data model), GitHub issue #7212 / discussion #7442 (headless + start_xvfb removal).

## 1. UnstructuredGrid from tetrahedral connectivity

```python
import numpy as np
import pyvista as pv

points = np.asarray(verts, dtype=np.float64)            # (n_pts, 3)
# cells: flat int array, leading count 4 per tet: [4, i0,i1,i2,i3, 4, j0,j1,j2,j3, ...]
cells = np.hstack([np.full((n_tets, 1), 4, dtype=np.int64), tets_conn]).ravel()
celltypes = np.full(n_tets, pv.CellType.TETRA, dtype=np.uint8)   # VTK_TETRA == 10
grid = pv.UnstructuredGrid(cells, celltypes, points)
```

- YES, the leading `4` per cell is required in this 3-arg constructor (canonical docstring example in 0.48.4: `cells = [4, 0, 1, 2, 3]`).
- `pv.CellType.TETRA` evaluates to `10` (= `VTK_TETRA`). celltypes as `np.uint8` works.
- dtypes: cells `int64` fine, points `float64` fine. Verified: `grid.cells` round-trips the input array verbatim; `grid.celltypes` all 10.
- 0.47+ adds an optional `validate=` kwarg to the constructor (off by default).

## 2. cell_data ordering GUARANTEE (load-bearing)

**YES — cell i is exactly input tet i, in the order you supplied the cells array.**
Empirically verified on 0.48.4:

- `grid.get_cell(i).point_ids` == the i-th 4-tuple of the supplied connectivity, for each i.
- `grid.cell_centers().points[i]` == hand-computed centroid of input tet i.
- `grid.cell_data['E'] = arr` (length `n_cells`) round-trips bit-exact; value `arr[i]` belongs to input tet i.

VTK assigns cell IDs in insertion order of the cells array; PyVista does not reorder. So a centroid-mask
computed on your input tets indexes `cell_data` arrays directly. (If you ever pass cells through a filter
— clip, threshold, extract — ordering/identity is NOT preserved there; use `crinkle=True`'s `cell_ids`
array to map back, see below.)

## 3. Plane clipping for cross-sections

- **Scripted PNG output:** `clipped = mesh.clip(normal=(nx,ny,nz), origin=(ox,oy,oz))` (filter, no widget).
  Verified: all `cell_data` arrays (e.g. `'E'`) survive the clip and are carried onto the cut cells.
  Then color the *clipped* mesh explicitly:
  ```python
  pl.add_mesh(clipped, scalars="E", cmap="viridis", clim=(lo, hi), show_edges=True)
  ```
  `cmap`/`clim` are `add_mesh` kwargs — set them on the post-clip mesh; nothing about the clip resets them.
- **Gotcha (verified):** default `invert=True` REMOVES the half on the `normal` side of `origin`,
  i.e. keeps the side *opposite* the normal. With `normal=+z`, `origin` at z=0, the z<0 tet was kept.
  Use `invert=False` to keep the +normal side.
- **Cell identity through the clip:** plain clip cuts cells (new cell count, new IDs). For whole-cell
  cross-sections with traceability use `mesh.clip(..., crinkle=True)` — verified it adds
  `cell_data['cell_ids']` holding the ORIGINAL cell indices (e.g. `[1]` for the kept lower tet).
- **Interactive only:** `plotter.add_mesh_clip_plane(mesh, normal=..., origin=..., invert=..., crinkle=...)`
  attaches a drag widget; clipped result lands in `plotter.plane_clipped_meshes`. Do NOT use for scripted
  off-screen PNGs — it exists for live interaction.

## 4. Headless screenshots on this box (DISPLAY=:1, live X server)

- **`pv.start_xvfb()` DOES NOT EXIST in 0.48.4** — deprecated 0.45.0, removed 0.48.0. Any code calling it
  raises `AttributeError`. Not needed here anyway: DISPLAY=:1 is a live X server, and VTK ≥9.5 wheels
  support headless off-screen out of the box.
- Verified recipe (non-blank PNG, 16 KB > 10 KB threshold):
  ```python
  pl = pv.Plotter(off_screen=True, window_size=(1024, 768))
  pl.add_mesh(clipped, scalars="E", cmap="viridis", clim=(0.0, 1e6),
              show_edges=True, scalar_bar_args={"title": "E (Pa)"})
  pl.camera_position = "iso"
  pl.screenshot("/path/out.png")   # renders implicitly; no pl.show() needed off-screen
  pl.close()
  ```
  Run with `DISPLAY=:1` in the environment. `screenshot()` also accepts
  `window_size=` / `scale=` overrides at call time.
- Tip for "non-blank": a bare 2-tet render on white background can compress tiny; `show_edges=True`
  plus a scalar bar comfortably clears 10 KB at 1024x768.

## 5. Version-specific gotchas (0.48.4)

1. `pv.start_xvfb` removed (see §4) — the single most likely hallucination from older training data.
2. `clip(..., plane=PolyData)` alternative exists only since 0.47 — fine here, but don't assume on older docs.
3. `UnstructuredGrid(..., validate=...)` kwarg is 0.47+.
4. `extract_surface()` emits `PyVistaFutureWarning` about its default `algorithm` kwarg changing —
   pass `algorithm` explicitly (or accept the warning); harmless for rendering.
5. `Plotter.__init__` is `@_deprecate_positional_args`-wrapped — pass everything by keyword
   (`off_screen=True`, `window_size=[w,h]`), never positionally.
6. `grid.celltypes` returns `uint8`; comparisons against `pv.CellType.TETRA` (IntEnum, ==10) work fine.

## Smoke artifact paths

- Script: `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/pyvista_smoke_tets.py`
- Output: `/tmp/pyvista_smoke_tets.png` (16,373 bytes, ALL CHECKS PASSED, exit 0)
