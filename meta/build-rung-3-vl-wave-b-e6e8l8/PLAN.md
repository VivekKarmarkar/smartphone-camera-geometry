# PLAN — Rung 3-vL Wave B.2: Perceptual-Loss Validation Gate + Normal⟷Impressionist Render Mode

*Project root: `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry`. All prose in continuum-mechanics / applied-math / engineering framing. Source paper referred to only as **Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024**. Legacy identifiers in file paths (e.g. `tactile_elastography_figN.png`) are fixed strings, quoted verbatim, never paraphrased into prose. Spine = Approach A from THOUGHTS.md (manifest-first, SSIM-only, manual atomization), with C as a bounded spike, D's extras only if free, B strictly optional and last.*

---

## 1. RELEVANT SKILLS

| Skill (exact name) | Where in the pipeline | Why it genuinely fits |
|---|---|---|
| `find-evidence-in-paper` | Stage 1 (manifest) | The manifest's subplot classifications (`gt` vs `recon`) are load-bearing claims with page citations — the CRITICAL TARGET RULE rides on them. This skill returns verbatim excerpts + page numbers and appends to the per-paper journal, which **already exists for this paper** (`tactile_elastography_reconstruction/find-evidence-in-paper_tactile_elastography.md`). Use it to verify the figure-level claims the scoring targets depend on (e.g. that the upper panel rows of the benchmark figures depict prescribed ground-truth modulus distributions while lower rows depict the inverse solver's output, and that the authors report SSIM/PSNR as their own evaluation metrics). Per standing memory: never deliver an inference in citation voice — this skill is the verification channel. |
| `niche-library-research` | Stage 2 (impressionist module), before writing code | pyvista (<5k GitHub stars) is exactly the skill's target class. The impressionist renderer uses the less-traveled corner of its API — `style='points_gaussian'`, per-point opacity/emissive options, `render_points_as_spheres` — where option-name hallucination is likeliest. One bounded dispatch on "pyvista 0.48 translucent point-cloud scatter rendering, offscreen" before writing `samples/impressionist.py`. Do NOT re-research the already-validated offscreen recipe (knife.py is the template). |
| `formal-decompose` | Stage 4 (preprocessing freeze), before writing the scorer/compositor | The crop→preprocess→SSIM mapping and the atom-composition layout (LEFT render / RIGHT crop / header band) are spatial mappings between two image domains under competing constraints (aspect preservation, common resize, window size vs crop size, readable header). The skill exists to force inputs/outputs/bounds/invariants before code — exactly the anti-vibes guard the metric pipeline needs, since every downstream score inherits this spec. |
| `swarm` (optional, scoped) | Stage 5 (render–match–compose loop) only | Once the manifest is frozen, per-entry camera matching + rendering + atom composition across ~10–13 benchmark entries is embarrassingly parallel and rubric-driven. A small swarm can cut wall-clock substantially. Strictly scoped: the Stage-1 classification sweep stays single-threaded (cross-figure consistency of the `gt|recon|apparatus|plot` call is the gravest correctness risk and must be one judgment), and swarm agents never run pip, never touch shipped files. Skip if the serial loop proves fast enough after the pilot. |

**Explicitly considered and rejected:** `extract-figures-from-paper` (already done — 15 crops on disk; re-running would churn validated inputs), `paper-download`/`paper-download-hack` (PDF already at `papers/10.1109_tro.2025.3577024.pdf`), `ask-question-about-paper` (claim-driven `find-evidence-in-paper` is the tighter fit; raw page text answers open questions directly), `visual-verify` (Playwright/frontend-only — wrong substrate for offscreen pyvista PNGs; atom self-audit is built into the gallery design instead), `compval` (numerical validation of math theorems, not image-pipeline builds), `deep-research`/`litreview` (no open research question — all context is on disk), `pdf` (raw per-page text already extracted), `latex`, `email`, `find-flight` (no fit), Telegram/`share` skills (**Telegram is DISCONNECTED this session — delivery is disk + SendUserFile at the terminal, full stop**), `gitcommit`/`gitpush` (project root is not a git repo).

---

## 2. CREDENTIALS

**None required.** Every input is already on local disk (paper PDF, per-page raw text, 15 figure crops, 15 built mesh caches in `samples/cache/`), rendering is offscreen pyvista in the project `.venv`, and the primary metric (SSIM via scikit-image 0.25.2, already installed) requires zero installs. The optional LPIPS upgrade (Approach B) needs only anonymous access to the public wheel index at https://download.pytorch.org/whl/cu128 — no account, no API key — and is OFF by default per the pip landmine protocol (torch==2.11.0+cu128 is pinned; pip never touches torch; any anomaly → uninstall torchvision/lpips, fall back to SSIM). Delivery uses the terminal SendUserFile tool — no external service.

---

## 3. STOPPING CRITERION (output-verifiable)

> **From the project root, `.venv/bin/python samples/verify_wave_b2.py` exits 0, AND the SendUserFile call delivering the `perceptual_loss/` gallery + scoreboard to the terminal returns success.**

`verify_wave_b2.py` is a NEW verifier (shipped verifiers are never edited) that internally asserts, machine-checkably, the full spec (a)–(f):

- (a) `perceptual_loss/manifest.json` exists; covers all 15 of `extracted_figures/tactile_elastography_fig1..15.png`; every subplot carries a classification in `{gt, recon, apparatus, plot}`, a page citation, pixel crop box, and (for `gt`) a library-entry + camera mapping.
- (b) every `gt`-classified atom has a composed comparison image in `perceptual_loss/` whose header embeds the loss value + metric definition; **zero** `recon`-classified subplots appear as scoring targets (target-leakage assertion).
- (c) scoreboard JSON + markdown exist with per-sample scores and the metric definition (which metric was used is recorded).
- (d) cylinder outer (`fig4e_cylinder_hole_inclusion`) and sphere outer (`sphere_demo`) re-confirmation artifact exists and records tet-volume-vs-analytic agreement and zero NaNs.
- (e) `samples/verify_all.py`, `samples/verify_wave_b.py`, `samples/verify_wave_b1.py` are byte-identical to the SHA snapshot recorded at wave start (`meta/build-rung-3-vl-wave-b-e6e8l8/SHIPPED_VERIFIER_SHAS_B2.txt` — note: the prior wave's SHA file pins only two of the three; B.2 records all three in its own meta dir without editing the old file) AND all three still exit 0.
- (f) `samples/impressionist.py` imports cleanly; the dispatch hook string is present in `gui_sample_library.py`; both-mode screenshots exist for ≥2 benchmark entries.

The human checkpoint follows the machine gate, never replaces it: Vivek reviews gallery + scoreboard at the terminal, THEN walks the B.1 GUI checklist (B.2 validates B.1 — that ordering is the point).

---

## 4. ORDERED PLAN OF ATTACK

0. **Pre-flight (baseline + landmine fencing).** `sha256sum` the three shipped verifiers → `meta/build-rung-3-vl-wave-b-e6e8l8/SHIPPED_VERIFIER_SHAS_B2.txt`; run all three, confirm green baseline; confirm `.venv` facts read-only (`pip list | grep -Ei 'torch|lpips|torchvision|scikit-image|pyvista'`) — **no pip runs in the default plan**. Confirm `DISPLAY=:1` live and the offscreen screenshot recipe works (one knife.py render of `fig4a`).
1. **Stage 1 — Manifest.** Single-threaded sweep: Read each of the 15 crops, classify every subplot `gt|recon|apparatus|plot`, record pixel boxes (bounded ≤30-min auto-segmentation spike on the fig-4 grid via scikit-image projection profiles; fall back to manual boxes unless precision is 100%), map `gt` subplots → library entries (`fig4a..g`, `fig5a..c`, `model1_shallow`, `model2_deep` candidates) → camera-view intent; page-cite each figure from `tactile_elastography_reconstruction/tactile_elastography_pageN_raw.txt`. Verify the load-bearing classification claims via **find-evidence-in-paper**. Emit `perceptual_loss/manifest.json`.
2. **Stage 2 — Impressionist module + GUI hook.** **niche-library-research** bounded dispatch on pyvista point-scatter; write `samples/impressionist.py` (NEW file; knife.py skeleton: npz → cell-centroid cloud colored by per-element E, translucent scatter, offscreen screenshot gate); additive-only GUI change in `gui_sample_library.py` (one toggle widget + one `IMPRESSIONIST = ...` dispatch constant + one branch — no working path modified); capture both-mode screenshots for ≥2 benchmark entries.
3. **Stage 3 — Outer re-confirmation.** Load the two cached meshes, tet-volume sum vs analytic volume, NaN scan over vertices/E-map; record results (JSON + short md) in this wave's meta dir. Rebuild only on failure.
4. **Stage 4 — Pilot pair + preprocessing freeze.** **formal-decompose** the crop→score mapping and atom layout; run one matched pair (fig-4 group a) AND one deliberately mismatched pair to measure the SSIM noise floor; freeze the documented preprocessing (grayscale, common resize, background handling, optional paper-matched colormap for scoring only); the frozen definition is the metric text printed in every atom header. Loss = 1 − SSIM (field-native: the authors themselves report SSIM).
5. **Stage 5 — Full scoring run.** For every `gt` atom: match camera by-eye iteration (record final camera params in the manifest), render impressionist view, compose atom (our render LEFT | paper crop RIGHT | loss + metric definition header) into `perceptual_loss/`; optionally **swarm** the per-entry loops after the rubric is frozen. Emit scoreboard JSON + markdown (per-sample scores, matched-vs-mismatched calibration row, metric record). Visual pass over the full gallery (R4 audit).
6. **Stage 6 — Verifier + regression.** Write `samples/verify_wave_b2.py` asserting (a)–(f) above; run it plus the three shipped verifiers; all exit 0; SHA check byte-identical.
7. **Stage 7 — Delivery + human checkpoint.** SendUserFile: composed-atom gallery, scoreboard md, both-mode screenshots. Write `HUMAN_CHECKPOINT.md` in this wave's meta dir directing Vivek: review gallery + scoreboard, then walk the B.1 GUI checklist. **No Telegram delivery attempts.**
8. **Stage 8 — OPTIONAL, last, headroom-only: guarded LPIPS.** Only after the SSIM scoreboard is archived: install torchvision from the cu128 index, mandatory post-checks (`pip list` shows torch 2.11.0+cu128; `python -c "import torch; assert torch.cuda.is_available()"`); any anomaly → uninstall torchvision/lpips, SSIM stands. A second scoreboard column, never a blocker.
