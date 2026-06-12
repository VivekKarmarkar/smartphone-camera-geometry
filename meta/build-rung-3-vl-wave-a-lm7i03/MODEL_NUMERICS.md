# MODEL_NUMERICS — Tactile Elastography Simulated Models 1 & 2 (pinned 2026-06-09)

Paper: Xiang et al., "Tactile Elastography", IEEE T-RO vol. 41, 2025
(`papers/10.1109_tro.2025.3577024.pdf`; printed pages 3722–3737; PDF pages 1–16).
Provenance trail: `tactile_elastography_reconstruction/ask-question-about-paper_tactile_elastography.md`
entries [5]–[11] (this exercise) plus [1]–[4]; `find-evidence-in-paper_tactile_elastography.md` entry [2].

Source-status legend:
- **text-quoted** — verbatim sentence in the paper (page-cited).
- **figure-derived** — read off a figure axis/colorbar (page-cited figure); never stated in prose.
- **chosen-not-cited** — paper silent; value chosen for the Genesis replication with rationale.

## The table

| # | Parameter | Value | Unit | SI for Genesis | Source / provenance |
|---|-----------|-------|------|----------------|---------------------|
| 1 | Cube edge length (Models 1 & 2) | 1.0 | cm | 0.01 m | **figure-derived.** Text says only "two unit cubes" (printed 3728, PDF p.7; journal [5]). Fig. 7 depth axis runs 0–0.9 cm (printed 3729); Fig. 8 depths in ×10⁻³ m. Corroborated: the paper's other simulated cube is explicitly "side length: 1 cm" (depth-estimation study, printed 3731). |
| 2 | Inclusion shape | sphere | — | — | **text-quoted:** "two spherical hard inclusions in different depths" (printed 3728, PDF p.7; journal [5]). |
| 3 | Inclusion radius | 2 | mm | 0.002 m | **chosen-not-cited** (journal [6]: paper silent for Models 1 & 2). Anchors: radius 2 mm in the paper's own depth-estimation simulated cube (printed 3731); diameter 4 mm in the real-world phantom (printed 3732); Fig. 7(a) ground-truth blob spans ~4 depth slices × 0.1 cm ≈ 3–4 mm. |
| 4 | Model 1 (shallow) inclusion center | depth 2.5 mm below pressed top face, laterally centered → (5, 5, 7.5) mm in a [0,10]³ mm cube with top at z=10 | mm | (0.005, 0.005, 0.0075) m | **chosen-not-cited, figure-anchored** (journal [7]). Caption: "Inclusion at a shallow layer" (printed 3728). Fig. 7 slices 0–0.3 cm show the blob; Fig. 8(a) depth axis 1–2.5 ×10⁻³ m. 2.5 mm center keeps the r=2 mm sphere fully interior (span 0.5–4.5 mm depth) — mesh-safe vs. the figure-suggested surface-tangent placement. |
| 5 | Model 2 (deep) inclusion center | depth 7.0 mm below pressed top face, laterally centered → (5, 5, 3) mm | mm | (0.005, 0.005, 0.003) m | **chosen-not-cited, figure-anchored** (journal [8]). Caption: "Inclusion at a deep layer" (printed 3728). Fig. 7 slices 0.5–0.8 cm; Fig. 8(b) depth axis 7–8.5 ×10⁻³ m. Sphere span 5–9 mm depth, 1 mm clearance above the fixed bottom face. |
| 6 | Matrix Young's modulus E | 0.1 | MPa | 1.0e5 Pa | **figure-derived** (journal [9]): Fig. 6 colorbar floor 0.1 MPa = the blue cube body (printed 3728); Fig. 7 colorbar consistent. Never stated in prose. NOT to be confused with optimizer init 0.2 MPa or bounds [0.001, 100] MPa (printed 3727) or sensor gel ~0.12 MPa. |
| 7 | Inclusion Young's modulus E | 1.0 | MPa | 1.0e6 Pa | **figure-derived** (journal [10]): Fig. 6 colorbar ceiling 1 MPa = the red sphere (printed 3728). 10× contrast — at the project's default contrast cap and at the top of the documented Genesis FEM-stable envelope (≤1e6 Pa); validator-safe. |
| 8 | E contrast (inclusion/matrix) | 10× | — | — | **figure-derived** (Fig. 6 colorbar, printed 3728). Matches the THOUGHTS/RUNGS "~10×" working assumption and the validator default. |
| 9 | Poisson ratio ν | 0.45 | — | 0.45 | **chosen-not-cited (paper-anchored)** (journal [11]). The simulations' default ν is never printed; the paper's ONLY numeric ν is "Neo-Hookean model with a Poisson ratio 0.45" for the human-hand experiment (printed 3733, PDF p.12). Discussion confirms a default ν is assumed, not reconstructed (printed 3735). |
| 10 | Boundary condition | bottom face fixed (zero-length springs on fixing nodes) | — | fix z=0 face nodes | **text-quoted:** "defining zero-length springs on the fixing nodes, which ensures the bottom of the object to be tested is fixed in the simulated environment" (printed 3725, PDF p.4; find-evidence journal entry [2], verified in page-4 raw text). |
| 11 | Constitutive model (paper) | stable neo-Hookean; λ = eν/((1+ν)(1−2ν)), μ = e/(2(1+ν)) | — | same Lamé relations feed Genesis `mu/lam` | **text-quoted** (printed 3725, PDF p.4, Eq. (2) context). Genesis Route-1 uses `linear_corotated` per the verified test3 pattern — a deliberate, documented model substitution (geometry/E-map identical). |

## Units & known inconsistencies in the paper (record, don't inherit)

1. **pmax units clash (printed 3729):** body text "maximum pressure pmax ranging from 5 kPa to 20 kPa with a step size r = 5 kPa" vs. Table II header columns pmax (MPa) = 0.09 / 0.12 / 0.15 / 0.18 (= 90–180 kPa) — an 18×/9× discrepancy (find-evidence entry [2], caveat 1). Affects rung 3-v0 pressing, NOT Wave A geometry. Both interpretations must be carried until resolved.
2. **Three nearby silicone/gel moduli — do not conflate:** Fig. 6 matrix ground truth 0.1 MPa (simulated Models 1 & 2, figure-derived); real-world phantom silicone "approximately 0.2 MPa" (printed 3733, text); tactile-sensor gel ~0.12 MPa (sensor spec, elsewhere in paper / THOUGHTS #7). Wave A Models 1 & 2 use the 0.1 MPa figure value.
3. **Mixed length units across figures:** Fig. 7 axes in cm (0–0.9), Fig. 8 axes in m (×10⁻³), real-world specs in mm; no prose statement of the simulated cube size anywhere. All values above normalized to mm + SI.
4. **Optimizer parameters ≠ phantom parameters:** initial uniform E = 0.2 MPa, bounds e_l = 0.001 MPa, e_u = 100 MPa (printed 3727) describe the inverse solver, not the ground-truth phantoms.

## Genesis simulation-safety check (consume, not re-derive)

- E ∈ {1e5, 1e6} Pa: inside the documented FEM-stable envelope (≤ ~1e6 Pa), contrast 10× ≤ 100× cap → validator-clean (`research/genesis-heterogeneity-2026-06-09.md`).
- Solid cube + solid spherical inclusion → analytic centroid mask, no cavity (tetgen cavity-fill trap not triggered).
- cm-scale mesh: `nobisect=False` + `maxvolume` scaled to ~1e-9–1e-10 m³ (THOUGHTS unknown #1) so the r=2 mm sphere captures enough tet centroids.
