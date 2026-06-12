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
