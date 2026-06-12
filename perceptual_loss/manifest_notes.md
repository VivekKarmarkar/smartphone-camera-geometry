# Wave B.2 manifest notes — figure → subplot → entry → camera mapping

Companion to `manifest.json` in this directory. Engineering summary of how the
mapping was built, what it asserts, and where the honest gaps are.

Source: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
Inputs (read-only): the 15 validated crops `extracted_figures/tactile_elastography_fig1.png` ..
`tactile_elastography_fig15.png` and the per-page text layer
`tactile_elastography_reconstruction/tactile_elastography_pageN_raw.txt`.
Every page citation in the manifest was verified by grep in those raw-text files;
no page is cited that was not checked.

## Method

- **Single-threaded sweep.** One judge read all 15 crops in one session and
  classified every subplot as exactly one of `gt | recon | apparatus | plot`,
  so the class boundaries are mutually consistent across figures.
- **Crop boxes.** A bounded automated-segmentation spike (scikit-image
  projection profiles + saturated-component labeling, run on
  `tactile_elastography_fig4.png`) was evaluated and **rejected**: colored
  slice panels segmented cleanly, but 3-D wireframe panels merged with
  colorbars/caption text and thin slice bars in groups (e)–(g) dropped out —
  short of the 100%-precision adoption bar. All final boxes are therefore
  **manual**, read off zoomed crops with the detector/profile outputs used
  only as rulers, and every figure's boxes were verified by rendering the
  rectangles onto the crop and visually inspecting the overlay.
- **Load-bearing claims** ride on the per-paper evidence journal
  (`tactile_elastography_reconstruction/find-evidence-in-paper_tactile_elastography.md`):
  - entry **5** — the benchmark figures' upper/labeled panels are the
    prescribed ground-truth distributions; the counterpart panels are the
    inverse solver's output (Fig. 4/5 captions, PDF p. 7, printed 3728).
  - entry **6** — the authors themselves evaluate with SSIM, normalized
    correlation s, PSNR, RMSE against the prescribed ground truth
    ("2) Metrics", PDF p. 6, printed 3727).
- **Settled findings consumed, not re-derived:** ground-truth slice views are
  faceted element-wise renders; 3-D views are translucent scatter;
  reconstructions look diffuse because the inverse solution is diffuse;
  tetgen fills cavities, so voids are emulated as near-zero-E elements.

## Critical target rule

Only `gt` subplots become scoring targets. The paper's reconstruction panels
are the source inverse solver's OUTPUT — matching them would replicate that
solver's errors. `recon` subplots are excluded from targets and reserved as
the future 5a baseline report card. The verifier must assert zero recon
leakage into the target set.

## Coverage

182 subplots across 15 figures: **67 gt**, 71 recon, 11 apparatus, 33 plot.
52 gt atoms carry a library-entry mapping; 15 are honestly `null`:

| figure | gt | mapped to | basis |
|---|---|---|---|
| fig4 | 28 | fig4a_cube_cake … fig4g_hemisphere_blobs (4 views × 7 groups) | caption-backed (raw p. 7) |
| fig6 | 4 | model1_shallow, model2_deep (scatter + slice-plane views) | caption-backed (raw p. 7) |
| fig7 | 6 | model2_deep (depth slices 0.4–0.9 cm) | caption-backed (raw p. 8) |
| fig8 | 14 | model1_shallow (10 depth slices), model2_deep (4) | caption-backed (raw p. 8) |
| fig9 | 9 | null — text never names the resized model; visual consistency with model2_deep recorded as inference only | withheld |
| fig12 | 2 | null — two-inclusion hemisphere and toy-like quadruped have no library counterpart | honest gap |
| fig15 | 4 | null — hardware-specimen designs (cube + large sphere; cube + corner void) not replicated by any spec; void needs near-zero-E emulation | honest gap |

Camera intents are recorded per gt atom (planar slice with its plane label,
or oblique translucent 3-D view ~az −37.5°, el 30°); the numeric camera
parameters get refined in the scoring stage and written back.

## Crop-boundary findings (important, verified)

The validated crops do not coincide 1:1 with the printed figure boundaries:

1. **fig5 crop holds only the solver-output block.** The printed Fig. 5
   stacks a ground-truth block over a reconstruction block; template
   correlation against a render of PDF p. 7 places the crop's panels on the
   lower (solver) block (NCC 0.772 vs 0.628). Consequence: **zero gt atoms
   for the heterogeneous entries fig5a/b/c** — their gt counterparts are not
   in the validated crops.
2. **fig7 and fig8 crops tile the printed Fig. 7 grid.** The fig8 crop
   additionally contains TABLE II and the printed Fig. 8 trend plots. The
   manifest records per-crop content with cross-references; the Model-1/
   Model-2 row attribution comes from the printed Fig. 7 caption (raw p. 8).
3. **fig10 crop duplicates Fig. 11.** The right half of the fig10 crop is a
   second rendering of the Fig. 11 matrices; the canonical version is the
   fig11 crop. Marked `duplicate-of` to avoid double counting.

## Judgment calls (marked in the manifest, not delivered in citation voice)

- Credibility-map strips (fig1) and ultrasound reference images (fig15) are
  classed `plot`: neither is a prescribed modulus field nor the tactile
  inverse solver's output. Either way they are excluded from targets.
- Press-configuration header icons in the fig8 crop are classed `apparatus`
  (setup schematics).
- fig12's top-row dome views are sampling-point layout diagrams (`plot`),
  while the "Results" rows are solver output (`recon`).
- fig15 "Designed Model" panels are prescribed specimen layouts → `gt`,
  mapping null (no buildable counterpart).
