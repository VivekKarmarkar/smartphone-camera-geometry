# THOUGHTS — rung 3-vL Wave B.1: GUI redesign + fidelity fixes (Vivek's live-test punch list, 2026-06-10)

*Slug: `build-rung-3-vl-wave-b-1ny9q0v`. Sibling of `build-rung-3-vl-wave-a-lm7i03` and
`build-rung-3-vl-wave-b-rs8dxo` (both at project-root `meta/`; this dir follows that
precedent — the cwd-relative location would fall inside the read-only
`tactile_elastography_reconstruction/` zone, which the punch list itself forbids touching).*

All file references below are under the project root
`/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/`.

---

## 1. Restated problem and what "solved" concretely means

Wave A+B shipped a working phantom-library stack: `samples/builder.py` (Genesis Route-1
FEM builds), `samples/knife.py` (PyVista cross-sections), `samples/prompt_to_spec.py`
(NL → schema-valid spec via the claude CLI), `samples/gui_sample_library.py` (GTK3 thin
dispatcher), `samples/sample_schema.json`, `samples/geometry_wave_b.py`,
`samples/wave_b_manifest.json`, plus two green verifiers (`verify_all.py` 25/25,
`verify_wave_b.py`). Vivek live-tested the GUI and produced a 7-item punch list. Wave B.1
is an **evolutionary** rung: fix UX and fidelity gaps in the shipped artifacts without
breaking either verifier at any point.

"Solved" means, concretely and checkably:

1. **Library UX** — clicking a library item *instantly* shows a new **Default** view: one
   composite pane with all three cross-sections (axial + sagittal + coronal side by side).
   View buttons read `[Default | Axial | Sagittal | Coronal]`. The library section has **no
   Build button** (library items are prebuilt); it offers only *Interactive Knife* and,
   where allowed, *Delete*.
2. **Prompt area, chatbot-style** — push-to-talk becomes a **mic-emoji button inside/attached
   to the text entry** (chat-app pattern), keeping press-hold-release semantics via `arecord`;
   *Generate Spec* sits below it; the validator-surface panel is **much shorter**; a **Build**
   button sits below the validator panel and applies **only to freshly generated specs**,
   never to library items.
3. **Tag system** — every spec carries a tag. The 12 paper replicas (manifest entries) get
   tag `"B"` (benchmark); user saves *require* a custom tag and get category `"C"` (custom);
   Save-to-library prompts for the tag; the library list displays tags and gains a filter
   (All / Benchmark / Custom); benchmark entries are **undeletable** (no Delete button **and**
   a hard guard in code); custom entries get Delete with an are-you-sure dialog.
4. **Knife rendering** — scalar bar moved clear of the mesh (today
   `scalar_bar_args={"title": "E (Pa)"}` with default placement overlaps the geometry);
   E displayed in **kPa** everywhere (knife PNGs, interactive knife, GUI panels). The stored
   npz `emap` stays in Pa untouched (A-C2: the knife consumes the identical array; kPa is a
   display-only conversion).
5. **Feature-adaptive mesh fineness** — per-spec element sizing keyed to the *smallest
   inclusion feature* (target: ≥3 elements across the smallest blob/inclusion radius), with
   a sane cap protecting build times; affected cached entries rebuilt; build log documents
   that the paper itself used 1,130–3,130 tets with average edge ≤10% of bbox diagonal
   (printed p. 3727 + Table I) and that we already exceed paper fidelity — this fix is for
   small-feature resolution and visual quality.
6. **Fidelity rules** — a true **sphere** outer geometry (trimesh icosphere; gravity-settle
   on the plane is fine); the binding rule **never silently reinterpret geometry**: any
   unsupported-request reinterpretation surfaces as a LOUD colored banner above the validator
   panel showing exactly what changed and why; interpretation notes already in spec JSON
   (e.g. the live-test `hemisphere_mickey_mouse_inclusion` note "Input 'A sphere'
   interpreted as hemisphere") are displayed there too. Few-shots improved so a Mickey-Mouse
   inclusion has properly distinct ears (tangent-or-separated, sized per the canonical
   silhouette — the current few-shot's ears overlap the head heavily).
7. **Verification** — scriptable checks extended (tag fields present; benchmark-undeletable
   guard fires; sphere outer builds; adaptive sizing satisfies the ≥3-across rule; kPa labels
   in knife output); the new Default view gets a headless smoke render; both shipped
   verifiers stay green throughout; the final stopping criterion is a **HUMAN CHECKPOINT**:
   Vivek re-runs the GUI and confirms the new UX end to end (instant default view, chatbot
   prompt box, tags+filter+delete-with-confirm, uncluttered kPa legend, and a real sphere
   with a proper 3-blob Mickey when he asks for one).

Hard constraints: project `.venv` (torch 2.11.0+cu128 — verified present and pinned; NEVER
reinstall); GTK3 stays and `gui_sample_library.py` is evolved (not replaced); read-only
zones `hetero_tests/`, `research/`, `papers/`, `*_reconstruction/`, `RUNGS.md`; all prior
specs/screenshots remain valid or are regenerated to match.

---

## 2. FEASIBILITY FIRST — verdict: **exists**

Honest assessment: a solution plausibly exists for every punch-list item, because each one
maps onto machinery already verified in this repo, with two genuinely uncertain physics/scale
items that have bounded fallbacks rather than existential risk.

Evidence per item:

- **GUI items (1)(2)(3)(6-banner)** are plain GTK3 widget work on an existing, smoke-tested
  app. Composite default view = three `GtkImage`s in an `Gtk.Box`/`Gtk.Grid` fed from the
  *already-prebuilt* per-preset PNGs (`samples/screenshots/<entry>_{axial,sagittal,coronal}.png`
  exist for all 14 entries — "instant" is just loading files on selection-changed). Mic-in-entry:
  `Gtk.Entry` natively supports secondary icons with **`icon-press` / `icon-release` signals**,
  exactly the press-hold-release contract the current `pressed`/`released` button uses
  (fallback: `Gtk.Overlay` with a small 🎤 button over the existing TextView). Confirmation
  dialog = `Gtk.MessageDialog`. Colored banner = `Gtk.InfoBar` (stock GTK3). Filter =
  ComboBox/TreeView filtering. None of this is research; it is layout surgery on a 535-line file.
- **Tag system (3)** — verified today that `ceiling_validator.validate_spec` starts with
  `copy.deepcopy(spec)`, i.e. unknown keys **pass through unchanged**, so the
  `verify_wave_b` bit-identical re-validation witness survives a new `tag` field as long as
  `sample_schema.json` (top-level `additionalProperties: false`) gains the property. Schema
  evolution is additive and the box-branch `allOf` conditioning pattern already exists for
  exactly this kind of extension.
- **Knife kPa + legend (4)** — PyVista `scalar_bar_args` accepts `position_x/position_y/
  width/height/vertical`; moving the bar and retitling to `E (kPa)` with a display-scaled
  array (`emap/1e3`) is a localized change to `render_presets`/`run_interactive`. The
  A-C2 single-source-of-truth contract is preserved by keeping the npz and
  `grid.cell_data["E"]` in Pa (or adding a derived `E_kPa` array used only for rendering).
- **Sphere outer (6)** — `geometry_wave_b.hemisphere_outer` already builds from
  `trimesh.creation.icosphere`; a full-sphere factory is strictly simpler (no boolean).
  The Contract-D frame witness, Contract-F volume rule (`(4/3)πR³` closed form), and the
  schema `allOf` dimension-conditioning all extend mechanically. The settle-on-plane and
  bottom-BC questions are real but bounded (see §3).
- **Adaptive fineness (5)** — the diagnosis is confirmed from artifacts on disk: the
  live-test Mickey (`hemisphere R=0.01 m`, head r=2 mm, ears r=1.5 mm) built at
  `maxvolume=1.047e-9` but produced only **12,136 tets** (mean tet edge ≈1.1 mm → ~1.3
  elements across a 1.5 mm ear → visually merged blobs). Two mechanical causes, both
  already understood in `PROBE_NOTES.md`: (a) the F-C4 preflight keys `maxvolume` on the
  *whole region volume* (sum of blobs), not the smallest single feature; (b) the hemisphere
  factory's fixed `subdivisions=4` surface spacing binds the tet count (surface conformity,
  PROBE_NOTES §2 — the same effect that inflated the hyperboloid, here acting as a *floor*
  on element size). Fixing both is deterministic engineering: a `feature_min_radius(region)`
  helper (smallest blob radius / cone tip scale / torus minor radius / thinnest cake tier /
  sphere radius) driving `V_max ≤ fill·(r_feat/3)³/(6√2)`-style sizing, plus co-scaled
  factory surface resolution, plus a tet-count cap. Genesis's tet cache is content+config
  keyed (PROBE_NOTES §3, probe-proven), so rebuilds at new maxvolume are honored, and the
  F-I4 strict-increase tripwire already exists.
- **Verification (7)** — `verify_wave_b.py` already demonstrates the composition pattern
  (imports `Report` from `verify_all`); the new checks are all disk/static/CLI-scriptable.
  The GUI smoke test already captures the window headlessly on `DISPLAY=:1`; pointing it at
  the new Default view is an in-kind change.

Why not "uncertain": the only items that could *fail* outright are (i) a 3-elements-across
target colliding with the build-time cap for adversarially tiny features, and (ii) sphere
settle stability — and both have explicit, acceptable degraded modes (loud cap warning;
pinned contact patch instead of free contact). Nothing requires new packages, new hardware,
or unverified third-party behavior. Verdict: **exists**.

---

## 3. Key unknowns / what must be learned

1. **Adaptive-sizing arithmetic vs the cap, worst case.** For the live-test Mickey
   (R=1 cm body, 1.5 mm ears) a 0.5 mm edge target (3 across the ear radius) implies
   `V_max ≈ 1.5e-11 m³` → ≈3.2e5 tets, breaching the F-C5 soft 1e5 budget and far past the
   largest build so far (33k tets, `hemisphere_deep_sphere`). Must learn: (a) Genesis
   implicit-solver build+settle time and **8 GB GPU memory** behavior at 1e5–3e5 tets
   (probe before committing); (b) the chosen cap value and its *semantics* — does verify
   assert unconditional ≥3-across, or "≥3-across unless the cap binds, in which case a loud
   build-log + GUI warning"? (The punch list demands both a ≥3 rule and a sane cap; they
   conflict only for tiny-feature-in-big-body specs, so the rule needs a precedence
   decision documented in the contract.)
2. **Which cached entries are "affected" and must rebuild.** Requires computing
   `feature_min_radius` for all 14 specs and comparing against achieved mean edge from the
   npz. Mickey is certain; `fig5*` heterogeneous entries and `fig4g` blobs need the check.
   Rebuilds cascade: npz mtime → knife PNGs stale → regenerate → `gui_smoke.png` re-capture;
   build-log fields (`n_elements`, `inclusion_tet_counts`, F-I3 sanity bands) must re-pass.
3. **Sphere-on-plane mechanics.** A sphere touches z=0 at a point. Unknowns: does the
   Contract-G picker (τ prior + doubling to `TAU_CAP=5e-4`) pin ≥8 vertices on an icosphere
   (cap-geometry estimate says yes at R≈1–4 cm with ~1 mm edges: cap radius
   `√(2R·τ)`≈3 mm at R=1 cm — but estimate ≠ proof); is a pinned tangent patch the right
   reading of "gravity-settle on plane is fine", or genuine FEM-plane contact (never used in
   Waves A/B); does an unpinned/lightly-pinned sphere stay NaN-free and non-rolling over 60
   implicit steps? → standalone GPU probe before builder wiring, per the Wave B method.
4. **Tag migration for the 2 existing non-benchmark specs** (`hemisphere_deep_sphere`,
   `hemisphere_mickey_mouse_inclusion` — live-test saves, on disk but *not* in the
   12-entry manifest). They predate the tag rule: assign category "C" with which custom
   tags? (Default candidate: tag = entry name; confirm at the human checkpoint.) Also: does
   `tag`/`category` become schema-*required* (forcing migration of all 14 specs) or optional
   with the GUI/verify enforcing presence (gentler on bit-identical witnesses)?
5. **Library widget evolution.** Current `Gtk.ComboBoxText` can't easily show per-row tags +
   delete affordances + filter. Learn whether a `Gtk.TreeView`/`ListBox` swap keeps the
   smoke test and "instant default view on click" semantics clean (selection-changed
   signal), and how filter state interacts with current selection.
6. **LLM-behavior items are probabilistic.** Improved few-shots (distinct tangent ears,
   canonical proportions) and the no-silent-reinterpretation rule live partly in
   `claude-haiku-4-5`'s behavior. Must learn an acceptance protocol: scripted N-prompt run
   asserting geometric properties of returned specs (ear/head ratio, tangency/separation,
   sphere outer honored), with the deterministic GUI banner as the safety net for whatever
   the model still does.
7. **kPa check scriptability.** `verify_wave_b` is deliberately pure-disk/no-GPU. A kPa
   assertion needs either (a) a fresh knife render in a new verifier stage (requires
   `DISPLAY=:1` + GPU-adjacent PyVista — fine on this box, but a new verifier dependency
   class), or (b) static source/log asserts ("kPa" in knife's emitted text + scalar-bar
   title). Decide which tier each check lives in.
8. **GTK detail to confirm on this box:** `Gtk.Entry` `icon-press`/`icon-release` event
   granularity (some themes deliver only press) — fallback design ready (Overlay button
   keeps the existing `pressed`/`released` path verbatim).

---

## 4. Assumptions and risks

**Assumptions**
- The punch list's explicit "evolve the SHIPPED artifacts" mandate overrides the global
  "never touch working code" rule for exactly these files; the two shipped verifiers held
  green at every step act as the regression net that makes evolution safe.
- `samples/` (specs, schema, scripts, cache, screenshots) is writable; only
  `hetero_tests/`, `research/`, `papers/`, `*_reconstruction/`, `RUNGS.md` are read-only.
- Tags live **in the spec JSON** (single source of truth the GUI, verifiers, and manifest
  can all read); the manifest stays the benchmark-entry roster (its 12 ids define tag "B").
- The pinned `.venv` already contains everything needed (jsonschema, pyvista 0.48.4,
  trimesh 4.12.2, genesis 1.1.1, torch cu128); GUI keeps running on system python3 + GTK3.
  No new installs anywhere.
- Vivek's human checkpoint is the rung's stopping criterion; scriptable verification is
  necessary but not sufficient.

**Risks**
- *Verifier breakage during evolution.* `verify_wave_b` asserts bit-identical
  re-validation of every spec — schema/spec edits must be staged so both verifiers pass
  after every commit-sized step (add schema property first, then specs, then code).
- *Rebuild regressions.* Finer meshes change `n_elements`, tet counts, sanity-band ratios,
  and settle behavior; a rebuilt entry could trip F-I3 bands or NaN at high resolution.
  Mitigation: per-entry rebuild → immediate verifier run → knife re-render → eyeball PNG.
- *GPU memory / build time blowup* at 1e5+ tets on the 8 GB RTX 2000 Ada (implicit solver
  Hessian). Mitigation: probe first, set the cap from measured data, never queue parallel
  Genesis builds.
- *kPa unit drift.* If any code path rescales the stored `emap`, the A-C2 identical-array
  contract and old npz caches silently break. Mitigation: conversion at render/format time
  only; verify asserts npz emap values are in the Pa band for known entries.
- *Sphere instability* (rolling/pivot about a point contact) producing NaN settles or
  visible drift. Mitigation: pinned tangent patch via the existing Contract-G picker with a
  sphere-specific τ prior; probe before integration; loud failure if N_pinned < 8.
- *Delete is destructive.* A bug could delete benchmark specs/caches. Mitigation: the hard
  guard refuses tag-"B" ids at the lowest level (not just hidden buttons); delete moves
  files to a `samples/trash/` staging dir instead of unlinking (cheap undo); verify asserts
  all 12 manifest specs exist after any GUI test run.
- *Smoke-test fragility.* The redesigned layout changes the capture; keep the
  `gui_smoke.png > 10 KB` contract and add the Default-view assertion as a *new* check so
  the old gate never flickers.
- *Few-shot regressions:* changing FEW_SHOT can shift model behavior on previously-good
  prompts; mitigation: keep the existing three examples' intent, adjust only Mickey geometry
  + add sphere-outer example + interpretation-note discipline, and re-run the scripted
  acceptance prompts.

---

## 5. Candidate approaches

### A. All-in-place evolution (minimal file count)
Everything edited into the existing files: GUI redesign inside `gui_sample_library.py`;
adaptive sizing inline in `builder.py`; kPa/legend in `knife.py`; tag logic in the GUI;
checks appended into `verify_wave_b.py`; schema + 14 specs edited.
- **Pros:** fewest artifacts; literal reading of "extend verify scripts"; no new import wiring.
- **Cons:** tag/delete policy becomes GUI-embedded and untestable from the `.venv` verifier
  (the GUI imports `gi`, which the venv lacks — the undeletable guard then can't be asserted
  scriptably without X/GTK); editing the *shipped* verifier risks the green gate itself;
  GUI file balloons toward a monolith, against the Unix-philosophy house rule.

### B. Evolve mandated files + thin additive modules (RECOMMENDED)
`gui_sample_library.py` is evolved (mandated) but stays a thin dispatcher; policy/logic that
verifiers must exercise goes into small new pure-stdlib/numpy modules:
- `samples/library_meta.py` (new, no `gi`): tag/category read, benchmark-id roster from the
  manifest, `is_deletable()`, `delete_entry()` with the hard tag-"B" guard + trash staging —
  imported by both the GUI (system python) and the verifier (`.venv`).
- `geometry_wave_b.py` gains `sphere_outer()`, `volume → sphere` dispatch,
  `feature_min_radius(region)`, `adaptive_maxvolume(...)` + self-tests (numpy-only, its
  existing pattern); `builder.py` calls them via a small additive hook next to the F-C4
  preflight; factory surface resolution co-scales with target edge.
- `knife.py`: kPa display conversion + scalar-bar placement constants (stored emap untouched).
- `prompt_to_spec.py`: few-shot upgrades (canonical Mickey, sphere-outer example,
  mandatory `notes`-based interpretation disclosure); `sample_schema.json`: `sphere` enum +
  dims branch + `tag`/`category` properties (optional in schema; presence enforced by
  verify + GUI to keep bit-identical witnesses calm).
- `samples/verify_wave_b1.py` (new) composes `Report` from `verify_all` — the *established*
  extension pattern in this repo (`verify_wave_b` itself composes `verify_all`) — so the two
  shipped verifiers are never edited and stay trivially green; B.1 checks live in the new gate.
- **Pros:** testable, additive, smallest blast radius per change, matches every prior-wave
  convention (probe → contract → composed verifier), old gates byte-stable.
- **Cons:** more files; "extend verify scripts" satisfied by composition rather than edits
  (defensible — it's how Wave B extended Wave A).

### C. External sizing-field meshing (fallback for item 5 only)
If global `maxvolume` refinement explodes tet counts/build times (the 3.2e5-tet Mickey
case), do *local* refinement: pre-tetrahedralize outside Genesis with a per-region sizing
field (tetgen `-m`/mtr or equivalent) and inject the tet mesh.
- **Pros:** fine elements only near small features; tet budget stays small.
- **Cons:** Genesis `gs.morphs.Mesh` consumes surface STLs and tetrahedralizes internally —
  injecting precomputed tets is unverified territory (new probe campaign, possible dead
  end), and it bypasses the probe-proven content+config tet cache. **Hold as fallback**;
  prefer B's adaptive-global-with-cap + loud-warning semantics, which the punch list's
  "sane cap" language anticipates.

### D. Fresh GUI rewrite (rejected)
A new `gui_wave_b1.py` replacing the shipped GUI violates the explicit constraint
"GTK3 stays (evolve the existing file)" and orphans the smoke-test contract. Rejected.

**Recommendation:** Approach **B**, with two pre-implementation probes in the Wave-B style
(sphere-on-plane settle; high-tet-count build cost/memory curve) feeding a short B.1
contract addendum (cap value + ≥3-across precedence rule + sphere BC), then staged
evolution with both shipped verifiers run after every stage, new composed verifier
`verify_wave_b1.py` for the punch-list checks, and a HUMAN_CHECKPOINT.md for Vivek's final
GUI walkthrough.
