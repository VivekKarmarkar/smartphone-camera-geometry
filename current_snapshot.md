# Current Snapshot — smartphone-camera-geometry

**As of 2026-06-11 ~04:00 CDT.** A precise record of where the project stands: what just finished, what is pending Vivek's hands-on test, and what comes next. `RUNGS.md` is the canonical ladder map; `SESSION_HANDOFF.md` is the live frontier doc; this file is the point-in-time snapshot.

---

## What the project is

Point a consumer smartphone camera at an everyday object and extract a ladder of increasingly hard mechanics — shape → metric size → deformation+force → full interior stiffness map. The current build effort is **rung 3-vL**: a machine-verified phantom **sample-library platform** built in the Genesis physics engine, whose outputs are validated by perceptual comparison against the figures of the rung-3 source paper (Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024).

---

## What just finished (shipped + machine-verified)

All waves built autonomously via the `/meta` → generated-workflow → `/goal` chain, each gated on a re-runnable verifier; shipped files kept byte-identical across waves (SHA-snapshot enforced).

| Wave | What it delivered | Status |
|---|---|---|
| **A** | Engine: spec schema, stiffness-ceiling validator, Route-1 per-element heterogeneous FEM builder, PyVista "knife" clip-plane viewer, `verify_all.py` | ✅ verified |
| **B** | 12-entry paper-replica library + GTK GUI + voice/text prompt path; Vivek voice-built the Mickey-Mouse phantom (#013) | ✅ verified |
| **B.1** | GUI redesign + fidelity fixes (composite default view, tag filters, guarded delete, kPa legend, feature-adaptive meshing, true sphere outer) | ✅ verified |
| **B.2** | Perceptual-loss validation gate + Normal⟷Impressionist render mode; manifest over all 15 figures (GT-only targets), 52/67 gt atoms scored, metric = 1−SSIM | ✅ verified |
| **B.3** | **Meshless flat-slice renderer + slice-family re-score + AI sample generation** | ✅ verified 8/8 |

### B.3 headline result (the most recent win)
- **Slice family closed:** mean perceptual loss **0.9135 → 0.4018**, anticorrelated atoms **8 → 0**, all 41 re-scored atoms improved, 39/41 now at/below the v2 matched calibration floor (0.7577).
- **Mechanisms removed by construction:** flat normal-on rasterizer (no oblique 3-D clip), per-atom manifest depth (fig7/fig8 depth stacks no longer compared against one preset plane), content-bbox registration, and an **empirically sampled paper colormap** (blue → light-gray → dark-red; fig4 and fig7/8 families proven to match — see `COLORMAP_EVIDENCE.md`).
- **Honest ceiling:** the worst remaining atom (`fig4_b_gt_z_slice`, 0.8405) lags because **our render is smoother than the paper's coarse-faceted FEM panel** — matching it further would mean mimicking a mesh-display artifact, not physics. (The paper's GT slices genuinely ARE faceted element-wise.)
- **Scope kept honest:** the 3-D scatter family was NOT re-scored (impressionist already matched at grade; B.2 rows stand bit-identical); 2 crossing-plane overview atoms were explicitly excluded with reasons, not silently dropped; centered-inclusion placements flagged as chosen-not-cited.
- **AI sample generation works:** 3 custom (category C) samples built with zero NaNs via `ai_suggest.py` → `claude -p` — `cylinder_centered_cone`, `cylinder_eccentric_sphere`, `hyperboloid_torus_midheight`.
- **Resilience note:** the B.3 run survived two API-session-limit walls via journal resume (colormap phase cached across resumes) and was independently re-verified on Opus 4.8.

---

## Pending tests from Vivek's side (the open human checkpoints)

1. **Live GUI review of B.3** — relaunch the GUI and exercise the new controls:
   ```
   cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && DISPLAY=:1 python3 samples/gui_sample_library.py
   ```
   (System `python3`, not the venv — GTK/cairo are system packages. Close any old Sample Library window first.)
   - **Meshless** checkbox (next to Impressionist) → flat in-plane cross-section views.
   - **AI suggestion** button → AI writes a prompt, populates the text box, auto-builds a custom sample.
   - **AI batch** button → batch generate N samples (default 5).
2. **Scoreboard v3 review** — `perceptual_loss/scoreboard.md` (B.2 archived at `scoreboard_b2_archive.*`); confirm the slice-family improvement reads as expected.
3. **B.1 GUI walkthrough** — the original B.1 punch-list checkpoint (`meta/build-rung-3-vl-wave-b-1ny9q0v/HUMAN_CHECKPOINT.md`) was never formally walked; B.2/B.3 scoreboards are now its validation evidence.

---

## What's next (agreed build order)

1. **3-vD — data-collection factory.** Mass-produce training tuples from the library: one press = one boundary excitation/response pair; a session = one sampled operator.
2. **Rung 5b — Neural Inverse Operators extended to elasticity.** The nearest research delta; laptop/weekend-scale. (NIO + uniqueness groundwork already read; `research/` has the analysis. Note: Nakamura–Uhlmann 1994 global-uniqueness claim was retracted by the 2003 erratum — cite honestly.)
3. **4P / 4F — video → deformation+force fields.** Compute-heavy, deferred last by design. 4F (full-surface field) is the confirmed white-space niche.
4. **Rung 2 — metric radius/volume (fruit + tape measure).** Independent quick-win thread, available anytime; de-risked engineering per the literature sweep.

### Optional small follow-ups surfaced by B.3
- The 2 fig6 crossing-plane overview atoms remain on B.2 rows (flat-slice model doesn't apply) — could get a dedicated oblique-overview comparison if desired.
- Centered-inclusion placement vs the paper's off-center blobs is a known residual SSIM cost (documented, not a bug).

---

## Hard environment facts (carry forward)

- venv at `.venv` — **never reinstall torch** (pinned `torch==2.11.0+cu128`; default PyPI torch is cu130 and silently kills the GPU on this driver).
- GPU = RTX 2000 Ada 8 GB. First Genesis kernel compile ~22 s.
- Heterogeneity = Route-1 (FEM per-element μ/λ written into the live solver before first step, implicit solver). tetgen FILLS cavities → emulate holes as near-zero-E.
- GUI runs on **system python3** (GTK/cairo); render/build subprocesses use the venv interpreter.
- This session: Fable 5 repeatedly crashed on conversational turns (content-classifier choke); background workflows were unaffected. Switched to Opus 4.8 for stability.
