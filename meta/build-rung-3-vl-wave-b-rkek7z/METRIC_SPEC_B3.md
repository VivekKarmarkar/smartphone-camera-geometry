# METRIC_SPEC_B3 — slice-registration metric-prep addendum (Wave B.3, prep v2)

Formal decomposition (via /formal-decompose) of the registered-slice scoring
prep. This addendum EXTENDS the frozen baseline rubric
`meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md` — that file is never
edited; everything it freezes (the SSIM core, the F1–F6 values, the atom
layout, the calibration row) remains in force. B.3 adds ONE thing: a
registration-aware preprocess variant **P2** for flat in-plane cross-section
(slice) atoms, replacing the generic trim/pad prep of B.2 with a
content-bbox-to-physical-frame registration. FROZEN BEFORE any prep code was
written; the implementation (`samples/slice_prep_v2.py`, NEW additive module)
is a transcription of this spec. `samples/perceptual_score.py` stays
byte-identical; its frozen constants and SSIM call convention are IMPORTED,
never re-declared and never modified.

Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

Settled inputs this spec is built on:

- **(i) Phase-1 square-tile finding.** The ~34x17 px (2:1) fig7 gt boxes of
  B.2 were misregistered half-tiles, not evidence of non-square printed
  thumbnails. A luminance gutter scan of the fig7 ground-truth column (x band
  214–240) measures six square ~34x34 px tiles spanning y 40–245 at a 34.2 px
  pitch (tile x-extent exactly [210, 244]); the B.2 boxes had compressed all
  six rows into y 40–140 at a 16.7 px pitch, capturing half a tile each. The
  same diagnosis holds for the fig8 segment of the printed grid. The printed
  thumbnails are therefore genuinely square, consistent with the square
  cross-section of the unit-cube domain. Consequence: the slice-panel crop
  frame is an aspect-preserving 1:1 map of the square domain cross-section —
  **no anisotropic scaling term in the content-bbox-to-crop affine model**.
- **(ii) Baseline rubric:** the frozen B.2 spec named above (extended here).
- **(iii) Repaired crops:** `perceptual_loss/crops_b3/` (read-only inputs;
  depth-stack tiles measure 34 x 33–35 px, JPEG-degraded).
- **(iv) Empirical LUT evidence:**
  `meta/build-rung-3-vl-wave-b-rkek7z/COLORMAP_EVIDENCE.md` and its
  deliverable `lut_gt_slices_shared.npy` (same directory).

---

## THE V2 METRIC ONE-LINER (printed verbatim in every v2 slice atom header)

> loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, data_range=1) after content-bbox registration to the common physical grid, long side 128 (slice prep v2)

The SSIM core inside this line is bit-for-bit the B.2 freeze (F1 T_bg=0.97,
F2 S=128, F3 win=31, F4 gray, F5 uniform, F6 trim retained as the bbox
detector). Only the prep between trim and SSIM changes: registration to a
physically indexed grid instead of pad-to-square.

---

## Sub-problem V2 — registered slice scoring: P2(A), P2(B) -> common grid; loss = 1 - SSIM

### Step 1: Variables

| Variable | Type | Value / Formula | Source |
|---|---|---|---|
| `A_raw` | DYNAMIC | rendered flat in-plane elastic-modulus cross-section: RGB, square pixels, white outside-domain background, empirical-LUT colors (see LUT section) | render driver, `perceptual_loss/renders_b3/` |
| `B_raw` | DYNAMIC | printed gt slice tile crop, h_B x w_B px (depth stack: 34 x 33–35), JPEG-degraded, unknown content offset inside the box | `perceptual_loss/crops_b3/` (read-only) |
| `Ω` | COMPUTED per atom | physical cross-section rectangle [0, W] x [0, H] cm from the entry geometry spec; depth-stack atoms: W = H = 1 cm (`samples/specs/model{1,2}_*.json`, `size_m` = [0.01]^3) | entry spec |
| `α_phys` | COMPUTED | W / H, default 1.0 (square cross-section); legal range bounded by C4 | entry spec / caller |
| `T_bg` | CONSTANT (inherited F1) | 0.97 — content iff min(R,G,B) < T_bg | imported from `samples/perceptual_score.py` |
| `S` | CONSTANT (inherited F2) | 128 — common-grid length of the LONG physical side | imported |
| `(S_y, S_x)` | COMPUTED | α_phys >= 1: (round(S/α_phys), S); else (S, round(S·α_phys)) — physical aspect preserved on the grid | this spec |
| `win_size`, `gaussian_weights`, `data_range`, `channel_mode` | CONSTANT (inherited F3/F5/HARD/F4) | 31, False, 1.0, gray — the frozen SSIM core | imported |
| `bbox(I)` | COMPUTED | tight bounding box of pixels with min-channel < T_bg (identical detector to B.2) | `slice_prep_v2.content_bbox` |
| `ρ` | COMPUTED | (w_c / h_c) / α_phys — registration-consistency ratio of the measured content bbox against the physical model | `slice_prep_v2.prep_slice` |
| `RHO_MAX` | CONSTANT (NEW, prep-model) | 1.25 — guard bound on max(ρ, 1/ρ); derivation in C3 | this spec |
| `MIN_CONTENT_PX` | CONSTANT (NEW, prep-model) | 8 — minimum bbox side in native px | this spec |
| `loss` | COMPUTED | 1 - SSIM(P2(A), P2(B)) | `slice_prep_v2.score_slice` |

The NEW constants are prep-model guards, not SSIM free parameters: they gate
inputs (raise on model violation), they never tune the score. The B.2 FREE
parameter table is NOT reopened.

### Step 2: Constraints (content-bbox alignment + aspect handling)

1. **HARD — edge correspondence (the registration constraint).** In both
   domains the background outside Ω is near-white (render: white canvas;
   print: white page/gutter), so the four edges of bbox(A) and bbox(B) are
   images of the four boundary lines of ∂Ω (x=0, x=W, y=0, y=H). P2 maps
   edge to edge exactly: left↔x=0, right↔x=W, top↔top boundary, bottom↔bottom
   boundary. This fixes 4 dof per image (2 translation + 2 per-axis scale)
   and removes the unknown content offset BY CONSTRUCTION — no search, no
   estimated registration parameters. Enforced by: crop-to-bbox then
   resize-to-grid in `prep_slice`.
2. **HARD — isotropy of the model (settled fact i).** The printed tile frame
   is an aspect-preserving 1:1 image of the square (generally: known-aspect)
   domain cross-section; the affine model F_B contains NO anisotropic scaling
   term. The measured bbox deviation from the model aspect (repaired crops:
   ratio <= 34/33 ≈ 1.03) is box-snap / JPEG-edge discretization noise, ±1–2
   px per edge. The per-axis bbox→grid resize is therefore registration of
   the SAME physical rectangle absorbing edge-measurement noise — not content
   distortion — and its implicit anisotropy is bounded by C3.
3. **HARD — registration-consistency guard.** max(ρ, 1/ρ) <= RHO_MAX = 1.25,
   ρ = (w_c/h_c)/α_phys. Violation raises `SlicePrepError` — the input
   violates the registration model and must not be scored (never silently
   stretch). Derivation of 1.25: observed snap noise ratio ≈ 1.03; the known
   failure mode (B.2 half-tile, 34x17) gives 2.0; in log scale 1.25 sits
   ≈ 7.5x above the noise and ≈ 3.1x below the failure. The B.2
   misregistration thus becomes an EXCEPTION in v2, not a quietly wrong loss.
4. **HARD — SSIM window legality on the common grid.** win_size = 31 <=
   min(S_x, S_y), i.e. α_phys (or 1/α_phys) <= S/win_size = 128/31 ≈ 4.13.
   Enforced by assert in `grid_shape` / `score_slice`. Depth-stack atoms:
   α_phys = 1, grid exactly 128 x 128.
5. **HARD — resample-then-score order.** Registration resampling to the
   common grid happens BEFORE SSIM; SSIM is never computed at crop-native
   resolution. Rationale: (a) a 33-px tile with win=31 leaves a 3x3 valid
   field — statistically meaningless; (b) downsampling the render to tile
   scale instead would discard the registration frame. Upscale factor for the
   depth stack ≈ 128/34 ≈ 3.8, shared across the whole stack, so win=31 on
   the common grid corresponds to ≈ 8.2 px at tile-native scale — exactly the
   blob-scale structure the B.2 freeze iteration 3 selected win=31 for.
   LANCZOS on the upscale is deterministic; its ringing on JPEG-degraded
   tiles is identical-by-construction across the stack (same factor, same
   kernel) and symmetric in rank impact.
6. **HARD — symmetric treatment (inherits B.2 C3).** Both images pass through
   the IDENTICAL pure function P2; no per-image hand-tuning.
7. **HARD — scoring-only transforms (inherits B.2 C4).** Gray/trim/registration
   exist only inside the scorer; composed atoms display ORIGINAL pixels.
8. **HARD — frozen core untouched.** All SSIM call parameters are IMPORTED
   from `samples/perceptual_score.py` (byte-frozen, single source of truth);
   v2 introduces no new free parameters into the SSIM call.
9. **SOFT — residual sliver.** A <=1 px white gutter inside the box is
   removed by the bbox detector itself; a <=1 px dark sliver of a neighboring
   tile extends the bbox at the edge-noise scale and is absorbed by C3.
   Mitigation lives in the repaired `crops_b3` boxes, not the scorer.
10. **HARD — degenerate-input guards.** Empty content mask, or bbox side <
    MIN_CONTENT_PX = 8, raises `SlicePrepError`. Justification: in the slice
    model the content fills the whole tile and the empirical ramp never
    reaches the background threshold (its lightest entry, the gray midpoint
    ≈ 220/255 = 0.863, is below T_bg = 0.97), so an empty mask means a broken
    input, not a scoreable state. This intentionally REPLACES the B.2
    full-frame fallback FOR SLICE ATOMS ONLY; the B.2 fallback remains in
    force for everything scored through the B.2 prep.

### Step 3: Optimization objective

Unchanged from B.2: the metric must RANK correspondence (loss of the matched
gt tile << loss of any other tile/figure), maximizing separation. v2 does not
reopen the freeze; its contribution to the objective is the removal of
REGISTRATION error from the loss — B.2's prep charged the score for pad bands
(white strips from the s = S/max(h,w) + symmetric-pad path), the half-pad
translation (~2 px on the grid per px of bbox asymmetry), and box-snap aspect
noise. After P2 the residual loss measures in-plane field structure only.
Trade-off: P2 trusts the bbox edges as ∂Ω landmarks; inputs that violate that
trust are rejected (C3/C10) instead of degrading the ranking silently.

### Step 4: Mappings (the physical-extent -> crop-frame affine and the common grid)

```
Physical frame:  Ω = [0, W] x [0, H] cm — the domain cross-section
                 (depth stack: the unit-cube cross-section, W = H = 1 cm).

F_A : Ω -> A-pixels   similarity (square pixels, known render extent);
                      white outside Ω  =>  bbox(A) = F_A(Ω) up to AA noise.
F_B : Ω -> B-pixels   modeled SIMILARITY (settled fact i: no anisotropy
                      term), unknown translation + scale (print layout);
                      white page outside =>  bbox(B) = F_B(Ω) + edge noise.

Common grid G:   S_y x S_x px (depth stack: 128 x 128), pixel centers
                 g_ij = ((j + 0.5) W / S_x, (i + 0.5) H / S_y),
                 row 0 = top boundary (shared top-down orientation, V9).

P2 resample:     Ĩ[i, j] = LANCZOS-interp of (normalized gray I) at F_I(g_ij)
                 — implemented as crop-to-bbox + per-axis resize to (S_x, S_y),
                 which realizes the edge-correspondence constraint C1 exactly.

Composite registration map F_B ∘ F_A⁻¹ : bbox(A) -> bbox(B) is never
materialized; both images pull back to G and meet there.

Preserves: physical pixel-for-pixel correspondence (same (i,j) = same material
           point of Ω, up to the C3-bounded edge noise); relative luminance
           ordering; in-plane structural layout.
Discards:  print scale, page offset, hue (F4 gray), sub-noise aspect deviation.
```

SSIM then maps the registered pair to [-1, 1]; loss = 1 - SSIM in [0, 2].

### Step 5: Invariants

- **V1 (symmetry of treatment)** — inherited I1: identical P2 for both
  arguments.
- **V2 (determinism)** — inherited I2: same two files -> bit-identical loss;
  LANCZOS, no RNG.
- **V3 (range)** — inherited I3: loss in [0, 2], finite, asserted.
- **V4 (read-only sources)** — inherited I4: `crops_b3/` and renders are
  read-only inputs; all outputs land at NEW b3 paths.
- **V5 (no fabricated numbers)** — inherited I5: a loss exists only if the
  scorer actually ran on the two on-disk images.
- **V6 (physical correspondence, NEW):** after P2, pixel (i, j) of both
  arrays refers to the same material point of Ω up to the C3-bounded
  edge-measurement noise. Broken by: skipping the bbox snap, or scoring
  unregistered pad-to-square arrays — forbidden for slice atoms.
- **V7 (fail-loud on model violation, NEW):** aspect-guard, empty-content and
  tiny-bbox violations raise `SlicePrepError`; there is no silent fallback
  that could reproduce the B.2 half-tile failure as a plausible number.
- **V8 (single source of truth, NEW):** every frozen-core value used by v2 is
  imported from `samples/perceptual_score.py` at runtime; re-declaring them
  is forbidden (a drift between modules could not be detected otherwise).
- **V9 (orientation is a render-side contract, NEW):** both images are
  top-down views of the slice plane with the in-plane axes of the printed
  grid; P2 applies no flips or rotations. A violated orientation contract
  shows up as gross matched loss, not as a prep failure.

### Step 6: Algorithm (frozen pseudocode)

```
INPUT:  pathA (render PNG), pathB (crop PNG), α_phys (default 1.0),
        inherited frozen core (T_bg, S, win_size, gray, uniform, data_range)
OUTPUT: loss = 1 - SSIM, float

P2(I; α_phys):
  1. load RGB, alpha over white, float in [0,1]      — frozen loader, reused
  2. content mask: min-channel < T_bg
     if mask empty -> SlicePrepError                  — C10
  3. bbox = tight box of mask; (h, w) its sides
     if min(h, w) < MIN_CONTENT_PX -> SlicePrepError  — C10
  4. ρ = (w/h)/α_phys
     if max(ρ, 1/ρ) > RHO_MAX -> SlicePrepError       — C3 (half-tile guard)
  5. g = rgb2gray(I) cropped to bbox; g[g >= T_bg] = 1.0   — F4, F1 inherited
  6. (S_y, S_x) = grid_shape(α_phys)  [C4 asserted]
     resize g to (S_x, S_y), LANCZOS                  — C1/C2/C5 registration
  POST: array shape (S_y, S_x), float64 in [0, 1], physically registered (V6)

score_slice(pathA, pathB, α_phys):
  a = P2(load(pathA)); b = P2(load(pathB))            — C6
  assert win_size odd and win_size <= min(a.shape)    — C4
  return 1 - structural_similarity(a, b, win_size, uniform, data_range=1.0)

POSTCONDITION: deterministic loss in [0, 2] (V2, V3); registration error
excluded by construction (C1); model violations raised, never scored (V7).
```

---

## Per-atom-depth rule (depth-stack atoms)

**Depth-stack atoms** are the fig7/fig8 gt tiles whose manifest
(`perceptual_loss/manifest.json`) `camera_intent.plane` field reads
`"z-depth d cm"` (fig7: d = 0.4–0.9 for model2_deep; fig8: d = 0–0.9 for
model1_shallow and d = 0–0.3 for model2_deep).

**Rule:** the render for such an atom is the flat in-plane cross-section of
the prescribed modulus field at the spec-frame plane

> z = L_z − d  (cm),   i.e.  z_m = 0.01 − d/100  (m),

with L_z = 1 cm the entry's z-extent — d is the depth below the indented
(top) surface, in the entry spec frame ([0, 0.01]^3 m, z up, base z = 0,
`samples/specs/model{1,2}_*.json`). **Per-atom:** each tile gets its OWN
render at its OWN d. (B.2 had reused one axial preset render,
`samples/screenshots/model*_axial.png`, across all depth rows of a stack —
v2 forbids that reuse.)

**Convention check** (inference, verified against the printed grid content,
not a quoted statement of the source): Model 1's inclusion (center 0.75 cm
above the base, radius 0.2 cm) occupies the depth band d ∈ [0.05, 0.45] cm
below the surface — and the printed Model 1 tiles show interior structure
exactly in the rows d = 0.1–0.4 (structured tiles at small printed depths).
Model 2's inclusion (center 0.3 cm above the base) occupies d ∈ [0.5, 0.9] —
structure appears in the printed rows d = 0.5–0.9 (large printed depths).
The opposite convention (z = d measured from the base) contradicts both
stacks simultaneously, so z = L_z − d is the only consistent reading.

Other plane styles in the manifest (fig4 coordinate strings "z = 0.8 cm" /
"x = -0.15 cm", fig9 fraction levels "z-slice level k/8", fig15 central
cross-sections) are NOT depth-stack atoms; their plane strings pass through
under their own stated conventions and are outside this rule.
`slice_prep_v2.parse_plane_depth` returns the depth only for the
depth-stack form and None otherwise — it never guesses.

---

## LUT reference (render-side color contract)

Slice renders MUST color the modulus field with the empirically determined
printed ramp:

- file: `meta/build-rung-3-vl-wave-b-rkek7z/lut_gt_slices_shared.npy`
  — shape (256, 3), float64 RGB in [0, 1], index 0 = low modulus (bar
  bottom), index 255 = high modulus (bar top);
- determination + validation: `COLORMAP_EVIDENCE.md` (same directory): one
  shared ramp for the fig4 and fig7/fig8 families (cross-family deviation at
  or below intra-family print noise), sampled from the printed colorbars and
  validated against the gt slice panels.

Why it matters even under gray scoring (F4): the ramp's luminance is
NON-monotone — saturated blue (dark, ≈ 0.34 luminance) at the low end, light
gray (≈ 0.86) at the midpoint, dark red (≈ 0.28) at the high end. Matching
the grayscale CONTRAST between matrix and inclusion therefore requires
rendering with this ramp at the right bar positions; a generic monotone
display map would invert or flatten the printed contrast structure. (This is
the slice-specific refinement of B.2's F4 note that a paper-matched colormap
is legal FOR SCORING-RELEVANT RENDERING; display conventions elsewhere are
untouched.)

The modulus -> bar-position normalization (including the per-figure printed
bar ranges and any nonlinearity of that axis) is a separate render-driver
decision, documented as out of scope in `COLORMAP_EVIDENCE.md`'s closing
note; it is likewise out of scope for this prep spec.

---

## Implementation contract

- Module: `samples/slice_prep_v2.py` — NEW, additive; importable functions
  (`content_bbox`, `grid_shape`, `prep_slice`, `score_arrays`, `score_slice`,
  `parse_plane_depth`, `slice_z_from_depth`, `load_gt_lut`,
  `SlicePrepError`, `METRIC_LINE_V2`) + a small CLI
  (`score`, `plane`, `self-test`).
- `samples/perceptual_score.py` stays byte-identical; v2 imports its frozen
  constants and loader (V8) and calls the same
  `skimage.metrics.structural_similarity` core with them.
- New constants introduced by this spec: `RHO_MAX = 1.25`,
  `MIN_CONTENT_PX = 8`, `METRIC_LINE_V2` (the v2 one-liner above),
  `LUT_PATH` (the shared-LUT file above).
- Interpreter: the venv interpreter
  (`.venv/bin/python samples/slice_prep_v2.py self-test`) — skimage 0.25.2.
- All scoring artifacts produced under this spec land at NEW b3 paths
  (`perceptual_loss/renders_b3/`, `atoms_b3/`, `fragments_b3/`,
  `pilot_b3/`); B.2 artifacts are never overwritten.
