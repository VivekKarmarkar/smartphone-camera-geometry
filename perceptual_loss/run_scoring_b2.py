"""run_scoring_b2 — Wave B.2 full perceptual-loss scoring run (52 mapped gt atoms).

One job: for every gt atom in perceptual_loss/manifest.json with a
library-entry mapping, score render-vs-crop with the FROZEN metric
(samples/perceptual_score.py — transcription of METRIC_SPEC_B2.md) and
compose the per-atom image (LEFT ours | RIGHT paper crop | frozen header).

Render sources (Normal/Impressionist dichotomy per the manifest camera_intent):
  - 3D translucent-scatter atoms -> samples/impressionist.py renders at the
    by-eye + metric refined cameras pinned in CAMERA_FINAL below
    (camera-iteration log: perceptual_loss/renders_b2/ + scoreboard.md).
  - faceted planar-slice atoms   -> existing knife.py preset PNGs in
    samples/screenshots/ (Normal mode, UNTOUCHED): z->axial, y->coronal,
    x->sagittal, top-down depth stacks -> axial; crossing-slice-plane panels
    -> axial (closest Normal-mode output; recorded honestly).

Writes ONLY: perceptual_loss/atom_*.png, perceptual_loss/fragments_b2/*.json,
and the camera_final field of mapped gt atoms in perceptual_loss/manifest.json
(the manifest's own camera_note reserves exactly this write; classifications
untouched). Source paper: Xiang et al., IEEE T-RO 2025, DOI
10.1109/tro.2025.3577024.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PL_DIR = Path(__file__).resolve().parent
ROOT = PL_DIR.parent
sys.path.insert(0, str(ROOT / "samples"))

from perceptual_score import METRIC_LINE, compose_atom, score  # noqa: E402

# ---- FINAL cameras for the 9 impressionist atoms (by-eye + metric, <=5 rounds)
# (fig, subplot_id) -> (entry, (az, el, zoom), render filename in renders_b2/)
CAMERA_FINAL = {
    (4, "a_gt_3d"): ("fig4a_cube_cake", (-55.0, 30.0, 1.0),
                     "fig4a_cube_cake_azm55_el30_z1.png"),
    (4, "b_gt_3d"): ("fig4b_cube_torus", (-37.5, 40.0, 1.0),
                     "fig4b_cube_torus_azm37p5_el40_z1.png"),
    (4, "c_gt_3d"): ("fig4c_cube_cone_hard", (-45.0, 25.0, 1.0),
                     "fig4c_cube_cone_hard_azm45_el25_z1.png"),
    (4, "d_gt_3d"): ("fig4d_cube_cone_soft", (-42.0, 32.0, 1.0),
                     "fig4d_cube_cone_soft_azm42_el32_z1.png"),
    (4, "e_gt_3d"): ("fig4e_cylinder_hole_inclusion", (-35.0, 25.0, 1.0),
                     "fig4e_cylinder_hole_inclusion_azm35_el25_z1.png"),
    (4, "f_gt_3d"): ("fig4f_hyperboloid_inclusion", (-45.0, 30.0, 1.0),
                     "fig4f_hyperboloid_inclusion_azm45_el30_z1.png"),
    (4, "g_gt_3d"): ("fig4g_hemisphere_blobs", (-40.0, 12.0, 1.0),
                     "fig4g_hemisphere_blobs_azm40_el12_z1.png"),
    (6, "a_gt_3d_scatter"): ("model1_shallow", (-37.5, 30.0, 1.0),
                             "model1_shallow_azm37p5_el30_z1.png"),
    (6, "b_gt_3d_scatter"): ("model2_deep", (-45.0, 30.0, 1.0),
                             "model2_deep_azm45_el30_z1.png"),
}

# planar-slice plane axis -> knife preset (knife.py PRESETS, UNTOUCHED)
AXIS_PRESET = {"z": "axial", "y": "coronal", "x": "sagittal"}


def preset_for(subplot):
    """Map a slice-view camera_intent to the knife preset name."""
    view = subplot["camera_intent"]["view"]
    if view == "3d_with_crossing_slice_planes":
        # no crossing-planes preset exists in the Normal mode; axial is the
        # closest preset output (z-plane content dominates) — recorded honestly
        return "axial"
    plane = subplot["camera_intent"]["plane"].strip()
    return AXIS_PRESET[plane[0]]


def main():
    manifest_path = PL_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    frag_dir = PL_DIR / "fragments_b2"
    frag_dir.mkdir(exist_ok=True)

    rows = []
    for fig in manifest["figures"]:
        for sp in fig["subplots"]:
            if sp.get("class") != "gt" or not sp["mapping"].get("entry"):
                continue
            fig_n, sid, entry = fig["figure"], sp["id"], sp["mapping"]["entry"]
            crop = PL_DIR / "crops_b2" / f"fig{fig_n}_{sid}_crop.png"
            key = (fig_n, sid)
            if key in CAMERA_FINAL:
                ent, (az, el, zoom), fname = CAMERA_FINAL[key]
                assert ent == entry, f"entry mismatch at {key}"
                render = PL_DIR / "renders_b2" / fname
                camera_final = {
                    "mode": "impressionist",
                    "azimuth_deg": az, "elevation_deg": el, "zoom": zoom,
                    "render_png": str(render.relative_to(ROOT)),
                }
            else:
                preset = preset_for(sp)
                render = ROOT / "samples" / "screenshots" / f"{entry}_{preset}.png"
                camera_final = {
                    "mode": "normal_knife_preset",
                    "preset": preset, "camera": "pyvista iso (preset, fixed)",
                    "render_png": str(render.relative_to(ROOT)),
                }
            assert render.exists(), f"missing render {render}"
            assert crop.exists(), f"missing crop {crop}"

            loss = score(str(render), str(crop))
            atom_name = f"atom_fig{fig_n}_{sid}_{entry}.png"
            compose_atom(str(render), str(crop), loss, METRIC_LINE,
                         PL_DIR / atom_name,
                         atom_id=f"fig{fig_n}_{sid} | {entry}")
            sp["camera_final"] = camera_final

            frag = {
                "fig": fig_n, "subplot": sid, "entry": entry,
                "render_png": str(render.relative_to(ROOT)),
                "crop_png": str(crop.relative_to(ROOT)),
                "camera_final": camera_final,
                "loss": round(loss, 6),
                "metric": METRIC_LINE,
                "atom_png": f"perceptual_loss/{atom_name}",
            }
            (frag_dir / f"fig{fig_n}_{sid}.json").write_text(
                json.dumps(frag, indent=1) + "\n")
            rows.append(frag)
            print(f"[SCORE] fig{fig_n}_{sid:<22} {entry:<30} "
                  f"{camera_final['mode']:<20} loss={loss:.6f}")

    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"[DONE] {len(rows)} atoms scored; manifest camera_final written back")
    return 0


if __name__ == "__main__":
    sys.exit(main())
