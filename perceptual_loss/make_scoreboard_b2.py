"""make_scoreboard_b2 — aggregate the Wave B.2 scoring run into scoreboard.json/.md.

One job: read perceptual_loss/fragments_b2/*.json (one per scored gt atom,
written by run_scoring_b2.py) plus the visual-pass flags and camera-iteration
notes recorded below, and emit scoreboard.json + scoreboard.md.

No score is recomputed, edited, or dropped here (METRIC_SPEC_B2 invariant I5);
this module only aggregates. Source paper: Xiang et al., IEEE T-RO 2025,
DOI 10.1109/tro.2025.3577024.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import mean

PL_DIR = Path(__file__).resolve().parent

METRIC_RECORD = {
    "name": "perceptual loss (structural dissimilarity)",
    "definition": ("loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, "
                   "data_range=1) after content-trim, white-pad to square, "
                   "resize 128x128"),
    "library": {"scikit-image": "0.25.2", "resampling": "PIL LANCZOS (deterministic)"},
    "preprocessing": ("P = pad_to_square_1.0 . resize_uniform . "
                      "normalize_Tbg=0.97 . rgb2gray . trim_content_bbox; "
                      "identical pure function applied to both images "
                      "(METRIC_SPEC_B2.md, frozen iteration 3 of 3)"),
    "spec": "meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md",
    "implementation": "samples/perceptual_score.py",
    "range_note": "loss in [0, 2]; values > 1 mean negative SSIM (anticorrelated structure at blob scale)",
}

CALIBRATION = {
    "matched_floor": 0.576123,
    "mismatched_scale": 0.693398,
    "separation": 0.117275,
    "matched_grade_threshold": 0.63,
    "note": ("pilot pair (freeze iteration 3 of 3, pilot camera = manifest "
             "intent az -37.5, el 30, zoom 1.0): MATCHED = fig4 a_gt_3d crop "
             "vs fig4a_cube_cake impressionist render = 0.576123; MISMATCHED "
             "= same render vs fig6 a_gt_3d_scatter crop = 0.693398; "
             "separation +0.117275 (~20% of floor). it1 (S=256/win=7/"
             "T_bg=.94) was NOT separated (-0.011); it2 (S=128/win=11 "
             "gaussian) weakly separated (+0.047)."),
}

SWARM_DECISION = {
    "decision": "serial (swarm skipped)",
    "why": ("METRIC_SPEC_B2 pilot wall-clock: ~1.3 s per fixed-camera atom, "
            "~8 s per camera-iterated atom. This run measured: 9 "
            "camera-iterated atoms (5 sweep rounds, 34 renders total, ~19 s "
            "per 15-render round) + 43 fixed-preset atoms (score+compose "
            "~0.1 s each) = under 5 minutes of serial compute, far below the "
            "~40-minute fan-out threshold. The /swarm skill was therefore "
            "not invoked."),
}

# ---- camera-iteration log for the 9 impressionist atoms (by-eye + metric) ---
CAMERA_LOG = {
    "fig4_a_gt_3d": "5 rounds; metric path (-45,30) 0.5630 -> (-50,30) 0.5625 -> (-55,30) 0.5099; (-60,30) worse; eye accepts the -55 azimuth (right face prominence matches the crop). FINAL (-55,30,1.0).",
    "fig4_b_gt_3d": "5 rounds; numeric optimum (-37.5,50) 0.6242 REJECTED by eye (top face far more open than the crop's oblique view); lowest-loss eye-consistent camera taken. FINAL (-37.5,40,1.0) loss 0.6726.",
    "fig4_c_gt_3d": "5 rounds; numeric drift toward flat elevations ((-45,15) 0.5728) rejected by eye (crop shows a clearly open top face); eye-consistent FINAL (-45,25,1.0) loss 0.5902. Crop carries a blue colorbar sliver on its left edge (frozen manifest box; spec C6 case).",
    "fig4_d_gt_3d": "3 rounds; metric and eye agree. FINAL (-42,32,1.0) loss 0.6980.",
    "fig4_e_gt_3d": "4 rounds; camera saturated near (-35,25); residual loss is idiom, not viewpoint: the printed panel is a coarse-mesh wireframe ring with heavy black edges, our cylinder cloud is fine-mesh haze. FINAL (-35,25,1.0) loss 0.8769.",
    "fig4_f_gt_3d": "2 rounds; interior optimum first sweep; same coarse-wireframe idiom gap as e. FINAL (-45,30,1.0) loss 0.7324.",
    "fig4_g_gt_3d": "4 rounds; low-elevation dome view wins numerically and by eye. FINAL (-40,12,1.0) loss 0.6699.",
    "fig6_a_gt_3d_scatter": "5 rounds; metric nearly flat (0.628-0.672 across el 5-30) because axis-label glyphs and a colorbar sliver in the frozen crop box dominate; el 5 too flat by eye -> manifest-intent camera kept. FINAL (-37.5,30,1.0) loss 0.6721 (= pilot-convention camera).",
    "fig6_b_gt_3d_scatter": "2 rounds; interior optimum, eye agrees. FINAL (-45,30,1.0) loss 0.6904.",
}

# ---- visual-pass flags (every composed atom Read once; no score deleted) ----
VISUAL_FLAGS = {
    "fig8_gt_m1_z0cm": "SEVERE box misregistration in the frozen manifest crop: the crop is dominated by the printed column-header text ('Groun[d]'), not a slice panel. Entry pairing (model1_shallow Ground-Truth column) is correct; the box is offset upward. Score kept, flagged.",
    "fig8_gt_m1_z0.1cm": "SEVERE box misregistration: crop shows header text ('Truth') plus a thin panel sliver. Score kept, flagged.",
    "fig8_gt_m1_z0.2cm": "Crop straddles two adjacent slice panels (gutter mid-crop). Box offset, flagged.",
    "fig8_gt_m1_z0.3cm": "Crop straddles two adjacent slice panels. Flagged.",
    "fig8_gt_m1_z0.4cm": "Crop straddles two adjacent slice panels. Flagged.",
    "fig8_gt_m1_z0.5cm": "Crop straddles panels (gutter near top). Flagged (mild).",
    "fig8_gt_m1_z0.6cm": "Crop straddles two plain panels (gutter mid-crop). Flagged (mild).",
    "fig8_gt_m1_z0.7cm": "Crop straddles two plain panels. Flagged (mild).",
    "fig8_gt_m1_z0.8cm": "Crop straddles two plain panels. Flagged (mild).",
    "fig8_gt_m1_z0.9cm": "Crop straddles panels (gutter near top). Flagged (mild).",
    "fig8_gt_m2_z0cm": "Gutter straddle; plain-matrix slices above the deep inclusion (consistent with the manifest's own note). Flagged (mild).",
    "fig8_gt_m2_z0.1cm": "Gutter straddle; plain matrix. Flagged (mild).",
    "fig8_gt_m2_z0.2cm": "Gutter straddle; plain matrix. Flagged (mild).",
    "fig4_c_gt_3d": "Blue colorbar sliver on the crop's left edge (frozen manifest box; METRIC_SPEC_B2 soft constraint C6). Flagged (mild).",
    "fig6_a_gt_3d_scatter": "Crop includes axis-label glyphs ('x','y') and a colorbar sliver at the right edge. Flagged (mild).",
    "fig6_b_gt_3d_scatter": "Crop includes axis-label glyphs. Flagged (mild).",
}

DRIVE_TO_ZERO = """\
Engineering reading (driven-toward-zero):

1. CLOSEST TO THE CALIBRATION FLOOR (matched-grade, loss < ~0.63):
   fig4_a_gt_3d (0.5099, BELOW the 0.5761 pilot floor — the 5-round camera
   refinement bought ~0.066 over the pilot camera) and fig4_c_gt_3d (0.5902).
   Both are translucent-scatter cube atoms where our impressionist idiom is
   structurally the same picture as the printed panel.

2. THE 3-D SCATTER FAMILY clusters at 0.51-0.73 (9 atoms), i.e. at or near
   the matched/mismatched calibration band. Residual levers, in order:
   (a) palette/alpha differences (their pink soft cloud vs our viridis cloud
       — discarded hue helps but luminance profiles still differ);
   (b) the printed panels' coarse surface wireframe (fig4_e 0.877, fig4_f
       0.732: their cylinder/hyperboloid meshes are drawn with heavy black
       edges that read as texture at the 128-px blob scale — a mesh-density
       display artifact, not a camera or geometry error);
   (c) frozen-box ink (axis glyphs, colorbar slivers) in fig6/fig4c crops.

3. THE SLICE FAMILY LAGS BY CONSTRUCTION (43 atoms, 0.64-1.10; 8 atoms
   exceed 1.0 = anticorrelated structure). Dominant cause: the Normal-mode
   knife.py preset is an OBLIQUE iso-camera render of the clipped 3-D body
   with an in-frame scalar bar and title text, while the printed gt slice
   panels are FLAT in-plane 2-D modulus maps. The comparison is honest but
   idiom-mismatched end to end. The single biggest lever toward zero is a
   flat in-plane slice renderer (new lean module; knife.py itself stays
   untouched per the shipped-file guardrail) that (i) renders the slice
   normal-on, (ii) drops the scalar bar and title from the scored frame,
   and (iii) clips at the per-atom depth named in the manifest plane field
   instead of the fixed inclusion-center preset plane (fig7/fig8 depth
   stacks compare 10-14 different depths against one fixed preset image).

4. FROZEN-BOX MISREGISTRATION (fig8 model1 column, flagged above) puts a
   floor under those atoms that no renderer can pass: two crops score
   header TEXT against a phantom render (1.048, 0.912). These scores are
   kept and flagged rather than deleted; fixing them requires a manifest
   box revision, which is out of scope for this run (classifications and
   boxes frozen).
"""


def main():
    frags = sorted(PL_DIR.glob("fragments_b2/*.json"))
    atoms = [json.loads(p.read_text()) for p in frags]
    assert len(atoms) == 52, f"expected 52 fragments, found {len(atoms)}"
    order = {f"fig{a['fig']}_{a['subplot']}": i for i, a in enumerate(atoms)}

    for a in atoms:
        a["atom_key"] = f"fig{a['fig']}_{a['subplot']}"
        a["visual_flag"] = VISUAL_FLAGS.get(a["atom_key"])
        a["camera_iteration"] = CAMERA_LOG.get(a["atom_key"])

    by_entry = {}
    for a in atoms:
        by_entry.setdefault(a["entry"], []).append(a)
    entry_stats = {
        e: {
            "n_atoms": len(rows),
            "loss_min": round(min(r["loss"] for r in rows), 6),
            "loss_mean": round(mean(r["loss"] for r in rows), 6),
            "loss_max": round(max(r["loss"] for r in rows), 6),
        }
        for e, rows in sorted(by_entry.items())
    }

    losses = [a["loss"] for a in atoms]
    best = min(atoms, key=lambda a: a["loss"])
    worst = max(atoms, key=lambda a: a["loss"])

    board = {
        "stage": "Wave B.2 - full perceptual-loss scoring run (52 mapped gt atoms)",
        "generated_utc": "2026-06-10",
        "source_paper": "Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024",
        "metric": METRIC_RECORD,
        "calibration": CALIBRATION,
        "swarm_decision": SWARM_DECISION,
        "totals": {
            "gt_atoms_total": 67,
            "gt_atoms_scored": len(atoms),
            "gt_atoms_mapping_null": 15,
            "loss_min": round(min(losses), 6),
            "loss_max": round(max(losses), 6),
            "loss_mean": round(mean(losses), 6),
            "best_atom": {"atom": best["atom_key"], "entry": best["entry"], "loss": best["loss"]},
            "worst_atom": {"atom": worst["atom_key"], "entry": worst["entry"], "loss": worst["loss"]},
            "atoms_at_matched_grade": sorted(
                a["atom_key"] for a in atoms
                if a["loss"] < CALIBRATION["matched_grade_threshold"]),
        },
        "per_entry": entry_stats,
        "atoms": sorted(atoms, key=lambda a: order[a["atom_key"]]),
        "driven_toward_zero": DRIVE_TO_ZERO,
        "visual_pass": {
            "protocol": "every composed atom_*.png Read once; flags below; no score deleted or recomputed",
            "wrong_entry_pairings": [],
            "flags": VISUAL_FLAGS,
        },
    }
    (PL_DIR / "scoreboard.json").write_text(json.dumps(board, indent=1) + "\n")

    # ---------------- markdown ----------------
    md = []
    md.append("# Wave B.2 perceptual-loss scoreboard — 52 mapped gt atoms\n")
    md.append("Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.")
    md.append("Rubric: FROZEN (`meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md`, "
              "freeze iteration 3 of 3; scorer `samples/perceptual_score.py`).\n")
    md.append("## Metric record\n")
    md.append(f"> {METRIC_RECORD['definition']}\n")
    md.append(f"- library: scikit-image {METRIC_RECORD['library']['scikit-image']}; "
              f"{METRIC_RECORD['library']['resampling']}")
    md.append(f"- preprocessing: {METRIC_RECORD['preprocessing']}")
    md.append(f"- {METRIC_RECORD['range_note']}\n")
    md.append("## Calibration row (pilot, computed on disk)\n")
    md.append("| quantity | value | meaning |")
    md.append("|---|---|---|")
    md.append("| achievable floor (matched) | 0.5761 | fig4a_cube_cake render @ manifest-intent camera vs its own gt crop |")
    md.append("| separation scale (mismatched) | 0.6934 | same render vs fig6 a_gt_3d_scatter crop |")
    md.append("| separation | +0.1173 (~20% of floor) | losses below ~0.63 indicate matched-grade agreement |\n")
    md.append("## Parallelism decision\n")
    md.append(f"**{SWARM_DECISION['decision']}** — {SWARM_DECISION['why']}\n")
    md.append("## Per-entry summary\n")
    md.append("| library entry | atoms | min | mean | max |")
    md.append("|---|---|---|---|---|")
    for e, s in entry_stats.items():
        md.append(f"| {e} | {s['n_atoms']} | {s['loss_min']:.4f} | "
                  f"{s['loss_mean']:.4f} | {s['loss_max']:.4f} |")
    md.append("")
    md.append("## Per-atom losses (grouped per library entry)\n")
    for e, rows in sorted(by_entry.items()):
        md.append(f"### {e}\n")
        md.append("| atom | mode | camera | loss | flag |")
        md.append("|---|---|---|---|---|")
        for a in sorted(rows, key=lambda r: order[r["atom_key"]]):
            cf = a["camera_final"]
            cam = (f"az {cf['azimuth_deg']:g}, el {cf['elevation_deg']:g}, zoom {cf['zoom']:g}"
                   if cf["mode"] == "impressionist"
                   else f"knife preset `{cf['preset']}` (iso, fixed)")
            flag = "FLAGGED" if a["visual_flag"] else ""
            md.append(f"| `{a['atom_key']}` | {cf['mode']} | {cam} | "
                      f"**{a['loss']:.4f}** | {flag} |")
        md.append("")
    md.append("## Camera iteration (impressionist atoms, by eye + frozen metric, <= 5 rounds)\n")
    for k, v in CAMERA_LOG.items():
        md.append(f"- `{k}`: {v}")
    md.append("")
    md.append("## Visual pass\n")
    md.append("Every composed atom was Read once. **No wrong-entry pairings found**; "
              "all flags below are frozen-manifest crop-box artifacts, kept and "
              "scored honestly (no score deleted).\n")
    for k, v in VISUAL_FLAGS.items():
        md.append(f"- `{k}`: {v}")
    md.append("")
    md.append("## Driven-toward-zero reading\n")
    md.append(DRIVE_TO_ZERO)
    t = board["totals"]
    md.append(f"\n**Totals:** {t['gt_atoms_scored']}/67 gt atoms scored (15 unmapped, "
              f"honest nulls in the manifest); loss range {t['loss_min']:.4f} - "
              f"{t['loss_max']:.4f}, mean {t['loss_mean']:.4f}; best "
              f"`{t['best_atom']['atom']}` ({t['best_atom']['loss']:.4f}), worst "
              f"`{t['worst_atom']['atom']}` ({t['worst_atom']['loss']:.4f}).\n")
    (PL_DIR / "scoreboard.md").write_text("\n".join(md))
    print(f"[SCOREBOARD] {len(atoms)} atoms -> scoreboard.json + scoreboard.md")
    print(f"  loss range {t['loss_min']:.6f} .. {t['loss_max']:.6f}  mean {t['loss_mean']:.6f}")
    print(f"  best {t['best_atom']}  worst {t['worst_atom']}")
    print(f"  matched-grade atoms: {t['atoms_at_matched_grade']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
