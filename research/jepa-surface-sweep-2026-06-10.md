# JEPA → Surface Fields: Prior-Art Sweep (3-lane swarm, 2026-06-10 ~5 AM)

**Question (Vivek's):** has anyone used a JEPA-family / JEPA-inspired architecture (or multi-view SSL) to go from monocular camera video to dense SURFACE information — ideally with multi-view training of one latent model decoded to surface fields?

## VERDICT

**The full architecture — multi-view JEPA pretraining → template-frame physical surface-field decoding on a deforming object — does NOT exist.** But every component is now independently validated in the literature, which upgrades 4F from "plausible idea" to "assembly of proven parts":

| Component of our 4F | Proven by | Loss/regime | What it lacks |
|---|---|---|---|
| JEPA latents carry dense geometric info | **V-JEPA 2.1** (Meta FAIR, arXiv 2603.14482, Mar 2026) — frozen-probe SOTA monocular depth (NYUv2 0.307 RMSE) | latent JEPA + new Dense Predictive Loss | geometry probes only; no physical fields |
| JEPA → decoded physical PDE fields | **PI-JEPA** (arXiv 2604.01349) — textbook JEPA (masked latent, EMA, ℓ2) + light decoders → pressure/saturation/concentration fields | latent | fixed grids; no vision, no multi-view, no deformation |
| Template/canonical-frame deformation field from video of a deforming scene | **St4RTrack** (ICCV 2025, arXiv 2504.13152) — both pointmaps in first-frame coords | supervised regression | not JEPA; geometry/motion only, no force |
| Multi-view correspondence as the pretraining signal | **CroCo / CroCo v2** (arXiv 2210.10716 / 2211.10408) → DUSt3R/MASt3R/MUSt3R/Fast3R/**VGGT** (CVPR25 Best Paper) | reconstruction/regression | rigid scenes first; pixels/coords loss not latent; geometry only |
| Monocular RGB → dense force/pressure field | **PressureVision++** (WACV 2024, arXiv 2301.02310, code MIT) — RGB → dense contact-pressure map | supervised (pressure-mat GT) | hand-on-surface only; 2D pressure image; no deformation |
| Dense displacement+strain fields from images | **Deep-DIC** (arXiv 2110.13720, 98★) / **StrainNet** (70★) | supervised (synthetic speckle) | planar speckled surfaces; image pairs; no force |
| Video → deformation + interaction force jointly | **PhysTwin** (ICCV 2025, arXiv 2503.17973, 412★ MIT) | per-scene inverse optimization | multi-view RGB-D; not feed-forward; force = actuating hand force, not dense field |

**Key practical detail:** plain V-JEPA 2 was WEAK at dense prediction (NYUv2 0.642); V-JEPA 2.1's Dense Predictive Loss redesign fixed it (0.307). → **4F initializes from V-JEPA 2.1, not 2.**

**Key negative (three independent lanes agree):** no JEPA work decodes surface normals, scene flow, strain, stress, force, or per-point deformation; no one has put an SSL video encoder + dense physical-field head on a contact/press task. Lane 3's phrasing: "the SSL encoder swap is unclaimed" — PressureVision++ and Deep-DIC are the decode-head templates awaiting a modern SSL encoder.

**The four-axis white space (lane 2's synthesis):** nobody combines (a) JEPA latent loss, (b) multi-view correspondence of the same *deforming* scene, (c) template/canonical-frame decoding, (d) physical surface fields. Our 4F = St4RTrack's representation × PI-JEPA's objective × PressureVision/Deep-DIC's output targets — with the Genesis factory supplying what none of them had: dense force+deformation ground truth.

## Lane summaries

### Lane 1 — JEPA-family dense/geometric applications
Established: V-JEPA 2.1 dense depth/seg via frozen probes; I-JEPA Clevr-depth probes beat view-invariance SSL; AD-L-JEPA / AD-LiST-JEPA (LiDAR → detection, decoded occupancy grids); MC-JEPA (the one dense optical-flow JEPA); 3D-JEPA/Point-JEPA (semantic only); V-JEPA 2-AC (latent robot dynamics, no field decode). Loose end (not load-bearing): whether arXiv 2404.08636 probes I-JEPA for normals.

### Lane 2 — Multi-view SSL → geometry lineage
CroCo's pretext (mask one view, reconstruct using the other) is the conceptual ancestor of multi-view-correspondence pretraining — but pixel-reconstruction loss, rigid, stills. DUSt3R line → VGGT: one model decoding cameras/depth/pointmaps/tracks, supervised regression, rigid-first. Dynamic descendants (MonST3R, CUT3R, St4RTrack + DynaDUSt3R/V-DPM/DePT3R/STREAM3R/AMB3R) fine-tune static backbones with regression losses. JEPA-proper 3D (3D-JEPA, CrossJEPA, POMA-JEPA): classification/segmentation only. Tracker: github.com/ruili3/awesome-dust3r.

### Lane 3 — Video → physical-field implementations
- **PhysTwin** (412★, MIT, maintained): multi-view RGB-D video → simulatable twin with inferred interaction forces + stiffness field (`visualize_force.py`); per-scene optimization. Best working "video→deformation+force" repo.
- **PGND** (RSS 2025): learned particle-grid dynamics from <20 min RGB-D video/category; deformation prediction, force as input only.
- **SoMA** (2026): 3-cam learned soft-body sim; forces latent; no code.
- **PressureVision++ / PressureVision**: single RGB → dense pressure map (hand); real pressure-mat GT; code MIT (orig archived).
- **Deep-DIC / StrainNet**: speckle image pair → dense displacement+strain; synthetic training; code + weights.
- **CoTracker3-strain** (arXiv 2601.01315): frozen pretrained point-tracker → strain field on tissue video without speckle — the existing "pretrained-transformer-backbone → physical field" bridge.
- **Surgical force-from-video** (10-yr lineage, e.g., Sci. Reports 2024 porcine study: monocular endoscopic RGB → scalar force via VGG-16): proves external-monocular-video→contact-force works; outputs scalar, code unavailable.
- SSL flags: V-JEPA 2 and JEPA-Intuitive-Physics stop at latent world-modeling/probing — no field decode.

## Implications adopted into RUNGS.md (rung 4F)
1. Initialize from **V-JEPA 2.1** (Dense Predictive Loss checkpoint), not V-JEPA 2.
2. Decode-head design cribs from PressureVision++ (pressure head) and Deep-DIC (displacement+strain heads); output on the rung-2 template surface.
3. St4RTrack = the template-frame representation precedent; PI-JEPA = the latent→field objective precedent; CroCo lineage = the multi-view pretext precedent. Cite all three as the near-miss triangle.
4. PhysTwin is the strongest systems-level prior art to benchmark against (and its force formulation is worth reading before rung-3 v1 details are frozen).
