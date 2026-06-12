# PLAN — Rung 3-vL Wave B.1: GUI Redesign + Fidelity Fixes (live-test punch list, 2026-06-10)

*Scoped 2026-06-10 by the /meta scoping stage, grounded in
`meta/build-rung-3-vl-wave-b-1ny9q0v/THOUGHTS.md` (read in full) and fresh disk probes:
14 specs in `samples/specs/` (12 manifest-benchmark ids + 2 live-test saves
`hemisphere_deep_sphere` / `hemisphere_mickey_mouse_inclusion`), 42 prebuilt preset PNGs in
`samples/screenshots/` (3 per entry — the "instant Default view" is pure file loading),
`knife.py` carrying exactly two `scalar_bar_args={"title": "E (Pa)"}` sites (lines 126/153),
`gui_sample_library.py` at 534 lines, `claude` CLI 2.1.170 authenticated, `OPENAI_API_KEY`
present, `arecord` present. Precedent format follows the sibling
`meta/build-rung-3-vl-wave-b-rs8dxo/PLAN.md`.*

Recommended approach (from THOUGHTS §5): **B** — evolve the mandated shipped files
(`gui_sample_library.py`, `knife.py`, `builder.py`, `prompt_to_spec.py`,
`geometry_wave_b.py`, `sample_schema.json`, the 14 specs) while pushing verifier-exercisable
policy into thin NEW modules: `samples/library_meta.py` (tag/category/roster/undeletable
guard — no `gi`, importable from the `.venv`) and `samples/verify_wave_b1.py` (composes
`Report` from `verify_all`, the established extension pattern — the two SHIPPED verifiers
are never edited and stay trivially green). Two pre-implementation GPU/GTK probes feed a
short B.1 contract addendum before any engine code. Approach C (external sizing-field
meshing) is held as fallback for item 5 only; approach D (GUI rewrite) is rejected by
constraint.

---

## 1. RELEVANT SKILLS

### Use

1. **`formal-decompose`** — Before touching `builder.py`/`geometry_wave_b.py` or wiring the
   sphere: this is exactly the skill's trigger (spatial/geometric computation, competing
   constraints needing simultaneous satisfaction). Use it to produce
   `meta/build-rung-3-vl-wave-b-1ny9q0v/WAVE_B1_CONTRACT.md` pinning down, *before code*:
   (a) `feature_min_radius(region)` per shape (smallest blob radius / cone tip scale / torus
   minor radius / thinnest cake tier / sphere radius); (b) the adaptive-sizing formula
   (target edge ≤ r_feat/3 → `V_max ≈ fill·(r_feat/3)³/(6√2)`) and factory surface-resolution
   co-scaling; (c) the **precedence rule** for the punch list's internal conflict — ≥3-across
   target vs. the sane tet-count cap — including the loud-warning degraded mode and which
   side `verify_wave_b1` asserts (THOUGHTS §3.1 demands this decision be documented, not
   discovered); (d) the sphere-on-plane BC contract (pinned tangent patch via the Contract-G
   picker, sphere-specific τ prior, `N_pinned ≥ 8` floor, `(4/3)πR³` Contract-F volume rule);
   (e) the kPa display-only conversion rule preserving A-C2 (npz `emap` and
   `grid.cell_data["E"]` stay in Pa; kPa exists only at render/format time); (f) tag/category
   semantics (schema-optional, presence enforced by verify + GUI — keeps `verify_wave_b`'s
   bit-identical re-validation witnesses calm) and trash-staged delete.

2. **`niche-library-research`** — CONDITIONAL, probes first. Three residual API unknowns,
   each cheaper to resolve with a local probe on this exact box than with web agents:
   (a) `Gtk.Entry` `icon-press`/`icon-release` event granularity under this theme (THOUGHTS
   §3.8 — some themes deliver only press; the `Gtk.Overlay` mic-button fallback keeps the
   shipped `pressed`/`released` path verbatim); (b) PyVista 0.48.4 `scalar_bar_args`
   placement kwargs (`position_x/position_y/width/height/vertical`); (c) Genesis 1.1.1
   implicit-solver behavior at 1e5+ tets on the 8 GB GPU. Invoke this skill ONLY if a probe
   contradicts expectations — same verdict pattern that held for the rs8dxo rung.

### Considered and rejected (with reasons)

- **`swarm` / `human-emulate`** — builds are serialized by the single 8 GB GPU (never queue
  parallel Genesis builds, a stated risk mitigation), and the generated solve workflow is
  itself the orchestrator; a swarm adds coordination overhead without parallelizable GPU work.
- **`extract-figures-from-paper` / `pdf` / `paper-download*`** — the only paper facts this
  rung needs (1,130–3,130 tets, average edge ≤10% of bbox diagonal, printed p. 3727 +
  Table I) are already stated in the punch list and present in the on-disk reconstruction
  text; no new PDF work. Wave B already extracted the figures
  (`meta/build-rung-3-vl-wave-b-rs8dxo/figures/`).
- **`visual-verify`** — the scriptable gate stays deliberately objective (tet-edge
  arithmetic for ≥3-across, spec-level ear tangency/separation predicates, source +
  PNG-size asserts for kPa and the Default view); subjective visual quality (uncluttered
  legend, "properly distinct ears") is precisely what the final HUMAN CHECKPOINT exists for.
- **`claude-api`** — the prompt→spec path remains an env-scrubbed shell-out to the locally
  authenticated `claude -p` CLI (few-shot text edits only), not SDK integration code.
- **git skills (`gitcommit`, `gitpush`, …)** — the project directory is not a git repo.
- **`deep-research`, `email`, `latex`, `find-flight`, etc.** — plainly inapplicable domains.

---

## 2. CREDENTIALS

**No new credentials required.** Two pre-existing credentials must simply remain valid for
the build window — both re-verified live during this scoping pass:

1. **`claude` CLI local auth** (v2.1.170 at `~/.local/bin/claude`) — powers the few-shot
   acceptance runs for the upgraded `prompt_to_spec.py`
   (`env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p ... --model claude-haiku-4-5`).
   Nothing for the human to provide.
2. **`OPENAI_API_KEY`** (present in session env) — powers `transcribe.py` (whisper-1) behind
   the relocated mic button; the audio path itself is unchanged by this rung but is
   exercised at the human checkpoint. Nothing for the human to provide.

If either expires mid-build, the workflow STOPS at a credential checkpoint and hands off to
Vivek (`claude login` / re-export the key) — it never powers through a credential wall.
Separately, the **final GUI walkthrough is a designated HUMAN CHECKPOINT** (a person at the
keyboard, not a credential): the workflow stops there and never fakes it.

---

## 3. STOPPING CRITERION (output-verifiable)

**From the project root, the compound check**

```
.venv/bin/python samples/verify_all.py \
  && .venv/bin/python samples/verify_wave_b.py \
  && .venv/bin/python samples/verify_wave_b1.py
```

**exits 0 — with `samples/verify_all.py` and `samples/verify_wave_b.py` byte-identical to
their shipped Wave A/B versions — AND
`meta/build-rung-3-vl-wave-b-1ny9q0v/HUMAN_CHECKPOINT.md` exists stating the GUI
walkthrough is pending Vivek at the keyboard.**

Where `samples/verify_wave_b1.py` (new file, composes `Report` from `verify_all`) asserts
from artifacts on disk:

- **(a) tags** — every spec in `samples/specs/*.json` carries `tag` + `category`; all 12
  `wave_b_manifest.json` ids have category `"B"`; every non-manifest spec has category `"C"`
  and a non-empty custom tag;
- **(b) undeletable guard** — `library_meta.delete_entry()` refuses (raises) for every
  benchmark id, and all 12 benchmark spec/cache/screenshot sets still exist afterwards;
  a custom-id delete round-trip stages to `samples/trash/` (no unlink) and restores;
- **(c) sphere outer** — a sphere-outer spec exists, validates, `build_log.json` records a
  NaN-free 60-step settle with `N_pinned ≥ 8`, and the npz bbox/volume matches the
  `(4/3)πR³` closed form within the Contract-F tolerance;
- **(d) adaptive sizing** — for every built entry, mean tet edge ≤ `feature_min_radius/3`
  (≥3 elements across the smallest feature) **or** `build_log.json` carries that entry's
  explicit loud cap-bound warning per the WAVE_B1_CONTRACT precedence rule — including the
  rebuilt Mickey, whose smallest feature is the 1.5 mm ear;
- **(e) kPa** — both knife scalar-bar titles read `E (kPa)` in source, scalar-bar placement
  constants are off-mesh per contract, stored npz `emap` values remain in the Pa band for
  known entries, and all regenerated preset PNGs exist and are >10 KB;
- **(f) Default-view smoke** — the new headless composite-view capture
  `samples/screenshots/gui_smoke_default.png` exists and is >10 KB (the old `gui_smoke.png`
  >10 KB contract stays untouched as its own check).

---

## 4. ORDERED PLAN OF ATTACK

0. **Baseline gate.** Run both shipped verifiers untouched — must exit 0 before anything
   else; they are then re-run after *every* stage below (the regression net that makes
   evolution of working code safe).
1. **Probes (Wave-B method; GPU work serialized).**
   P1 — sphere-on-plane settle: standalone script, icosphere R≈1 cm, Contract-G picker with
   sphere τ prior; assert `N_pinned ≥ 8`, 60-step NaN-free, no roll/drift.
   P2 — high-tet-count cost curve: builds at ~30k / 60k / 1e5 / 2e5 tets; record wall time +
   GPU memory on the 8 GB RTX 2000 Ada → sets the cap value with measured data.
   P3 — GTK micro-probe (system python3, DISPLAY=:1): `Gtk.Entry` `icon-press`/`icon-release`
   granularity; pick Entry-icon vs. `Gtk.Overlay` fallback. Escalate to
   `niche-library-research` only on surprise.
2. **Contract.** Invoke `formal-decompose` → `WAVE_B1_CONTRACT.md` (items (a)–(f) of §1.1,
   with the cap value and ≥3-across precedence rule frozen from P2 data).
3. **Schema + tag migration (additive).** `sample_schema.json`: optional `tag`/`category`
   properties + `sphere` outer enum + dims `allOf` branch. Migrate all 14 specs (12 manifest
   ids → category "B"; the 2 live-test saves → category "C", default tag = entry name,
   flagged for confirmation at the human checkpoint). Both shipped verifiers must stay green
   (deepcopy pass-through + additive schema keep the bit-identical witnesses valid).
4. **Thin modules.** NEW `samples/library_meta.py` (no `gi`): tag/category read, benchmark
   roster from the manifest, `is_deletable()`, `delete_entry()` with the hard category-"B"
   guard at the lowest level + `samples/trash/` staging. `geometry_wave_b.py` gains
   `sphere_outer()`, `feature_min_radius()`, `adaptive_maxvolume()` + numpy self-tests;
   `builder.py` gets the additive adaptive-sizing hook beside the F-C4 preflight + co-scaled
   factory surface resolution + sphere dispatch.
5. **Builds.** Build the sphere entry; compute `feature_min_radius` for all 14 specs;
   rebuild every entry whose achieved mean edge violates the rule (Mickey is certain) —
   sequentially on GPU, immediate verifier run + F-I3 band check after each; re-render
   affected knife PNGs; `build_log.json` gains the paper-fidelity note (paper used
   1,130–3,130 tets, mean edge ≤10% bbox diagonal, printed p. 3727 + Table I — we already
   exceed paper fidelity; this rung fixes small-feature resolution and visual quality).
6. **Knife kPa + legend.** `knife.py`: display-scaled array (`emap/1e3`) and `E (kPa)`
   titles at both sites, scalar-bar placement constants moving the bar clear of the mesh
   (per P-probe/contract); npz and `cell_data["E"]` stay in Pa. Regenerate all preset PNGs
   so every screenshot matches the shipped renderer.
7. **prompt_to_spec few-shots + fidelity rules.** Canonical Mickey few-shot (ears
   tangent-or-separated from head, ear/head ratio per the canonical silhouette); sphere-outer
   example; mandatory interpretation-note discipline (any reinterpretation must be disclosed
   in `notes`). Scripted N-prompt acceptance run asserting geometric predicates of returned
   specs (ear tangency/separation, ratio band, sphere outer honored) — probabilistic layer,
   with the deterministic GUI banner as the safety net.
8. **GUI evolution** (`gui_sample_library.py` stays a thin dispatcher; all policy via
   `library_meta`). Library: TreeView/ListBox with tag column, All/Benchmark/Custom filter,
   instant **Default** composite view (3 `GtkImage`s fed from prebuilt PNGs) on
   selection-changed, view buttons `[Default | Axial | Sagittal | Coronal]`, NO Build
   button, Interactive Knife + Delete (custom only, `Gtk.MessageDialog` confirm). Prompt
   area: mic emoji inside/attached to the entry (P3 winner; press-hold-release `arecord`
   kept), Generate Spec below, much shorter validator panel, Build below it gated to
   freshly generated specs only. `Gtk.InfoBar` LOUD interpretation banner above the
   validator panel showing spec `notes` + any reinterpretation warning. Save-to-library
   prompts for the custom tag (category "C" forced).
9. **Headless Default-view smoke.** DISPLAY=:1 capture of the new composite view →
   `samples/screenshots/gui_smoke_default.png` (>10 KB) as a NEW check; the old
   `gui_smoke.png` contract never flickers.
10. **Verification.** Write `samples/verify_wave_b1.py` asserting §3 (a)–(f); run the
    compound stopping-criterion check until exit 0 with the two shipped verifiers
    byte-identical.
11. **Human checkpoint.** Write `meta/build-rung-3-vl-wave-b-1ny9q0v/HUMAN_CHECKPOINT.md`:
    exact GUI launch instructions and the walkthrough script (instant default view on
    click, chatbot prompt box with in-entry mic, tags+filter+delete-with-confirm,
    uncluttered kPa legend, a real sphere with a proper 3-blob Mickey on request,
    confirm the 2 migrated custom tags). STOP there — Vivek's sign-off is the rung's true
    finish line; scriptable verification is necessary but not sufficient.

**File budget** — NEW: `samples/library_meta.py`, `samples/verify_wave_b1.py`,
`samples/trash/` (runtime staging), probe scripts + `WAVE_B1_CONTRACT.md` +
`HUMAN_CHECKPOINT.md` under `meta/build-rung-3-vl-wave-b-1ny9q0v/`, one sphere spec, the
acceptance-run artifacts. EVOLVED (explicitly mandated by the punch list, overriding the
never-touch-working-code default): `samples/gui_sample_library.py`, `samples/knife.py`,
`samples/builder.py`, `samples/prompt_to_spec.py`, `samples/geometry_wave_b.py`,
`samples/sample_schema.json`, `samples/specs/*.json` ×14 (+ regenerated PNGs/npz for
rebuilt entries). UNTOUCHED: `samples/verify_all.py`, `samples/verify_wave_b.py`,
`samples/ceiling_validator.py`, `hetero_tests/`, `research/`, `papers/`,
`*_reconstruction/`, `RUNGS.md`. Environment: project `.venv` (torch 2.11.0+cu128 — NEVER
reinstall), GUI on system python3 + GTK3, GPU per global rules, no new installs anywhere.
