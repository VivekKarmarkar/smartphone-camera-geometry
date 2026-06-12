# METRIC_SPEC_B2 — frozen perceptual-metric pipeline (Wave B.2 scoring)

Formal decomposition (via /formal-decompose) of the crop -> preprocess -> score
mapping and the composed-atom layout. FROZEN BEFORE any scoring code was
written. The implementation (`samples/perceptual_score.py`) is a transcription
of this spec; any future change must re-freeze here first, and only the
enumerated FREE parameters may move (bounded to 3 freeze iterations in the
pilot, then take the best separation honestly).

Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

**Field-native justification:** the authors themselves evaluate their
elasticity reconstructions with SSIM-class image metrics — "2) Metrics: To
assess the relative difference of the elasticity distributions e, we compute
the structural similarity SSIM(ê, egt) [...], PSNR [...], RMSE" (PDF p. 6,
printed 3727). Evidence journal entry **6** (corroborated by entry **5**) in
`tactile_elastography_reconstruction/find-evidence-in-paper_tactile_elastography.md`,
cited from the manifest provenance (`perceptual_loss/manifest_notes.md`).
Scoring our renders against their ground-truth panels with 1 - SSIM is
therefore the paper's own assessment idiom, not an imported convention.

---

## THE FROZEN METRIC ONE-LINER (printed verbatim in every atom header)

> loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, data_range=1) after content-trim, white-pad to square, resize 128x128

(Final freeze = iteration 3 of 3; the bounded pilot re-freeze protocol below
moved only FREE parameters F1/F2/F3/F5. Iteration-1 one-liner for the record:
"loss = 1 - SSIM (skimage 0.25.2, win=7, gray, data_range=1) after
content-trim, white-pad to square, resize 256x256".)

---

## Sub-problem 1 — preprocess(imageA, imageB) -> aligned arrays; score = 1 - SSIM

### Step 1: Variables

| Variable | Type | Value / Formula | Source |
|---|---|---|---|
| `A_raw` | DYNAMIC | RGB(A) array, 768 x 1024 window (content much smaller, white margins) | `samples/impressionist.py` offscreen render PNG |
| `B_raw` | DYNAMIC | RGB array, h x w = box height x width (pilot: 89x84 and 155x143 px) | manifest `box_px` crop of `extracted_figures/tactile_elastography_figN.png` (read-only source) |
| `T_bg` | CONSTANT (FREE F1) | 0.97 final (it1: 0.94 ≈ 240/255): pixel is background iff min(R,G,B) >= T_bg | this spec |
| `S` | CONSTANT (FREE F2) | 128 final (it1: 256): common scoring grid is S x S | this spec |
| `win_size` | CONSTANT (FREE F3) | 31 final (it1: 7), odd | this spec |
| `channel_mode` | CONSTANT (FREE F4) | `gray` = ITU-R 601 luminance via `skimage.color.rgb2gray` — FOR SCORING ONLY | this spec |
| `gaussian_weights` | CONSTANT (FREE F5) | False final (it2 tried True; uniform window) | this spec |
| `trim` | CONSTANT (FREE F6) | True: content-bbox trim against background before resize | this spec |
| `data_range` | CONSTANT | 1.0 (float images in [0,1]; skimage 0.25.x requires it explicitly for floats) | skimage contract |
| `bbox(I)` | COMPUTED | tight bounding box of pixels with min-channel < T_bg | `perceptual_score.preprocess` |
| `s_i` | COMPUTED | per-image uniform scale = S / max(h_i, w_i) after trim | `perceptual_score.preprocess` |
| `loss` | COMPUTED | 1 - SSIM(P(A), P(B)) | `perceptual_score.score` |

### Step 2: Constraints

1. **HARD — SSIM window legality.** `win_size` odd AND `win_size <= min(S, S)`.
   With the final freeze S=128, win=31 (and the it1 values S=256, win=7):
   satisfied by construction. Scoring on the common S x S
   grid DECOUPLES win_size from the smallest crop dimension (raw crops go down
   to ~83 px and would otherwise bound win_size; after resize the bound is S).
   Enforced by: resize-to-common-grid before SSIM; assert in `score()`.
2. **HARD — aspect preservation.** Resize uses ONE scalar scale per image
   (`s_i = S / max(h_i, w_i)`); the off-axis remainder is filled by symmetric
   PADDING with background value 1.0, never anisotropic stretch.
   Enforced by: `preprocess()` pad-to-square step.
3. **HARD — symmetric treatment.** Both images pass through the IDENTICAL
   pure function `P = pad ∘ resize ∘ normalize ∘ gray ∘ trim`; no per-image
   hand-tuning. Enforced by: single code path for both inputs.
4. **HARD — scoring-only transforms.** Grayscale / trim / resize exist ONLY
   inside the scorer; `compose_atom` displays the ORIGINAL render and ORIGINAL
   crop pixels. Any paper-matched colormap (F4 alternative) is likewise
   applied for scoring only — display renders keep viridis (library display
   convention). Enforced by: `compose_atom` takes file paths and never calls
   `preprocess`.
5. **SOFT — background normalization.** After grayscale, pixels with
   luminance >= T_bg are set to exactly 1.0, suppressing page-grey / JPEG
   shimmer of the white page around the panel. (Soft: content pixels above
   T_bg are clipped too; acceptable because both domains are normalized
   identically.)
6. **SOFT — colorbar slivers.** Manifest boxes were drawn to exclude
   colorbars; any residual edge sliver is non-background and would survive the
   trim. Mitigation lives in the manifest boxes, not the scorer; the pilot
   separation test is the detector.

### Step 3: Optimization objective

The metric must RANK correspondence: for a render at the manifest-intent
camera, `loss(matched gt crop) << loss(any other figure's gt crop)`.
Formal: maximize separation `Δ = loss_mismatched - loss_matched` over the FREE
parameters only, with at most 3 freeze iterations; ties broken toward skimage
defaults. Trade-off: stronger normalization (high T_bg, gray) discards palette
information — acceptable because the paper panels and our renders use
different palettes by construction (settled: idiom matches, palette does not).

### Step 4: Mapping

```
Domain:  pixels of A (render, 768x1024 window) and B (crop, arbitrary h x w)
Range:   [0,1]^(S x S) grayscale scoring grid, S = 128 (final freeze)
Mapping: P(I) = pad_to_square_1.0( resize_uniform_s_i( normalize_T_bg( gray( trim_bbox(I) ) ) ) )
Preserves: content aspect ratio; relative luminance ordering; left-right /
           up-down structural layout. Discards: absolute scale, hue, page
           margin geometry.
```
SSIM then maps `([0,1]^(SxS))^2 -> [-1, 1]`; `loss = 1 - SSIM in [0, 2]`,
practically [0, 1] for natural images.

### Step 5: Invariants

- **I1 (symmetry of treatment):** `score(A,B)` applies P identically to both
  arguments. Broken by: per-image special-casing — forbidden.
- **I2 (determinism):** same two files -> bit-identical loss; no RNG anywhere.
  Broken by: gaussian sampling, dithering resize — `PIL.Image.LANCZOS` chosen
  (deterministic).
- **I3 (range):** loss in [0, 2]; assert finite.
- **I4 (read-only sources):** `extracted_figures/` and the render PNG are
  never modified; crops are written as NEW files under `perceptual_loss/`.
- **I5 (no fabricated numbers):** a loss exists only if `score()` actually ran
  on the two on-disk images; the pilot numbers below were computed, not
  estimated.

### Step 6: Algorithm (frozen pseudocode)

```
INPUT:  pathA (render PNG), pathB (crop PNG), frozen params (T_bg, S, win_size,
        channel_mode, gaussian_weights, trim)
OUTPUT: loss = 1 - SSIM, float

preprocess(I):
  1. load RGB, drop alpha over white, float in [0,1]
  2. g = rgb2gray(I)                          — F4 channel_mode='gray'
  3. if trim: g = g[bbox(min-channel(I) < T_bg)]   — C5/C6; fall back to full
     frame if no content pixel found (degenerate, loss will say so honestly)
  4. g[g >= T_bg] = 1.0                       — C5 background normalization
  5. s = S / max(h, w); resize (round(h*s), round(w*s)), LANCZOS  — C2
  6. symmetric pad with 1.0 to exactly S x S  — C2
  POST: array shape (S, S), dtype float64, values in [0, 1]

score(pathA, pathB):
  a = preprocess(load(pathA)); b = preprocess(load(pathB))   — C3
  assert win_size odd and win_size <= S                       — C1
  return 1 - structural_similarity(a, b, win_size=win_size,
            gaussian_weights=gaussian_weights, data_range=1.0)
POSTCONDITION: deterministic loss in [0, 2] (I2, I3)
```

---

## Sub-problem 2 — composed-atom layout (LEFT render | RIGHT crop | header band)

### Step 1: Variables

| Variable | Type | Value / Formula | Source |
|---|---|---|---|
| `render_png`, `crop_png` | DYNAMIC | original images (NOT preprocessed arrays) | caller |
| `loss_text` | DYNAMIC | `"loss = {loss:.4f}"` + atom id | caller |
| `METRIC_LINE` | CONSTANT | the frozen one-liner above, verbatim | this spec |
| `H_header` | CONSTANT | 96 px: two text lines (28 px bold id+loss, 18 px metric line) + padding | this spec |
| `H_panel` | CONSTANT | 360 px common display height for both panels | this spec |
| `H_caption` | CONSTANT | 26 px footer strip: "ours (entry)" under LEFT, "Xiang et al. crop" under RIGHT | this spec |
| `M` | CONSTANT | 12 px outer margin; `G` = 16 px inter-panel gap | this spec |
| `w_L`, `w_R` | COMPUTED | `w_i = round(H_panel * aspect_i)` (aspect preserved, height common) | compose_atom |
| `W_atom` | COMPUTED | `max(2M + w_L + G + w_R, W_min_text)` | compose_atom |
| `font` | CONSTANT | DejaVuSans(-Bold).ttf, /usr/share/fonts/truetype/dejavu/ (verified present) | system |

### Step 2: Constraints

1. **HARD — no overlap.** Header occupies y in [0, H_header); panels y in
   [H_header, H_header + H_panel); captions y in [H_header + H_panel,
   H_header + H_panel + H_caption). Bands are disjoint by construction.
2. **HARD — fixed header height.** H_header is a CONSTANT, independent of
   text length; if the metric line at 18 px exceeds W_atom - 2M, the CANVAS
   WIDENS (W_min_text) — the header never grows or shrinks.
3. **HARD — common panel height, aspect preserved.** Both panels scaled to
   H_panel with one scalar each; widths differ freely.
4. **HARD — readability at gallery size.** id+loss line >= 28 px bold,
   metric line >= 18 px on a >= 770 px-wide canvas: legible when the gallery
   shows atoms at half size.
5. **HARD — originals only.** Panels show the verbatim source pixels
   (scoring transforms never leak into display; Sub-problem 1, C4).

### Step 3: Objective

Maximize panel display area subject to fixed header/caption bands and the
readability floor. Trade-off: a longer metric line widens the canvas rather
than shrinking text (C2 beats compactness).

### Step 4: Mapping

```
Domain: render pixel space (768x1024) and crop pixel space (h x w)
Range:  atom canvas, width W_atom, height H_header + H_panel + H_caption + 2M
Mapping: per panel an affine uniform scale (LANCZOS) to height H_panel,
         translated to [x_L, H_header] and [x_L + w_L + G, H_header]
Preserves: each panel's aspect ratio and pixel content; left/right order
           (LEFT = ours, RIGHT = paper crop) — fixed semantic convention.
```

### Step 5: Invariants

- **L1:** LEFT is always our render, RIGHT always the paper crop — the
  gallery reads orientation without a legend.
- **L2:** every atom header carries the SAME frozen METRIC_LINE verbatim;
  the loss value is the only number that varies.
- **L3:** deterministic: same inputs -> same canvas (no RNG, no timestamps
  inside the image).

### Step 6: Algorithm

```
INPUT:  render_png, crop_png, loss (float), metric_text (= METRIC_LINE), out_png
OUTPUT: out_png written; returns its Path

1. load both originals; scale each to height H_panel (uniform, LANCZOS)  — C3
2. W_atom = max(2M + w_L + G + w_R, text widths + 2M)                    — C2
3. white canvas (W_atom, H_header + H_panel + H_caption + 2M)
4. draw header line 1 (bold 28): "<atom-id>   loss = X.XXXX"             — C4
5. draw header line 2 (18): METRIC_LINE verbatim                          — L2
6. paste LEFT panel at (M, H_header), RIGHT at (M + w_L + G, H_header)   — C1, L1
7. draw captions under each panel (16 px, grey)                           — C1
POSTCONDITION: bands disjoint, originals displayed verbatim, header fixed
```

---

## FREE parameters (the ONLY pilot-re-freeze knobs)

| id | parameter | it1 freeze | FINAL freeze (it3) | legal moves |
|---|---|---|---|---|
| F1 | `T_bg` background threshold | 0.94 | **0.97** | [0.85, 0.99] |
| F2 | `S` scoring grid | 256 | **128** | {128, 192, 256, 384} |
| F3 | `win_size` | 7 | **31** | odd, 3..31 |
| F4 | `channel_mode` | `gray` | `gray` (unchanged) | {`gray`, paper-matched colormap FOR SCORING ONLY} |
| F5 | `gaussian_weights` | False | False (it2 tried True) | {False, True (sigma=1.5)} |
| F6 | content trim | True | True (unchanged) | {True, False} |

Everything else (LANCZOS, data_range=1.0, pad value 1.0, layout constants,
LEFT/RIGHT convention, the one-liner format) is HARD-frozen.

---

## Pilot + noise floor (Step 3 of the phase) — RESULTS

Every number below was computed by `samples/perceptual_score.py` on the two
on-disk images named (spec I5); nothing estimated. Pilot artifacts live in
`perceptual_loss/pilot_b2/`.

### Pilot pairs

- **MATCHED:** fig4 subplot `a_gt_3d` (manifest box [147,157,236,241] of the
  validated crop `extracted_figures/tactile_elastography_fig4.png`, cut to
  `pilot_b2/fig4_a_gt_3d_crop.png`, 89x84 px) vs the impressionist render of
  its mapped library entry `fig4a_cube_cake`.
- **MISMATCHED (separation scale):** the SAME render vs a different figure's
  gt crop — fig6 subplot `a_gt_3d_scatter` (box [75,52,230,195] of
  `extracted_figures/tactile_elastography_fig6.png`, cut to
  `pilot_b2/fig6_a_gt_3d_scatter_crop.png`, 155x143 px; entry
  `model1_shallow`).

### Camera iteration (by eye, 6 rounds; camera is the per-atom alignment
### variable, NOT a preprocessing free parameter)

| camera (az, el, zoom) | by-eye note | matched | mismatched | sep |
|---|---|---|---|---|
| cam1 (-37.5, 30, 1.0) = manifest intent | top face a bit steep | **0.576123** | 0.693398 | +0.117275 |
| cam2 (-37.5, 20, 1.0) | shallower top face, closest look | 0.594320 | 0.709985 | +0.115665 |
| cam3 (-30, 25, 1.0) | similar | 0.610642 | 0.731967 | +0.121325 |
| cam4 (-37.5, 20, 0.4) far/near-ortho | wireframe relatively thicker (screen-space line_width) -> darker texture | 0.781392 | 0.841111 | +0.059719 |
| cam5 (-37.5, 15, 0.4) | same effect | 0.788152 | 0.846388 | +0.058236 |
| cam6 (-30, 20, 0.4) | same effect | 0.790186 | 0.837927 | +0.047741 |

(losses in this table = FINAL freeze it3; the far-camera lesson: zoom < 1
approximates the crops' orthographic look but thickens the screen-space
wireframe relative to the body — keep zoom ~1.)

**Pilot camera = cam1, the manifest camera_intent (-37.5, 30, 1.0):** lowest
matched loss AND clear separation under the final freeze.

### Freeze-iteration log (bounded protocol: 3 iterations, free params only)

| it | free params | matched (best cam) | mismatched | sep | verdict |
|---|---|---|---|---|---|
| 1 | T_bg=.94, S=256, win=7, uniform | 0.465705 (cam1) | 0.454291 | -0.011414 (cam2: +0.012840) | NOT separated — fine-texture mismatch (1024-px render vs 89-px crop) dominates |
| 2 | S->128, win->11, gaussian_weights=True | 0.437150 (cam2) | 0.484448 | +0.047298 | separated but weak (~11% relative) |
| 3 | win->31 uniform (blob-scale structure), T_bg->.97 (keep faint crop blob) | **0.576123 (cam1)** | **0.693398** | **+0.117275 (~20% relative)** | CLEARLY separated — FINAL freeze |

Best separation taken honestly = iteration 3. Note the it3 losses are larger
in absolute terms than it2's — irrelevant: the scoreboard consumes the
matched floor and the separation scale, not absolute values.

### CALIBRATION ROW (for the scoreboard)

| quantity | value | meaning |
|---|---|---|
| achievable floor (matched) | **0.5761** | render of the true entry at manifest-intent camera vs its own gt crop |
| separation scale (mismatched) | **0.6934** | same render vs a different figure's gt crop (also a cube + inclusion — an honest hard negative) |
| separation | **+0.1173** (~20% of floor) | scores below ~0.63 indicate matched-grade agreement |

Sanity (computed): `score(A, A) = 0.0` exactly; repeated calls bit-identical
(spec I2); composed atoms render with disjoint bands and verbatim panels
(`pilot_b2/atom_matched_fig4_a_gt_3d.png`,
`pilot_b2/atom_mismatched_fig6_a_gt_3d_scatter.png`).

## Pilot wall-clock per atom (Step 4 of the phase)

Measured on this box (offscreen pyvista on DISPLAY=:1, ~3e5-element mesh):

| stage | wall-clock |
|---|---|
| render (impressionist.py, one camera) | 1.21 s |
| match (score(), one pair) | 0.034 s |
| compose (compose_atom) | 0.050 s |
| **one atom, one camera, serial** | **~1.3 s** |
| one atom with ~6-round camera iteration | ~8 s |

Scoring-stage decision input: 52 mapped gt atoms x ~6 camera rounds ≈ 7 min
SERIAL — a swarm is unnecessary; run the scoring stage serially.
