# THOUGHTS — Rung 3-vL Wave B.2: Perceptual-Loss Validation Gate + Normal⟷Impressionist Render Mode

*Pre-planning reasoning. Project root: `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry`. All prose here is continuum-mechanics / applied-math / engineering framing. The source paper is referred to only as **Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024**. File/dir names that carry legacy identifiers (e.g. `tactile_elastography_figN.png`) are fixed identifiers and are quoted verbatim, never paraphrased into prose.*

---

## 1. Restated problem — and what "solved" concretely means

Wave B.1 shipped a 15-entry phantom library (heterogeneous linear-elastic solids with per-element modulus maps, built via Route-1 FEM internals) and a GTK viewer. Vivek's open question is: **how do we know our phantoms are faithful replicas of the benchmark geometries depicted in Xiang et al.?** Wave B.2 is the answer: a machine-scored, figure-grounded validation gate. Its scoreboard is the *evidence package* Vivek reviews before walking the B.1 GUI human checkpoint — B.2 validates B.1; that ordering is the entire point.

Four deliverables:

1. **Normal⟷Impressionist render mode.** Normal = today's honest element-wise faceted rendering (`samples/knife.py`, untouched). Impressionist = a *new* module (`samples/impressionist.py`) producing translucent volumetric point-scatter renders that mimic the visual idiom of the paper's 3D views (verified by prior direct figure inspection: their 3D ground-truth views are translucent scatter; their slice views are faceted element-wise; their reconstructions look diffuse because the inverse solution is diffuse). GUI integration = a surgical additive toggle in `gui_sample_library.py` choosing which renderer subprocess to dispatch — no refactor of working code (cardinal rule).

2. **Perceptual-loss validation gate.** A mapping MANIFEST (JSON): figure → subplot → classification (`gt|recon|apparatus|plot`) → library entry → matched camera view, page-cited against the paper PDF (`papers/10.1109_tro.2025.3577024.pdf`, raw page text in `tactile_elastography_reconstruction/tactile_elastography_pageN_raw.txt`). All 15 extracted figures covered. **CRITICAL TARGET RULE: only `gt`-classified subplots become scoring targets.** The paper's reconstruction panels are their inverse solver's *output*; matching them would replicate the solver's smoothing error. Recon panels are excluded and reserved as the future rung-5a baseline report card. Then: render our matched benchmark entries in the matched impressionist views, compute a perceptual similarity per (our render, paper GT crop) pair, and emit a per-sample scoreboard (JSON + markdown) with the loss driven toward zero.

3. **Outer-shell re-confirmation.** Cylinder outer (`fig4e_cylinder_hole_inclusion`) and true sphere outer (`sphere_demo`) rebuild/load correctly: tet-volume sum vs analytic volume, zero NaNs. Both already have cache npz files; this is a recorded re-check, not a rebuild from scratch (unless the check fails).

4. **Atomized comparison gallery.** Smallest visual unit = one rendered phantom view = one *atom*. Per gt-atom, ONE composed image: our impressionist render LEFT | paper crop RIGHT | loss number + metric definition in the header. All atoms in `perceptual_loss/` at project root. Delivery: disk + `SendUserFile` at the terminal. **Telegram is DISCONNECTED this session — the SESSION_HANDOFF line about Telegram delivery is superseded; do NOT attempt it.**

**"Solved" = the machine-checkable stopping criterion, verbatim:**
- (a) manifest JSON exists, covers all 15 figures, every subplot classified + page-cited;
- (b) every gt-atom has a composed comparison image in `perceptual_loss/` with loss in header;
- (c) scoreboard JSON + markdown with per-sample scores + metric definition;
- (d) cylinder + sphere outer re-confirmation recorded (volume check, no NaNs);
- (e) a NEW `verify_wave_b2.py` passes AND `verify_all.py` + `verify_wave_b.py` + `verify_wave_b1.py` still pass with the shipped verifiers **byte-identical** (sha-checked, never edited);
- (f) `impressionist.py` importable + GUI hook present + screenshot evidence of both render modes for ≥2 benchmark entries.
- Then the human checkpoint: Vivek reviews gallery + scoreboard at the terminal, THEN walks the B.1 GUI checklist.

---

## 2. FEASIBILITY FIRST — does a solution plausibly exist?

**Verdict: EXISTS.** Every component reduces to operations already validated in this codebase or to zero-install library calls. Recon performed before writing this file:

- **All 15 entries are built.** `samples/build_log.json` shows `built: True` for every spec including `fig4e_cylinder_hole_inclusion` and `sphere_demo`; `samples/cache/` holds a `<entry>_mesh.npz` for all 15. Rendering needs only the npz (vertices, tets, emap) — **Genesis is not needed**; the 22 s kernel compile is irrelevant to this wave.
- **The renderer template exists.** `knife.py` (194 lines) is a clean npz→PyVista pipeline with the validated offscreen recipe (`Plotter(off_screen=True)`, `DISPLAY=:1`, screenshot-size sanity gate). `impressionist.py` is the same skeleton with `add_mesh`-faceted swapped for translucent point-scatter (cell-centroid point cloud colored by per-element E, low opacity, `render_points_as_spheres` / `style='points_gaussian'`). This is well inside pyvista 0.48.4's documented capability.
- **The GUI hook is additive.** `gui_sample_library.py` dispatches `knife.py` as a *subprocess* (`KNIFE = str(SAMPLES_DIR / "knife.py")`). A toggle widget + a second dispatch constant (`IMPRESSIONIST = ...`) + a branch at dispatch time is a strictly additive change — no working code path is modified, satisfying the cardinal rule.
- **The metric is zero-risk.** `skimage.metrics.structural_similarity` is already installed (scikit-image 0.25.2 confirmed in `.venv`). Loss = 1 − SSIM. **Decisive supporting fact from figure recon: Xiang et al. label their own reconstruction panels with SSIM and PSNR** — so an SSIM-family gate speaks the paper's own evaluation language. This is not an arbitrary metric choice; it is the field-native one.
- **The figure substrate exists.** 15 caption-bearing crops in `extracted_figures/`; per-page raw text for citations; figs 4 and 5 visually confirmed as GT-top / recon-bottom subplot grids (fig 4: seven sample groups a–g matching our `fig4a..g` entries; fig 5: three groups matching `fig5a..c`).
- **The verifier pattern exists.** Three green verifiers + `meta/build-rung-3-vl-wave-b-1ny9q0v/SHIPPED_VERIFIER_SHAS.txt` establish the byte-identical regression discipline; `verify_wave_b2.py` extends the pattern without touching them.
- **Venv landmine confirmed and routable-around.** `pip list`: torch 2.11.0+cu128 (pinned), no torchvision, no lpips. The SSIM path never invokes pip. LPIPS stays an optional, guarded, fully-reversible upgrade.

**The one honest caveat (does not flip the verdict):** "loss driven toward zero" cannot mean *absolute* zero for cross-source image pairs. Our render and the paper's crop differ in colormap, background, resolution, antialiasing, and figure-compression artifacts — these set a nuisance noise floor on any image-space metric. The gate is feasible and meaningful as a *structural-correspondence score under a documented preprocessing pipeline* (grayscale, common resize, background handling), with "driven toward zero" operationalized as: minimize per-pair loss over camera/preprocessing choices, record the residual, and let Vivek judge the gallery side-by-sides (which is exactly why the atom images put render and crop adjacent). A scoreboard where geometry-matched pairs score systematically better than mismatched pairs is achievable and is the real validation content.

---

## 3. Key unknowns — what must be learned during the build

1. **The full subplot inventory.** Only figs 4 and 5 have been inspected at subplot granularity. The other 13 figures must each be swept and every subplot classified `gt|recon|apparatus|plot` with a page citation. Unknown until done: which figures beyond 4/5 depict samples at all (candidates: figures showing `model1_shallow` / `model2_deep`), and the exact gt-atom count (estimate: ~25–40 atoms across ~10–13 paper-matched benchmark entries).
2. **Subplot crop coordinates.** The extracted figures are single PNGs; atomization needs per-subplot pixel boxes. Manual-by-inspection (Read the figure, record boxes in the manifest) is auditable; automated whitespace segmentation is faster but error-prone on dense grids with colorbars. Method choice and per-figure verification effort are unknowns.
3. **SSIM noise floor.** What does 1 − SSIM look like for a *correctly matched* pair after preprocessing vs a deliberately mismatched pair? Must be measured early (one pilot pair, e.g. fig4a) — it calibrates what "good" means on the scoreboard and decides preprocessing (grayscale vs channel-wise, resize policy, background masking, possibly rendering our view with a paper-like colormap to kill hue nuisance).
4. **Camera-view matching.** The paper's 3D scatter views sit at specific azimuth/elevation/zoom. Matching is by-eye iteration per view; convergence speed unknown. Manifest must record final camera params for reproducibility.
5. **Impressionist look tuning.** Point size, opacity, point density (cell centroids ~10³–10⁴ per phantom vs the paper's voxel-grid density), and whether `points_gaussian` or sphere-rendered points best reproduce the translucent-scatter idiom. Pure aesthetics iteration; bounded but unknown duration.
6. **GUI display of impressionist output.** Whether the toggle merely switches which PNGs the existing preview pane shows (cheap) or needs a new preview slot (slightly more). Must be resolved against the actual `_build_*_pane` layout without modifying working paths.
7. **(Only if the optional LPIPS upgrade is attempted)** whether the cu128 index (https://download.pytorch.org/whl/cu128) carries a torchvision wheel exactly matching torch 2.11.0+cu128, and whether pip can install it with `--no-deps`-grade discipline that provably leaves torch untouched (post-check: `pip list` shows torch 2.11.0+cu128 AND `python -c "import torch; assert torch.cuda.is_available()"`). If anything is off: uninstall torchvision/lpips, fall back to SSIM. Default plan does not attempt this.

---

## 4. Assumptions and risks

**Assumptions (each grounded in recon or prior verified findings):**
- A1. Prior figure-inspection findings hold: paper GT slice views are faceted element-wise; 3D views are translucent scatter; recon panels are diffuse solver output. (Verified previously; reuse, don't re-derive.)
- A2. The npz cache is the single source of truth for rendering; no settle-sims are re-run; Genesis is untouched this wave.
- A3. `DISPLAY=:1` X server is live (GUI ran on it during B.1) and pyvista offscreen screenshots work per the validated Wave-A recipe.
- A4. The benchmark↔figure correspondence is the naming convention itself (`fig4a..g`, `fig5a..c`) plus spec provenance for `model1_shallow`/`model2_deep`; the manifest makes it explicit and page-cited.
- A5. SSIM on preprocessed grayscale crops is an acceptable primary metric — defensible because it is the paper's own reported metric family.
- A6. The orchestrator's instruction supersedes SESSION_HANDOFF on two points: B.2 is GO (explicit go recorded ~2 AM CDT 2026-06-10), and delivery is disk + SendUserFile (Telegram disconnected).

**Risks and mitigations:**
- R1. **Touching working code.** Cardinal-rule violation is the project's gravest failure mode. Mitigation: `impressionist.py` is new; the GUI change is one additive widget + one additive dispatch branch; shipped verifiers are sha-checked before and after; `verify_wave_b2.py` includes the byte-identical check.
- R2. **Metric nuisance dominance.** Raw SSIM across colormap/background mismatch could make all scores uniformly bad, gutting the gate's discriminative value. Mitigation: pilot pair first (unknown #3); preprocessing pipeline documented in the metric definition printed in every atom header; optionally render impressionist views in a paper-matched colormap for scoring while keeping viridis for the GUI.
- R3. **Target leakage.** Accidentally scoring against a recon panel would replicate the paper solver's error — the exact failure the GT-only rule exists to prevent. Mitigation: classification is a manifest field; the compositing/scoring code *refuses* any atom not classified `gt`; verify_wave_b2 asserts no recon-classified subplot appears in `perceptual_loss/`.
- R4. **Atomization errors.** Wrong crop boxes silently corrupt every downstream score. Mitigation: every composed atom is itself the audit artifact (paper crop visible RIGHT); a visual pass over the gallery before delivery.
- R5. **The pip landmine.** Any torchvision/lpips attempt that disturbs torch kills the GPU on this driver. Mitigation: default plan never runs pip; LPIPS is opt-in, from the cu128 index only, with mandatory post-checks and a rollback path. The scoreboard records WHICH metric was used regardless.
- R6. **Scope creep in figure coverage.** 15 figures × all subplots is a large manual sweep. Mitigation: classification is cheap per subplot (four buckets); only gt subplots get the expensive treatment (camera match, render, compose).
- R7. **Prose framing drift.** Artifact prose must stay continuum-mechanics/engineering; legacy identifiers in paths are quoted as fixed strings only. Mitigation: framing rule stated at the top of every emitted artifact; final pass over manifest/markdown prose.

---

## 5. Candidate approaches

### Approach A — Manifest-first, SSIM-only, manual atomization (RECOMMENDED)
Pipeline: (1) figure sweep → manifest JSON (all 15 figures, every subplot classified + page-cited + pixel boxes + entry/camera mapping); (2) `impressionist.py` + GUI toggle + two-entry screenshot evidence; (3) outer re-confirmation (tet-volume sum vs analytic, NaN scan) recorded into the wave artifacts; (4) pilot pair → freeze preprocessing → render all matched gt views → compose atoms with 1−SSIM in headers → scoreboard JSON+md; (5) `verify_wave_b2.py` + sha-check of shipped verifiers + full regression run; (6) SendUserFile gallery + scoreboard.
- **Pros:** zero install risk; metric matches the paper's own evaluation family; every atom is self-auditing; fully inside validated tooling.
- **Cons:** manual crop boxes are labor; SSIM is less "perceptual" than a learned metric; by-eye camera matching iterates.

### Approach B — Approach A + guarded LPIPS upgrade
Same pipeline; after the SSIM scoreboard is green and archived, optionally install torchvision from the cu128 index, verify the torch pin and CUDA availability, install lpips, re-score, and emit a second scoreboard column. Rollback (uninstall both) on any anomaly.
- **Pros:** a learned perceptual metric is more aligned with "looks like the paper's view" than SSIM.
- **Cons:** touches the landmine for marginal evidentiary gain (Vivek's gate decision rides on the gallery + SSIM, not on metric sophistication); adds a failure mode the wave doesn't need. Only attempt with explicit headroom; never as a blocker.

### Approach C — Automated atomization (segmentation-driven crops)
Use whitespace/edge projection profiles (scikit-image, already installed) to auto-detect subplot bounding boxes, then visually verify each box before it enters the manifest.
- **Pros:** scales across ~15 figures; reproducible crop derivation.
- **Cons:** dense grids with embedded colorbars and per-panel labels (fig 4 has ~40+ panels) break naive segmentation; verification effort may equal manual effort; a hybrid (auto-propose, vision-verify, hand-correct) is the only safe form. Worth a 30-minute spike on fig 4; fall back to manual boxes if precision <100%.

### Approach D — Multi-metric hedge (SSIM primary + auxiliary statistics in JSON only)
Compute 1−SSIM as the header metric, and additionally record MS-SSIM-style multi-scale SSIM and a normalized histogram-correlation per pair in the scoreboard JSON (markdown and atom headers stay single-metric per spec).
- **Pros:** hedges single-metric noise; richer future 5a baseline.
- **Cons:** more numbers to explain; risks diluting the single clear gate number Vivek asked for. Only include if it costs nothing extra at scoring time.

**Recommendation: A as the spine, C as a bounded spike inside A's stage 1, D's extras only if free, B strictly optional and last.**
