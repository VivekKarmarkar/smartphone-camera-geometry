# Wave B Paper-Replica Approximation Table

Grounding source: Xiang et al., "Tactile Elastography," IEEE T-RO vol. 41, 2025
(`papers/10.1109_tro.2025.3577024.pdf`). Figures extracted via the
`/extract-figures-from-paper` skill into
`meta/build-rung-3-vl-wave-b-rs8dxo/figures/` (15/15 figures, zero missing).
Primary imagery: `tactile_elastography_fig4.png`, `tactile_elastography_fig5.png`
(printed page 3728 / raw page 7), panel crops `gt_a.png` … `gt_g.png`,
`panel_fig5_left3x.png`. Caption text cross-checked against the read-only
`tactile_elastography_reconstruction/tactile_elastography_page7_raw.txt`.

## Paper-stated anchors (NOT approximations)

| Quantity | Value | Citation |
|---|---|---|
| Lower modulus bound `el` | 0.001 MPa = 1e3 Pa | printed p. 3727 (PDF p. 6), Sec. IV-A-1 "el = 0.001 MPa" |
| Upper modulus bound `eu` | 100 MPa = 1e8 Pa | printed p. 3727 (PDF p. 6), Sec. IV-A-1 "eu = 100 MPa" |
| Initial / background modulus | uniform 0.2 MPa = 2e5 Pa | printed p. 3727 (PDF p. 6), Sec. IV-A-1 |
| Bottom boundary condition | `kc = 1000` "to ensure rigid attachment of the nodes at the bottom of the models" | printed p. 3727 (PDF p. 6), Sec. IV-A-1 |
| Homogeneous-cube study moduli | 5 / 7.5 / 10 MPa (Fig. 3 credibility study, NOT Fig. 4 inclusions) | printed p. 3726–3727 (PDF p. 6) |
| Fig. 4 panel identities | cake / torus / hard cone / softer cone / cylinder+hole+inclusion / hyperboloid+inclusion / hemisphere distributed | printed p. 3728 / raw page 7, Fig. 4 caption |
| Fig. 5 panel identities | heterogeneous cubes (a),(b); heterogeneous hemisphere (c) | printed p. 3728 / raw page 7, Fig. 5 caption |
| Slice-plane labels | e.g. z=0.8 cm, y=0.0 cm, x=−0.15 cm (per panel, listed below) | printed p. 3728 / raw page 7, Fig. 4/5 subplot titles |
| Colorbar ranges | Fig. 4(a)–(c): 0.001–4 MPa; Fig. 4(d): 0.001–0.15 MPa; Fig. 4(e)–(g): 0.001–2 MPa; Fig. 5: 0.001–1.5 MPa | printed p. 3728 / raw page 7, Fig. 4/5 colorbars |
| Colormap-range caveat | "We also adjusted the range of the color map to better visualize the scalar map for different comparisons." | printed p. 3728 / raw page 7, Sec. IV-B |

## Project clamp conventions (replica side)

- Validator floor 1e3 Pa, ceiling 1e6 Pa, contrast cap 100x (Wave A / `ceiling_validator` convention).
- Paper background 0.2 MPa = 2e5 Pa is WITHIN the ceiling; paper-figure inclusion values ~1.5–4 MPa
  and the 5/7.5/10 MPa text examples EXCEED 1e6 Pa and clamp to 1e6 Pa with
  requested-vs-applied provenance (by design, not an error).
- Holes: tetgen fills cavities → holes are modeled as near-zero-E regions at the 1e3 Pa floor
  (project convention, verified in `hetero_tests/test5.py`).
- fig4e special rule: the hole sits at the 1e3 Pa floor, which anchors the 100x contrast cap →
  ALL fig4e moduli are designed inside [1e3, 1e5] Pa.

Cross-panel scale note (approximation:true, printed p. 3728 / raw page 7): each
subplot is independently fit-to-width, so absolute sizes come only from the
slice-plane coordinate labels plus within-subplot aspect ratios (pixel-measured;
e.g. cylinder side view w/h = 3.70, hemisphere half-disk w/h = 2.00).

---

## fig4a_cube_cake — cube + hard two-tier-cake inclusion (Fig. 4a)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | cube, side 0.020 m, centered at origin, z ∈ [−0.010, +0.010] m | **true** | side inferred from slice labels z=0.8 cm, x=0.0 cm, y=0.0 cm and x=−0.15 cm (panels c/d) requiring span ⊇ [−1,1] cm; printed p. 3728 / raw page 7. "Cube" itself: caption, not approximation |
| Inclusion shape | two-tier cake = union of 2 coaxial z-cylinders | false (caption: "hard two-tier cake-shaped inclusion") | printed p. 3728 / raw page 7 |
| Bottom tier | radius 0.005 m, height 0.0045 m, z ∈ [−0.001, +0.0035] m, axis (0,0,1) through (0,0) | **true** | gt_a.png: y=0.0 slice blob spans ≈ middle 50% of width, upper-middle height; printed p. 3728 |
| Top tier | radius 0.003 m, height 0.005 m, z ∈ [+0.0035, +0.0085] m, axis (0,0,1) through (0,0) | **true** | gt_a.png: z=0.8 cm slice shows small (~0.3 cm radius) blob → top tier crosses z=0.8 cm; printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa (no clamp) | false (0.2 MPa stated) | printed p. 3727 |
| E inclusion | requested 3e6 Pa, applied 1e6 Pa (CLAMP, ceiling) | **true** (salmon on 0.001–4 MPa colorbar read as ~3 MPa) | printed p. 3728 / raw page 7 |
| Placement | inclusion centered laterally, upper half of cube (top tier within 1.5 mm of top face) | **true** | gt_a.png; printed p. 3728 |
| Bottom BC | bottom face z = −0.010 m fixed (paper: kc=1000 rigid bottom attachment) | false (BC stated; mapping to fixed-face is replica convention) | printed p. 3727 |

## fig4b_cube_torus — cube + hard torus inclusion (Fig. 4b)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | cube, side 0.020 m, centered at origin | **true** | same inference as fig4a; printed p. 3728 |
| Inclusion shape | torus, axis (0,0,1) | false (caption: "hard torus"); axis **true** (z=0.6 cm slice is a full annulus) | printed p. 3728 / raw page 7 |
| Torus params | center (0, 0, +0.005) m; major R = 0.006 m; minor r = 0.003 m | **true** | gt_b.png pixel measure: annulus outer dia ≈ 0.94 of cube width → R+r ≈ 0.009 m; hole dia ≈ 1/3 outer → R−r ≈ 0.003 m; tube lobes in y=0.0 slice ≈ 0.0056 m tall → r ≈ 0.003 m; z=0.6 cm full annulus → |0.6 cm − z_c| < r → z_c ≈ 0.5 cm; printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa (no clamp) | false | printed p. 3727 |
| E inclusion | requested 3e6 Pa, applied 1e6 Pa (CLAMP, ceiling) | **true** (salmon on 0.001–4 MPa colorbar) | printed p. 3728 |
| Placement | torus coaxial with cube vertical axis, upper half (tube top at z ≈ +0.8 cm) | **true** | gt_b.png; printed p. 3728 |
| Bottom BC | bottom face z = −0.010 m fixed | false (kc=1000 stated) | printed p. 3727 |

## fig4c_cube_cone_hard — cube + hard cone inclusion (Fig. 4c)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | cube, side 0.020 m, centered at origin | **true** | slice x=−0.15 cm requires x-span ∋ −0.15; printed p. 3728 |
| Inclusion shape | cone, apex UP | false (caption: "hard cone"); apex-up orientation **true** | gt_c.png: y=0.1 cm slice triangle apex up; 3D inset cone apex up; printed p. 3728 |
| Cone SDF params | apex (0, +0.0005, +0.007) m; axis (0,0,−1) (apex→base); height 0.009 m (base plane z = −0.002 m); base radius 0.0045 m; half-angle atan(0.0045/0.009) = 26.6° | **true** | gt_c.png: triangle base ≈ 0.9 cm wide, ≈ 0.9 cm tall; z=0.6 cm slice small blob → apex above 0.6 cm; slices y=0.1 / x=−0.15 → axis near (0, +0.05~0.1 cm); printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa (no clamp) | false | printed p. 3727 |
| E inclusion | requested 1.5e6 Pa, applied 1e6 Pa (CLAMP, ceiling) | **true** (pale blue-white on 0.001–4 MPa colorbar read as ~1.5 MPa — visibly milder than the salmon of (a)/(b) but caption says "hard") | printed p. 3728 |
| Placement | cone centered laterally (slight +y offset ≈ 0.5–1 mm), mid-to-upper cube | **true** | gt_c.png; printed p. 3728 |
| Bottom BC | bottom face z = −0.010 m fixed | false (kc=1000 stated) | printed p. 3727 |

## fig4d_cube_cone_soft — cube + softer cone inclusion (Fig. 4d)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | cube, side 0.020 m, centered at origin | **true** | same as fig4c; printed p. 3728 |
| Inclusion shape & SDF params | SAME cone as fig4c: apex (0, +0.0005, +0.007) m, axis (0,0,−1), height 0.009 m, base radius 0.0045 m, half-angle 26.6° | **true** (identical slice labels z=0.6 / y=0.1 / x=−0.15 as (c); caption parallelism "cube with a softer cone"; GT blue blob shows small placement jitter vs (c) that is below approximation resolution) | printed p. 3728 / raw page 7 |
| E background | requested 2e5 Pa, applied 2e5 Pa (no clamp) | **true** (GT background saturates the red end of the 0.001–0.15 MPa display colorbar; taken as the stated 0.2 MPa initial value with display range clipped per the paper's colormap-range caveat) | printed p. 3727 + p. 3728 |
| E inclusion | requested 2e4 Pa, applied 2e4 Pa (no clamp; contrast 10x ≤ 100x cap) | **true** (deep blue on 0.001–0.15 MPa colorbar read as ~0.02 MPa) | printed p. 3728 |
| Placement | as fig4c | **true** | printed p. 3728 |
| Bottom BC | bottom face z = −0.010 m fixed | false (kc=1000 stated) | printed p. 3727 |

## fig4e_cylinder_hole_inclusion — cylinder + hole AND inclusion (Fig. 4e)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | upright cylinder, radius 0.055 m, height 0.032 m, base at z = 0 | **true** | side-view (x=0.0 cm) aspect w/h = 3.70 (pixel-measured) → 2R ≈ 3.7·H; slice z=3.0 cm inside body → H > 3 cm → H ≈ 3.2 cm, R ≈ 5.5–5.9 cm; printed p. 3728 |
| Hole | vertical through-hole, coaxial cylinder, radius 0.027 m, center axis (0,0); modeled as material region at the 1e3 Pa validator floor (tetgen fills cavities — project convention) | **true** (hole presence: caption, false; radius/coaxial placement from dark band ≈ 0.52 of diameter in y=0.0 slice, full height) | printed p. 3728 / raw page 7 |
| Inclusion | sphere, center (+0.044, 0, +0.024) m, radius 0.009 m — touching the lateral wall near the top face | **true** | z=3.0 cm slice: salmon blob at right rim (x ≈ +0.8R, y ≈ 0); y=0.0 slice: blob at right end, upper half; printed p. 3728 |
| E design (CONTRAST-CAP ANCHOR) | hole at the 1e3 Pa floor anchors the 100x cap → ALL moduli designed inside [1e3, 1e5] Pa. Applied: hole 1e3 Pa; matrix 1e4 Pa; inclusion 1e5 Pa | design rule per task contract; ratios **true** | — |
| E requested (paper-derived) | hole 1e3 Pa (matches stated el floor — NOT an approximation); matrix 2e5 Pa (stated 0.2 MPa — NOT an approximation); inclusion 1.5e6 Pa (**true**, salmon on 0.001–2 MPa colorbar) | mixed, see left | printed p. 3727 (el, 0.2 MPa), p. 3728 (colorbar) |
| Provenance | requested (1e3, 2e5, 1.5e6) → applied (1e3, 1e4, 1e5): matrix and inclusion rescaled to honor the 100x cap against the hole floor while preserving ordering hole << matrix << inclusion | rescale is replica design, flagged | — |
| Bottom BC | bottom disk z = 0 fixed | false (kc=1000 stated) | printed p. 3727 |

## fig4f_hyperboloid_inclusion — hyperboloid + inclusion (Fig. 4f)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | one-sheet hyperboloid of revolution, axis z, r(z) = a·sqrt(1+(z/c)²), waist a = 0.018 m, c = 0.015 m, z ∈ [−0.020, +0.020] m (height 0.040 m, end radius ≈ 0.030 m) | **true** | y=0.0 silhouette w/h = 1.51 (pixel-measured) → 2·r_end/H ≈ 1.5; slice labels z=1.0 cm, x=1.0 cm anchor scale; waist/end ratio ≈ 0.6 from silhouette; printed p. 3728. "Hyperboloid": caption, false |
| Inclusion | sphere, center (0, 0, +0.005) m (at the waist, slightly above mid-height), radius 0.0075 m | **true** | y=0.0 slice: dark-red blob centered, slightly above center; z=1.0 cm slice: blob still visible (0.5+0.75 > 1.0 cm); printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa (no clamp) | false | printed p. 3727 |
| E inclusion | requested 2e6 Pa, applied 1e6 Pa (CLAMP, ceiling) | **true** (dark red at top of 0.001–2 MPa colorbar) | printed p. 3728 |
| Placement | inclusion on the axis at the waist | **true** | printed p. 3728 |
| Bottom BC | bottom circular face z = −0.020 m fixed | false (kc=1000 stated) | printed p. 3727 |

## fig4g_hemisphere_blobs — hemisphere, dome-up, distributed multi-blob inclusions (Fig. 4g)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | hemisphere, dome up, radius 0.040 m, flat base at z = 0 | **true** | y=0.0 and x=0.0 half-disk slices w/h = 2.00 exactly (pixel-measured → true hemisphere); slice z=3.0 cm inside → R > 3 cm → R ≈ 4 cm; printed p. 3728. "Hemisphere", dome-up: caption + inset, false |
| Inclusions | 3 spherical blobs (count from 3D inset + slice coverage) | **true** (caption says only "distributed inclusions", plural) | printed p. 3728 / raw page 7 |
| Blob 1 | center (−0.005, +0.010, +0.028) m, r = 0.0065 m | **true** | z=3.0 cm slice upper-left blob; also crosses x=0.0 slice near dome top; printed p. 3728 |
| Blob 2 | center (−0.007, −0.010, +0.027) m, r = 0.0075 m | **true** | z=3.0 cm slice lower-left (larger) blob; printed p. 3728 |
| Blob 3 | center (−0.004, +0.001, +0.013) m, r = 0.006 m | **true** | y=0.0 slice blob left-of-center at mid-height; printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa (no clamp) | false | printed p. 3727 |
| E blobs (all 3) | requested 2e6 Pa, applied 1e6 Pa (CLAMP, ceiling) | **true** (dark red at top of 0.001–2 MPa colorbar) | printed p. 3728 |
| Placement | blobs clustered in upper hemisphere (2 near z ≈ 2.8 cm, 1 mid-depth); all interior (center+r < R envelope) | **true** | printed p. 3728 |
| Bottom BC | flat circular base z = 0 fixed | false (kc=1000 stated) | printed p. 3727 |

## fig5a_hetero_cube1 — heterogeneous cube 1 (Fig. 5a)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | cube, side 0.020 m, centered at origin (slice label x=0.05 cm) | **true** | consistent with Fig. 4 cubes; slice x=0.05 cm; printed p. 3728 / raw page 7 |
| Material model | smooth heterogeneous field = background + 6 Gaussian/sphere blobs (paper gives NO analytic field; GT is a random-looking smooth distribution on a jet 0.001–1.5 MPa colorbar) | **true** (entire blob parameterization is replica design) | printed p. 3728 / raw page 7 |
| Blob table (center m / radius m / E_req Pa → E_applied Pa) | b1 (+0.003,−0.002,+0.006)/0.0045/1.5e6→1e6 (CLAMP); b2 (−0.006,+0.005,+0.001)/0.004/6e5→6e5; b3 (+0.006,−0.006,−0.004)/0.004/4e5→4e5; b4 (−0.003,−0.005,+0.007)/0.0035/8e5→8e5; b5 (+0.002,+0.006,−0.007)/0.0045/5e4→5e4 (soft pocket); b6 (−0.007,−0.002,−0.006)/0.0035/1e5→1e5 | **true** (all) | hot region near top-center of x=0.05 cm GT slice motivates b1; rest chosen to span the displayed 0.001–1.5 MPa range; printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa | false (0.2 MPa stated initial) | printed p. 3727 |
| Contrast check | applied min 5e4, max 1e6 → 20x ≤ 100x cap; max clamped from 1.5e6 (colorbar top) | mixed | printed p. 3728 |
| Bottom BC | bottom face z = −0.010 m fixed | false (kc=1000 stated) | printed p. 3727 |

## fig5b_hetero_cube2 — heterogeneous cube 2 (Fig. 5b)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | cube, side 0.020 m, centered at origin (slice label x=0.2 cm) | **true** | printed p. 3728 / raw page 7 |
| Material model | background + 6 blobs, DIFFERENT arrangement from fig5a (paper shows a visibly different random field) | **true** (entire parameterization replica-designed) | printed p. 3728 |
| Blob table (center m / radius m / E_req Pa → E_applied Pa) | b1 (−0.004,+0.003,−0.005)/0.0045/1.5e6→1e6 (CLAMP); b2 (+0.005,−0.004,+0.005)/0.004/7e5→7e5; b3 (+0.006,+0.006,−0.002)/0.0035/9e4→9e4; b4 (−0.005,−0.006,+0.003)/0.004/3e5→3e5; b5 (0.000,+0.001,+0.0075)/0.003/5e4→5e4; b6 (+0.001,−0.007,−0.007)/0.0035/5e5→5e5 | **true** (all) | printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa | false | printed p. 3727 |
| Contrast check | applied min 5e4, max 1e6 → 20x ≤ 100x cap | mixed | printed p. 3728 |
| Bottom BC | bottom face z = −0.010 m fixed | false (kc=1000 stated) | printed p. 3727 |

## fig5c_hetero_hemisphere — heterogeneous hemisphere, dome-up (Fig. 5c)

| Field | Value | approximation | Citation / basis |
|---|---|---|---|
| Outer geometry | hemisphere, dome up, radius 0.040 m, flat base at z = 0 (slice label x=−0.0 cm) | **true** (radius reused from fig4g; Fig. 5c gives no independent scale) | printed p. 3728 / raw page 7 |
| Material model | background + 5 blobs (smooth heterogeneous field, jet 0.001–1.5 MPa colorbar) | **true** (entire parameterization replica-designed) | printed p. 3728 |
| Blob table (center m / radius m / E_req Pa → E_applied Pa) | b1 (+0.010,+0.005,+0.025)/0.008/1.2e6→1e6 (CLAMP); b2 (−0.015,−0.005,+0.015)/0.009/6e5→6e5; b3 (+0.005,−0.015,+0.010)/0.008/8e4→8e4; b4 (−0.005,+0.015,+0.020)/0.007/3e5→3e5; b5 (0.000,0.000,+0.008)/0.009/1.5e5→1.5e5 | **true** (all) | printed p. 3728 |
| E background | requested 2e5 Pa, applied 2e5 Pa | false | printed p. 3727 |
| Contrast check | applied min 8e4, max 1e6 → 12.5x ≤ 100x cap | mixed | printed p. 3728 |
| Bottom BC | flat circular base z = 0 fixed | false (kc=1000 stated) | printed p. 3727 |

---

## Global provenance notes

1. Every dimension in meters above is figure-derived (subplot slice labels +
   pixel aspect ratios) — the paper text states NO absolute dimensions for the
   Fig. 4/5 models ("unit cube" appears only for the Fig. 3 / Fig. 6 design-factor
   models, printed p. 3726/3728). All flagged approximation:true.
2. Every inclusion E value above is colorbar-derived (diverging/jet colormap
   position read by eye) — the paper text states NO per-inclusion moduli for
   Fig. 4/5. All flagged approximation:true. The stated values are only:
   el = 0.001 MPa, eu = 100 MPa, initial 0.2 MPa (printed p. 3727), and the
   Fig. 3 study's 5/7.5/10 MPa (printed p. 3726–3727) — the latter exceed the
   project 1e6 Pa ceiling and would clamp with requested-vs-applied provenance.
3. Clamps: fig4a/b/c/f/g inclusions and the fig5a/b/c hottest blobs clamp at the
   1e6 Pa ceiling; fig4d has no clamp; fig4e is fully redesigned into
   [1e3, 1e5] Pa per the contrast-cap anchor rule.
4. Bottom BC for all entries replicates the paper's kc = 1000 rigid bottom
   attachment (printed p. 3727) as a fixed bottom face/base; the fixed-face
   mapping itself is a replica convention.
5. Nothing in this table was invented silently: caption-stated facts are marked
   approximation:false; everything else carries approximation:true with the
   page citation (printed p. 3728 / raw page 7 unless otherwise noted).
