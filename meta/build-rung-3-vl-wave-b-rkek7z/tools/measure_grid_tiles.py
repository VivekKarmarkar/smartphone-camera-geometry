"""measure_grid_tiles — throwaway B.3 audit tool (Phase 1).

Measures the exact pixel extents of the ground-truth thumbnail tiles in the
depth-stack grid columns of the fig7 and fig8 crops by luminance gutter
detection, so the revised manifest box_px values are measured, not eyeballed.

For each configured column band, scans rows: a row belongs to a tile when its
mean luminance over the in-tile x band falls below THRESH (blue tile body),
and to a gutter/header otherwise. Prints contiguous tile runs with heights,
plus an x-extent scan inside the first detected tile. Read-only.

Run: .venv/bin/python meta/build-rung-3-vl-wave-b-rkek7z/tools/measure_grid_tiles.py
Source figures: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/home/vivekkarmarkar/Python Files/smartphone-camera-geometry")
FIG_DIR = ROOT / "extracted_figures"

THRESH = 215          # below = tile body (blue), above = white gutter/paper
MIN_TILE_H = 8        # ignore runs thinner than this (axis lines, specks)

SCANS = [
    # (label, file, x_in0, x_in1, y0, y1) — x band strictly inside the tiles
    ("fig7  gt column (Model 2, depths 0.4-0.9)",
     "tactile_elastography_fig7.png", 214, 240, 20, 280),
    ("fig8  gt column, Model-1 block + Model-2 block",
     "tactile_elastography_fig8.png", 90, 116, 300, 964),
]

XSCANS = [
    # (label, file, y_in0, y_in1, x0, x1) — y band strictly inside one tile
    ("fig7  tile x-extent (row band inside first tile)",
     "tactile_elastography_fig7.png", None, None, 180, 280),
    ("fig8  tile x-extent (row band inside first tile)",
     "tactile_elastography_fig8.png", None, None, 60, 145),
]


def runs_below(lum, thresh, min_len):
    mask = lum < thresh
    runs, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        elif not m and start is not None:
            if i - start >= min_len:
                runs.append((start, i))
            start = None
    if start is not None and len(mask) - start >= min_len:
        runs.append((start, len(mask)))
    return runs


def main():
    first_tile = {}
    for label, fname, xi0, xi1, y0, y1 in SCANS:
        img = np.asarray(Image.open(FIG_DIR / fname).convert("L"), float)
        lum = img[y0:y1, xi0:xi1].mean(axis=1)
        runs = runs_below(lum, THRESH, MIN_TILE_H)
        print(f"\n{label}  [x band {xi0}:{xi1}, y scan {y0}:{y1}]")
        for k, (a, b) in enumerate(runs):
            ya, yb = y0 + a, y0 + b
            print(f"  tile {k:2d}: y {ya:4d}..{yb:4d}  h={yb - ya}")
        if runs:
            first_tile[fname] = (y0 + runs[0][0], y0 + runs[0][1])

    for label, fname, _, _, x0, x1 in XSCANS:
        ya, yb = first_tile[fname]
        mid0, mid1 = ya + (yb - ya) // 3, yb - (yb - ya) // 3
        img = np.asarray(Image.open(FIG_DIR / fname).convert("L"), float)
        lum = img[mid0:mid1, x0:x1].mean(axis=0)
        runs = runs_below(lum, THRESH, MIN_TILE_H)
        print(f"\n{label}  [y band {mid0}:{mid1}, x scan {x0}:{x1}]")
        for k, (a, b) in enumerate(runs):
            print(f"  span {k}: x {x0 + a:4d}..{x0 + b:4d}  w={b - a}")


if __name__ == "__main__":
    main()
