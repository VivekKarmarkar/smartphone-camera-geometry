#!/usr/bin/env python
"""Author the 10 Wave B paper-replica specs + wave_b_manifest.json (audit trail).

Source of truth for every paper-derived value:
meta/build-rung-3-vl-wave-b-rs8dxo/APPROXIMATION_TABLE.md (the table). Nothing
is invented silently: every approximated quantity carries approximation:true
plus the page citation (printed p. 3728 / raw page 7); the few sub-mm/1.5-mm
interiority nudges BEYOND the table (forced by WAVE_B_CONTRACT D-I2: region
AABB within body AABB) are recorded per spec under
provenance.beyond_table_adjustments and printed in the run summary.

Frame conventions (sample_schema.json, binding — pure translations of the
table's centered frames, not value changes):
  - cubes:       spec frame [0, 0.020]^3, bottom z=0; table centered frame
                 [-0.010, +0.010]^3 -> add +0.010 m on each axis.
  - cylinder:    axis +z through (0,0), base z=0 — table frame identical.
  - hemisphere:  dome-up, flat base z=0 — table frame identical.
  - hyperboloid: bottom cap z=0, waist at mid-height; table z in
                 [-0.020, +0.020] about the waist -> add +0.020 m in z.

Pipeline per entry: raw spec (plain requested E numbers) -> jsonschema
(sample_schema.json) -> ceiling_validator.validate_spec (writes the
{requested, applied} pairs; warnings collected) -> idempotence check
V(V(s)) == V(s) -> jsonschema again on the validated spec -> D-I2
interiority asserts -> H-C2 asserts for the hole-bearing entry -> write
samples/specs/<entry>.json. Then write samples/wave_b_manifest.json
(12 entries: model1_shallow, model2_deep + the 10 Wave B entries).

NO GPU / NO Genesis here. Run with the project venv:
  .venv/bin/python "meta/build-rung-3-vl-wave-b-rs8dxo/author_wave_b_specs.py"
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/vivekkarmarkar/Python Files/smartphone-camera-geometry")
SAMPLES = ROOT / "samples"
SPEC_DIR = SAMPLES / "specs"
sys.path.insert(0, str(SAMPLES))

import jsonschema  # noqa: E402

from ceiling_validator import validate_spec, clamp_warnings  # noqa: E402
from geometry_wave_b import assert_disjoint_tiers  # noqa: E402

SCHEMA = json.loads((SAMPLES / "sample_schema.json").read_text())

PAPER = (
    'Xiang et al., "Tactile Elastography", IEEE Transactions on Robotics, '
    "vol. 41, 2025 (papers/10.1109_tro.2025.3577024.pdf; printed pages 3722-3737)"
)
CITE = "printed p. 3728 / raw page 7"
TABLE = "meta/build-rung-3-vl-wave-b-rs8dxo/APPROXIMATION_TABLE.md"
BC_NOTE = (
    "paper-stated kc=1000 rigid bottom attachment (printed p. 3727); the "
    "fixed-bottom-face mapping is a replica convention (approximation:false "
    "for the BC itself)"
)
E_BG_NOTE = (
    "approximation:false — paper-stated uniform 0.2 MPa initial/background "
    "modulus (printed p. 3727)"
)
CUBE_FRAME = (
    "Spec frame [0, 0.020]^3 m, z up; bottom face z=0 (fixed), pressed top "
    "face z=0.020 m. APPROXIMATION_TABLE.md states cube coordinates in a "
    "centered frame (cube z in [-0.010, +0.010] m); every table coordinate is "
    "translated by +0.010 m on each axis into this spec frame (pure frame "
    "convention per sample_schema.json, not a value change). Spec frame == "
    "world frame (Contract A box decision)."
)
CUBE_SIDE_NOTE = (
    "approximation:true — side 0.020 m inferred from slice labels (z=0.8 cm, "
    "x=0.0 cm, y=0.0 cm; x=-0.15 cm on panels c/d) requiring span within "
    "[-1, +1] cm; printed p. 3728 / raw page 7. 'Cube' itself: caption, not "
    "approximation"
)
STD_NOTES = [
    "Wave B paper-replica entry authored strictly from "
    "meta/build-rung-3-vl-wave-b-rs8dxo/APPROXIMATION_TABLE.md; "
    "spec-authoring step only — no GPU build performed here.",
    "E values on disk are post-ceiling_validator {requested, applied} pairs; "
    "the builder consumes 'applied' only (FORMAL_CONTRACT C.6 / Contract H).",
]


def sphere_inc(center, radius, e, note=None, role=None):
    inc = {
        "shape": "sphere",
        "pose": {"center_m": list(center), "radius_m": radius},
        "E": e,
        "approximation": True,
        "citation": CITE,
    }
    if role:
        inc["role"] = role
    return inc


RAW_SPECS = []

# ---------------------------------------------------------------- fig4a ----
RAW_SPECS.append({
    "name": "fig4a_cube_cake",
    "outer_geometry": "box",
    "dimensions": {"size_m": [0.020, 0.020, 0.020]},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [{
        "shape": "cake",
        "pose": {"tiers": [
            {"base_center_m": [0.010, 0.010, 0.009], "radius_m": 0.005,
             "height_m": 0.0045},
            {"base_center_m": [0.010, 0.010, 0.0135], "radius_m": 0.003,
             "height_m": 0.005},
        ]},
        "E": 3.0e6,
        "approximation": True,
        "citation": CITE,
    }],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(a) — cube with a hard two-tier cake-shaped "
                      "inclusion (printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": CUBE_FRAME,
        "values": {
            "cube_side_0.020_m": CUBE_SIDE_NOTE,
            "inclusion_shape_cake": "approximation:false — caption: 'hard "
                "two-tier cake-shaped inclusion' (printed p. 3728); the "
                "union-of-2-coaxial-z-cylinders parameterization is the "
                "Contract E cake mask",
            "bottom_tier": "approximation:true — radius 0.005 m, height "
                "0.0045 m; table z in [-0.001, +0.0035] m -> spec z in "
                "[0.009, 0.0135] m, axis through table (0,0) -> spec "
                "(0.010, 0.010); gt_a.png y=0.0 slice blob spans ~middle 50% "
                "of width at upper-middle height (printed p. 3728)",
            "top_tier": "approximation:true — radius 0.003 m, height 0.005 m; "
                "table z in [+0.0035, +0.0085] m -> spec z in "
                "[0.0135, 0.0185] m; z=0.8 cm slice shows a small (~0.3 cm "
                "radius) blob -> top tier crosses z=0.8 cm (printed p. 3728)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "E_inclusion_3e6_Pa": "approximation:true — salmon on the "
                "0.001-4 MPa colorbar read as ~3 MPa (printed p. 3728); "
                "exceeds the 1e6 Pa project ceiling -> validator clamps to "
                "1e6 Pa with {requested, applied} provenance (by design, not "
                "an error)",
            "bottom_face_fixed": BC_NOTE,
        },
    },
    "notes": STD_NOTES + [
        "Expected validator warning: E_ABOVE_CEILING on inclusions[0].E "
        "(3e6 -> 1e6 Pa).",
    ],
})

# ---------------------------------------------------------------- fig4b ----
RAW_SPECS.append({
    "name": "fig4b_cube_torus",
    "outer_geometry": "box",
    "dimensions": {"size_m": [0.020, 0.020, 0.020]},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [{
        "shape": "torus",
        "pose": {"center_m": [0.010, 0.010, 0.015], "major_radius_m": 0.006,
                 "minor_radius_m": 0.003},
        "E": 3.0e6,
        "approximation": True,
        "citation": CITE,
    }],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(b) — cube with a hard torus inclusion "
                      "(printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": CUBE_FRAME,
        "values": {
            "cube_side_0.020_m": CUBE_SIDE_NOTE,
            "inclusion_shape_torus": "approximation:false — caption: 'hard "
                "torus'; vertical (z) axis approximation:true (z=0.6 cm "
                "slice is a full annulus; printed p. 3728)",
            "torus_params": "approximation:true — table center (0, 0, "
                "+0.005) m -> spec (0.010, 0.010, 0.015) m; major R=0.006 m, "
                "minor r=0.003 m; gt_b.png pixel measure: annulus outer dia "
                "~0.94 of cube width -> R+r ~ 0.009 m; hole dia ~1/3 outer "
                "-> R-r ~ 0.003 m; tube lobes in y=0.0 slice ~0.0056 m tall "
                "-> r ~ 0.003 m; z=0.6 cm full annulus -> z_c ~ 0.5 cm "
                "(printed p. 3728). Hard ring condition R > r holds (E-C2)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "E_inclusion_3e6_Pa": "approximation:true — salmon on the "
                "0.001-4 MPa colorbar read as ~3 MPa (printed p. 3728); "
                "clamps to the 1e6 Pa ceiling with provenance (by design)",
            "bottom_face_fixed": BC_NOTE,
        },
    },
    "notes": STD_NOTES + [
        "Expected validator warning: E_ABOVE_CEILING on inclusions[0].E "
        "(3e6 -> 1e6 Pa).",
    ],
})

# ---------------------------------------------------------------- fig4c ----
CONE_POSE = {"apex_m": [0.010, 0.0105, 0.017], "base_z_m": 0.008,
             "base_radius_m": 0.0045}
CONE_NOTE = (
    "approximation:true — table apex (0, +0.0005, +0.007) m -> spec "
    "(0.010, 0.0105, 0.017) m; axis (0,0,-1) apex-up; height 0.009 m -> base "
    "plane table z=-0.002 m -> spec z=0.008 m; base radius 0.0045 m; "
    "half-angle atan(0.0045/0.009)=26.6 deg. gt_c.png: triangle ~0.9 cm wide "
    "x ~0.9 cm tall; z=0.6 cm slice small blob -> apex above 0.6 cm; slices "
    "y=0.1 / x=-0.15 -> axis near (0, +0.05~0.1 cm) (printed p. 3728)"
)

RAW_SPECS.append({
    "name": "fig4c_cube_cone_hard",
    "outer_geometry": "box",
    "dimensions": {"size_m": [0.020, 0.020, 0.020]},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [{
        "shape": "cone",
        "pose": dict(CONE_POSE),
        "E": 1.5e6,
        "approximation": True,
        "citation": CITE,
    }],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(c) — cube with a hard cone inclusion "
                      "(printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": CUBE_FRAME,
        "values": {
            "cube_side_0.020_m": CUBE_SIDE_NOTE,
            "inclusion_shape_cone": "approximation:false — caption: 'hard "
                "cone'; apex-up orientation approximation:true (y=0.1 cm "
                "slice triangle apex up; 3D inset cone apex up; printed "
                "p. 3728)",
            "cone_sdf_params": CONE_NOTE,
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "E_inclusion_1.5e6_Pa": "approximation:true — pale blue-white on "
                "the 0.001-4 MPa colorbar read as ~1.5 MPa, visibly milder "
                "than the salmon of (a)/(b) but caption says 'hard' (printed "
                "p. 3728); clamps to the 1e6 Pa ceiling with provenance",
            "bottom_face_fixed": BC_NOTE,
        },
    },
    "notes": STD_NOTES + [
        "Expected validator warning: E_ABOVE_CEILING on inclusions[0].E "
        "(1.5e6 -> 1e6 Pa).",
    ],
})

# ---------------------------------------------------------------- fig4d ----
RAW_SPECS.append({
    "name": "fig4d_cube_cone_soft",
    "outer_geometry": "box",
    "dimensions": {"size_m": [0.020, 0.020, 0.020]},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [{
        "shape": "cone",
        "pose": dict(CONE_POSE),
        "E": 2.0e4,
        "approximation": True,
        "citation": CITE,
    }],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(d) — cube with a softer cone inclusion "
                      "(printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": CUBE_FRAME,
        "values": {
            "cube_side_0.020_m": CUBE_SIDE_NOTE,
            "cone_sdf_params": "approximation:true — IDENTICAL cone geometry "
                "to fig4c_cube_cone_hard: identical slice labels (z=0.6 / "
                "y=0.1 / x=-0.15) and caption parallelism 'cube with a "
                "softer cone'; GT blue blob shows small placement jitter vs "
                "(c) that is below approximation resolution (printed "
                "p. 3728). " + CONE_NOTE,
            "E_matrix_2e5_Pa": "approximation:true — GT background saturates "
                "the red end of the 0.001-0.15 MPa display colorbar; taken "
                "as the paper-stated 0.2 MPa initial value with the display "
                "range clipped per the paper's colormap-range caveat "
                "(printed p. 3727 + p. 3728)",
            "E_inclusion_2e4_Pa": "approximation:true — deep blue on the "
                "0.001-0.15 MPa colorbar read as ~0.02 MPa (printed "
                "p. 3728); no clamp (10x contrast, exactly the advisory "
                "default — validator-clean)",
            "bottom_face_fixed": BC_NOTE,
        },
    },
    "notes": STD_NOTES + [
        "Expected validator warnings: none (2e4/2e5 both in-bounds; contrast "
        "exactly 10x).",
    ],
})

# ---------------------------------------------------------------- fig4e ----
RAW_SPECS.append({
    "name": "fig4e_cylinder_hole_inclusion",
    "outer_geometry": "cylinder",
    "dimensions": {"radius_m": 0.055, "height_m": 0.032},
    "E_matrix": 1.0e4,
    "nu": 0.45,
    "inclusions": [
        {
            "shape": "sphere",
            "role": "inclusion",
            "pose": {"center_m": [0.044, 0.0, 0.023], "radius_m": 0.009},
            "E": 1.0e5,
            "approximation": True,
            "citation": CITE,
        },
        {
            "shape": "cake",
            "role": "hole",
            "pose": {"tiers": [
                {"base_center_m": [0.0, 0.0, 0.0], "radius_m": 0.027,
                 "height_m": 0.032},
            ]},
            "E": 1.0e3,
            "approximation": True,
            "citation": CITE,
        },
    ],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(e) — cylinder with a hole AND an inclusion "
                      "(printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": "Spec frame: axis +z through (x,y)=(0,0), base disk z=0 "
                 "(fixed), top face z=0.032 m; identical to the table's "
                 "frame (base at z=0) — coordinates carry over verbatim. "
                 "Spec frame == world frame (Contract D baked-STL decision).",
        "values": {
            "cylinder_R_0.055_m_H_0.032_m": "approximation:true — side-view "
                "(x=0.0 cm) aspect w/h=3.70 pixel-measured -> 2R ~ 3.7H; "
                "slice z=3.0 cm inside the body -> H > 3 cm -> H ~ 3.2 cm, "
                "R ~ 5.5 cm (printed p. 3728)",
            "hole_region": "hole PRESENCE approximation:false (caption); "
                "radius 0.027 m + coaxial placement approximation:true "
                "(dark band ~0.52 of diameter in the y=0.0 slice, full "
                "height; printed p. 3728). Modeled as a single-tier cake "
                "region with role:'hole' at the 1e3 Pa validator floor — "
                "tetgen FILLS cavities (project convention, verified in "
                "hetero_tests/test5.py; WAVE_B_CONTRACT Contract I)",
            "inclusion_sphere": "approximation:true — center (+0.044, 0, "
                "+0.023) m, radius 0.009 m, touching the lateral wall near "
                "the top face; z=3.0 cm slice salmon blob at the right rim "
                "(x ~ +0.8R, y ~ 0); y=0.0 slice blob at right end, upper "
                "half (printed p. 3728)",
            "E_design_contrast_cap_anchor": "CONTRAST-CAP ANCHOR "
                "(WAVE_B_CONTRACT Contract H): the hole's requested E = "
                "1e3 Pa (the paper-stated el floor, printed p. 3727 — NOT an "
                "approximation) pins the post-bounds contrast anchor, so ALL "
                "applied E must lie in [1e3, 1e5] Pa. The paper-derived raw "
                "values — matrix 2e5 Pa (stated 0.2 MPa, printed p. 3727); "
                "inclusion ~1.5e6 Pa (salmon on the 0.001-2 MPa colorbar, "
                "approximation:true, printed p. 3728) — are RESCALED by "
                "replica design to requested matrix 1e4 Pa and inclusion "
                "1e5 Pa, preserving the ordering hole << matrix << inclusion "
                "under the 100x cap (H-C3 authoring discipline). Recorded "
                "here because feeding the raw values through the clamp "
                "pipeline (2e5 -> 1e5, 1.5e6 -> 1e5) would collapse matrix "
                "and inclusion to the same applied value, destroying the "
                "figure's three-band structure",
            "bottom_face_fixed": BC_NOTE + " (bottom disk z=0)",
        },
        "beyond_table_adjustments": [
            "inclusion sphere center z: table +0.024 m -> +0.023 m (1 mm "
            "down). The table value put the sphere top at z=0.033 m, 1 mm "
            "above the 0.032 m top face; nudged to exact top-face tangency "
            "to satisfy region interiority (WAVE_B_CONTRACT D-I2: region "
            "AABB within body AABB). Below the table's stated "
            "pixel-measurement resolution; still 'touching wall near top'.",
        ],
    },
    "notes": STD_NOTES + [
        "Hole-bearing entry: all applied E designed inside [1e3, 1e5] Pa per "
        "the contrast-cap anchor (Contract H); hole applied == 1e3 Pa "
        "(H-C2).",
        "Expected validator warning: CONTRAST_ABOVE_DEFAULT advisory only "
        "(ratio exactly 100x; value-free, no clamp).",
    ],
})

# ---------------------------------------------------------------- fig4f ----
RAW_SPECS.append({
    "name": "fig4f_hyperboloid_inclusion",
    "outer_geometry": "hyperboloid",
    "dimensions": {"waist_radius_m": 0.018, "c_m": 0.015, "height_m": 0.040},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [{
        "shape": "sphere",
        "pose": {"center_m": [0.0, 0.0, 0.025], "radius_m": 0.0075},
        "E": 2.0e6,
        "approximation": True,
        "citation": CITE,
    }],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(f) — hyperboloid with an inclusion "
                      "(printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": "Spec frame: axis +z through (x,y)=(0,0), bottom cap z=0 "
                 "(fixed), top cap z=0.040 m, waist at mid-height z=0.020 m. "
                 "The table states z in [-0.020, +0.020] m about the waist "
                 "-> +0.020 m z-translation (pure frame convention). Spec "
                 "frame == world frame (Contract D baked-STL decision).",
        "values": {
            "hyperboloid_params": "approximation:true — one-sheet "
                "hyperboloid of revolution r(zeta)=a*sqrt(1+(zeta/c)^2), "
                "waist a=0.018 m, c=0.015 m, height 0.040 m, end radius "
                "~0.030 m; y=0.0 silhouette w/h=1.51 pixel-measured -> "
                "2*r_end/H ~ 1.5; slice labels z=1.0 cm, x=1.0 cm anchor the "
                "scale; waist/end ratio ~0.6 from the silhouette (printed "
                "p. 3728). 'Hyperboloid' itself: caption, not approximation",
            "inclusion_sphere": "approximation:true — on-axis at the waist, "
                "table (0, 0, +0.005) m -> spec (0, 0, 0.025) m, radius "
                "0.0075 m; y=0.0 slice dark-red blob centered slightly above "
                "center; z=1.0 cm slice blob still visible (0.5+0.75 > "
                "1.0 cm) (printed p. 3728)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "E_inclusion_2e6_Pa": "approximation:true — dark red at the top "
                "of the 0.001-2 MPa colorbar (printed p. 3728); clamps to "
                "the 1e6 Pa ceiling with provenance (by design)",
            "bottom_face_fixed": BC_NOTE + " (bottom cap z=0; annular-rim "
                "picker tolerance per Contract G)",
        },
    },
    "notes": STD_NOTES + [
        "Expected validator warning: E_ABOVE_CEILING on inclusions[0].E "
        "(2e6 -> 1e6 Pa).",
    ],
})

# ---------------------------------------------------------------- fig4g ----
RAW_SPECS.append({
    "name": "fig4g_hemisphere_blobs",
    "outer_geometry": "hemisphere",
    "dimensions": {"radius_m": 0.040},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [{
        "shape": "blobs",
        "pose": {"blobs": [
            {"center_m": [-0.005, 0.010, 0.028], "radius_m": 0.0065},
            {"center_m": [-0.007, -0.010, 0.027], "radius_m": 0.0075},
            {"center_m": [-0.004, 0.001, 0.013], "radius_m": 0.006},
        ]},
        "E": 2.0e6,
        "approximation": True,
        "citation": CITE,
    }],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 4(g) — hemisphere with distributed inclusions "
                      "(printed p. 3728 / raw page 7)",
        "approximation_table": TABLE,
        "frame": "Spec frame: hemisphere DOME-UP, flat base on z=0 (fixed), "
                 "apex at z=0.040 m, axis +z through (x,y)=(0,0); identical "
                 "to the table's frame — coordinates carry over verbatim. "
                 "Dome-up is the paper's press-from-above orientation "
                 "(Contract G-C2). Spec frame == world frame (Contract D).",
        "values": {
            "hemisphere_R_0.040_m": "approximation:true — y=0.0 and x=0.0 "
                "half-disk slices w/h=2.00 exactly (pixel-measured -> true "
                "hemisphere); slice z=3.0 cm inside -> R > 3 cm -> R ~ 4 cm "
                "(printed p. 3728). 'Hemisphere' + dome-up: caption + inset, "
                "not approximation",
            "blob_count_3": "approximation:true — caption says only "
                "'distributed inclusions' (plural); count 3 from the 3D "
                "inset + slice coverage (printed p. 3728)",
            "blob_1": "approximation:true — center (-0.005, +0.010, "
                "+0.028) m, r=0.0065 m; z=3.0 cm slice upper-left blob; also "
                "crosses the x=0.0 slice near the dome top (printed p. 3728)",
            "blob_2": "approximation:true — center (-0.007, -0.010, "
                "+0.027) m, r=0.0075 m; z=3.0 cm slice lower-left (larger) "
                "blob (printed p. 3728)",
            "blob_3": "approximation:true — center (-0.004, +0.001, "
                "+0.013) m, r=0.006 m; y=0.0 slice blob left-of-center at "
                "mid-height (printed p. 3728)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "E_blobs_2e6_Pa": "approximation:true — all 3 blobs dark red at "
                "the top of the 0.001-2 MPa colorbar (printed p. 3728); "
                "clamps to the 1e6 Pa ceiling with provenance (by design)",
            "bottom_face_fixed": BC_NOTE + " (flat circular base z=0)",
        },
    },
    "notes": STD_NOTES + [
        "All 3 blobs share one modulus (single blobs-region, one E), per the "
        "table.",
        "Expected validator warning: E_ABOVE_CEILING on inclusions[0].E "
        "(2e6 -> 1e6 Pa).",
    ],
})

# ---------------------------------------------------------------- fig5a ----
FIG5_FIELD_NOTE = (
    "the paper gives NO analytic heterogeneous field — the entire blob "
    "parameterization (count, centers, radii, per-blob E) is replica-designed "
    "(approximation:true) to reproduce the random-looking smooth GT "
    "distribution on the jet 0.001-1.5 MPa colorbar (printed p. 3728 / raw "
    "page 7)"
)

RAW_SPECS.append({
    "name": "fig5a_hetero_cube1",
    "outer_geometry": "box",
    "dimensions": {"size_m": [0.020, 0.020, 0.020]},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [
        sphere_inc([0.013, 0.008, 0.0155], 0.0045, 1.5e6),
        sphere_inc([0.004, 0.015, 0.011], 0.004, 6.0e5),
        sphere_inc([0.016, 0.004, 0.006], 0.004, 4.0e5),
        sphere_inc([0.007, 0.005, 0.0165], 0.0035, 8.0e5),
        sphere_inc([0.012, 0.0155, 0.0045], 0.0045, 5.0e4),
        sphere_inc([0.0035, 0.008, 0.004], 0.0035, 1.0e5),
    ],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 5(a) — heterogeneous cube 1 (printed p. 3728 / "
                      "raw page 7; slice label x=0.05 cm)",
        "approximation_table": TABLE,
        "frame": CUBE_FRAME,
        "values": {
            "cube_side_0.020_m": CUBE_SIDE_NOTE + "; consistent with the "
                "Fig. 4 cubes; slice label x=0.05 cm",
            "material_model": FIG5_FIELD_NOTE + "; expressed as a "
                "multi-region inclusion list (6 spheres, one E each) per the "
                "Wave B schema extension",
            "blob_table_centered_frame": "approximation:true (all) — table "
                "centers (m)/radius (m)/E_req (Pa): b1 (+0.003,-0.002,"
                "+0.006)/0.0045/1.5e6 (hottest, motivated by the hot region "
                "near top-center of the x=0.05 cm GT slice); b2 (-0.006,"
                "+0.005,+0.001)/0.004/6e5; b3 (+0.006,-0.006,-0.004)/0.004/"
                "4e5; b4 (-0.003,-0.005,+0.007)/0.0035/8e5; b5 (+0.002,"
                "+0.006,-0.007)/0.0045/5e4 (soft pocket); b6 (-0.007,-0.002,"
                "-0.006)/0.0035/1e5 — spec-frame centers add +0.010 m per "
                "axis plus the D-I2 nudges listed below (printed p. 3728)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "contrast_check": "applied min 5e4 Pa, max 1e6 Pa -> 20x <= 100x "
                "cap; max clamped from 1.5e6 Pa (colorbar top, printed "
                "p. 3728)",
            "bottom_face_fixed": BC_NOTE,
        },
        "beyond_table_adjustments": [
            "b1 center z: table +0.006 m -> +0.0055 m (0.5 mm down; sphere "
            "top was 0.5 mm above the top face; now exactly tangent).",
            "b4 center z: table +0.007 m -> +0.0065 m (0.5 mm down; same "
            "top-face poke; now exactly tangent).",
            "b5 center z: table -0.007 m -> -0.0055 m (1.5 mm up; sphere "
            "bottom was 1.5 mm below the bottom face; now exactly tangent).",
            "b5 center y: table +0.006 m -> +0.0055 m (0.5 mm in; sphere was "
            "0.5 mm outside the +y face; now exactly tangent).",
            "b6 center x: table -0.007 m -> -0.0065 m (0.5 mm in; sphere was "
            "0.5 mm outside the -x face; now exactly tangent).",
            "All four are centered-frame values (spec frame adds +0.010 m), "
            "forced by WAVE_B_CONTRACT D-I2 (region AABB within body AABB); "
            "each is at or below the table's pixel-read resolution.",
        ],
    },
    "notes": STD_NOTES + [
        "Heterogeneous entry: 6 sphere regions, one E each; overlapping "
        "blobs permitted (F-C8 SOFT), later spec-order regions win on "
        "overlap (Contract E composition).",
        "Expected validator warnings: E_ABOVE_CEILING on inclusions[0].E "
        "(1.5e6 -> 1e6 Pa) + CONTRAST_ABOVE_DEFAULT advisory (20x).",
    ],
})

# ---------------------------------------------------------------- fig5b ----
RAW_SPECS.append({
    "name": "fig5b_hetero_cube2",
    "outer_geometry": "box",
    "dimensions": {"size_m": [0.020, 0.020, 0.020]},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [
        sphere_inc([0.006, 0.013, 0.005], 0.0045, 1.5e6),
        sphere_inc([0.015, 0.006, 0.015], 0.004, 7.0e5),
        sphere_inc([0.016, 0.016, 0.008], 0.0035, 9.0e4),
        sphere_inc([0.005, 0.004, 0.013], 0.004, 3.0e5),
        sphere_inc([0.010, 0.011, 0.017], 0.003, 5.0e4),
        sphere_inc([0.011, 0.0035, 0.0035], 0.0035, 5.0e5),
    ],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 5(b) — heterogeneous cube 2 (printed p. 3728 / "
                      "raw page 7; slice label x=0.2 cm)",
        "approximation_table": TABLE,
        "frame": CUBE_FRAME,
        "values": {
            "cube_side_0.020_m": CUBE_SIDE_NOTE + "; slice label x=0.2 cm",
            "material_model": FIG5_FIELD_NOTE + " — a visibly DIFFERENT "
                "random field from Fig. 5(a); expressed as a multi-region "
                "inclusion list (6 spheres, one E each) per the Wave B "
                "schema extension",
            "blob_table_centered_frame": "approximation:true (all) — table "
                "centers (m)/radius (m)/E_req (Pa): b1 (-0.004,+0.003,"
                "-0.005)/0.0045/1.5e6 (hottest); b2 (+0.005,-0.004,+0.005)/"
                "0.004/7e5; b3 (+0.006,+0.006,-0.002)/0.0035/9e4; b4 "
                "(-0.005,-0.006,+0.003)/0.004/3e5; b5 (0.000,+0.001,"
                "+0.0075)/0.003/5e4 (softest); b6 (+0.001,-0.007,-0.007)/"
                "0.0035/5e5 — spec-frame centers add +0.010 m per axis plus "
                "the D-I2 nudges listed below (printed p. 3728)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "contrast_check": "applied min 5e4 Pa, max 1e6 Pa -> 20x <= 100x "
                "cap; max clamped from 1.5e6 Pa (printed p. 3728)",
            "bottom_face_fixed": BC_NOTE,
        },
        "beyond_table_adjustments": [
            "b5 center z: table +0.0075 m -> +0.007 m (0.5 mm down; sphere "
            "top was 0.5 mm above the top face; now exactly tangent).",
            "b6 center y: table -0.007 m -> -0.0065 m and center z: table "
            "-0.007 m -> -0.0065 m (0.5 mm in each; sphere was 0.5 mm "
            "outside the -y face and the bottom face; now exactly tangent).",
            "Centered-frame values (spec frame adds +0.010 m), forced by "
            "WAVE_B_CONTRACT D-I2; at or below the table's pixel-read "
            "resolution.",
        ],
    },
    "notes": STD_NOTES + [
        "Heterogeneous entry: 6 sphere regions, one E each.",
        "Expected validator warnings: E_ABOVE_CEILING on inclusions[0].E "
        "(1.5e6 -> 1e6 Pa) + CONTRAST_ABOVE_DEFAULT advisory (20x).",
    ],
})

# ---------------------------------------------------------------- fig5c ----
RAW_SPECS.append({
    "name": "fig5c_hetero_hemisphere",
    "outer_geometry": "hemisphere",
    "dimensions": {"radius_m": 0.040},
    "E_matrix": 2.0e5,
    "nu": 0.45,
    "inclusions": [
        sphere_inc([0.010, 0.005, 0.025], 0.008, 1.2e6),
        sphere_inc([-0.015, -0.005, 0.015], 0.009, 6.0e5),
        sphere_inc([0.005, -0.015, 0.010], 0.008, 8.0e4),
        sphere_inc([-0.005, 0.015, 0.020], 0.007, 3.0e5),
        sphere_inc([0.000, 0.000, 0.009], 0.009, 1.5e5),
    ],
    "route": "fem_internals",
    "boundary": {"bottom_face_fixed": True},
    "approximation": True,
    "citation": CITE,
    "provenance": {
        "paper": PAPER,
        "replicates": "Fig. 5(c) — heterogeneous hemisphere (printed "
                      "p. 3728 / raw page 7; slice label x=-0.0 cm)",
        "approximation_table": TABLE,
        "frame": "Spec frame: hemisphere DOME-UP, flat base on z=0 (fixed), "
                 "apex at z=0.040 m, axis +z through (x,y)=(0,0); identical "
                 "to the table's frame — coordinates carry over verbatim "
                 "(one D-I2 nudge listed below). Dome-up per Contract G-C2. "
                 "Spec frame == world frame (Contract D).",
        "values": {
            "hemisphere_R_0.040_m": "approximation:true — radius reused from "
                "fig4g_hemisphere_blobs; Fig. 5(c) gives no independent "
                "scale (printed p. 3728). 'Hemisphere' + dome-up: caption + "
                "inset",
            "material_model": FIG5_FIELD_NOTE + "; expressed as a "
                "multi-region inclusion list (5 spheres, one E each) per the "
                "Wave B schema extension",
            "blob_table": "approximation:true (all) — centers (m)/radius "
                "(m)/E_req (Pa): b1 (+0.010,+0.005,+0.025)/0.008/1.2e6 "
                "(hottest); b2 (-0.015,-0.005,+0.015)/0.009/6e5; b3 "
                "(+0.005,-0.015,+0.010)/0.008/8e4 (softest); b4 (-0.005,"
                "+0.015,+0.020)/0.007/3e5; b5 (0.000,0.000,+0.008)/0.009/"
                "1.5e5 (b5 z nudged, see below) (printed p. 3728)",
            "E_matrix_2e5_Pa": E_BG_NOTE,
            "contrast_check": "applied min 8e4 Pa, max 1e6 Pa -> 12.5x <= "
                "100x cap; max clamped from 1.2e6 Pa (printed p. 3728)",
            "bottom_face_fixed": BC_NOTE + " (flat circular base z=0)",
        },
        "beyond_table_adjustments": [
            "b5 center z: table +0.008 m -> +0.009 m (1 mm up; sphere bottom "
            "was 1 mm below the z=0 base plane; now exactly tangent). Forced "
            "by WAVE_B_CONTRACT D-I2 (region AABB within body AABB); below "
            "the table's pixel-read resolution.",
        ],
    },
    "notes": STD_NOTES + [
        "Heterogeneous entry: 5 sphere regions, one E each; hemisphere "
        "dome-up (G-C2).",
        "Expected validator warnings: E_ABOVE_CEILING on inclusions[0].E "
        "(1.2e6 -> 1e6 Pa) + CONTRAST_ABOVE_DEFAULT advisory (12.5x).",
    ],
})


# =============================================================================
# D-I2 interiority asserts (necessary AABB/radial conditions, spec frame)
# =============================================================================

TOL = 1e-12


def _sphere_like(region):
    """Yield (center, radius) bounding-sphere primitives for a region."""
    shape, pose = region["shape"], region["pose"]
    if shape == "sphere":
        yield pose["center_m"], pose["radius_m"]
    elif shape == "blobs":
        for b in pose["blobs"]:
            yield b["center_m"], b["radius_m"]


def assert_interior(spec):
    og, dims = spec["outer_geometry"], spec["dimensions"]
    for k, region in enumerate(spec["inclusions"]):
        shape, pose = region["shape"], region["pose"]
        tag = f"{spec['name']} inclusions[{k}] ({shape})"
        if og == "box":
            lx, ly, lz = dims["size_m"]
            if shape == "sphere":
                aabbs = [[(c - r, c + r) for c, r in zip(pose["center_m"],
                                                         [pose["radius_m"]] * 3)]]
            elif shape == "torus":
                c = pose["center_m"]
                R, r = pose["major_radius_m"], pose["minor_radius_m"]
                aabbs = [[(c[0] - R - r, c[0] + R + r),
                          (c[1] - R - r, c[1] + R + r),
                          (c[2] - r, c[2] + r)]]
            elif shape == "cone":
                ax, ay, az = pose["apex_m"]
                bz, rb = pose["base_z_m"], pose["base_radius_m"]
                aabbs = [[(ax - rb, ax + rb), (ay - rb, ay + rb),
                          (min(az, bz), max(az, bz))]]
            elif shape == "cake":
                aabbs = []
                for t in pose["tiers"]:
                    cx, cy, z0 = t["base_center_m"]
                    r, h = t["radius_m"], t["height_m"]
                    aabbs.append([(cx - r, cx + r), (cy - r, cy + r),
                                  (z0, z0 + h)])
            else:  # blobs
                aabbs = [[(c[i] - r, c[i] + r) for i in range(3)]
                         for c, r in _sphere_like(region)]
            for aabb in aabbs:
                for (lo, hi), L in zip(aabb, (lx, ly, lz)):
                    assert lo >= -TOL and hi <= L + TOL, \
                        f"D-I2 violated: {tag} AABB [{lo}, {hi}] outside [0, {L}]"
        elif og == "cylinder":
            R, H = dims["radius_m"], dims["height_m"]
            if shape == "cake":
                for t in pose["tiers"]:
                    cx, cy, z0 = t["base_center_m"]
                    r, h = t["radius_m"], t["height_m"]
                    assert math.hypot(cx, cy) + r <= R + TOL, f"D-I2: {tag} radial"
                    assert z0 >= -TOL and z0 + h <= H + TOL, f"D-I2: {tag} z"
            else:
                for c, r in _sphere_like(region):
                    assert math.hypot(c[0], c[1]) + r <= R + TOL, f"D-I2: {tag} radial"
                    assert c[2] - r >= -TOL and c[2] + r <= H + TOL, f"D-I2: {tag} z"
        elif og == "hemisphere":
            R = dims["radius_m"]
            for c, r in _sphere_like(region):
                assert math.sqrt(sum(v * v for v in c)) + r <= R + TOL, \
                    f"D-I2: {tag} spherical interiority"
                assert c[2] - r >= -TOL, f"D-I2: {tag} below base plane"
        elif og == "hyperboloid":
            a, h = dims["waist_radius_m"], dims["height_m"]
            for c, r in _sphere_like(region):
                # conservative: contained in the waist-radius inscribed cylinder
                assert math.hypot(c[0], c[1]) + r <= a + TOL, f"D-I2: {tag} radial"
                assert c[2] - r >= -TOL and c[2] + r <= h + TOL, f"D-I2: {tag} z"


# =============================================================================
# Main: validate, clamp, assert, write specs + manifest
# =============================================================================

EXPECTED_NAMES = [
    "fig4a_cube_cake", "fig4b_cube_torus", "fig4c_cube_cone_hard",
    "fig4d_cube_cone_soft", "fig4e_cylinder_hole_inclusion",
    "fig4f_hyperboloid_inclusion", "fig4g_hemisphere_blobs",
    "fig5a_hetero_cube1", "fig5b_hetero_cube2", "fig5c_hetero_hemisphere",
]


def main():
    assert [s["name"] for s in RAW_SPECS] == EXPECTED_NAMES
    summary = {}
    for raw in RAW_SPECS:
        name = raw["name"]
        jsonschema.validate(raw, SCHEMA)              # schema on the RAW form
        assert_interior(raw)                          # D-I2 necessary condition
        for inc in raw["inclusions"]:                 # E-C3 where applicable
            if inc["shape"] == "cake":
                assert_disjoint_tiers(inc["pose"]["tiers"])

        validated, warnings = validate_spec(raw)      # ceiling_validator pass
        again, w2 = validate_spec(validated)          # idempotence V(V(s))==V(s)
        assert again == validated, f"{name}: V(V(s)) != V(s)"
        assert not clamp_warnings(w2), f"{name}: re-validation clamp warnings {w2}"
        jsonschema.validate(validated, SCHEMA)        # schema on the validated form

        # H-C2 for hole-bearing entries: anchor at 1e3, all applied <= 1e5.
        applied = [validated["E_matrix"]["applied"]] + \
                  [inc["E"]["applied"] for inc in validated["inclusions"]]
        holes = [inc for inc in validated["inclusions"]
                 if inc.get("role") == "hole"]
        if holes:
            assert all(h["E"]["applied"] == 1e3 for h in holes), f"{name}: hole != 1e3"
            assert min(applied) == 1e3 and max(applied) <= 1e5, \
                f"{name}: H-C2 violated, applied={applied}"

        out = SPEC_DIR / f"{name}.json"
        out.write_text(json.dumps(validated, indent=2) + "\n")
        summary[name] = {
            "file": str(out.relative_to(ROOT)),
            "warnings": warnings,
            "applied_E_Pa": applied,
        }
        print(f"[ok] {name}: schema PASS, validator PASS "
              f"({len(clamp_warnings(warnings))} clamp warning(s), "
              f"{len(warnings) - len(clamp_warnings(warnings))} advisory)")

    # ------------------------------------------------------------ manifest --
    def regions_of(spec):
        return [{"shape": inc["shape"], "role": inc.get("role", "inclusion")}
                for inc in spec["inclusions"]]

    def manifest_entry(spec, wave, replicates, heterogeneous):
        name = spec["name"]
        regs = regions_of(spec)
        return {
            "id": name,
            "wave": wave,
            "replicates": replicates,
            "spec_file": f"{name}.json",
            "outer_geometry": spec["outer_geometry"],
            "regions": regs,
            "n_regions": len(regs),
            "inclusion_shapes": [
                r["shape"] + (":hole" if r["role"] == "hole" else "")
                for r in regs
            ],
            "has_hole": any(r["role"] == "hole" for r in regs),
            "heterogeneous": heterogeneous,
            "screenshots": [f"{name}_{view}.png"
                            for view in ("axial", "sagittal", "coronal")],
        }

    wave_a = []
    for name, repl in (
        ("model1_shallow",
         "Simulated Model 1 — spherical hard inclusion, shallow (printed p. 3728)"),
        ("model2_deep",
         "Simulated Model 2 — spherical hard inclusion, deep (printed p. 3728)"),
    ):
        spec = json.loads((SPEC_DIR / f"{name}.json").read_text())
        wave_a.append(manifest_entry(spec, "A", repl, False))

    fig_meta = {
        "fig4a_cube_cake": ("Fig. 4(a) cube + hard two-tier cake inclusion", False),
        "fig4b_cube_torus": ("Fig. 4(b) cube + hard torus inclusion", False),
        "fig4c_cube_cone_hard": ("Fig. 4(c) cube + hard cone inclusion", False),
        "fig4d_cube_cone_soft": ("Fig. 4(d) cube + softer cone inclusion", False),
        "fig4e_cylinder_hole_inclusion":
            ("Fig. 4(e) cylinder + hole AND inclusion", False),
        "fig4f_hyperboloid_inclusion": ("Fig. 4(f) hyperboloid + inclusion", False),
        "fig4g_hemisphere_blobs":
            ("Fig. 4(g) hemisphere (dome-up) + distributed multi-blob inclusions",
             False),
        "fig5a_hetero_cube1": ("Fig. 5(a) heterogeneous cube 1", True),
        "fig5b_hetero_cube2": ("Fig. 5(b) heterogeneous cube 2", True),
        "fig5c_hetero_hemisphere":
            ("Fig. 5(c) heterogeneous hemisphere (dome-up)", True),
    }
    wave_b = []
    for raw in RAW_SPECS:
        spec = json.loads((SPEC_DIR / f"{raw['name']}.json").read_text())
        repl, hetero = fig_meta[raw["name"]]
        wave_b.append(manifest_entry(spec, "B", repl + f" ({CITE})", hetero))

    manifest = {
        "manifest": "wave_b_manifest",
        "description": "Verifier source of truth for the rung 3-vL sample "
                       "library: Wave A (#001/#002) + the 10 Wave B "
                       "paper-replica entries. Screenshot basenames are the "
                       "expected knife outputs under samples/screenshots/.",
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "paper": PAPER,
        "approximation_table": TABLE,
        "spec_dir": "samples/specs",
        "screenshot_dir": "samples/screenshots",
        "entries": wave_a + wave_b,
    }
    assert len(manifest["entries"]) == 12
    mpath = SAMPLES / "wave_b_manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"[ok] manifest: {mpath} ({len(manifest['entries'])} entries)")

    print("\n=== validator warning summary ===")
    print(json.dumps({k: v["warnings"] for k, v in summary.items()}, indent=2))


if __name__ == "__main__":
    main()
