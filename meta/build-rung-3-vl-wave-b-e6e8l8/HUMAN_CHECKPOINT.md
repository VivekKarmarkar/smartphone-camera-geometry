# HUMAN CHECKPOINT — Wave B.2 delivered

Date: 2026-06-10 (delivery session; Telegram disconnected — delivery is disk + terminal file send)

## STATUS: GREEN

The full Wave B.2 stopping criterion is GREEN. The verification chain

```
cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && .venv/bin/python samples/verify_wave_b2.py && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_wave_b1.py
```

exits 0. Final run this session, exit line verbatim:

```
EXIT:0
```

What GREEN means, in plain terms:

- **Manifest complete.** `perceptual_loss/manifest.json` covers all 15 figure crops (182 subplots). Every subplot is classified gt / recon / apparatus / plot and every figure carries page citations verified against the raw page text. 67 gt atoms total: 52 promoted to scoring targets with a caption-backed library-entry mapping and a matched camera; 15 honestly withheld with a written justification (the paper does not name a buildable counterpart) — withheld atoms are never scored.
- **Gallery composed.** Every one of the 52 mapped gt atoms has a composed side-by-side comparison image (`perceptual_loss/atom_*.png`) with its perceptual loss printed in the header, pixel-exact against recomposition.
- **Zero recon leakage.** No reconstruction panel from the paper is used as a scoring target — those panels are the inverse solver's OUTPUT, and matching them would copy that solver's errors. All 71 recon subplots are excluded and reserved as the future 5a baseline report card. The verifier asserts 0 of 71 recon ids appear in the scoreboard or atom set.
- **Scoreboard on disk.** `perceptual_loss/scoreboard.json` + `perceptual_loss/scoreboard.md` record the frozen metric (loss = 1 − SSIM, scikit-image 0.25.2, win=31 uniform, grayscale, after content-trim / white-pad-to-square / resize 128×128; spec frozen in `meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md`), a calibration row (matched 0.5761 vs mismatched 0.6934, separation +0.1173), and all 52 per-atom losses — every loss was actually computed from the two images on disk.
- **Outers re-confirmed.** The cylinder (`fig4e_cylinder_hole_inclusion`) and sphere (`sphere_demo`) outer meshes are volume-true against the analytic volume (relative error 4.89e-04 and 2.16e-03, both within 5e-03) and NaN-free.
- **Shipped verifiers untouched.** `verify_all.py`, `verify_wave_b.py`, `verify_wave_b1.py` are byte-identical to the SHA snapshot (`SHIPPED_VERIFIER_SHAS_B2.txt`) and all re-run green (verify_wave_b1: 151/151 checks).
- **Impressionist mode live.** New module `samples/impressionist.py` (translucent volumetric scatter render) plus one additive GUI toggle; both-mode evidence screenshots are in `perceptual_loss/mode_evidence/` (Normal faceted vs Impressionist scatter, for fig4a_cube_cake and sphere_demo).

## THE REVIEW ORDER (the point of B.2)

**First — review the scoring evidence at the terminal:**

1. Gallery: `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/perceptual_loss/atom_*.png` — 52 composed comparisons, paper crop vs our render, loss in each header. A one-glance contact sheet is at `perceptual_loss/gallery_contact_sheet.png`.
2. Scoreboard: `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/perceptual_loss/scoreboard.md` — metric record, calibration row, per-entry summary, per-atom losses (one atom is FLAGGED for review: `fig4_c_gt_3d`).

**Then — walk the B.1 GUI checklist.** B.2's scoreboard is the validation evidence for B.1: the numbers tell you which library entries already track their paper panels and where to look harder during the GUI walk.

GUI launch:

```
python3 "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/gui_sample_library.py"
```

The Normal <-> Impressionist toggle is the "Impressionist" checkbox at the right end of the view-button row (DEFAULT | AXIAL | SAGITTAL | CORONAL), just below the sample list — unchecked is the existing Normal faceted views; checked shells out to `samples/impressionist.py` for the translucent scatter render.

## Re-verify anytime

```
cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && .venv/bin/python samples/verify_wave_b2.py && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_wave_b1.py
```

Source paper for all panel references: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
