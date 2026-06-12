# Smartphone Camera Geometry — The Ladder

**Problem statement.** Point a consumer smartphone camera — noisy sensor, dirty lens, one monocular view — at an everyday object and extract physics from pixels: first *what it is*, then *its measurements*, then *how it deforms and what forces act on it*. Each rung of the ladder asks one more question than a camera should be able to answer, and needs exactly one more piece of machinery to answer it.

**Origin:** defined by Vivek via Telegram voice messages, 2026-06-09. This file is the canonical map of the rungs.

---

## Rung 1 — Name the shape

**Question:** Given one photo, does the object fit a standard named shape (sphere, cube, ...)?
**Status:** ✅ Solved by inspection — any modern VLM does this. Zero build needed.
**Excitement:** none. **Time:** minutes.

## Rung 2 — Measure the shape

**Question:** Given one photo, extract *metric* parameters (sphere radius in cm) and *volume* (mL) — for nameable shapes and for arbitrary blobs (banana, plate of food).
**Core obstacle:** monocular scale ambiguity — a small orange close up and a melon far away project identically.
**Architecture:** one pipeline, two output tracks, routed automatically by parametric fit residual:

- **Track A (parametric):** SAM-2 segmentation → metric monocular depth (Depth Pro / Metric3D v2 / UniDepth) → back-project to point cloud → RANSAC primitives + superquadric library fit → shape name, parameters with units, uncertainty, residual. (A bent/tapered superquadric *is* a banana; tip-to-tip axis = first PCA axis; height off chord = sagitta → curvature.)
- **Track B (volumetric):** close the visible surface — SPAR3D single-image-to-closed-mesh for the hidden back side — impose scale from metric depth (MDMS-style global-scale solve) → volume in mL + principal-axis dimensions. *Volume doesn't need a shape name.* Downstream: × food-density prior → mass → calories (quantitative upgrade to fuel-check).

**Routing principle:** good parametric fit → "nameable shape + parameters"; poor fit → "no standard name, here's volume + dimensions." The residual decides, not a human.
**Literature anchor:** arXiv 2602.13041 (Feb 2026) implements nearly this exact pipeline for food volume (0.21 MAPE) — rung 2 is de-risked engineering, not novelty.
**Eval data:** MetaFood3D (metric meshes + volume + nutrition; access TBV in browser), Nutrition5k (real plates, CC-BY), and — for the sphere target, where no clean dataset exists — Vivek's tape-measured fruit photographed over Telegram.
**Status:** 🟡 Fully specced, not yet built. **MVP order:** orange → banana → plate of food.
**Excitement:** #3 (first contact with reality). **Time:** 1–2 sessions MVP; 2–4 sessions full.

## Rung 3 — Manufacture the data (re-scoped 2026-06-09)

**Original question** ("can a smartphone see deformation + force?") proved deep, so it was recursively decomposed. **Rung 3 now = prove ONE instance of the training-data tuple is manufacturable in simulation.** The original question moves to rung 4.

**The target instance** — the Tactile Elastography paper's apparatus (Xiang et al., IEEE T-RO 2025; PDF in `papers/`) rebuilt inside Genesis, **plus the one thing they lacked: a smartphone camera in the scene** (their own stated future work is replacing robot-kinematics tracking with external tracking — our smartphone IS that, cheaply):

> Franka arm + gel sensor quasi-statically presses a soft sample on a table; a deliberately-degraded scene camera records video; ground truth rides along for free.

**One data instance = (smartphone video, tactile stream, casing 6D pose, surface deformation field, applied force).** Once one instance exists, scaling is a for-loop with domain randomization.

### Rung 3-vL — Sample library layer (scaffolding)

**STATUS: Wave B.1 BUILT ✅ (2026-06-10, autonomous run wf_8615b4d4-d41, first attempt, all 3 verifiers green incl. byte-identical shipped verifiers).** GUI redesign + fidelity fixes landed: instant composite Default view + [Default|Axial|Sagittal|Coronal], chatbot prompt box w/ in-entry mic, B/C tag system (12 benchmarks undeletable w/ hard guard; customs delete-to-trash w/ confirm) + filter, kPa legend clear of mesh, feature-adaptive meshing (Mickey ears: 110→7,945 inclusion-tets), TRUE sphere outer (sphere_demo, 234k elem, volume-checked), loud no-silent-reinterpretation banner. New: library_meta.py, verify_wave_b1.py, samples/trash/. **HUMAN CHECKPOINT OPEN: GUI walkthrough** (GUI relaunched on display :1; checklist in meta/build-rung-3-vl-wave-b-1ny9q0v/HUMAN_CHECKPOINT.md). Re-verify: `sha256sum --check meta/build-rung-3-vl-wave-b-1ny9q0v/SHIPPED_VERIFIER_SHAS.txt && .venv/bin/python samples/verify_all.py && samples/verify_wave_b.py && samples/verify_wave_b1.py`. Wave C (physical twins) future.

**Wave B status (2026-06-10, autonomous run, first attempt — superseded by B.1):** The COMPLETE 12-entry paper library (fig4a–g + fig5a–c + Models 1/2; approximations page-cited), `geometry_wave_b.py` (cylinder/hemisphere/hyperboloid outers; cone/torus/cake/blob/hole SDF masks), `prompt_to_spec.py` (claude -p → schema-valid spec), `gui_sample_library.py` (GTK3: text prompt + push-to-talk + dropdown + companion knife), 36 knife screenshots, voice path CLI-verified from a real .oga, Wave A regression green. Re-verify: `.venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_all.py`. **HUMAN CHECKPOINT CLOSED ✅ (2026-06-10 02:16 CDT):** Vivek live-mic-tested the GUI and spoke the CANONICAL example into existence — `hemisphere_mickey_mouse_inclusion` (1 cm hemisphere, 100 kPa matrix, three-blob Mickey Mouse inclusion at 5× contrast: head + two ears) — voice → arecord → transcribe → claude → validator-passed spec → 12,136-element heterogeneous build, zero NaNs → three knife views, all autonomous from one utterance. The library's first voice-born phantom is entry #013. **3-vL Waves A+B fully verified, including the human loop.** Wave C (physical twins) remains future.

**Wave A status (2026-06-10 ~3:50 AM, autonomous /meta→/goal run, first attempt, 53/53 spec checks):** Artifacts in `samples/`: `sample_schema.json`, `ceiling_validator.py` (self-tested; E ∈ [1 kPa, 1 MPa], contrast hard-cap 100×/advisory 10×, requested+applied provenance), `specs/model1_shallow.json` + `specs/model2_deep.json` (the elastography paper's Models 1 & 2 — library entries #001/#002; 10× contrast, bottom fixed, settle-verified, no NaNs), `builder.py` (Route-1 per-element internals write), `knife.py` (PyVista clip-plane, axial/sagittal/coronal, E-map single-source-of-truth verified), 6 cross-section screenshots, `build_log.json`, re-runnable `verify_all.py`. Plan/audit trail in `meta/build-rung-3-vl-wave-a-lm7i03/`. Interactive knife: `.venv/bin/python samples/knife.py model1_shallow --interactive`. Deferred: staircased tet boundaries (mesh refinement), Waves B (voice/text generative) and C (physical twins).

Samples are *data, not code*. JSON spec: `{outer geometry, dimensions, E_matrix, inclusions: [{shape, pose, E}]}`. Three waves:
- **Wave A — paper replicas:** the elastography paper's phantom set (cubic silicone + 4 mm hard inclusion, spherical-hole phantom, hemisphere/toy models with inclusions; gel 0.12 MPa, objects 0.001–4 MPa). Bonus: their published reconstruction results become a free validation benchmark for our sim.
- **Wave B — user-driven generative:** voice/text → spec ("hemisphere, E=1, Mickey-Mouse-shaped inclusion at E=10") via transcribe.py + GTK GUI + LLM parsing → mesh booleans → tet mesh.
- **Wave C — physical twins:** the spec doubles as a manufacturing order (silicone casting / multi-material printing) for real-world validation later.

**✅ Heterogeneity verdict (2026-06-09, niche-library-research, 3 agents incl. EMPIRICAL GPU CONFIRMATION — full report in `research/genesis-heterogeneity-2026-06-09.md`):** YES, confirmed working on the laptop GPU (RTX 2000 Ada, 8 GB). **Route 1 (FEM, the quantitative path):** mu/lam are per-element solver fields; post-build `to_numpy → centroid-mask → from_numpy` writes verified — a 100× stiff core measurably changes deformation (−9.4% max squash). Exact known per-tet E-map = the elastography answer key, same representation as the paper's target e ∈ Rᵐ. **Route 2 (MPM, the supported path):** fully-embedded entities with different E bond through the shared grid — stable, stiffness contrast physically expressed (host −40% extent vs inclusion −3–10%). Rigid inclusions in MPM: stay embedded. **Cavity trap (empirical):** tetgen silently FILLS internal cavities — emulate holes via near-zero-E elements instead. **Numerics discipline:** contrast ≤100× (documented high-E explosions in the wild; paper's range 0.001–4 MPa is safe). **Setup trap:** this machine's driver (CUDA 12.8) needs torch pinned from the cu128 index — default PyPI torch silently loses the GPU. Working venv at `.venv`, test scripts at `hetero_tests/`. Nobody has done this publicly. **3-vL Wave A: GREEN-LIT.**

**vL design additions (Vivek, 2026-06-09):**
- **Stiffness ceiling validator** — in the spec schema, not just the GUI: hard E bounds + contrast cap (~100× max, 10× default), any entry path (GUI/voice/JSON) clamps + warns, and the spec records both requested and applied values (provenance — the JSON never silently lies).
- **The knife 🔪** — interactive cross-section viewer (PyVista clip-plane widget): drag a plane through the sample, halves open, cut faces colored by the per-element E-map — the *same array* written into Genesis (single source of truth). Standard axial/sagittal/coronal presets. Not decoration: it's the library's verification instrument (inclusions are invisible from outside), and later the science instrument — slice pressed samples to inspect deformation/stress fields against the known E answer key.

**Demo flow, locked with Vivek 2026-06-10 (identical for v0 and v1):** pick a library sample (knife-inspect first) → place on table → quasi-static press strategy → in-scene smartphone records → three occluder scenarios, one video each (Franka / hand mesh + sensor / bare) → labels beside each video. **The ONLY v0→v1 delta is what the gel IS** (rigid prop + taxel costume vs. real FEM pad + SAP contact + pin-spring F/T readout); library, knife, press, camera, costumes, label plumbing are byte-identical.

### Rung 3-v0 — Costume gel (one end-to-end instance)

Rigid hemispherical tip + ElastomerTaxel (GelSight-like signals, mechanics faked) on the Franka; spring vertex-constraint press → **applied force known by construction (F = k·Δx)**; deformation = `get_state().pos − init_positions`; camera records actual `.mp4`; labels saved alongside. All APIs verified (see `research/genesis-api-findings-2026-06-09.md`).
**Stopping criterion (script-checkable):** video plays and shows the press; labels.npz holds per-frame deformation + force; force rises monotonically with dent depth; all five streams from one scene.
**Occluder design (2026-06-10 refinement):** training videos show the SENSOR HEAD pressing but NO robot arm — the arm existed only to replicate the paper's apparatus; for data generation the sensor-shaped rigid body is driven directly (prescribed pose trajectory), physics still from the spring press. Occluder domain randomization = swap the visible prop (sensor head / rigged hand mesh / finger / glove) — this is what forces occluder-invariance in the learned model.
**The three-variant demo matrix (Vivek's spec, 2026-06-10):** same scene, same sample, same press trajectory — three occluder costumes, all Genesis-native: (1) **Franka arm + sensor** (paper-replica look; doubles as the Use-B benchmark scene), (2) **human hand mesh + sensor** (deployment look; posed static mesh via gs.morphs.Mesh riding the press point), (3) **nothing** (bare sensor head or invisible presser; clean-view control). Physics identical (spring press) in all three ⇒ **identical ground-truth labels across variants** ⇒ a free occluder-invariance test set: the trained net should output the same fields for all three videos of the same press; divergence = quantitative occluder sensitivity, and variant 3 isolates pure-occlusion error. One sample, one press, three costumes, one truth. **Vid2vid (Replicate) arm→hand transfer: reserve as masked realism augmentation ONLY — generative editing can hallucinate near the contact zone, and those pixels are the label-bearing signal; mask-protect the contact region + verify label consistency if ever used.**
**Process:** good /meta + /goal candidate — Vivek triggers; the generated workflow consumes tonight's research artifacts + sample spec #001.
**Excitement:** #4 (assembly). **Time:** 1–2 sessions.

### Rung 3-v1 — Real gel

Swap exactly one component into the proven v0 harness: a small FEM elastic pad **vertex-pinned to the arm tip** (shipped Genesis pattern), pressing the sample under the SAP coupler (FEM-FEM contact; float64 + implicit solver).
**The trick worth publishing:** the gel↔arm pin constraints transmit contact force as computable spring forces — **the mounting itself is a simulated wrist F/T sensor**, bypassing Genesis's soft-contact sensor blindness.
**Plan written only after v0's report card** (sim speeds, SAP behavior are inputs, not assumptions).
**Excitement:** #1 — unpublished trick, uncharted Genesis territory, closes the "press → (video, deformation, force) dataset" gap nobody has filled. **Time:** 2–5 sessions, fat error bars.

### Rung 3-v2 — Frozen-Sparsh grades the world model (Vivek's design, 2026-06-10)

Synthesize the sensor's internal view from v1's physical gel state (TACTO — Meta's own DIGIT simulator — or Taxim's optics-calibrated GelSight renderer; render the sensor Sparsh was trained on) and feed it through **frozen, untouched Sparsh** (encoder + force/pose decoders). **The audit direction is flipped on purpose:** real-trained Sparsh is the fixed reference instrument; the match/mismatch GRADES OUR SIM. No fine-tuning — you don't recalibrate the ruler to fit the thing you're measuring.
**Readout protocol:** Sparsh's published force-estimation error on real benchmarks is the NOISE FLOOR. Synthetic-input error ≈ their real-data error ⇒ the sim is operationally indistinguishable from reality for this operator. Error above the floor = the measured, cleanly-attributed synthetic gap — the price tag on trusting the world model.
**Bonus stake:** Sparsh's force-field task (T1A) is evaluated only qualitatively in their paper (reality has no dense force-field ground truth; our sim does) — this doubles as the first quantitative dense-field audit of a Sparsh-class tactile model.
**Time:** ~2 sessions of integration after v1.

### Rung 3-vD — The data-collection lab (added 2026-06-10)

Once v1 gives a visceral feel for what ONE instance of data collection looks like, package it: the scaled factory — press at chosen locations (Bayesian or scripted), record the full tuple per press, batch over library samples and domain randomizations. **Its output format is dictated by downstream consumers:** rung 4 wants (video → force/deformation) pairs; rung 5 wants operator-sampling sets — one press = one boundary excitation/response pair, a multi-press session = one sampled operator Λa paired with the known interior E-map a. Built after v1; the meta workflow for it is written with v0/v1's lessons in hand.

## Rung 4 — Answer the original question (future)

**4P/4F split (Vivek's restructure, 2026-06-10 ~4:40 AM):**
- **4P (partial):** video → force + deformation fields on the VISIBLE region only — as originally discussed. Stays as sanity/fallback arm.
- **4F (full):** video → the ENTIRE surface deformation + force fields, hidden regions inferred — i.e., manufacture the full Neumann-to-Dirichlet sample NIO wants natively. **The strategic point: concentrate the novelty in ONE layer.** Instead of three stacked unsolved problems (video→partial net + NIO→elasticity + NIO→partial data), 4F makes the chain: video → full NtD pair (4F, the one hard learned step) → NIO-extended-to-elasticity on FULL data (engineering-grade) → interior E-map. Old 5b-hard (partial-data NIO) becomes the comparison arm.
- **Why 4F is plausible:** (i) mask-to-predict is exactly JEPA's pretraining objective and LANO's published mechanism (mask observed regions to create artificial supervision — for forward operators; 4F transplants it); (ii) the 2026 EIT data-completion paper (Chen-Yang-Yi, arXiv 2602.07813, in `papers/`) validates completion-then-invert in the Calderón setting with theoretical bounds (conditional diffusion completes partial DtN → off-the-shelf solver); (iii) quasi-static elastic surface fields are elliptically smooth — the visible majority strongly constrains the hidden remainder; (iv) **the force field is nearly free: we KNOW the applied traction everywhere by construction** (zero off-patch, gel-measured on it) — it can even be an input, leaving deformation completion as the real learned task.
- **Honest limit:** hidden-region values are inferred, not measured — 4F must output uncertainty, and the sim grades completion error per viewpoint (the information-availability curve again). Novelty positioning: the completion PATTERN is published (EIT 2026); ours is video-input, elasticity, known-traction structure.
- **Architecture-agnostic frontier map (swarm four, 2026-06-10 ~5:15 AM — full map + code links in `research/mono-surface-solutions-2026-06-10.md`):** depth/normals/pointmaps solved-or-nearly from one camera (VGGT-class pointmap transformers = 2025 breakthrough; ViT+DPT = proven fallback; materials still open). Deformation: physics-SfT lineage (Thin-Shell-SfT best; physics-guided SfT also recovers stiffness — rung-5 bridge) is the strongest existing candidate but ALL per-scene optimization → **the 4P incumbent benchmark to beat**. Properties: spatial stiffness fields exist only as multi-view/per-scene (PhysDreamer) or VLM-guessed (PhysGS); **Vid2Sim (June 2025) = our program in miniature** (sim-trained, feed-forward, masked-video-SSL backbone — stops at multi-view + scalar where we go monocular + field). **Five-direction convergence: every sweep tonight (operators, JEPA, geometry, deformation, properties) terminates at the same unoccupied cell — feed-forward × monocular × dense field × mechanically measured.** 4F encoder shortlist = three-way ablation: V-JEPA 2.1 vs VideoMAE vs VGGT-style.
- **4F prior-art sweep (3-lane swarm, 2026-06-10 ~5 AM — full report `research/jepa-surface-sweep-2026-06-10.md`):** the full architecture does NOT exist; every component is independently validated. JEPA→dense: V-JEPA 2.1 (**init from 2.1, not 2** — plain V-JEPA 2 was weak at dense until the Dense Predictive Loss redesign). JEPA→physical fields: PI-JEPA (grids). Template-frame deformation from video: St4RTrack (regression). Multi-view pretext: CroCo→VGGT lineage (reconstruction/regression, rigid-first). RGB→dense force field: PressureVision++ (hands). Video→deformation+force jointly: only PhysTwin (per-scene optimization, multi-view RGB-D — strongest systems benchmark). Four-axis white space confirmed: JEPA loss × multi-view deforming-scene × template-frame decode × physical fields = unoccupied. 4F = St4RTrack's representation × PI-JEPA's objective × PressureVision/Deep-DIC decode heads, fed by the factory's dense GT.
- **4F architecture settled (Vivek, 2026-06-10 ~4:55 AM): multi-view JEPA pretraining + template-frame field decoding.** Different monocular views of the SAME press = JEPA pairing (content = physical state; nuisance = camera pose/noise/lighting); the factory mints unlimited multi-camera renders label-free for this phase. JEPA = the representation half only — a supervised field-decoder head (latent → full-surface deformation + force) completes it, trained on Genesis GT; possibly init from Meta's pretrained V-JEPA. **Output fields live on the rung-2 TEMPLATE surface, not image space** — multi-view consistency becomes trivial and the rung-2→rung-4 chain becomes structural. Footnotes: view-invariance ≠ information creation (hidden side still inferred → uncertainty output + per-viewpoint sim grading stay); multi-view training improves single-view inference by teaching the state→view projection manifold.
- **LANO architecture read (2026-06-10, post-skim):** three pieces — MAE/BERT-style mask-to-predict training (+ consistency loss), **boundary-first autoregressive generation in latent space** (Physics-Cross-Attention → latent tokens → progressive outward propagation; avoids blurry all-at-once completion), mesh-free point-set inputs. **JEPA verdict: adjacent, not identical** — loss on reconstructed field values (MAE-style), not latent embeddings (JEPA-style); carries the masking + latent-prediction DNA. Three mismatches in our favor: their task is temporal next-frame (dynamics), ours static completion (strictly easier, quasi-static); their boundary-first propagation maps exactly onto visible-surface → occluded/hidden propagation; point-set encoding fits our irregular visible-surface clouds. Design fork kept open: two blocks (4P video→patchwise, then LANO-style patchwise→full — modular, block 2 trains on pure field data, no rendering) vs one end-to-end block (video→full with training-time masking). Same sim data feeds both.

Scale the v1 generator → dataset → train **video in → (deformation field, force field) out** → then answer: *how much force information lives in external video alone?*

**Established epistemics (the trust map):**
- The network automates harvesting every signal in the pixels (texture tracking, looming flow ≈ (x/Z)·Δz, minification, shading) — it makes observability *empirical*, not irrelevant. It cannot recover signal that isn't there, and in low-information regimes it hallucinates confidently. Side view = trust; head-on = audit.
- Deformation head: well-posed geometry. Force head: smuggles a material prior in the weights — fails silently on look-alike materials. Outs: instrumented indenter at deployment, or force output with uncertainty.
- **The publishable scientific core:** the information-availability curve — force/deformation accuracy vs. viewing angle and material diversity, measured against sim ground truth.

**Architecture sketch (2026-06-10, Vivek's JEPA intuition, refined):** V-JEPA-style encoder pretrained on abundant unlabeled sim video (cheap to generate) + dense task-decoder heads (deformation field, force) trained on the labeled tuples — exactly the Sparsh pattern (their SSL variants literally include I-JEPA) transplanted from tactile images to external video. Caveat: JEPA latents make occluder-invariance cheap to learn, but occluder domain randomization is what *creates* it.

**Real-world final exam:** Vivek's tape measure, kitchen scale, fruit — and for force, his Tekscan sheets or a GelSight Mini (~$500).
**Excitement:** #2 (deepest, but gated). **Time:** weeks at evening cadence.

---

## Rung 5 — The full inverse problem (added 2026-06-10)

**Question:** from MULTIPLE quasi-static loading videos of an object, reconstruct the full INTERIOR stiffness map — solve the entire elastography inverse problem from a smartphone. Feeds on 3-vD's operator-sampling datasets (one press = one boundary excitation/response pair; a session = one sampled operator Λa; ground truth a = the per-element E-map we set). Four parallel solver tracks, deliberately diverse:

- **5a — Bayesian + inverse FEM (the paper's way):** recreate Tactile Elastography's interleaved loop (per-press inverse solve → credibility-weighted Gaussian posterior → max-uncertainty next press). Baseline + sanity anchor against their published SSIM/PSNR numbers.
- **5b — Neural Inverse Operators (Mishra group, ETH):** paper downloaded (`papers/10.48550_arxiv.2301.11167.pdf`, journal: `neural_inverse_operators_reconstruction/`). Their training sample = (Λa, a): the boundary observation operator — represented as a SET of boundary input/output function pairs (Dirichlet/Neumann pairs (g_k, Ψ_k)) — mapped to the interior coefficient via DeepONet-branch-over-pairs + FNO. **Structural match to our build is strong: our multi-press session IS operator sampling.** Bonus: NIO claims robustness to fluctuating measurement counts and is "orders of magnitude faster" than PDE-constrained optimization — exactly the learned surrogate the elastography paper wishes for. **With the 4F restructure, 5b's primary form = NIO extended to ELASTICITY on full NtD data (engineering-grade); the partial-data extension becomes the comparison arm.**
- **Citation-sweep verdict (3-lane swarm, 2026-06-10 ~4:30 AM):** the exact cell — operator→interior-coefficient from patch-restricted press/observe data — remains UNOCCUPIED, but the neighborhood is active (2024–26). Two-camps map: operator-learning papers all assume full boundary coverage (NIO; Calderón-via-DeepONets arXiv 2212.08941 — theory anchor; de Hoop et al. FNO-EIT 2511.20361; ND-DeepONet 2407.17182); partial-data papers aren't operator-learning (KTC2023 partial-boundary EIT winners 2407.01559). Classical anchors: Kenig–Sjöstrand–Uhlmann (Annals 2007) + Imanuvilov–Uhlmann–Yamamoto (JAMS 2010) — partial-boundary determination is well-posed ⇒ learnable. **Near-misses downloaded to `papers/`:** PI-DIONs (Cho & Son, ICLR 2025, 2412.03161 — unsupervised inverse operator learning from partial measurements, confirmed NIO citer that Semantic Scholar's own index dropped); LANO (2601.15547 — mask-to-predict partial-observation learning for FORWARD operators; 4F's architectural precedent); EIT data-completion diffusion (Chen-Yang-Yi 2602.07813 — completion-then-invert in Calderón, theoretical bounds; 4F's pattern precedent). S2 lane screened 87 citers (vs OpenAlex's 10 — preprint tail matters).
- **5c — PINN:** physics-informed network with the unknown E-field as trainable; slower, but an independent epistemic check.
- **5d — Classical adjoint:** PDE-constrained optimization with old-school initialization + adjoint solver — the conventional-methods control arm.

Scoreboard for all four: same 3-vD datasets, same ground-truth E-maps, same metrics (SSIM/PSNR/RMSE per the elastography paper) — a controlled solver bake-off reality could never referee (it lacks interior ground truth; we set it).

## Build order (resequenced 2026-06-10 ~5:30 AM — compute-aware)

**Wave B GUI (running) → 3-v0 → 3-v1 (→ 3-v2 Sparsh audit) → 3-vD factory → rung 5b NIO-extended-to-elasticity + 5a baseline → 4P/4F LAST.**
Rationale: everything except 4F is laptop-shaped — NIO-class models (DeepONet+FNO, ~tens of M params, operator-pair data not video) train comfortably on 8 GB; 5a is CPU scipy; only 4F's video encoder is compute-heavy. Deferring 4F to last also upgrades its evaluation: by then the full-data chain (sim fields → NIO → E-map) works end-to-end, so 4F gets graded on downstream E-map degradation (the metric that matters), not field MSE in a vacuum. Rung 2 (fruit, tape measure) remains an independent quick-win thread.
**Reality-check menu for rung 3+ (fruit is rung-2-only):** 3D-printed/cast phantoms from vL specs (Wave C — the spec schema is already a manufacturing order) · GelSight Mini (~$500) · **Sparsh's released force-labeled DIGIT dataset (75k F/T-synced samples — a real-world tactile anchor for free)** · Tekscan sheets for coarse force.
**Project thesis (Vivek, 5:30 AM):** an isolated FEM service gives physics without optics; a renderer gives optics without physics; the Genesis world's value is the CONJUNCTION — one press simultaneously mints video tuples (4P/4F), operator pairs (5a-5d), tactile streams (3-v2/Sparsh audit), and end-to-end chains.

## Principles established (2026-06-09)

1. **Ground truth must be more trustworthy than the system under test.** (Why Marble's AI-estimated metric scale can't grade our AI — and why Genesis, tape measures, and fiducial-scanned datasets can.)
2. **No material priors about the measured object.** Calibrating your instrument is fine; assuming the orange's Young's modulus is not. Deformation is geometry; force needs either an instrument or an admitted prior.
3. **The shared observable of two touching bodies is the interface *shape*** — not their displacement fields. (Resolves the gel-vs-object deformation confusion: object patch deformation = measured interface shape − rung-2 rest template.)
4. **Decompose until the bottom of the stack is a finite, buildable artifact.** "Can a smartphone see force?" became "can a for-loop produce labeled videos?"
5. **Never debug two new things at once.** v0 proves the harness; v1 swaps one component.
6. **Samples are data, not code.** The spec schema comes first; v0's sample is library entry #001.

## Quasi-static capture protocol ladder (rung 3/4 deployment)

Side-view video (2 of 3 displacement components measured, free) → press-hold-orbit per load step (all 3, well-posed, costs a wrist motion) → + laser pointer (speckle/interferometric class, costs $5). Phase-based algorithms (visual-microphone lineage) promote head-on viewing from hopeless to weakly observable.

## Artifacts so far

- `papers/10.1109_tro.2025.3577024.pdf` — Tactile Elastography (T-RO 2025), the rig blueprint
- `papers/10.48550_arxiv.2410.24090.pdf` — Sparsh (FAIR), learned tactile→force decoders
- `research/world-model-survey-2026-06-09.md` — 6-agent survey: Marble, world models, image-to-3D, sim stacks, datasets
- `research/genesis-api-findings-2026-06-09.md` — verified Genesis APIs + v0 recipe + corrections
- `tactile_elastography_reconstruction/` — per-page raw text + evidence journal (find-evidence-in-paper)
- Genesis repo clone: `/tmp/genesis_repo` (v1.1.1)
