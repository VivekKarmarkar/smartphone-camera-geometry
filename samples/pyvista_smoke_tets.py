"""PyVista 0.48.4 smoke test: tet UnstructuredGrid + cell_data ordering + clip + headless PNG.

One job: empirically validate the five hallucination-prone facts before the
knife/visualization module is written. Run with the project venv python.
Exit code 0 + 'ALL CHECKS PASSED' means every load-bearing fact holds.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pyvista as pv

OUT_PNG = "/tmp/pyvista_smoke_tets.png"


def build_two_tets() -> tuple[pv.UnstructuredGrid, np.ndarray, np.ndarray]:
    """Two tets sharing face (0,1,2). Returns (grid, cells, points)."""
    points = np.array(
        [
            [0.0, 0.0, 0.0],  # 0
            [1.0, 0.0, 0.0],  # 1
            [0.0, 1.0, 0.0],  # 2
            [0.0, 0.0, 1.0],  # 3 apex of tet 0 (z > 0)
            [0.0, 0.0, -1.0],  # 4 apex of tet 1 (z < 0)
        ],
        dtype=np.float64,
    )
    # VTK layout: [npts, i0, i1, i2, i3, npts, ...] -> leading 4 per tet
    cells = np.array([4, 0, 1, 2, 3, 4, 0, 1, 2, 4], dtype=np.int64)
    celltypes = np.full(2, pv.CellType.TETRA, dtype=np.uint8)  # VTK_TETRA == 10
    grid = pv.UnstructuredGrid(cells, celltypes, points)
    return grid, cells, points


def main() -> int:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
        if not ok:
            failures.append(name)

    grid, cells, points = build_two_tets()

    # --- Q1: construction round-trip ---
    check("n_cells == 2", grid.n_cells == 2)
    check("n_points == 5", grid.n_points == 5)
    check("cells round-trip verbatim", np.array_equal(grid.cells, cells))
    check("celltypes all TETRA(10)", np.array_equal(grid.celltypes, np.full(2, 10)))

    # --- Q2: cell i == input tet i, in supplied order ---
    conn_in = [cells[1:5].tolist(), cells[6:10].tolist()]
    for i in range(2):
        got = list(grid.get_cell(i).point_ids)
        check(f"get_cell({i}).point_ids == input tet {i}", got == conn_in[i], f"{got}")
    E = np.array([1.0e6, 5.0e4])
    grid.cell_data["E"] = E
    check("cell_data['E'] round-trip", np.array_equal(np.asarray(grid.cell_data["E"]), E))
    # centroid of cell i must match hand-computed centroid of input tet i
    cents = grid.cell_centers().points
    for i in range(2):
        expect = points[conn_in[i]].mean(axis=0)
        check(
            f"cell {i} centroid matches input tet {i}",
            np.allclose(cents[i], expect),
            f"{cents[i]} vs {expect}",
        )

    # --- Q3: scripted plane clip keeps scalars ---
    clipped = grid.clip(normal=(0.0, 0.0, 1.0), origin=(0.25, 0.25, 0.0))
    check("clip returns cells", clipped.n_cells > 0, f"n_cells={clipped.n_cells}")
    check("clipped keeps cell_data 'E'", "E" in clipped.cell_data.keys())
    crink = grid.clip(normal=(0.0, 0.0, 1.0), origin=(0.25, 0.25, 0.0), crinkle=True)
    check(
        "crinkle clip adds 'cell_ids' (orig cell IDs)",
        "cell_ids" in crink.cell_data.keys(),
        f"ids={np.asarray(crink.cell_data.get('cell_ids', []))}",
    )

    # --- Q4: headless screenshot, off_screen=True, no start_xvfb ---
    check("start_xvfb absent in 0.48.x", not hasattr(pv, "start_xvfb"))
    pl = pv.Plotter(off_screen=True, window_size=(1024, 768))
    pl.add_mesh(
        clipped,
        scalars="E",
        cmap="viridis",
        clim=(0.0, 1.0e6),
        show_edges=True,
        scalar_bar_args={"title": "E (Pa)"},
    )
    pl.add_mesh(grid.extract_surface(), style="wireframe", color="grey", opacity=0.5)
    pl.camera_position = "iso"
    pl.screenshot(OUT_PNG)
    pl.close()
    size = os.path.getsize(OUT_PNG) if os.path.exists(OUT_PNG) else 0
    check("PNG exists and >10 KB", size > 10_240, f"{size} bytes -> {OUT_PNG}")

    if failures:
        print(f"FAILED: {failures}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
