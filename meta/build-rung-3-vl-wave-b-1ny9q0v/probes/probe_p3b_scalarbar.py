"""P3b — PYVISTA 0.48.4 SCALAR-BAR PLACEMENT probe (Wave B.1; NO shipped file touched).

Off-screen render of an EXISTING knife npz (load path read from
samples/knife.py: samples/cache/<entry>_mesh.npz) reproducing the shipped
preset framing exactly (clip through inclusion center, iso camera, wireframe
context, title text, 1024x768), then testing scalar_bar_args placement kwargs
(position_x / position_y / width / height / vertical) to find a set that puts
the bar FULLY CLEAR of the mesh.

Overlap check (objective, pixel-level):
  A = render WITHOUT scalar bar  ->  mesh footprint = non-background pixels
  B = render WITH a candidate bar -> bar pixels = pixels where B != A
  bar is clear  <=>  |bar_pixels AND mesh_footprint| == 0

Run:  .venv/bin/python probes/probe_p3b_scalarbar.py [entry]   (default model1_shallow)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("DISPLAY", ":1")

import numpy as np

PROBE_DIR = Path(__file__).resolve().parent
PROJECT = PROBE_DIR.parents[2]
SAMPLES_DIR = PROJECT / "samples"
sys.path.insert(0, str(SAMPLES_DIR))

import pyvista as pv  # noqa: E402

# knife.py is import-only here (read, never edited): reuse its npz load path,
# grid construction (A-I1/I2/I3 asserts included) and clip-center derivation
# so the probe framing is EXACTLY the shipped preset framing.
import knife  # noqa: E402

# candidate scalar_bar_args placement sets (normalized viewport coords)
CANDIDATES = {
    "default_horizontal": {},  # shipped behavior baseline (title only)
    "vertical_right_edge": {"vertical": True, "position_x": 0.88, "position_y": 0.25,
                            "width": 0.06, "height": 0.50},
    "vertical_far_right_slim": {"vertical": True, "position_x": 0.92, "position_y": 0.30,
                                "width": 0.05, "height": 0.45},
    "horizontal_bottom_left": {"vertical": False, "position_x": 0.02, "position_y": 0.02,
                               "width": 0.35, "height": 0.08},
}
DIFF_THRESH = 8        # per-channel uint8 diff threshold (antialias noise guard)
BG_THRESH = 8          # distance from background color to count as "mesh"


def render(entry, preset, grid, surface, center, clim, sbar_args, out_path):
    clipped = grid.clip(normal=knife.PRESETS[preset], origin=tuple(center))
    pl = pv.Plotter(off_screen=True, window_size=knife.WINDOW_SIZE)
    kwargs = dict(scalars="E", cmap=knife.CMAP, clim=clim, show_edges=True)
    if sbar_args is None:
        kwargs["show_scalar_bar"] = False
    else:
        kwargs["scalar_bar_args"] = {"title": "E (Pa)", **sbar_args}
    pl.add_mesh(clipped, **kwargs)
    pl.add_mesh(surface, style="wireframe", color="grey", opacity=0.3)
    pl.add_text(f"{entry} — {preset}", font_size=12)
    pl.camera_position = "iso"
    img = pl.screenshot(str(out_path), return_img=True)
    pl.close()
    return np.asarray(img, dtype=np.int16)


def main():
    entry = sys.argv[1] if len(sys.argv) > 1 else "model1_shallow"
    verts, tets, emap = knife.load_npz(entry)
    grid, centroids = knife.build_grid(verts, tets, emap)
    center = knife.inclusion_center(emap, centroids)
    clim = (float(emap.min()), float(emap.max()))
    surface = grid.extract_surface()

    results = {}
    any_clear_per_candidate = {name: True for name in CANDIDATES}
    for preset in knife.PRESETS:
        base = render(entry, preset, grid, surface, center, clim, None,
                      PROBE_DIR / f"p3b_{entry}_{preset}_nobar.png")
        bg = base[2, 2]  # corner pixel = background color
        mesh_mask = (np.abs(base - bg).max(axis=2) > BG_THRESH)
        print(f"[P3b] {preset}: baseline mesh+text footprint {int(mesh_mask.sum())} px")
        for name, sbar in CANDIDATES.items():
            out = PROBE_DIR / f"p3b_{entry}_{preset}_{name}.png"
            try:
                img = render(entry, preset, grid, surface, center, clim, sbar, out)
            except Exception as e:  # kwarg rejection => escalation trigger
                results[f"{preset}/{name}"] = {"kwargs": sbar,
                                               "error": f"{type(e).__name__}: {e}"}
                any_clear_per_candidate[name] = False
                print(f"[P3b] {preset}/{name}: REJECTED — {type(e).__name__}: {e}")
                continue
            bar_mask = (np.abs(img - base).max(axis=2) > DIFF_THRESH)
            overlap = int((bar_mask & mesh_mask).sum())
            ys, xs = np.nonzero(bar_mask)
            bbox = ([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
                    if xs.size else None)
            clear = overlap == 0
            any_clear_per_candidate[name] &= clear
            results[f"{preset}/{name}"] = {"kwargs": sbar, "bar_px": int(bar_mask.sum()),
                                           "overlap_px": overlap, "bar_bbox_xyxy": bbox,
                                           "clear_of_mesh": clear}
            print(f"[P3b] {preset}/{name}: bar_px={bar_mask.sum()}, overlap_px={overlap}, "
                  f"bbox={bbox}, clear={clear}")

    print("[P3b-RESULT] " + json.dumps({"entry": entry, "window": knife.WINDOW_SIZE,
                                        "clear_on_all_presets": any_clear_per_candidate,
                                        "per_render": results}))
    return 0 if any(any_clear_per_candidate.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
