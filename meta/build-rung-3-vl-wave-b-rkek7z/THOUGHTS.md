# THOUGHTS — Wave B.3: slice-family metric closure + AI-originated sample generation

Problem statement received 2026-06-10 (Vivek, terminal, after reviewing the Wave B.2
gallery). Project root: `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry`.
Source paper referred to throughout only as **Xiang et al., IEEE T-RO 2025,
DOI 10.1109/tro.2025.3577024**. All framing: continuum mechanics / engineering.

---

## 1. Restated problem — and what "solved" concretely means

Wave B.2 shipped a frozen perceptual-loss scoreboard (52 gt atoms, loss = 1 − SSIM
under the METRIC_SPEC_B2 pipeline). Its own diagnosis, which Vivek has accepted:

- The **3-D translucent-scatter family is closed** (9 atoms, 0.51–0.73; best atom
  0.5099 sits *below* the 0.5761 matched-calibration floor). These scores carry over
  untouched.
- The **slice / cross-section family lags by construction** (43 atoms, 0.64–1.10,
  8 atoms anticorrelated): the Normal `knife.py` preset renders an *oblique
  iso-camera view of the clipped 3-D body* with in-frame scalar bar + title, while
  the printed ground-truth panels are *flat in-plane 2-D modulus maps*. Three
  compounding defects: (i) idiom mismatch end-to-end, (ii) fig7/fig8 depth-stack
  atoms (10–14 distinct depths per model) were all compared against ONE fixed preset
  plane instead of their per-atom manifest depth, (iii) at least two fig8 model-1
  crop boxes are misregistered onto printed header text rather than panels.

Wave B.3 = three workstreams that turn the factory into the full sample-library
platform:

**W1 — slice-family closure.**
1. New lean module `samples/meshless.py` (no Genesis import): flat, normal-on,
   in-plane modulus map of a named clip plane at a parameterizable depth; smooth
   "meshless" appearance (no tet facet edges, no wireframe); paper-matched colormap
   determined *empirically* from the printed colorbars/panels (documented with
   evidence); scored frame carries zero ink (no scalar bar / title / axes); a
   legend-bearing display variant is allowed for the GUI only.
2. Crop-box re-audit of ALL gt subplot boxes in `perceptual_loss/manifest.json`
   (visual overlay read per figure), repair of every misregistered box (the two
   flagged fig8 model-1 atoms at minimum; fig7/fig8 exhaustively), re-snipped crops,
   and a revision log in the manifest provenance block (original box, revised box,
   reason). Classifications stay frozen; only boxes/crops are revisable.
3. v2 metric-prep freeze for the slice family (formal decomposition of
   registration: content-bbox alignment, aspect handling, physical-extent mapping),
   extending — not editing — METRIC_SPEC_B2; re-score all 43 slice atoms with the
   same skimage SSIM core; per-atom camera/depth refinement bounded ~5 rounds;
   re-composed atom images (meshless render LEFT | repaired crop RIGHT | v2 loss
   header); **scoreboard v3** (JSON + md) with the B.2 scoreboard archived first
   (`scoreboard_b2_archive.{json,md}`), a NEW slice-family calibration row
   (matched + deliberately mismatched pilot under v2 prep), 3-D rows carried over,
   and an honest engineering reading.

**W2 — AI-originated samples.**
4. "AI suggestion" GUI button: a new module `samples/ai_suggest.py` reuses the
   shipped `claude -p` pathway (`prompt_to_spec.py:301-321` is the exact template,
   model claude-haiku-4-5, env-scrubbed invocation) to emit ONE novel sample
   description distinct from the current entry list; the text visibly POPULATES the
   existing prompt box (the shipped voice path `gui_sample_library.py:805`
   `self.prompt_entry.set_text(transcript)` is the precedent — "same text path as
   typing"); the existing generate→validate→build flow then runs automatically,
   landing the entry in the CUSTOM category.
5. "AI batch generate" button with user-input count (default 5): N suggestions
   built SERIALLY (one GPU; first Genesis kernel compile ~22 s, never kill before
   ~120 s), progress narrated in the GUI log pane, plus a headless CLI equivalent
   (`.venv/bin/python samples/ai_suggest.py --batch N --build`).

**W3 — verification + delivery.**
6. New `samples/verify_wave_b3.py` (stopping criteria a–g below); the eight shipped
   files (`knife.py`, `builder.py`, `prompt_to_spec.py`, `perceptual_score.py`, the
   four verifiers) are byte-frozen against a wave-start SHA snapshot;
   `gui_sample_library.py` receives ONLY additive hook blocks mirroring the shipped
   `IMPRESSIONIST_DISPATCH` pattern (lines 80–81, 409–417, 575–580, 615–645).
7. Delivery of scoreboard v3 + sample meshless atoms + GUI screenshot via
   SendUserFile (proactive); human checkpoint telling Vivek to close + relaunch the
   GUI with system `python3` (NOT the venv interpreter — cairo/GTK are system
   packages) on DISPLAY :1.

**"Solved" =** verify_wave_b3.py exits 0 AND the four shipped verifiers still exit 0
byte-identical; meshless.py CLI-renders a clean flat slice at a named plane+depth in
the documented paper-matched colormap; MESHLESS_DISPATCH hook present and the GUI
still constructs headlessly; manifest revision log + repaired crops on disk; every
slice-family gt atom has a new composed image and scoreboard v3 exists with B.2
archived, slice calibration row included, 3-D rows unchanged; ai_suggest.py verified
end-to-end once for real (one AI custom entry built, zero NaNs, in build_log.json)
plus a real batch ≥ 2; both buttons present with screenshot evidence; artifacts
delivered to Vivek with the relaunch note.

---

## 2. FEASIBILITY FIRST

**Verdict: a solution exists — high confidence.** Every load-bearing ingredient was
verified on disk in this session, not assumed:

- **The field to slice exists and is renderer-ready.** `samples/cache/*.npz` holds
  `vertices (N,3) float32`, `tets (M,4) int32`, `emap (M,) float64` (verified on
  `fig4a_cube_cake_mesh.npz`: 53 383 vertices, 300 657 tets). A flat in-plane
  modulus map is plain field interpolation on a regular grid — no Genesis, no
  camera. `scipy 1.15.3`, `matplotlib 3.10.9`, `pyvista 0.48.4`, `PIL 11.3.0`,
  `skimage 0.25.2` all confirmed inside `.venv` (torch 2.11.0+cu128 untouched;
  zero new installs needed).
- **Per-atom depths are already recorded.** Manifest `camera_intent.plane` carries
  strings like `"z-depth 0.4 cm"` per fig7/fig8 atom (verified on `gt_m2_z0.4cm`,
  `gt_m1_z0cm`). The depth-parameterizable renderer has its inputs waiting.
- **Colormap determination is evidence-backed, not guesswork.** fig4 panels carry
  printed colorbars with MPa labels at usable resolution; fig7 has a colorbar at its
  right edge. Sampling colorbar pixel ramps gives an empirical LUT directly — the
  renderer can consume the sampled LUT itself, which sidesteps "name that colormap"
  entirely while satisfying "same color coding as the paper, determined empirically."
- **The GUI hook template is shipped and green.** The Wave B.2 `IMPRESSIONIST_DISPATCH`
  block (constant at line 80–81, checkbox at 409–417, dispatch branch at 575–581,
  `_show_impressionist` at 615–645) is exactly the additive pattern to mirror, and
  `verify_wave_b2.py` check_f already demonstrates how to verify such a hook
  headlessly.
- **The claude -p pathway is shipped.** `prompt_to_spec.py` `call_claude()` shows the
  exact env-scrubbed CLI invocation with auth/CLI error taxonomy; `claude` is on
  PATH (`~/.local/bin/claude`). The voice-transcript path already populates the
  prompt box programmatically — the AI-suggestion button is the same wiring with a
  different text source.
- **Verifier back-compat is reconcilable — but only by design (see Risks).** I read
  `verify_wave_b2.py` checks a–c closely: check_a validates manifest `box_px` only
  *structurally* (4 numbers, in-bounds) — in-place box revision is verifier-safe;
  check_b pixel-pins the B.2 root `atom_*.png` files against recomposition from
  `fragments_b2/` + the recorded crop paths, and rejects ORPHAN `atom_*.png` files
  in `perceptual_loss/` root; check_c pins `scoreboard.json` to the frozen
  METRIC_LINE, the B.2 calibration values, and 52 rows whose losses are bit-equal to
  `fragments_b2/` and appear verbatim in `scoreboard.md`. So scoreboard v3 must be a
  backward-compatible superset and all new artifacts must land at NEW paths. This is
  fully achievable — but a naive "overwrite the scoreboard" breaks stopping
  criterion (g). It is the single design landmine of the wave, and it is now mapped.

Nothing in the spec requires capabilities that don't exist on this machine; the
remaining uncertainty is about *how well the new metric closes the gap*, not whether
the deliverables can be built. The spec itself hedges that correctly ("an honest
engineering reading of what moved and what remains") — matching the calibration band
is the bar, not a magic loss number.

---

## 3. Key unknowns / what must be learned

1. **The empirical colormap(s).** fig4 slice panels read blue-matrix /
   warm-inclusion; the fig4_a z-slice crop is blue with a *pale-blue* blob (soft
   region of the same ramp). Possibly different ramps per figure family (fig4 vs
   fig7/fig8). Must be sampled from colorbar pixels per family and documented with
   an evidence image; JPEG ringing at print resolution will add noise to the LUT.
2. **Depth convention.** How "z-depth d cm" maps to domain coordinates:
   `model1_shallow` is a 1 cm cube with inclusion center at z = 0.0075 m, i.e.
   0.25 cm below the top (contact) face — so depth is almost certainly measured
   downward from the top surface (`z_plane = H − d`). Must be confirmed against
   inclusion visibility across the printed depth stacks (inclusion should peak at
   d ≈ 0.25 cm for model 1, ≈ 0.75 cm for model 2) before freezing.
3. **Printed-panel aspect vs physical aspect.** fig7 gt crops on disk are 34×17 px —
   a 2:1 box for what should be a square cross-section of a cubic domain. Either the
   printed thumbnails are genuinely non-square, or these boxes are part of the
   misregistration Vivek flagged ("some of the final samples have been snipped
   incorrectly"). The crop re-audit must settle this BEFORE the registration
   decomposition is frozen, because it decides whether v2 prep needs an explicit
   anisotropic physical-extent mapping step.
4. **SSIM meaningfulness at 34 px source crops.** Upscaling a 34×17 crop to the
   scoring grid makes interpolation the dominant texture. The slice-family
   calibration row (matched + mismatched pilot under v2 prep) is the designed
   detector; grid size / window may need their own bounded freeze for this family.
5. **Exact additive UX for mutual exclusion** (Impressionist vs Meshless): two
   checkboxes with cross-untoggle handlers in new code is the cheapest additive
   option; a Gtk RadioButton group would require touching the shipped Impressionist
   construction — forbidden. Must be settled and documented.
6. **Auto-build past the modal tag dialog.** `save_fresh_spec()` requires a human
   tag via a modal dialog; the AI path needs an additive save helper that supplies
   an AI-generated tag without the dialog (and without refactoring the shipped
   save path), then chains builder via the existing `done`-callback serialization
   (`busy_proc` gating).
7. **GUI process state at checkpoint time.** The spec says the GUI is running as
   PID 622208 on :1; `ps` shows no `gui_sample_library` process right now. The
   checkpoint note must handle both states (close if running, then relaunch with
   system python3).
8. **AI-suggestion diversity + validity rate.** How reliably claude-haiku-4-5 emits
   one-line phantom descriptions that are (a) distinct from the passed entry list
   and (b) survive spec validation; the batch path needs a bounded retry posture.
9. **Whether all 9 slice-family entries have npz caches on disk** (fig4a–g,
   model1_shallow, model2_deep) — fig4a–f confirmed; the rest presumably present
   since `knife.py` renders them, but must be checked, not assumed.

---

## 4. Assumptions and risks

**Assumptions**
- `emap` is the per-tet modulus in Pa, the same field `knife.py` colors; slicing it
  is the correct physical quantity for the printed "prescribed modulus" panels.
- The paper panels render the same prescribed-modulus field over the full domain
  cross-section (panel border = domain boundary), so content-bbox alignment is a
  valid registration anchor after crops are repaired.
- System python3 + GTK constructs the GUI headlessly on :1 (proven by B.2's
  verifier); pyvista offscreen works on :1 (proven by B.2 timing table).
- matplotlib use for LUT work and image writing is in-venv and install-free
  (confirmed 3.10.9).
- The four shipped verifiers currently exit 0 (B.2 shipped green); the wave-start
  SHA snapshot will capture them before any work.

**Risks**
1. **Verifier back-compat landmine (the big one).** Overwriting `scoreboard.{json,md}`
   or re-snipping crops IN PLACE breaks `verify_wave_b2` check_b/check_c. Mitigation
   (decided up front): repaired crops → new dir (e.g. `crops_b3/`); meshless renders
   → `renders_b3/`; v3 composed atoms → a subdirectory (root `PL.glob("atom_*.png")`
   is non-recursive, so `perceptual_loss/atoms_b3/atom_*.png` is orphan-safe); v3
   fragments → `fragments_b3/`; `scoreboard.json` v3 keeps the B.2 `atoms` rows
   bit-identical (losses still bit-equal to `fragments_b2/`), keeps
   `metric.definition` = frozen METRIC_LINE, keeps the B.2 `calibration` block, and
   adds NEW keys (`atoms_v3` / `calibration_slice_v2` / `metric_v2`); `scoreboard.md`
   v3 carries the frozen metric line verbatim, every B.2 atom key and 4-decimal loss
   (as the "v1 column"), plus the new v2 columns. Manifest `box_px` revised in place
   (check_a is structural only) with the revision log under provenance (additive
   key, unvalidated by check_a).
2. **Underdelivery on the score even with a perfect renderer** — tiny source crops,
   print-resolution texture. Covered by the honest-reading requirement and the
   slice-family calibration row; the deliverable is the *closed methodology*, not a
   guaranteed loss value.
3. **Crop re-audit scope creep** — 100+ subplot boxes exist; the audit is bounded to
   gt-class boxes (52) with fig7/fig8 exhaustive, others overlay-checked.
4. **GTK re-entrancy in the auto-chain** — generate→save→build must chain through
   the existing `done` callbacks honoring `busy_proc`, never nested event loops.
5. **GPU contention / serial discipline** — batch builds strictly serial; check
   `nvidia-smi` before builds; never kill a Genesis build before ~120 s.
6. **Colormap mis-identification** — mitigated by consuming the *sampled* LUT
   directly rather than asserting a named map, with the evidence image archived.
7. **Per-atom depth refinement budget** — ~5 bounded rounds × 43 atoms is fine
   serially (B.2 measured ~1.3 s/render-score; a flat rasterizer should be faster);
   no swarm needed.

---

## 5. Candidate approaches

### A. Meshless renderer as a direct field rasterizer (no camera at all) — favored
Load the npz, construct a regular 2-D sample grid over the cross-section at the
named plane + depth, interpolate `emap` at grid points (VTK/pyvista probe filter
with cell→point conversion for smooth barycentric interpolation, or scipy
point-in-tet/KD-tree fallback), then write the image directly through the empirical
LUT (matplotlib/PIL). Pros: deterministic, zero viewport/margin ambiguity (domain
extent → frame extent is an exact affine map — exactly what the registration
decomposition wants), truly flat, no facet edges by construction, fast. Cons: must
handle outside-domain pixels explicitly (background = white, trims cleanly under the
existing prep); interpolation choice needs one documented decision.

### B. Meshless renderer via pyvista orthographic slice scene
`mesh.slice(normal)` + `cell_data_to_point_data` + Gouraud shading + parallel
projection camera down the plane normal, offscreen screenshot, content-crop. Pros:
stays in the factory's pyvista idiom; reuses screenshot conventions. Cons: viewport
margins and anti-aliasing re-introduce the registration slop the wave exists to
remove; colormap fidelity is filtered through pyvista's LUT machinery; strictly more
moving parts than A for a worse-controlled result. Keep as fallback only.

### C. v2 registration prep: minimal additive extension vs full re-freeze
(i) *Minimal*: keep the frozen P-pipeline, add one slice-family registration
pre-step (physical-extent/aspect mapping into the crop's content bbox), new
preprocess-variant module, `perceptual_score.py` untouched. (ii) *Full re-freeze*:
new bounded pilot (≤3 iterations, B.2 protocol) for the slice family's own free
parameters. Middle path — and the one the spec actually demands — is (i) formalized
through /formal-decompose into a METRIC_SPEC_B3 slice addendum *plus* the
matched/mismatched slice pilot as the calibration row; only escalate any free
parameter if the pilot fails to separate. Cheapest honest option; preserves
comparability with B.2.

### D. GUI/AI integration shape
Meshless toggle: additive `Gtk.CheckButton` next to Impressionist with
cross-untoggle handlers in the new hook block (mutual exclusion without touching
shipped lines) — cheaper than any radio-group rework, documented as such.
AI suggestion: `samples/ai_suggest.py` (creative brief + current entry list →
one-line description; `--batch N --build` chains prompt_to_spec → builder → knife
serially for headless verification); GUI button = subprocess to ai_suggest.py →
`prompt_entry.set_text()` (voice-path precedent) → existing `on_generate` → additive
auto-save with AI tag → existing builder spawn, all serialized through the existing
`busy_proc`/`done` discipline. Batch button = Gtk.SpinButton (default 5) + the same
chain looped N times in callbacks, narrated in the log pane.

**Sequencing instinct** (for the PLAN stage): SHA-snapshot the shipped verifiers
first; then W1 in dependency order — crop re-audit/repair (it defines the
registration targets and settles the fig7 aspect question) → colormap evidence →
meshless.py → v2 prep freeze + slice pilot → re-score + scoreboard v3; W2 is
independent and can follow; verify_wave_b3.py grows alongside each criterion;
delivery + checkpoint last.
