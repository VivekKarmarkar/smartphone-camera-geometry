# Monocular Video → Surface Properties: Architecture-Agnostic Frontier Map

**Date:** 2026-06-10 ~5:15 AM · **Method:** 3-lane swarm (geometry/appearance · physical properties · deformation/tracking)
**Question (Vivek's):** has "monocular video → surface properties" been solved by ANY architecture? Find candidate architectures independent of JEPA.

## THE FRONTIER, PROPERTY BY PROPERTY

| Surface property | Verdict | Winning architecture family | Best representatives |
|---|---|---|---|
| Relative depth | **SOLVED** | ViT(DINOv2) + DPT dense head; data scale + distillation is the secret, not architecture | Depth Anything v2 |
| Metric depth | **NEARLY SOLVED** (δ1 ≈ 0.96–0.99) | same + camera modules / multi-scale ViT | Depth Pro (0.3 s, no intrinsics), Metric3D v2, UniDepthV2 |
| Surface normals | **NEARLY SOLVED** | split: discriminative heads win benchmarks (DSINE, Metric3D v2); diffusion priors win in-the-wild (StableNormal, GeoWizard) | StableNormal; NormalCrafter (video-native) |
| Pointmaps (geometry+camera jointly) | **2025 breakthrough class** | feed-forward multi-frame geometry transformers | **VGGT** (CVPR25 Best Paper), OmniVGGT — lead candidate for any video→dense-geometry net |
| Material/BRDF (albedo, roughness, metallic) | **PARTIAL → OPEN** | diffusion priors only (regression can't handle the ambiguity) | RGB↔X, IDArb; lighting-vs-albedo ambiguity unsolved |
| Video-consistent depth/normals | **SOLVED / NEARLY** | distilled image models (fast) vs SVD diffusion (sharp, slow) | Video Depth Anything; NormalCrafter |
| Dense 3D point tracks | partial | trained trackers (sparse) + metric-depth front-ends (dense) | SpatialTracker V2, TAPIP3D, DELTA(v2), CoTracker3 |
| **Dense deformation field (template-anchored)** | exists only as **per-scene optimization** | physics-based Shape-from-Template | **Thin-Shell-SfT** (2025, Kirchhoff–Love prior, best accuracy), φ-SfT, physics-guided SfT (400-500× faster via neural surrogate, also recovers stretch/shear/bending stiffness), DeepSfT (older feed-forward, isometric) |
| Elasticity (E, ν) from video | scalar-per-object only | inverse differentiable sim (per-scene) vs NEW feed-forward | PAC-NeRF, Spring-Gaus, GIC; **Vid2Sim (June 2025): first FEED-FORWARD — VideoMAE backbone, trained on 50k synthetic objects, 8× faster — but multi-view + scalar** |
| **Spatial stiffness fields** | exist but compromised | two camps that don't meet | PhysDreamer (spatial field! but multi-view, per-scene, diffusion-prior-driven); PhysGS/NeRF2Physics/PUGS (dense maps but VLM-prior GUESSES, not measured from motion) |
| Vibration-based properties | classic, monocular! | modal analysis (model-based → learned) | Visual Vibrometry (Davis, CVPR'15), CNN-LSTM successors |
| VLM zero-shot properties | weak | — | PhysBench (ICLR'25): GPT-4V/Gemini poor at stiffness; usable as priors only |

## THE CONVERGENCE (the night's headline)

Every lane of every sweep tonight terminates at the SAME unoccupied cell:
**feed-forward × monocular × dense spatial field × dynamics-grounded (measured, not guessed).**

- Deformation lane: "no feed-forward network today outputs a dense metric deformation field from mono RGB — all dense+physical methods are per-scene optimization."
- Properties lane: "no method yet produces a mechanically-measured stiffness field from a single monocular video of motion."
- JEPA sweep (earlier): "the SSL encoder swap is unclaimed."
- NIO sweep (earlier): operator-learning never leaves full-boundary coverage.

Approached from five directions (operators/EIT, JEPA, geometry, deformation, properties), the gap is the same. Our 4F/rung-5 program sits in it.

## STRONGEST EXISTING TEMPLATE FOR OUR WHOLE PROGRAM

**Vid2Sim (arXiv 2506.06440)** is our blueprint in miniature: sim-trained (50k synthetic Objaverse objects), feed-forward, masked-video-SSL backbone (VideoMAE), beats per-scene optimization 8× on speed. It stops exactly where we begin: multi-view→monocular, scalar→spatial field, elasticity-only→deformation+force. Its existence is the strongest evidence that the sim-trained feed-forward approach class WORKS for physical properties.

Note for the encoder choice: Vid2Sim uses VideoMAE; our JEPA sweep recommended V-JEPA 2.1. Both are masked-video-SSL — the choice becomes an empirical ablation, not a leap of faith.

## ADOPTED INTO THE LADDER

1. **4P benchmark/baseline:** Thin-Shell-SfT (and physics-guided SfT) — the per-scene-optimization incumbents our feed-forward 4P/4F must beat on speed and match on accuracy. The press-specimen supplies exactly the template+scale SfT needs (rung-2 chaining, again).
2. **Geometry backbone candidates for 4F:** VGGT-class pointmap transformer (native multi-frame, emits dense geometry) vs V-JEPA 2.1 (dense-feature SSL) vs VideoMAE (Vid2Sim precedent) — ablation, not religion.
3. **Physics-guided SfT recovers material stiffness** during deformation fitting → a fifth track candidate for rung 5 (5e?) or an anchor for 5a.
4. **PhysDreamer's substrate** (per-Gaussian/neural material field + differentiable MPM) is the right representation if rung 5 ever wants spatial fields inside a differentiable-sim loop.
5. Visual vibrometry: a monocular, classical, cheap side-channel for stiffness — potential extra excitation mode for the rig (tap the sample, read modal frequencies) — parked as an idea.

## Code links (selected)
Depth Pro github.com/apple/ml-depth-pro · Depth Anything v2 github.com/DepthAnything/Depth-Anything-V2 · UniDepth github.com/lpiccinelli-eth/UniDepth · StableNormal github.com/Stable-X/StableNormal · NormalCrafter github.com/Binyr/NormalCrafter · VGGT github.com/facebookresearch/vggt · SpatialTrackerV2 github.com/henry123-boy/SpaTrackerV2 · TAPIP3D github.com/zbw001/TAPIP3D · CoTracker3 github.com/facebookresearch/co-tracker · φ-SfT github.com/navamikairanda/phi_sft · PAC-NeRF github.com/xuan-li/PAC-NeRF · Spring-Gaus github.com/Colmar-zlicheng/Spring-Gaus · PhysDreamer github.com/a1600012888/PhysDreamer · Vid2Sim czzzzh.github.io/Vid2Sim · PhysBench github.com/USC-GVL/PhysBench
