"""revise_manifest_boxes — Wave B.3 Phase-1 gt crop-box repair (one-shot).

Applies the measured box_px corrections from the Phase-1 overlay + luminance
gutter audit to perceptual_loss/manifest.json IN PLACE, and appends a
revision_log block to the manifest provenance. Classifications, subplot ids,
glosses, mappings and camera records are NOT touched — box_px values only,
per the wave contract. Every change asserts the expected original value
first, so a re-run or a drifted manifest fails loudly instead of silently
mis-editing. Writes json.dumps(indent=1) + newline, which round-trips the
file byte-identically outside the edited lines.

Run: .venv/bin/python meta/build-rung-3-vl-wave-b-rkek7z/tools/revise_manifest_boxes.py
Source figures: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/home/vivekkarmarkar/Python Files/smartphone-camera-geometry")
MANIFEST = ROOT / "perceptual_loss" / "manifest.json"

# (figure, subplot_id, expected_old_box, revised_box, reason)
REVISIONS = [
    # ---- fig7: printed thumbnails are SQUARE ~34x34 px tiles; the B.2 boxes
    # used the correct x-extent [210,244] but compressed the six rows into
    # y 40..140 (pitch 16.7 px = half tiles). Luminance gutter scan of the
    # column band x[214:240] measures six 33-34 px tiles spanning y 40..245
    # with the depth ticks centered on the tiles.
    (7, "gt_m2_z0.4cm", [210, 40, 244, 57], [210, 40, 244, 73],
     "fig7 gt column tile 1 measured y[40,73]; old box covered only the upper half of the tile (2:1 box on a 1:1 printed thumbnail)"),
    (7, "gt_m2_z0.5cm", [210, 57, 244, 73], [210, 74, 244, 108],
     "fig7 gt column tile 2 measured y[74,108]; old box straddled the lower half of the 0.4 cm tile"),
    (7, "gt_m2_z0.6cm", [210, 73, 244, 90], [210, 108, 244, 142],
     "fig7 gt column tile 3 measured y[108,142]; old box straddled the 0.4/0.5 cm tile boundary"),
    (7, "gt_m2_z0.7cm", [210, 90, 244, 107], [210, 143, 244, 176],
     "fig7 gt column tile 4 measured y[143,176]; old box sat inside the 0.5 cm tile"),
    (7, "gt_m2_z0.8cm", [210, 107, 244, 123], [210, 176, 244, 211],
     "fig7 gt column tile 5 measured y[176,211]; old box straddled the 0.5/0.6 cm tile boundary"),
    (7, "gt_m2_z0.9cm", [210, 123, 244, 140], [210, 211, 244, 245],
     "fig7 gt column tile 6 measured y[211,245]; old box sat inside the 0.6 cm tile"),
    # ---- fig8 Model-1 block: the B.2 boxes stretched ten rows over
    # y 335..758 (pitch 42.3 px) anchored at the 'Ground Truth' column
    # header text; the printed tiles are ~34x34 px spanning y 416..759
    # (gutter-scan measured). The two worst boxes (z0, z0.1) contained the
    # column-header text instead of any thumbnail.
    (8, "gt_m1_z0cm", [86, 335, 120, 377], [86, 416, 120, 450],
     "fig8 M1 tile 1 measured y[416,450]; old box covered the 'Ground Truth' column-header text (no thumbnail content at all)"),
    (8, "gt_m1_z0.1cm", [86, 377, 120, 420], [86, 450, 120, 484],
     "fig8 M1 tile 2 measured y[450,484]; old box covered header text, white space and a 4 px sliver of the depth-0 tile"),
    (8, "gt_m1_z0.2cm", [86, 420, 120, 462], [86, 485, 120, 519],
     "fig8 M1 tile 3 measured y[485,519]; old box covered the depth-0 tile body (one-row shift)"),
    (8, "gt_m1_z0.3cm", [86, 462, 120, 504], [86, 519, 120, 553],
     "fig8 M1 tile 4 measured y[519,553]; old box straddled the depth-0/0.1 tile boundary"),
    (8, "gt_m1_z0.4cm", [86, 504, 120, 547], [86, 553, 120, 587],
     "fig8 M1 tile 5 measured y[553,587]; old box straddled the depth-0.2/0.3 tile boundary"),
    (8, "gt_m1_z0.5cm", [86, 547, 120, 589], [86, 588, 120, 621],
     "fig8 M1 tile 6 measured y[588,621]; old box covered the depth-0.4 tile (one-row shift)"),
    (8, "gt_m1_z0.6cm", [86, 589, 120, 631], [86, 621, 120, 656],
     "fig8 M1 tile 7 measured y[621,656]; old box straddled the depth-0.4/0.5 tile boundary"),
    (8, "gt_m1_z0.7cm", [86, 631, 120, 674], [86, 656, 120, 690],
     "fig8 M1 tile 8 measured y[656,690]; old box straddled the depth-0.5/0.6 tile boundary"),
    (8, "gt_m1_z0.8cm", [86, 674, 120, 716], [86, 691, 120, 724],
     "fig8 M1 tile 9 measured y[691,724]; old box straddled the depth-0.6/0.7 tile boundary"),
    (8, "gt_m1_z0.9cm", [86, 716, 120, 758], [86, 724, 120, 759],
     "fig8 M1 tile 10 measured y[724,759]; old box straddled the depth-0.7/0.8 tile boundary"),
    # ---- fig8 Model-2 block: measured tiles span y 776..912 (pitch 34 px);
    # the B.2 boxes used y 782..954 (pitch 43 px), drifting one full row by
    # the block bottom (z0.3 box held mostly gutter + white page).
    (8, "gt_m2_z0cm", [86, 782, 120, 825], [86, 776, 120, 809],
     "fig8 M2 tile 1 measured y[776,809]; old box straddled the depth-0/0.1 tile boundary"),
    (8, "gt_m2_z0.1cm", [86, 825, 120, 868], [86, 809, 120, 844],
     "fig8 M2 tile 2 measured y[809,844]; old box straddled the depth-0.1/0.2 tile boundary"),
    (8, "gt_m2_z0.2cm", [86, 868, 120, 911], [86, 844, 120, 878],
     "fig8 M2 tile 3 measured y[844,878]; old box covered the depth-0.2/0.3 boundary region"),
    (8, "gt_m2_z0.3cm", [86, 911, 120, 954], [86, 878, 120, 912],
     "fig8 M2 tile 4 measured y[878,912]; old box held only a 1 px tile sliver, the gutter, a clipped sliver of the next (out-of-set) row and white page"),
    # ---- fig12: panel-content extents measured by luminance scan.
    (12, "a_gt_3d", [100, 190, 190, 258], [100, 194, 190, 258],
     "'Ground Truth' label text bottom measured at y 192; old top edge 190 let a 2 px text sliver contaminate the crop; dome content spans y[207,252]"),
    (12, "b_gt_3d", [25, 395, 185, 478], [62, 395, 234, 478],
     "quadruped phantom content measured x[66,232] (next column's content starts x 278); old box clipped the hindquarters/tail at x 185 and held dead white space on the left"),
    # ---- fig15: designed-specimen panels measured at y[120,222] (102x102,
    # square sections); the B.2 boxes were anchored on the 'Designed Model'
    # header text rows instead of the panels.
    (15, "a_gt_designed_slice", [68, 66, 170, 150], [68, 120, 170, 222],
     "specimen (a) section panel measured x[68,170] y[120,222]; old box covered header text + white space + only the top 30 px of the panel"),
    (15, "a_gt_designed_3d", [75, 210, 180, 336], [66, 226, 175, 338],
     "specimen (a) translucent-volume panel measured x[68,173] y[235,336]; old top edge 210 included the section panel's black bottom strip (panel ends y 222) and old left edge clipped the wireframe"),
    (15, "b_gt_designed_slice", [530, 66, 634, 150], [531, 120, 633, 222],
     "specimen (b) section panel measured x[531,633] y[120,222]; old box covered header text + white space + only the top 30 px of the panel"),
    (15, "b_gt_designed_3d", [531, 238, 628, 336], [521, 226, 635, 341],
     "specimen (b) translucent-volume panel measured x[525,633] y[236,339]; old box clipped the wireframe on the left, right and bottom"),
]

REVISION_LOG = {
    "wave": "B.3 Phase 1 - gt crop-box re-audit and repair",
    "date_utc": "2026-06-11",
    "method": (
        "Every gt box_px was rendered onto its source figure crop "
        "(meta/build-rung-3-vl-wave-b-rkek7z/tools/overlay_boxes.py -> "
        "audit_overlays/: full-figure overlays + 8x nearest-neighbor zoomed "
        "sub-overlays per atom) and visually inspected; the depth-stack "
        "grids (fig7, fig8) and every flagged panel were additionally "
        "measured by luminance gutter scans "
        "(tools/measure_grid_tiles.py and companion scans) so all revised "
        "coordinates are pixel-measured, not eyeballed."
    ),
    "audit_coverage": (
        "All 67 gt atoms inspected: fig7 (6) and fig8 (14) box-by-box at 8x "
        "zoom with measured tile boundaries; fig4 (28), fig6 (4), fig9 (9), "
        "fig12 (2), fig15 (4) at full-overlay level with zoomed spot-checks "
        "of every thin-bar, label-adjacent and stack panel. fig4, fig6 and "
        "fig9 boxes verified correctly registered (fig9: minor benign "
        "interior offsets of a few px, content-only crops, mapping-null "
        "non-targets) - unchanged. 26 boxes revised (fig7 6, fig8 14, "
        "fig12 2, fig15 4)."
    ),
    "fig7_aspect_resolution": (
        "The ~34x17 px (2:1) fig7 gt boxes were MISREGISTERED, not evidence "
        "of non-square printed thumbnails. Luminance gutter scan of the "
        "fig7 gt column measures six square ~34x34 px tiles (y 40..245, "
        "pitch 34.2 px) with the depth-axis ticks centered on the tiles; "
        "the B.2 boxes compressed the six rows into y 40..140, halving "
        "each tile. The printed thumbnails are square, consistent with the "
        "square cross-section of the unit-cube domain; the revised boxes "
        "restore 1:1 aspect. The same applies to the fig8 grid (square "
        "~34x34 px tiles; B.2 used a 42.3 px pitch anchored on the column "
        "header text)."
    ),
    "out_of_scope_findings": [
        (
            "fig7/fig8 recon strip boxes share the same vertical "
            "misregistration as the gt columns they flank (fig7 strips end "
            "at y 140 where the grid truly ends at y ~245). They are not "
            "scoring inputs (recon = source inverse-solver output, excluded "
            "by the critical target rule) and the subplot set is frozen "
            "this wave, so they are flagged here, not edited."
        ),
        (
            "fig9 gt slice stack: the printed column contains SEVEN ~73 px "
            "tiles (measured y-spans 157-230, 232-306, 308-381, 383-457, "
            "459-532, 534-607, 609-682), while the manifest records EIGHT "
            "evenly subdivided boxes over y 158..682 and glosses them 'of "
            "8'. This is a subplot-count discrepancy, not a box-repairable "
            "defect: the subplot set, classifications and coverage totals "
            "are frozen this wave, and all fig9 gt atoms are mapping-null "
            "(withheld, never scored, no crops consumed). Corroboration: "
            "the adjacent 1.2(x,y,z) solver-output stack measures seven "
            "~88 px tiles (inflated body -> larger slices). Flagged for "
            "the next manifest-schema wave."
        ),
    ],
    "changes": [
        {
            "figure": fig_n,
            "subplot_id": sid,
            "box_px_original": old,
            "box_px_revised": new,
            "reason": reason,
        }
        for fig_n, sid, old, new, reason in REVISIONS
    ],
}


def main():
    manifest = json.loads(MANIFEST.read_text())
    if "revision_log" in manifest.get("provenance", {}):
        raise SystemExit("revision_log already present - refusing to re-run")

    index = {}
    for fig in manifest["figures"]:
        for sp in fig["subplots"]:
            index[(fig["figure"], sp["id"])] = sp

    n = 0
    for fig_n, sid, old, new, _reason in REVISIONS:
        sp = index[(fig_n, sid)]
        if sp["class"] != "gt":
            raise SystemExit(f"fig{fig_n}/{sid}: not a gt subplot - abort")
        if sp["box_px"] != old:
            raise SystemExit(f"fig{fig_n}/{sid}: on-disk box {sp['box_px']} "
                             f"!= expected original {old} - abort")
        sp["box_px"] = new
        n += 1

    # in-bounds assertion against each figure's recorded size
    sizes = {fig["figure"]: fig["size_px"] for fig in manifest["figures"]}
    for fig_n, sid, _old, new, _reason in REVISIONS:
        w, h = sizes[fig_n]
        x0, y0, x1, y1 = new
        assert 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h, (fig_n, sid, new)

    manifest["provenance"]["revision_log"] = REVISION_LOG
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"{n} box_px values revised in place; revision_log appended "
          f"({len(REVISION_LOG['changes'])} change records).")


if __name__ == "__main__":
    main()
