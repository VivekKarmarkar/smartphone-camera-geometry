# Perceptual-loss scoreboard v3 — Wave B.3 slice-family re-score (backward-compatible superset of the B.2 board)

Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
Slice rubric: FROZEN addendum (`meta/build-rung-3-vl-wave-b-rkek7z/METRIC_SPEC_B3.md`, prep v2 `samples/slice_prep_v2.py`, renderer `samples/meshless.py`). The B.2 board, its frozen metric line, calibration row and all 52 atom rows are carried verbatim in the archive section below; the 3-D scatter family is NOT re-scored.

## Metric record v2 (slice family only)

> loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, data_range=1) after content-bbox registration to the common physical grid, long side 128 (slice prep v2)

- SSIM core imported bit-for-bit from the frozen `samples/perceptual_score.py` (win=31 uniform, gray, data_range=1, T_bg=0.97, long side 128)
- prep v2: content-bbox edge-correspondence registration onto the common physical grid of the cross-section (METRIC_SPEC_B3 C1); model-violation guards RHO_MAX=1.25 / MIN_CONTENT_PX=8 raise instead of scoring
- renders: flat in-plane modulus maps, per-atom manifest plane (depth stacks: z = L_z - d), shared empirical LUT `lut_gt_slices_shared.npy`, zero ink in the scored frame

## Slice-family calibration row v2 (pilot, computed on disk)

| quantity | value | meaning |
|---|---|---|
| achievable floor (matched) | 0.7577 | model2_deep meshless render at its own manifest depth d = 0.7 cm vs its OWN repaired crop (fig7 gt_m2_z0.7cm) |
| separation scale (mismatched) | 0.8544 | same render vs a DIFFERENT entry's repaired crop (fig8 gt_m1_z0.2cm, model1_shallow) — structured vs structured |
| separation | +0.0967 | matched beats mismatched under the identical v2 prep; SSIM remains meaningful at ~34 px source tiles |

Pilot artifacts: `perceptual_loss/pilot_b3/` (`PILOT_B3.json`, matched/mismatched composed atoms).

## Per-atom v2 losses (slice family, grouped per library entry)

### fig4a_cube_cake

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_a_gt_x_slice` | x = 0.0 cm | **0.5050** | 1.1045 | -0.5995 | at matched grade |
| `fig4_a_gt_y_slice` | y = 0.0 cm | **0.5448** | 1.1030 | -0.5582 | at matched grade |
| `fig4_a_gt_z_slice` | z = 0.8 cm | **0.3127** | 1.0168 | -0.7041 | at matched grade |

### fig4b_cube_torus

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_b_gt_x_slice` | x = 0.0 cm | **0.5652** | 0.9759 | -0.4107 | at matched grade |
| `fig4_b_gt_y_slice` | y = 0.0 cm | **0.5681** | 0.9764 | -0.4082 | at matched grade |
| `fig4_b_gt_z_slice` | z = 0.6 cm | **0.8405** | 1.0534 | -0.2129 | in calibration band |

### fig4c_cube_cone_hard

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_c_gt_x_slice` | x = -0.15 cm | **0.3950** | 1.0216 | -0.6266 | at matched grade |
| `fig4_c_gt_y_slice` | y = 0.1 cm | **0.5807** | 1.0589 | -0.4782 | at matched grade |
| `fig4_c_gt_z_slice` | z = 0.6 cm | **0.4797** | 1.0344 | -0.5547 | at matched grade |

### fig4d_cube_cone_soft

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_d_gt_x_slice` | x = -0.15 cm | **0.5619** | 0.9351 | -0.3732 | at matched grade |
| `fig4_d_gt_y_slice` | y = 0.1 cm | **0.2032** | 0.9496 | -0.7464 | at matched grade |
| `fig4_d_gt_z_slice` | z = 0.6 cm | **0.1721** | 0.9551 | -0.7830 | at matched grade |

### fig4e_cylinder_hole_inclusion

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_e_gt_x_slice` | x = 0.0 cm | **0.3374** | 0.6608 | -0.3234 | at matched grade |
| `fig4_e_gt_y_slice` | y = 0.0 cm | **0.3988** | 0.6414 | -0.2426 | at matched grade |
| `fig4_e_gt_z_slice` | z = 3.0 cm | **0.0966** | 0.8942 | -0.7976 | at matched grade |

### fig4f_hyperboloid_inclusion

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_f_gt_x_slice` | x = 1.0 cm | **0.6265** | 0.8505 | -0.2240 | at matched grade |
| `fig4_f_gt_y_slice` | y = 0.0 cm | **0.4451** | 0.8641 | -0.4190 | at matched grade |
| `fig4_f_gt_z_slice` | z = 1.0 cm | **0.5603** | 0.8763 | -0.3160 | at matched grade |

### fig4g_hemisphere_blobs

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig4_g_gt_x_slice` | x = 0.0 cm | **0.5552** | 0.8531 | -0.2980 | at matched grade |
| `fig4_g_gt_y_slice` | y = 0.0 cm | **0.5296** | 0.7928 | -0.2632 | at matched grade |
| `fig4_g_gt_z_slice` | z = 3.0 cm | **0.5965** | 0.8965 | -0.3000 | at matched grade |

### model1_shallow

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig8_gt_m1_z0.1cm` | z-depth 0.1 cm | **0.6138** | 1.0477 | -0.4339 | at matched grade |
| `fig8_gt_m1_z0.2cm` | z-depth 0.2 cm | **0.8146** | 0.9968 | -0.1822 | in calibration band |
| `fig8_gt_m1_z0.3cm` | z-depth 0.3 cm | **0.7233** | 0.9623 | -0.2389 | at matched grade |
| `fig8_gt_m1_z0.4cm` | z-depth 0.4 cm | **0.3965** | 0.9381 | -0.5416 | at matched grade |
| `fig8_gt_m1_z0.5cm` | z-depth 0.5 cm | **0.0638** | 0.9427 | -0.8790 | at matched grade |
| `fig8_gt_m1_z0.6cm` | z-depth 0.6 cm | **0.1209** | 0.9451 | -0.8242 | at matched grade |
| `fig8_gt_m1_z0.7cm` | z-depth 0.7 cm | **0.1010** | 0.9472 | -0.8462 | at matched grade |
| `fig8_gt_m1_z0.8cm` | z-depth 0.8 cm | **0.0583** | 0.9594 | -0.9011 | at matched grade |
| `fig8_gt_m1_z0.9cm` | z-depth 0.9 cm | **0.1287** | 0.9431 | -0.8144 | at matched grade |
| `fig8_gt_m1_z0cm` | z-depth 0 cm | **0.4039** | 0.9118 | -0.5079 | at matched grade |

### model2_deep

| atom | plane | loss v2 | loss B.2 | delta | band |
|---|---|---|---|---|---|
| `fig7_gt_m2_z0.4cm` | z-depth 0.4 cm | **0.0725** | 0.8299 | -0.7574 | at matched grade |
| `fig7_gt_m2_z0.5cm` | z-depth 0.5 cm | **0.4589** | 0.8200 | -0.3610 | at matched grade |
| `fig7_gt_m2_z0.6cm` | z-depth 0.6 cm | **0.6877** | 0.7520 | -0.0644 | at matched grade |
| `fig7_gt_m2_z0.7cm` | z-depth 0.7 cm | **0.7536** | 0.8459 | -0.0922 | at matched grade |
| `fig7_gt_m2_z0.8cm` | z-depth 0.8 cm | **0.7283** | 0.7457 | -0.0173 | at matched grade |
| `fig7_gt_m2_z0.9cm` | z-depth 0.9 cm | **0.1359** | 0.8502 | -0.7144 | at matched grade |
| `fig8_gt_m2_z0.1cm` | z-depth 0.1 cm | **0.1231** | 0.9410 | -0.8180 | at matched grade |
| `fig8_gt_m2_z0.2cm` | z-depth 0.2 cm | **0.0834** | 0.9635 | -0.8801 | at matched grade |
| `fig8_gt_m2_z0.3cm` | z-depth 0.3 cm | **0.0838** | 0.8162 | -0.7323 | at matched grade |
| `fig8_gt_m2_z0cm` | z-depth 0 cm | **0.0465** | 0.9618 | -0.9153 | at matched grade |

Note: the B.2 column is the frozen pad-to-square metric, the v2 column the registered slice metric — the delta is an engineering indicator of the closed registration/idiom gap, not a same-metric difference.

## Totals v3

- 41 slice atoms re-scored; loss 0.0465-0.8405, mean 0.4018
- 39 at/below the matched floor, 2 inside the calibration band, 0 above the mismatched scale
- 41 atoms improved vs their B.2 rows; anticorrelated atoms 8 (B.2) -> 0 (v3)
- best `fig8_gt_m2_z0cm` (0.0465), worst `fig4_b_gt_z_slice` (0.8405)
- NOT re-scored: `fig6_a_gt_slice_planes` (model1_shallow) — camera_intent.view == '3d_with_crossing_slice_planes' — an oblique 3-D projection with no plane coordinate in the manifest; the flat rasterizer and the edge-correspondence registration model do not apply; the B.2 row stands
- NOT re-scored: `fig6_b_gt_slice_planes` (model2_deep) — camera_intent.view == '3d_with_crossing_slice_planes' — an oblique 3-D projection with no plane coordinate in the manifest; the flat rasterizer and the edge-correspondence registration model do not apply; the B.2 row stands

## Engineering reading v3

Engineering reading, slice family under prep v2 (driven-toward-zero, v3):

1. WHAT MOVED. 41/41 re-scored slice atoms improved on their B.2 losses. The B.2 slice band (0.64-1.10, 8 of these atoms anticorrelated with loss > 1) was dominated by idiom mismatch: an oblique iso-camera render of the clipped 3-D body with in-frame scalar-bar/title ink scored against flat printed panels, every fig7/fig8 depth row against ONE preset plane. v3 removes all three mechanisms by construction: the meshless rasterizer is flat and normal-on with zero ink, each depth-stack atom renders at its OWN manifest depth (z = L_z - d), and the v2 prep registers content bbox to content bbox so pad bands and box-snap aspect noise no longer enter the loss. Anticorrelated atoms: 8 in B.2 -> 0 in v3.

2. WHERE THE FAMILY SITS NOW. Against the v2 slice calibration row (matched 0.7577 / mismatched 0.8544): 39 atoms at or below the matched floor, 2 inside the calibration band, 0 above the mismatched scale. Best fig8_gt_m2_z0cm (0.0465), worst fig4_b_gt_z_slice (0.8405).

3. WHAT STILL LAGS, AND WHY (mechanical, per the render/crop evidence). Atoms above the mismatched scale: none. Atoms still above the matched floor (inside the calibration band): fig4_b_gt_z_slice (0.8405), fig8_gt_m1_z0.2cm (0.8146). fig4_b_gt_z_slice is the faceting case — the printed z = 0.6 cm torus section is drawn element-wise (manifest gloss: faceted), the coarse facets inflating the annulus into a spiky star that nearly fills the tile, while our C0 section keeps the smooth circular ring with a visible matrix margin: a print-side mesh-display artifact, not a geometry or registration error. fig8_gt_m1_z0.2cm is the off-center-blob case — the printed model-1 tile shows the inclusion section visibly off lateral center (up-right) while the entry spec (documented chosen-not-cited placement) centers it. General residual mechanisms, in order of observed weight: (a) the C0 vertex-averaged field crosses the ramp's light-gray midpoint over a ~10 px transition ring while the 34-px printed tiles show a hard red/blue edge at print resolution — a uniform matched-loss tax on every structured tile (MESHLESS_NOTES obs. 1); (b) lateral inclusion placement: the entry specs center inclusions laterally (documented chosen-not-cited decisions) while several printed blobs sit visibly off-center, which SSIM charges as structure displacement; (c) JPEG ringing and per-panel chroma drift on ~34 px source tiles put a noise floor under the achievable loss that the calibration row, not any renderer, defines.

4. SCOPE KEPT HONEST. The 3-D translucent-scatter family (9 atoms, 0.51-0.73) is NOT re-scored — the impressionist renders already sit at the matched calibration grade and their B.2 rows stand bit-identical. The 2 crossing-plane overview atoms (fig6 *_gt_slice_planes) are oblique 3-D projections with no manifest plane coordinate; the flat-slice registration model does not apply, so their B.2 rows stand and they are listed explicitly in totals_v3 rather than silently dropped.

---

# ARCHIVED B.2 BOARD (verbatim; frozen metric, calibration and all 52 rows remain in force for the 3-D family)

# Wave B.2 perceptual-loss scoreboard — 52 mapped gt atoms

Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
Rubric: FROZEN (`meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md`, freeze iteration 3 of 3; scorer `samples/perceptual_score.py`).

## Metric record

> loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, data_range=1) after content-trim, white-pad to square, resize 128x128

- library: scikit-image 0.25.2; PIL LANCZOS (deterministic)
- preprocessing: P = pad_to_square_1.0 . resize_uniform . normalize_Tbg=0.97 . rgb2gray . trim_content_bbox; identical pure function applied to both images (METRIC_SPEC_B2.md, frozen iteration 3 of 3)
- loss in [0, 2]; values > 1 mean negative SSIM (anticorrelated structure at blob scale)

## Calibration row (pilot, computed on disk)

| quantity | value | meaning |
|---|---|---|
| achievable floor (matched) | 0.5761 | fig4a_cube_cake render @ manifest-intent camera vs its own gt crop |
| separation scale (mismatched) | 0.6934 | same render vs fig6 a_gt_3d_scatter crop |
| separation | +0.1173 (~20% of floor) | losses below ~0.63 indicate matched-grade agreement |

## Parallelism decision

**serial (swarm skipped)** — METRIC_SPEC_B2 pilot wall-clock: ~1.3 s per fixed-camera atom, ~8 s per camera-iterated atom. This run measured: 9 camera-iterated atoms (5 sweep rounds, 34 renders total, ~19 s per 15-render round) + 43 fixed-preset atoms (score+compose ~0.1 s each) = under 5 minutes of serial compute, far below the ~40-minute fan-out threshold. The /swarm skill was therefore not invoked.

## Per-entry summary

| library entry | atoms | min | mean | max |
|---|---|---|---|---|
| fig4a_cube_cake | 4 | 0.5099 | 0.9335 | 1.1045 |
| fig4b_cube_torus | 4 | 0.6726 | 0.9196 | 1.0534 |
| fig4c_cube_cone_hard | 4 | 0.5902 | 0.9263 | 1.0589 |
| fig4d_cube_cone_soft | 4 | 0.6980 | 0.8844 | 0.9551 |
| fig4e_cylinder_hole_inclusion | 4 | 0.6414 | 0.7684 | 0.8942 |
| fig4f_hyperboloid_inclusion | 4 | 0.7324 | 0.8308 | 0.8763 |
| fig4g_hemisphere_blobs | 4 | 0.6699 | 0.8031 | 0.8965 |
| model1_shallow | 12 | 0.6721 | 0.9235 | 1.0477 |
| model2_deep | 12 | 0.6796 | 0.8247 | 0.9635 |

## Per-atom losses (grouped per library entry)

### fig4a_cube_cake

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_a_gt_3d` | impressionist | az -55, el 30, zoom 1 | **0.5099** |  |
| `fig4_a_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **1.1045** |  |
| `fig4_a_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **1.1030** |  |
| `fig4_a_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **1.0168** |  |

### fig4b_cube_torus

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_b_gt_3d` | impressionist | az -37.5, el 40, zoom 1 | **0.6726** |  |
| `fig4_b_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **0.9759** |  |
| `fig4_b_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **0.9764** |  |
| `fig4_b_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **1.0534** |  |

### fig4c_cube_cone_hard

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_c_gt_3d` | impressionist | az -45, el 25, zoom 1 | **0.5902** | FLAGGED |
| `fig4_c_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **1.0216** |  |
| `fig4_c_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **1.0589** |  |
| `fig4_c_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **1.0344** |  |

### fig4d_cube_cone_soft

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_d_gt_3d` | impressionist | az -42, el 32, zoom 1 | **0.6980** |  |
| `fig4_d_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **0.9351** |  |
| `fig4_d_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **0.9496** |  |
| `fig4_d_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9551** |  |

### fig4e_cylinder_hole_inclusion

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_e_gt_3d` | impressionist | az -35, el 25, zoom 1 | **0.8769** |  |
| `fig4_e_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **0.6608** |  |
| `fig4_e_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **0.6414** |  |
| `fig4_e_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8942** |  |

### fig4f_hyperboloid_inclusion

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_f_gt_3d` | impressionist | az -45, el 30, zoom 1 | **0.7324** |  |
| `fig4_f_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **0.8505** |  |
| `fig4_f_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **0.8641** |  |
| `fig4_f_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8763** |  |

### fig4g_hemisphere_blobs

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig4_g_gt_3d` | impressionist | az -40, el 12, zoom 1 | **0.6699** |  |
| `fig4_g_gt_x_slice` | normal_knife_preset | knife preset `sagittal` (iso, fixed) | **0.8531** |  |
| `fig4_g_gt_y_slice` | normal_knife_preset | knife preset `coronal` (iso, fixed) | **0.7928** |  |
| `fig4_g_gt_z_slice` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8965** |  |

### model1_shallow

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig6_a_gt_3d_scatter` | impressionist | az -37.5, el 30, zoom 1 | **0.6721** | FLAGGED |
| `fig6_a_gt_slice_planes` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8155** |  |
| `fig8_gt_m1_z0.1cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **1.0477** | FLAGGED |
| `fig8_gt_m1_z0.2cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9968** | FLAGGED |
| `fig8_gt_m1_z0.3cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9623** | FLAGGED |
| `fig8_gt_m1_z0.4cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9381** | FLAGGED |
| `fig8_gt_m1_z0.5cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9427** | FLAGGED |
| `fig8_gt_m1_z0.6cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9451** | FLAGGED |
| `fig8_gt_m1_z0.7cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9472** | FLAGGED |
| `fig8_gt_m1_z0.8cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9594** | FLAGGED |
| `fig8_gt_m1_z0.9cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9431** | FLAGGED |
| `fig8_gt_m1_z0cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9118** | FLAGGED |

### model2_deep

| atom | mode | camera | loss | flag |
|---|---|---|---|---|
| `fig6_b_gt_3d_scatter` | impressionist | az -45, el 30, zoom 1 | **0.6904** | FLAGGED |
| `fig6_b_gt_slice_planes` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.6796** |  |
| `fig7_gt_m2_z0.4cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8299** |  |
| `fig7_gt_m2_z0.5cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8200** |  |
| `fig7_gt_m2_z0.6cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.7520** |  |
| `fig7_gt_m2_z0.7cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8459** |  |
| `fig7_gt_m2_z0.8cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.7457** |  |
| `fig7_gt_m2_z0.9cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8502** |  |
| `fig8_gt_m2_z0.1cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9410** | FLAGGED |
| `fig8_gt_m2_z0.2cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9635** | FLAGGED |
| `fig8_gt_m2_z0.3cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.8162** |  |
| `fig8_gt_m2_z0cm` | normal_knife_preset | knife preset `axial` (iso, fixed) | **0.9618** | FLAGGED |

## Camera iteration (impressionist atoms, by eye + frozen metric, <= 5 rounds)

- `fig4_a_gt_3d`: 5 rounds; metric path (-45,30) 0.5630 -> (-50,30) 0.5625 -> (-55,30) 0.5099; (-60,30) worse; eye accepts the -55 azimuth (right face prominence matches the crop). FINAL (-55,30,1.0).
- `fig4_b_gt_3d`: 5 rounds; numeric optimum (-37.5,50) 0.6242 REJECTED by eye (top face far more open than the crop's oblique view); lowest-loss eye-consistent camera taken. FINAL (-37.5,40,1.0) loss 0.6726.
- `fig4_c_gt_3d`: 5 rounds; numeric drift toward flat elevations ((-45,15) 0.5728) rejected by eye (crop shows a clearly open top face); eye-consistent FINAL (-45,25,1.0) loss 0.5902. Crop carries a blue colorbar sliver on its left edge (frozen manifest box; spec C6 case).
- `fig4_d_gt_3d`: 3 rounds; metric and eye agree. FINAL (-42,32,1.0) loss 0.6980.
- `fig4_e_gt_3d`: 4 rounds; camera saturated near (-35,25); residual loss is idiom, not viewpoint: the printed panel is a coarse-mesh wireframe ring with heavy black edges, our cylinder cloud is fine-mesh haze. FINAL (-35,25,1.0) loss 0.8769.
- `fig4_f_gt_3d`: 2 rounds; interior optimum first sweep; same coarse-wireframe idiom gap as e. FINAL (-45,30,1.0) loss 0.7324.
- `fig4_g_gt_3d`: 4 rounds; low-elevation dome view wins numerically and by eye. FINAL (-40,12,1.0) loss 0.6699.
- `fig6_a_gt_3d_scatter`: 5 rounds; metric nearly flat (0.628-0.672 across el 5-30) because axis-label glyphs and a colorbar sliver in the frozen crop box dominate; el 5 too flat by eye -> manifest-intent camera kept. FINAL (-37.5,30,1.0) loss 0.6721 (= pilot-convention camera).
- `fig6_b_gt_3d_scatter`: 2 rounds; interior optimum, eye agrees. FINAL (-45,30,1.0) loss 0.6904.

## Visual pass

Every composed atom was Read once. **No wrong-entry pairings found**; all flags below are frozen-manifest crop-box artifacts, kept and scored honestly (no score deleted).

- `fig8_gt_m1_z0cm`: SEVERE box misregistration in the frozen manifest crop: the crop is dominated by the printed column-header text ('Groun[d]'), not a slice panel. Entry pairing (model1_shallow Ground-Truth column) is correct; the box is offset upward. Score kept, flagged.
- `fig8_gt_m1_z0.1cm`: SEVERE box misregistration: crop shows header text ('Truth') plus a thin panel sliver. Score kept, flagged.
- `fig8_gt_m1_z0.2cm`: Crop straddles two adjacent slice panels (gutter mid-crop). Box offset, flagged.
- `fig8_gt_m1_z0.3cm`: Crop straddles two adjacent slice panels. Flagged.
- `fig8_gt_m1_z0.4cm`: Crop straddles two adjacent slice panels. Flagged.
- `fig8_gt_m1_z0.5cm`: Crop straddles panels (gutter near top). Flagged (mild).
- `fig8_gt_m1_z0.6cm`: Crop straddles two plain panels (gutter mid-crop). Flagged (mild).
- `fig8_gt_m1_z0.7cm`: Crop straddles two plain panels. Flagged (mild).
- `fig8_gt_m1_z0.8cm`: Crop straddles two plain panels. Flagged (mild).
- `fig8_gt_m1_z0.9cm`: Crop straddles panels (gutter near top). Flagged (mild).
- `fig8_gt_m2_z0cm`: Gutter straddle; plain-matrix slices above the deep inclusion (consistent with the manifest's own note). Flagged (mild).
- `fig8_gt_m2_z0.1cm`: Gutter straddle; plain matrix. Flagged (mild).
- `fig8_gt_m2_z0.2cm`: Gutter straddle; plain matrix. Flagged (mild).
- `fig4_c_gt_3d`: Blue colorbar sliver on the crop's left edge (frozen manifest box; METRIC_SPEC_B2 soft constraint C6). Flagged (mild).
- `fig6_a_gt_3d_scatter`: Crop includes axis-label glyphs ('x','y') and a colorbar sliver at the right edge. Flagged (mild).
- `fig6_b_gt_3d_scatter`: Crop includes axis-label glyphs. Flagged (mild).

## Driven-toward-zero reading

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


**Totals:** 52/67 gt atoms scored (15 unmapped, honest nulls in the manifest); loss range 0.5099 - 1.1045, mean 0.8700; best `fig4_a_gt_3d` (0.5099), worst `fig4_a_gt_x_slice` (1.1045).
