# World-Model & Synthetic-Data Survey — Consolidated Report

**Date:** 2026-06-09 · **Method:** 6 parallel research agents (2 × Marble via niche-library-research, 4 × swarm lanes)
**Question:** Can Marble (World Labs) or other world models serve as programmatic synthetic-data sources with ground-truth geometry for the smartphone-camera-geometry pipeline? What are the alternatives for (a) rung-2 evaluation data and (b) rung-3 deformation/force training data?

---

## Verdict (synthesis)

1. **Marble is real and programmatic — but not a ground-truth source.** Public REST API (Jan 2026), official Python client, ~$0.12–2.50/world. Exports SPZ Gaussian splats + GLB collider mesh + a documented `metric_scale_factor`. **However:** the metric scale is itself a model estimate (NVIDIA's own tutorial manually recalibrates against a 1 m cube), no depth/labels/intrinsics are exported, the API mesh is a coarse collider, meshes are not watertight (community-reported holes). **Evaluating our monocular AI pipeline against another monocular AI's scale estimate is circular.** Use Marble for diverse robustness-test scenes, not for ground truth.
2. **Ground truth must be more trustworthy than the system under test.** That means: fiducial-calibrated scan datasets, physics simulators (metric by construction), or tape measures.
3. **Rung-2 eval data largely already exists** (MetaFood3D, Nutrition5k). The *sphere-radius* target is paradoxically the least covered — Vivek's tape-measured oranges are the cheapest exact ground truth.
4. **Rung-2b (volume of arbitrary food) is validated by literature:** arXiv 2602.13041 (Feb 2026) implements nearly our exact pipeline (image-to-3D mesh closure + metric-depth scaling), 0.21 MAPE. De-risks the build; also means novelty lives at rung 3, not rung 2.
5. **Rung-3 synthetic data source: Genesis** (FEM/MPM soft body + contact-force/tactile sensors, differentiable, single consumer GPU; v1.1.1 released 2026-06-09). DiffTactile (same lab) is the finger-press specialist. MuJoCo 3 flex = stable lightweight fallback (no photoreal RGB).

## Updated pipeline stack

| Role | Tool | Notes |
|---|---|---|
| Segmentation | SAM-2 | pretrained, local |
| Metric depth | Depth Pro / Metric3D v2 / UniDepth | pretrained, local GPU |
| Reconstruction (optional) | WorldMirror (Tencent) | feed-forward image→point cloud/depth/normals; Tencent license — extraction use OK, no training on outputs |
| Parametric fits | RANSAC primitives + superquadrics (EMS) | classical, no training |
| Back-side closure (track B) | **SPAR3D** (Stability) | purpose-built closed-mesh from 1 photo; 0.7 s; 10.5 GB VRAM (7 GB low-VRAM); license OK <$1M revenue |
| Metric scaling of closed mesh | MDMS-style global-scale solve vs metric-depth point cloud | recipe from arXiv 2602.13041 |
| Rung-2 eval data | MetaFood3D + Nutrition5k + tape-measured fruit | see below |
| Synthetic rendering (if needed) | BlenderProc2 | `pip install blenderproc`; Cycles path-traced; depth/seg/normals GT; built-in sensor-noise model |
| Rung-3 sim | Genesis (+ DiffTactile) | deformation field + contact force GT |
| Robustness scenes (optional) | Marble API | ~$1.20/world; scenes only, not GT |

---

## Lane 1 — Marble (official docs agent)

- **API:** `https://api.worldlabs.ai/marble/v1`, key via platform.worldlabs.ai, `WLT-Api-Key` header. `POST /worlds:generate` (async, ~5 min, poll operations). Prompt types: text, image (`is_pano`), multi-image (with per-image azimuth), video, depth-pano, inpaint-pano. Rate ~6 gen-starts/min.
- **Pricing:** API pay-as-you-go: $1 = 1,250 credits; draft 150–250 cr (~$0.12–0.20/world); marble-1.1 ~1,500–1,600 cr (~$1.20–1.28); 1.1-plus up to ~3,100 (~$2.48). App tiers: Free $0 (no export) / Standard $20 (splat+pano+collider export) / Pro $35 (HQ textured mesh + commercial rights) / Max $95.
- **Exports (API):** SPZ splats at 100k/500k/~2M; GLB collider mesh (100–200k tri, physics-grade); 360 pano PNG. **HQ mesh (600k tri textured / 1M vertex-colored) is app-only, Pro, 4 req/hr, up to 1 hr offline gen, 3,500 cr.**
- **Metric scale:** `assets.splats.semantics_metadata.metric_scale_factor` + `ground_plane_offset` (meters). Model-estimated; no accuracy guarantee; NVIDIA Isaac tutorial still calibrates manually.
- **Not exported:** depth maps (input-only modality), semantic/instance labels, camera intrinsics/poses. Watertightness undocumented.
- **License/TOS:** paid users own outputs incl. commercial + sublicense; Sec 2.8d bans developing "competing AI models" (world/3D-gen); geometry-extraction training is not explicitly prohibited; no research carve-out. Free tier: personal non-commercial only, WL retains rights.
- Docs: https://docs.worldlabs.ai/api · pricing https://docs.worldlabs.ai/api/pricing.md · world schema https://docs.worldlabs.ai/api/reference/worlds/get.md · export specs https://docs.worldlabs.ai/marble/export/specs.md · TOS https://www.worldlabs.ai/terms-of-service · NVIDIA workflow https://developer.nvidia.com/blog/simulate-robotic-environments-faster-with-nvidia-isaac-sim-and-world-labs-marble/

## Lane 2 — Marble (community/GitHub agent)

- **.spz is Niantic's format** (github.com/nianticlabs/spz, C++/Python); World Labs adopted it and maintains **Spark** (three.js splat renderer, github.com/sparkjsdev/spark).
- **Official Python client:** github.com/worldlabsai/worldlabs-api-python — sync/async, **bundles gsplat rendering** (render RGB from arbitrary cameras; `export_ply.py`, `render_video.py`). Examples: worldlabsai/worldlabs-api-examples. Community: Unity package (nigelhartman/worldlabs_unity), MCP server (sandraschi/worldlabs-mcp), ComfyUI node.
- **Workflows in the wild:** Marble→Isaac Sim (PLY→USDZ via 3DGRUT + collider GLB, manual alignment); Marble→Blender/Unity/Unreal via 3DGS plugins. All for environments/sim — **nobody demonstrably uses Marble as labeled CV training data.**
- **Community complaints:** mesh worse than splat (hole defects), quality dissolves away from prompt viewpoint, exteriors weak, static scenes, OBJ/FBX missing.
- **DIY label path (grounded speculation):** treat exported splat/mesh as the scene, render own RGB+depth via the bundled gsplat — a short script; caveats: estimated scale, coarse geometry, viewpoint-decay.

## Lane 3 — Scene-level world models (swarm)

| System | Geometry export | Metric | GT labels | Blocker |
|---|---|---|---|---|
| NVIDIA Cosmos + Omniverse/Isaac | full (sim) | yes | depth/seg/mesh | it's a simulator; Isaac too heavy for laptop |
| HunyuanWorld-Voyager | RGB-D video → .ply | partial (unverified) | depth | **license bans training other models on outputs**; 60 GB+ VRAM |
| HunyuanWorld-Mirror (WorldMirror) | point cloud/depth/normals/3DGS | unclear | predictions | it's a *reconstruction* model → pipeline candidate, not data source |
| HunyuanWorld 1.0 | layered meshes | no | layers only | same license family |
| Odyssey | splats | no | none | waitlist, no GT |
| Decart | video only | — | none | no geometry |
| Genie 3 | none | — | none | no export at all |

- Tencent license clause (Voyager LICENSE Sec 5(b), verbatim): outputs must not be used "to improve any other AI model." EU/UK/KR excluded.
- URLs: github.com/Tencent-Hunyuan/HunyuanWorld-Voyager · github.com/Tencent-Hunyuan/HunyuanWorld-Mirror · deepmind.google/blog/genie-3-a-new-frontier-for-world-models/ · odyssey.ml/introducing-explorer · decart.ai/api-platform · nvidia.com/en-us/ai/cosmos/

## Lane 4 — Image-to-3D object models (swarm)

- **KEY LITERATURE HIT:** *Implicit-Scale 3D Reconstruction for Multi-Food Volume Estimation from Monocular Images* (arXiv 2602.13041, Feb 2026): Hunyuan3D backbone closes the mesh; **MDMS** (metric-depth-driven multi-stage scaling: metric depth + coarse-to-fine 6D pose alignment + scale refinement vs tableware stats) imposes real units; **0.21 MAPE** on volume. https://arxiv.org/html/2602.13041v1
- **All generative meshes are normalized — no metric units, ever.** Scale is a separate stage.
- Ranked for local single-image→closed-mesh: **1) SPAR3D** (Stability; explicit back-side point-cloud conditioning; 0.7 s; 10.5 GB VRAM, 7 GB low-VRAM; Community License — free <$1M revenue) · 2) Hunyuan3D-2.1 (~10 GB shape; the food paper's backbone; EU/UK/KR carve-out, 1M MAU cap) · 3) TRELLIS.2-4B (MIT, best fidelity, 24 GB VRAM — cloud tier).
- URLs: github.com/Stability-AI/stable-point-aware-3d · huggingface.co/tencent/Hunyuan3D-2.1 · huggingface.co/microsoft/TRELLIS.2-4B · github.com/VAST-AI-Research/TripoSG (MIT, 8 GB, geometry-only)

## Lane 5 — Simulation stacks (swarm)

- **Rung-2 eval rendering: BlenderProc2** — `pip install blenderproc`; Cycles path-traced; GT: depth, normals, instance+semantic seg, optical flow, 6D pose; **built-in Kinect-style depth-noise model**; active (Blender 4.4.3, June 2025). github.com/DLR-RM/BlenderProc
- Runners-up: Kubric (richer GT, Docker, thinner maintenance), Infinigen (procedural photoreal scenes, **no parametric fruit generator** — fruit bowl is a static asset [unverified]).
- **Rung-3 deformation+force: Genesis** — unified FEM/MPM/PBD/SPH, **tactile + contact-force sensors**, differentiable MPM, native ray-tracing, `pip install genesis-world`, single RTX 4090; **v1.1.1 released 2026-06-09**; ~29k stars. Open item: per-vertex deformation-field accessor not doc-confirmed (likely yes). github.com/Genesis-Embodied-AI/Genesis
- **DiffTactile** (ICLR 2024, same lab): FEM elastomer presses MLS-MPM object, two-way coupling → contact forces, differentiable — exactly the finger-press scenario. github.com/Genesis-Embodied-AI/DiffTactile
- **MuJoCo 3 flex**: lightest install, mature; deformation field + contact forces readable; rasterized rendering only. mujoco.readthedocs.io
- Avoid: Isaac Sim (16 GB VRAM / 64 GB RAM), TDW (LTS/frozen).

## Lane 6 — Existing datasets (swarm)

| Rank | Dataset | GT | Real photos? | Access/license | Fit |
|---|---|---|---|---|---|
| 1 | **MetaFood3D** (Purdue) | metric meshes (fiducial-calibrated), weight, nutrition codes, volume, depth/normals | yes (iPhone RGBD) + renders | non-commercial; site cert error — **verify in browser**: lorenz.ecn.purdue.edu/~food3d | B strong (banana confirmed), C strong, A partial (orange unverified) |
| 2 | **Nutrition5k** (Google) | per-ingredient mass, calories, macros; overhead RGB-D (metric encoding) — no meshes | yes (real cafeteria plates) | **CC-BY 4.0**, 181.4 GB, gsutil direct (`gs://nutrition5k_dataset/`) | C strong; no A/B |
| 3 | OmniObject3D | scanned meshes, point clouds, videos | both | openxlab; metric scale **unverified** | A/B maybe |
| 4 | Google Scanned Objects | metric meshes (sim2real) | renders only | CC-BY 4.0, 13 GB | calibration; no produce |
| 5 | NutritionVerse-3D | 105 food scans + nutrition; scale unverified (Polycam) | scans real; imagery rendered | Kaggle | weak |
| 6+ | CO3D / MVImgNet | SfM — **scale ambiguous, not metric** | yes | NC licenses, TB-scale | shape only |

- Also: MetaFood CVPR-2024/2025 challenge sets (high-precision scans, deliberately no explicit scale references — mirrors our monocular problem, arXiv 2407.09285).
- **Coverage verdict:** C (plate→calories) fully covered; B (banana) covered pending MetaFood3D access check; **A (sphere radius) = gap → tape-measured oranges + ruler are the best ground truth.**

## Open items

1. Vivek: open https://lorenz.ecn.purdue.edu/~food3d/ in a browser (automated fetch hit a TLS error) — confirm download path, size, license, orange presence.
2. Confirm Genesis exposes per-vertex deformation field via Python API (when rung 3 starts).
3. Verify Voyager inference-time metric scale + WorldMirror license clause only if we adopt them.
4. Hunyuan3D 3.x open-weights status unverified (2.1 is the safe open release).
