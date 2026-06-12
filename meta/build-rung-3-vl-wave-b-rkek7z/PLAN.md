# PLAN — Wave B.3: slice-family metric closure + AI-originated sample generation

Scoped 2026-06-10 from THOUGHTS.md (same directory). Project root:
`/home/vivekkarmarkar/Python Files/smartphone-camera-geometry`. Source paper referred
to only as **Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024**. All prose
in continuum-mechanics / engineering framing.

---

## 1. Relevant skills

| Skill (exact name) | Role in this wave | Why it fits |
|---|---|---|
| `formal-decompose` | **Mandated by the spec.** Run BEFORE writing the v2 slice-family registration prep (Phase 3): variables, constraints, invariants for content-bbox alignment, aspect handling, and the physical-extent → crop-frame affine mapping. The output IS the METRIC_SPEC_B3 slice addendum's mathematical core. | The registration problem is exactly the skill's trigger class: mapping between two coordinate systems (domain cross-section ↔ printed-panel crop) with competing constraints (aspect, centering, scale). The spec literally says "formal-decompose the registration". |
| `niche-library-research` | **Conditional, invoke-before-coding.** If, when writing `samples/meshless.py`, any uncertainty remains about the exact pyvista probe-filter / `cell_data_to_point_data` semantics for barycentric interpolation of a per-tet field (or the scipy point-in-tet fallback), dispatch this skill before writing the interpolation code. Same trigger applies to GTK `CheckButton` cross-untoggle signal details if the additive mutual-exclusion block needs API confirmation. | Prevents hallucinated API parameters on the one genuinely fiddly call in the wave (cell→point field conversion + structured probing). Cheap insurance; Vivek's standing rule is "if unsure whether it applies, invoke it anyway." |

**Deliberately excluded** (checked, not skipped silently):
- `visual-verify` — Playwright/frontend-only contract (dev-server screenshots); the GUI here is GTK on display :1, screenshotted via X tools. Inapplicable domain.
- `swarm` / `code-audit-swarm` — THOUGHTS §4 risk 7: serial GPU discipline + ~1.3 s/render-score makes the 43-atom re-score loop fine serially; the crop re-audit is a Read-loop, not a fan-out problem.
- `email`, `telegram-*`, `share-screenshot`, `upload-and-share` — delivery is explicitly `SendUserFile` (status proactive) at the terminal; Telegram tools are not exposed in-session.
- `deep-research`, `paper-download-*`, `extract-figures-from-paper` — the paper figures are already on disk in `extracted_figures/`; the colormap is determined from local pixels, no retrieval needed.
- `meta` — this PLAN is itself the meta scoping stage; the solve workflow is generated next, not re-invoked.

## 2. Credentials

**None required.** Specifically verified:
- The AI-suggestion pathway reuses the shipped `claude -p` CLI (`~/.local/bin/claude`, model claude-haiku-4-5, env-scrubbed invocation per `samples/prompt_to_spec.py:301-321`) — already authenticated and proven green in the shipped factory. No API key to provide.
- All rendering/scoring is local (`.venv`: scipy 1.15.3, matplotlib 3.10.9, pyvista 0.48.4, PIL 11.3.0, skimage 0.25.2 — zero new installs; torch 2.11.0+cu128 untouched). Genesis builds run on the local NVIDIA GPU.
- No web access, no external service, no login anywhere in the critical path.

## 3. Stopping criterion (one, output-verifiable)

> **`cd` to the project root and run `.venv/bin/python samples/verify_wave_b3.py` → exit code 0.**
>
> `verify_wave_b3.py` machine-checks ALL of criteria (a)–(h) internally, so this single
> exit code is the done condition: (a) `samples/meshless.py` imports cleanly under the
> venv interpreter and CLI-renders a flat in-plane slice at a named plane+depth with the
> documented paper-matched colormap, clean scored frame; (b) `MESHLESS_DISPATCH` hook
> present in `gui_sample_library.py` (additive only) and the GUI still constructs
> headlessly under system python3; (c) manifest provenance revision log present and every
> flagged box repaired with re-snipped crops on disk (`perceptual_loss/crops_b3/`);
> (d) every slice-family gt atom has a composed v3 image
> (`perceptual_loss/atoms_b3/atom_*.png`), `scoreboard.json`+`.md` v3 exist with
> `scoreboard_b2_archive.{json,md}` archived, the slice-family calibration row included,
> and the 52 B.2 rows carried over bit-identical; (e) at least one real AI-suggested
> custom entry plus a real batch ≥ 2 present in `samples/build_log.json` with zero NaNs;
> (f) both AI buttons + Meshless checkbox present as additive hook blocks, screenshot
> evidence files on disk; (g) the four shipped verifiers (`verify_all.py`,
> `verify_wave_b.py`, `verify_wave_b1.py`, `verify_wave_b2.py`) re-run with exit 0 AND
> SHA-256 byte-identical to the wave-start snapshot
> (`meta/build-rung-3-vl-wave-b-rkek7z/SHA_SNAPSHOT.json`); (h) a delivery receipt
> (`meta/build-rung-3-vl-wave-b-rkek7z/DELIVERY_RECEIPT.json`) recording the
> `SendUserFile` proactive delivery of scoreboard v3 + sample meshless atoms + GUI
> screenshot, written immediately after the call is made in-session.

No subjective judgment anywhere in the condition; every sub-check is a file-existence,
byte-equality, exit-code, or JSON-content assertion.

---

## 4. Ordered plan of attack

**Phase 0 — Freeze the baseline (before touching anything).**
SHA-256 snapshot of the 8 byte-frozen shipped files → `SHA_SNAPSHOT.json`; run all four
shipped verifiers, confirm exit 0 now; `nvidia-smi` GPU idle check; confirm npz caches
exist for ALL 9 slice-family entries (fig4a–g, model1_shallow, model2_deep) — fig4a–f
verified, rest must be checked not assumed.

**Phase 1 — Crop-box re-audit + repair (W1, defines registration targets).**
Generate box-overlay images for all 52 gt atoms; Read each overlay against its figure
(fig7/fig8 exhaustive, others overlay-checked); revise misregistered `box_px` in place
(verifier check_a is structural-only → safe); re-snip repaired crops →
`perceptual_loss/crops_b3/` (NEVER overwrite `crops_b2/` — check_b pins them); append
`revision_log` to manifest provenance (original box, revised box, reason).
Classifications stay frozen. This phase settles the fig7 2:1-aspect question.

**Phase 2 — Empirical colormap determination.**
Sample colorbar pixel ramps from the printed gt panels per figure family (fig4 vs
fig7/fig8 may differ); build sampled LUT(s) consumed directly by the renderer
(sidesteps "name that colormap"); archive evidence image + determination write-up
(`COLORMAP_EVIDENCE.md` + LUT file in the meta dir). JPEG ringing noise handled by
median-filtering the ramp samples.

**Phase 3 — v2 registration prep freeze (invoke `formal-decompose` FIRST).**
Formal decomposition of slice registration (content-bbox alignment, aspect handling,
physical-extent mapping) → METRIC_SPEC_B3 slice addendum extending — never editing —
`meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md`. New additive preprocess-variant
module (e.g. `samples/slice_prep_v2.py`); `samples/perceptual_score.py` untouched.

**Phase 4 — `samples/meshless.py` (approach A: direct field rasterizer, no camera).**
Load npz (`vertices`/`tets`/`emap`), regular 2-D grid over the named plane at
parameterizable depth, barycentric interpolation (pyvista probe or scipy fallback —
`niche-library-research` gate here), empirical LUT, white outside-domain background,
zero-ink scored frame + `--display` legend variant, CLI entry point. Confirm the depth
convention (`z_plane = H − d`, inclusion visibility peaking at d ≈ 0.25 cm model 1 /
≈ 0.75 cm model 2) against the printed depth stacks BEFORE freezing.

**Phase 5 — Slice pilot + re-score + scoreboard v3.**
Matched + deliberately mismatched slice pilot under v2 prep (the new calibration row);
re-score all 43 slice atoms (per-atom manifest depth, ≤5 bounded refinement rounds,
same skimage SSIM core); compose v3 atom images (meshless LEFT | repaired crop RIGHT |
v2 loss header) → `perceptual_loss/atoms_b3/`; fragments → `fragments_b3/`; archive
B.2 scoreboard → `scoreboard_b2_archive.{json,md}` BEFORE writing v3; v3 JSON/md as a
backward-compatible superset (B.2 atoms rows bit-identical, frozen METRIC_LINE + B.2
calibration retained verbatim, new `atoms_v3`/`calibration_slice_v2`/`metric_v2` keys);
honest engineering reading of what moved and what remains.

**Phase 6 — `samples/ai_suggest.py` (W2, headless first).**
Creative-brief `claude -p` call (template: `prompt_to_spec.py:301-321`) with the current
entry list passed for diversity; bounded retry on validation failure; `--batch N --build`
chains spec→validate→build→knife SERIALLY (first kernel compile ~22 s, never kill before
~120 s). Verify for real: ONE single entry end-to-end + ONE batch of 2, all landing in
the CUSTOM category with zero NaNs in `build_log.json`.

**Phase 7 — GUI additive hooks (`gui_sample_library.py`, additive blocks only).**
(i) `MESHLESS_DISPATCH` constant + Meshless `Gtk.CheckButton` next to Impressionist,
mirroring the shipped IMPRESSIONIST_DISPATCH pattern (lines 80, 409-417, 575-580,
615-644); mutual exclusion via cross-untoggle handlers living entirely in the new block
(documented as the cheapest additive UX — no radio-group rework of shipped lines).
(ii) "AI suggestion" button → subprocess to `ai_suggest.py` → `prompt_entry.set_text()`
(voice-path precedent at line 805) → existing generate path → additive auto-tag save
helper (no modal dialog) → existing builder spawn, serialized through `busy_proc`/`done`
callbacks. (iii) "AI batch" button + `Gtk.SpinButton` (default 5), narrated in the log
pane. Headless construction test under system python3; screenshot on DISPLAY :1.

**Phase 8 — `samples/verify_wave_b3.py` + green run.**
Implement checks (a)–(h) as defined in §3 (grown alongside Phases 1–7, finalized here);
run it plus the four shipped verifiers; iterate to green. Shipped verifiers byte-frozen
throughout — any drift is a Phase-8 hard failure.

**Phase 9 — Delivery + human checkpoint.**
`SendUserFile` (status **proactive**): scoreboard v3 md + 2–3 meshless-vs-paper atom
images + GUI screenshot; write `DELIVERY_RECEIPT.json`. Checkpoint note to Vivek: the
GUI may still be running (spec PID 622208 — handle both running/stale states): close it,
then relaunch with **system** `python3 samples/gui_sample_library.py` (NOT
`.venv/bin/python` — cairo/GTK are system packages) with `DISPLAY=:1` to pick up the new
Meshless checkbox + AI buttons; review scoreboard v3 live.

**Standing landmine (THOUGHTS §4 risk 1, enforced in every phase):** all new artifacts
land at NEW paths (`crops_b3/`, `renders_b3/`, `atoms_b3/`, `fragments_b3/`); root
`atom_*.png` files and `scoreboard.{json,md}` B.2 content stay bit-compatible with
`verify_wave_b2.py` check_b/check_c; manifest box revision is in-place (structural
check only) with the additive provenance log.
