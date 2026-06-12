# PLAN — Rung 3-vL Wave B: Sample-Library GUI + Complete Paper-Replica Library

*Scoped 2026-06-10 by the /meta scoping stage, grounded in
`meta/build-rung-3-vl-wave-b-rs8dxo/THOUGHTS.md` (read in full) and fresh path probes:
`papers/10.1109_tro.2025.3577024.pdf` on disk, 5+ `.oga` files in
`~/.claude/channels/telegram/inbox/`, Wave A specs (`samples/specs/model1_shallow.json`,
`model2_deep.json`) and knife screenshots present, Wave A audit trail intact at
`meta/build-rung-3-vl-wave-a-lm7i03/`.*

Recommended approach (from THOUGHTS §5): **A + C** — GTK3 thin-dispatcher GUI (system
python3, every action a subprocess of an already-verified CLI; knife.py launched as a
companion PyVista window) + engine extension via a NEW geometry module
(`samples/geometry_wave_b.py`) with minimal additive branches in schema/builder/verify_all.
`knife.py` and `ceiling_validator.py` untouched. All new code in NEW files. Read-only zones
(`hetero_tests/`, `research/`, `RUNGS.md`, `papers/`, `*_reconstruction/`) untouched.

---

## 1. RELEVANT SKILLS

### Use

1. **`extract-figures-from-paper`** — Deliverable 2 requires approximating dimensions and
   E-values for Fig. 4(a)–(g) and Fig. 5(a)–(c) from the figure imagery (captions are on disk
   in the reconstruction raw text, but proportions are only in the pictures). This skill
   exists for exactly this: tight figure crops + captions from a paper PDF. Run it on
   `papers/10.1109_tro.2025.3577024.pdf` (read-only source is fine — it only reads the PDF).
   **Constraint: direct its output OUTSIDE the read-only zones** — e.g. into
   `meta/build-rung-3-vl-wave-b-rs8dxo/figures/` — never into `papers/` or
   `tactile_elastography_reconstruction/`. Per the global "Always Invoke an Existing Skill"
   rule, ad-hoc PDF cropping would be a violation when this skill exists.

2. **`formal-decompose`** — Before writing `geometry_wave_b.py` or touching `builder.py`:
   the work is exactly this skill's trigger (spatial/geometric computation, coordinate-system
   mapping, competing constraints). Use it to produce a Wave B contract addendum
   (`meta/build-rung-3-vl-wave-b-rs8dxo/WAVE_B_CONTRACT.md`) pinning down: the frame
   convention (bake spec frame into STL vertices, `pos=(0,0,0)`, so spec frame == world frame
   exactly as Wave A's Contract A); analytic SDF formulas for cone / torus / stacked-cylinder
   cake / multi-blob masks on element centroids; per-shape analytic volume functions for the
   Contract-B resolution guards (cone V=πr²h/3, torus V=2π²Rr², cake = Σ cylinders,
   blobs = Σ spheres); per-shape bottom-BC tolerance + minimum-pinned-vertex assert; the
   contrast-cap anchoring rule for hole+inclusion coexistence (Fig. 4e: hole at 1e3 Pa caps
   everything at 1e5 Pa — designed in, not discovered mid-build).

3. **`niche-library-research`** — CONDITIONAL. genesis-world 1.1.1 is a niche library, but
   the risky patterns are already de-risked empirically on this machine (`hetero_tests/
   test5.py`, `research/genesis-*.md` — both read-only). Invoke this skill ONLY if a local
   probe contradicts expectations on the two residual API unknowns: (a) tet-result cache
   semantics across `maxvolume` changes / regenerated same-path STLs (mitigation first:
   unique STL filenames + `force_retet=True`); (b) `trimesh.creation.revolve` profile
   conventions for the hyperboloid. Probes first; agents only on surprise.

### Considered and rejected (with reasons)

- **`swarm` / `human-emulate`** — the build is serialized by the single GPU (THOUGHTS R7:
  never parallelize Genesis on one GPU) and the generated solve workflow is itself the
  orchestrator; a swarm adds coordination overhead without parallelizable GPU work.
- **`deep-research`, `paper-download*`, `find-paper-by-title`** — the paper is already on
  disk; no retrieval or web research needed.
- **`pdf`** — superseded by the more specific `extract-figures-from-paper` for the only PDF
  task in scope; page-level visual reads use the Read tool's native PDF support.
- **`claude-api`** — the prompt→spec route is a shell-out to the locally-authenticated
  `claude -p` CLI (verified live in THOUGHTS §2.3), not SDK integration code; no API
  reference needed.
- **`latex`, `email`, `find-flight`, etc.** — plainly inapplicable domains.
- **git skills** — the project directory is not a git repo.
- **`visual-verify`** — screenshot verification is deliberately objective (>10 KB file-size
  asserts inside `verify_wave_b.py`), not subjective visual judgment.

---

## 2. CREDENTIALS

**No new credentials required.** Two pre-existing, already-verified credentials must simply
remain valid for the build window (THOUGHTS A2, both probed live during the thinking stage):

1. **`claude` CLI local auth** (CLI v2.1.170) — powers the prompt→spec path via
   `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p ... --model claude-haiku-4-5`.
   Verified returning output this session. Nothing for the human to provide.
2. **`OPENAI_API_KEY`** (exported in `.bashrc`, present in session env) — powers
   `transcribe.py` (OpenAI whisper-1) for both the voice CLI test and the GUI push-to-talk
   path. Verified present. Nothing for the human to provide.

If either expires mid-build, the workflow STOPS at a credential checkpoint and hands off to
Vivek (re-run `claude login` / re-export the key) — it never powers through a credential
wall. Separately, the **live-mic push-to-talk test is a designated HUMAN CHECKPOINT**
(a person at the keyboard, not a credential): the workflow stops there and never fakes it.

---

## 3. STOPPING CRITERION (output-verifiable)

**From the project root, the compound check**

```
.venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_all.py
```

**exits 0, AND `meta/build-rung-3-vl-wave-b-rs8dxo/HUMAN_CHECKPOINT.md` exists stating the
live-mic push-to-talk test is pending Vivek at the keyboard.**

Where `samples/verify_wave_b.py` (new file) asserts from artifacts on disk:
- (a) every library spec in `samples/specs/*.json` (~12 entries: #001, #002, plus the ~10
  Wave B paper replicas) passes `ceiling_validator`, and `build_log.json` records
  `built: true` with a NaN-free 60-step settle for every entry;
- (b) knife screenshots (axial/sagittal/coronal) exist and are each >10 KB for every entry;
- (c) the headless GUI smoke-test screenshot (DISPLAY=:1, dropdown entry loaded, knife view
  rendered) exists and is >10 KB;
- (d) the voice-path CLI test artifact exists: a validator-passed spec JSON produced from an
  existing `.oga` file via transcribe.py → prompt→spec → ceiling_validator;

and `verify_all.py` (additively extended) still passes — including the Wave A regression
gate for entries #001/#002.

---

## 4. ORDERED PLAN OF ATTACK

0. **Baseline gate.** Run `.venv/bin/python samples/verify_all.py` untouched — must exit 0
   for #001/#002 before anything else (Wave A regression baseline; THOUGHTS A1).
1. **Figure grounding.** Invoke `extract-figures-from-paper` on
   `papers/10.1109_tro.2025.3577024.pdf`, output to
   `meta/build-rung-3-vl-wave-b-rs8dxo/figures/`. From crops + captions, write a per-entry
   approximation table (dimensions, E-values, inclusion placement) citing printed p. 3728,
   flagging every approximated quantity → these become `approximation: true` + page-citation
   provenance fields in the specs. Never invent silently.
2. **Formal contracts.** Invoke `formal-decompose` → `WAVE_B_CONTRACT.md` (frame convention,
   SDFs, per-shape volumes, bottom-BC tolerances, hole-as-E_FLOOR convention, contrast-cap
   anchor for Fig. 4e) before any engine code.
3. **Standalone geometry probes.** New module `samples/geometry_wave_b.py` (trimesh
   factories: cylinder, hemisphere dome-up, hyperboloid via revolve → watertight STL in
   `samples/cache/` with unique per-(entry,maxvolume) filenames) + a probe script that builds
   each new outer ONCE via `gs.morphs.Mesh(file=..., nobisect=False)`, asserts the frame
   witness (`init_positions` bbox == analytic bbox), and confirms tet-cache behavior.
   Escalate to `niche-library-research` only if a probe surprises.
4. **Additive engine extension.** `sample_schema.json`: new outer-geometry enum values +
   shape-conditional fields; new inclusion shape enums (cone, torus, cake, blobs, hole).
   `builder.py`: outer-geometry dispatch in `_build_scene` (Box branch byte-identical),
   mask-shape dispatch in `build_e_map` (sphere branch byte-identical), per-shape volume
   guard, per-shape bottom tolerance. Re-run `verify_all.py` after each edit (gate stays
   green). `ceiling_validator.py` and `knife.py`: zero changes.
5. **Author + build the ~10 paper-replica specs.** Fig. 4(a)–(g): cube+two-tier-cake,
   cube+torus, cube+hard-cone, cube+softer-cone, cylinder+hole+inclusion (E-range designed
   within [1e3, 1e5] per the cap anchor), hyperboloid+inclusion, hemisphere+distributed
   blobs; Fig. 5(a)–(c): two heterogeneous cubes, heterogeneous hemisphere. Each: validate →
   build sequentially on GPU (first kernel compile ~22 s; never kill before ~120 s) →
   60-step NaN-free settle → three knife preset screenshots. Paper E-values above 1e6 Pa
   clamp with requested-vs-applied provenance (by design).
6. **prompt→spec module.** New `samples/prompt_to_spec.py`: env-scrubbed `claude -p`
   shell-out carrying schema + few-shot examples (including a multi-overlapping-sphere
   "Mickey Mouse" few-shot), JSON extraction, `jsonschema` validation, bounded retry loop,
   then `ceiling_validator` with the clamp+warn surface returned for GUI display. Smoke test
   accepts any schema-valid output (nondeterminism — no golden string).
7. **Voice CLI path test.** Existing `.oga` from `~/.claude/channels/telegram/inbox/` →
   `transcribe.py` → `prompt_to_spec` → validator → save the passed spec artifact (this is
   stopping-criterion item (d)).
8. **GTK3 GUI.** New `samples/gui_sample_library.py` (system python3, GTK3): prompt box;
   push-to-talk button (press/release → arecord wav → transcribe.py → same text path);
   dropdown over `samples/specs/*.json`; async build button (subprocess `builder.py`);
   axial/sagittal/coronal preset buttons displaying knife PNGs in a GtkImage; "interactive
   knife" button launching `.venv/bin/python samples/knife.py <entry> --interactive` as a
   companion window. Pure dispatcher — never imports the engine.
9. **Headless GUI smoke test.** On DISPLAY=:1, programmatically load a PREBUILT dropdown
   entry (fast path), render a knife view, capture the window (pick and prove one of: GTK
   widget snapshot / `xwd` / ImageMagick `import`) → screenshot >10 KB (item (c)).
10. **Verification.** Write `samples/verify_wave_b.py` asserting (a)–(d); extend
    `verify_all.py` additively with per-entry expectation data (hole-regions and
    heterogeneous fields included) without altering #001/#002 behavior. Run the compound
    stopping-criterion check until exit 0.
11. **Human checkpoint.** Write `meta/build-rung-3-vl-wave-b-rs8dxo/HUMAN_CHECKPOINT.md`:
    live-mic push-to-talk test pending Vivek at the keyboard, with exact launch instructions
    for the GUI. STOP there — never fake the mic test.

**File budget (all NEW unless marked additive):** `samples/geometry_wave_b.py`,
`samples/prompt_to_spec.py`, `samples/gui_sample_library.py`, `samples/verify_wave_b.py`,
`samples/specs/<entry>.json` ×~10, `samples/cache/*.stl`; additive-only edits:
`samples/sample_schema.json`, `samples/builder.py`, `samples/verify_all.py`. Untouched:
`knife.py`, `ceiling_validator.py`, all read-only zones. Environment: project `.venv`
(torch 2.11.0+cu128 — NEVER reinstall), GTK via system python3, GPU per global rules.
