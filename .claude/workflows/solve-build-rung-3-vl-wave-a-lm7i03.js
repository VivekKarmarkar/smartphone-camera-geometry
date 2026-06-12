export const meta = {
  name: "solve-build-rung-3-vl-wave-a-lm7i03",
  description: "Rung 3-vL Wave A of smartphone-camera-geometry: the Genesis phantom sample library. Deliverables under samples/: sample-spec JSON schema + stiffness-ceiling validator (clamp-and-warn, requested+applied provenance), Tactile Elastography Models 1 & 2 library entries, Route-1 heterogeneous FEM builder (per-element mu/lam internals write), PyVista knife clip-plane viewer with axial/sagittal/coronal presets, and gravity-settle verification. Terminal state: .venv/bin/python samples/verify_all.py exits 0 (done), or clean no_solution.",
  phases: [
    { title: "Feasibility gate", detail: "Verify pinned venv (torch 2.11.0+cu128, genesis-world 1.1.1), GPU, and all required research artifacts on disk; additively install pyvista+jsonschema then re-verify torch unchanged; create samples/ tree. Auto-quit no_solution if not viable." },
    { title: "Research", detail: "In parallel: spec-check (pre) requirements checklist from RUNGS.md 3-vL + THOUGHTS.md; ask-question-about-paper for page-cited Models 1 & 2 numerics; niche-library-research scoped strictly to PyVista (tet-to-cell ordering, clip API, headless screenshots)." },
    { title: "Formal decomposition", detail: "formal-decompose: single-source-of-truth E-map contract between Genesis element ordering and PyVista cell ordering; maxvolume cm-scale cubic scaling law; ceiling-validator clamp semantics." },
    { title: "Implementation", detail: "Write samples/ modules: JSON schema + ceiling validator with self-test; model1_shallow.json + model2_deep.json specs; builder.py implementing the verified test3.py internals-write pattern; knife.py; verify_all.py." },
    { title: "Verify loop", detail: "Bounded build / knife-render / settle / verify loop until samples/verify_all.py exits 0." },
    { title: "Post spec-check", detail: "spec-check (post) of deliverables vs the pre checklist; eyeball all six knife PNGs; one bounded remediation round that must leave the verifier green." },
    { title: "Wrap up", detail: "Print the clean ready screen and return done." }
  ]
};

// ---------------------------------------------------------------------------
// Constants (absolute paths everywhere — agents start with arbitrary cwd)
// ---------------------------------------------------------------------------
const ROOT = "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry";
const VENV_PY = ROOT + "/.venv/bin/python";
const VENV_PIP = ROOT + "/.venv/bin/pip";
const META_DIR = ROOT + "/meta/build-rung-3-vl-wave-a-lm7i03";
const SAMPLES = ROOT + "/samples";

const CRITERION =
  'Running `cd "' + ROOT + '" && .venv/bin/python samples/verify_all.py` exits 0, where verify_all.py asserts from artifacts on disk: ' +
  '(1) samples/specs/model1_shallow.json and samples/specs/model2_deep.json exist, parse as JSON, declare route "fem_internals", and contain BOTH requested and applied E values for matrix and inclusion; ' +
  "(2) six knife screenshots samples/screenshots/<entry>_{axial,sagittal,coronal}.png exist for both entries, each larger than 10 KB; " +
  "(3) samples/build_log.json records for both entries: built true, inclusion_tet_count >= 50, settle steps >= 60 (implicit solver), nan_detected false.";

const GUARDRAILS =
  "HARD GUARDRAILS (Cardinal Rule: never touch anything that works):\n" +
  "- NEVER modify anything in " + ROOT + "/hetero_tests/, " + ROOT + "/research/, " + ROOT + "/RUNGS.md, " + META_DIR + "/THOUGHTS.md, or " + META_DIR + "/PLAN.md. Read-only.\n" +
  "- NEVER reinstall, upgrade, or downgrade torch (pinned 2.11.0+cu128) or genesis-world (pinned 1.1.1). The ONLY allowed installs are additive: pyvista and jsonschema.\n" +
  "- Use " + VENV_PY + " for every Python invocation. Never global python, never a new venv.\n" +
  "- All NEW code and artifacts go under " + SAMPLES + "/ (notes/digests under " + META_DIR + "/). Build new, lean, modular modules — one thing each.\n" +
  "- CONSUME, do not re-derive, the verified Genesis facts: route verdicts and caveats in " + ROOT + "/research/genesis-heterogeneity-2026-06-09.md (tetgen FILLS cavities -> emulate holes as near-zero-E; Box morphs need nobisect=False + maxvolume for fine meshes; first kernel compile ~22 s — be patient, do not kill runs early), scene/camera/material APIs in " + ROOT + "/research/genesis-api-findings-2026-06-09.md, and the verified per-element write pattern in " + ROOT + "/hetero_tests/test3.py (post-build elements_i.mu/.lam to_numpy -> centroid-mask -> from_numpy, strictly BEFORE the first scene.step(), implicit solver).\n" +
  "- Use the local NVIDIA GPU (check nvidia-smi); DISPLAY=:1 is the live X display for offscreen rendering.";

const MET_SCHEMA = {
  type: "object",
  additionalProperties: false,
  properties: {
    met: { type: "boolean" },
    reason: { type: "string" }
  },
  required: ["met", "reason"]
};

// ---------------------------------------------------------------------------
// Phase 1 — Feasibility gate (FIRST step; auto-quit cleanly if not viable)
// ---------------------------------------------------------------------------
phase("Feasibility gate");

const gate = await agent(
  "You are the preflight feasibility gate for building rung 3-vL Wave A (Genesis phantom sample library) in " + ROOT + ".\n\n" +
  "Run these checks, in order, reporting honestly:\n" +
  "1. GPU: run `nvidia-smi` — an NVIDIA GPU must be visible.\n" +
  '2. Pinned stack: run `"' + VENV_PY + '" -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"` — must print a version starting with 2.11.0 and containing cu128, and True.\n' +
  '3. Genesis: run `"' + VENV_PIP + '" show genesis-world` — version must be 1.1.1.\n' +
  "4. Required artifacts exist on disk (use ls / test -f): " + ROOT + "/hetero_tests/test3.py, " + ROOT + "/research/genesis-heterogeneity-2026-06-09.md, " + ROOT + "/research/genesis-api-findings-2026-06-09.md, " + ROOT + "/RUNGS.md, " + META_DIR + "/PLAN.md, " + META_DIR + "/THOUGHTS.md, and the directory " + ROOT + "/tactile_elastography_reconstruction/.\n" +
  '5. Additive installs: run `"' + VENV_PIP + '" install pyvista jsonschema` (anonymous PyPI, no auth). Watch the output: if pip proposes touching torch in ANY way, note it. Then RE-RUN check 2. If the torch version or CUDA availability changed, that is FATAL — do NOT attempt to fix it by reinstalling torch; just report viable=false.\n' +
  '6. Confirm pyvista + jsonschema import: `"' + VENV_PY + '" -c "import pyvista, jsonschema; print(pyvista.__version__)"`.\n' +
  '7. Create the artifact tree: `mkdir -p "' + SAMPLES + '/specs" "' + SAMPLES + '/screenshots" "' + SAMPLES + '/cache"`.\n' +
  "8. Display probe (NON-fatal): try `DISPLAY=:1 xdpyinfo | head -1` — record whether a real X server answers on :1; if not, PyVista off_screen/start_xvfb is the fallback. Either way this check alone never makes viable=false.\n\n" +
  "viable=true only if checks 1-7 all pass. Put any failure detail in why.\n\n" + GUARDRAILS,
  {
    label: "preflight",
    phase: "Feasibility gate",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        viable: { type: "boolean" },
        torch_ok: { type: "boolean" },
        genesis_ok: { type: "boolean" },
        gpu_ok: { type: "boolean" },
        artifacts_ok: { type: "boolean" },
        pyvista_installed: { type: "boolean" },
        display_note: { type: "string" },
        why: { type: "string" }
      },
      required: ["viable", "torch_ok", "genesis_ok", "gpu_ok", "artifacts_ok", "pyvista_installed", "display_note", "why"]
    }
  }
);

if (!gate || !gate.viable) {
  log("Feasibility gate FAILED — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "Preflight gate failed: " + (gate ? gate.why : "gate agent returned nothing") +
      ". The pinned GPU/torch/genesis stack or required research artifacts are not in the verified state this build depends on; proceeding would risk corrupting a working environment."
  };
}
log("Preflight passed. Display note: " + gate.display_note);

// ---------------------------------------------------------------------------
// Phase 2 — Parallel research (spec-check pre, paper numerics, PyVista)
// ---------------------------------------------------------------------------
phase("Research");

const [specPre, paperNums, pyvistaNotes] = await parallel([
  () => agent(
    "Use the /spec-check skill in PRE-implementation mode. The design spec is the 3-vL section of " + ROOT + "/RUNGS.md plus " + META_DIR + "/THOUGHTS.md (read both in full, plus skim " + META_DIR + "/PLAN.md). Extract the concrete requirements CHECKLIST for rung 3-vL Wave A, covering at minimum:\n" +
    "- Sample-spec JSON schema fields: {outer geometry, dimensions, E_matrix, inclusions:[{shape, pose, E}], route} with route enum fem_internals|mpm_two_entity|mpm_rigid_inclusion.\n" +
    "- Ceiling-validator semantics: hard E bounds within the simulation-safe envelope, contrast cap 100x with 10x default, clamp-and-warn behavior, and provenance (spec records BOTH requested and applied values).\n" +
    "- Library entries: Tactile Elastography Models 1 & 2 (cubic, spherical hard inclusion shallow vs deep, ~10x E contrast, cm-scale, bottom face fixed).\n" +
    "- Builder: Route-1 internals write per hetero_tests/test3.py, implicit solver, before first step.\n" +
    "- Knife viewer: PyVista clip-plane cross-section colored by the per-element E-map (the SAME array fed to Genesis), axial/sagittal/coronal presets.\n" +
    "- Verification/settle criteria (gravity settle, no NaNs) and the artifact layout under samples/.\n" +
    "Write the checklist to " + META_DIR + "/SPEC_CHECKLIST_3vL_waveA.md (a NEW file; numbered items so the post-check can reuse it). Return a compact plain-text digest of the checklist.\n\n" + GUARDRAILS,
    { label: "spec-check pre", phase: "Research" }
  ),
  () => agent(
    "Pin down the exact numerics of the Tactile Elastography paper's simulated Models 1 & 2 with page-cited provenance — never guess.\n" +
    "1. FIRST read " + META_DIR + "/THOUGHTS.md, the 3-vL section of " + ROOT + "/RUNGS.md, and the existing journal " + ROOT + "/tactile_elastography_reconstruction/ask-question-about-paper_tactile_elastography.md. List which of these parameters are ALREADY pinned there: cube edge length, inclusion radius, inclusion center position for the shallow case (Model 1) and the deep case (Model 2), matrix E, inclusion E, Poisson ratio, boundary condition (bottom face fixed), units.\n" +
    "2. For EACH parameter still missing, use the /ask-question-about-paper skill with one targeted question (the paper lives in " + ROOT + "/tactile_elastography_reconstruction/; the skill appends indexed, page-cited entries to the journal). SKIP questions already answered — that is the conditional contract.\n" +
    "3. If the paper is silent on a parameter, choose a sensible cm-scale value consistent with ~10x E contrast and the simulation-safe envelope, and mark it clearly as chosen-not-cited.\n" +
    "4. Write the final numeric table (value, unit, source: page citation or chosen+rationale, plus any known units inconsistencies in the paper) to a NEW file " + META_DIR + "/MODEL_NUMERICS.md.\n" +
    "Return the table as compact text.\n\n" + GUARDRAILS,
    { label: "paper numerics", phase: "Research" }
  ),
  () => agent(
    "Use the /niche-library-research skill on PyVista — scope STRICTLY to PyVista; do NOT research Genesis (its facts are already verified in " + ROOT + "/research/*.md and " + ROOT + "/hetero_tests/test3.py and must be consumed, not re-derived). Answer exactly these hallucination-prone API questions:\n" +
    "1. Constructing a pv.UnstructuredGrid from tetrahedral connectivity: exact cells-array layout (leading 4 per cell?), celltypes (VTK_TETRA), points array.\n" +
    "2. cell_data ordering GUARANTEE: if I assign grid.cell_data['E'] = arr, does cell i correspond exactly to input tet i in the order I supplied the cells array? This is the load-bearing fact for the knife's correctness.\n" +
    "3. Plane clipping for cross-sections: mesh.clip(normal=..., origin=...) vs plotter.add_mesh_clip_plane — which for scripted PNG output, which for interactive; how to keep scalar coloring (cmap, clim) through the clip.\n" +
    "4. Headless screenshots on this Linux box where DISPLAY=:1 " + (gate.display_note ? "(probe result: " + gate.display_note + ")" : "") + ": off_screen=True on Plotter vs pv.start_xvfb() — give the exact recipe that produces a non-blank PNG >10 KB, including window_size and screenshot() call.\n" +
    "5. Any version-specific gotchas for the installed pyvista version (check it with " + VENV_PY + " -c \"import pyvista; print(pyvista.__version__)\").\n" +
    "Validate the final recipe with a tiny smoke script run via " + VENV_PY + " (e.g. two hard-coded tets, clip, screenshot to /tmp, check file size). Write findings to a NEW file " + META_DIR + "/PYVISTA_NOTES.md. Return a compact digest of the five answers.\n\n" + GUARDRAILS,
    { label: "pyvista research", phase: "Research" }
  )
]);

const specPreDigest = specPre || ("(spec-check pre agent failed; re-read " + ROOT + "/RUNGS.md 3-vL section and " + META_DIR + "/THOUGHTS.md directly, and check whether " + META_DIR + "/SPEC_CHECKLIST_3vL_waveA.md exists)");
const paperDigest = paperNums || ("(paper-numerics agent failed; check " + META_DIR + "/MODEL_NUMERICS.md; fallback defaults consistent with THOUGHTS/RUNGS: cm-scale cube, spherical inclusion, matrix E=1e5 Pa, inclusion E=1e6 Pa i.e. 10x contrast, bottom face fixed — verify against the journal before trusting)");
const pyvistaDigest = pyvistaNotes || ("(pyvista research agent failed; check " + META_DIR + "/PYVISTA_NOTES.md; do a minimal local smoke test before writing knife.py)");

log("Research complete (spec checklist, paper numerics, PyVista notes).");

// ---------------------------------------------------------------------------
// Phase 3 — Formal decomposition
// ---------------------------------------------------------------------------
phase("Formal decomposition");

const contract = await agent(
  "Use the /formal-decompose skill on the core correctness risks of the rung 3-vL Wave A build, BEFORE any builder/knife code is written. Inputs you must read: " + META_DIR + "/SPEC_CHECKLIST_3vL_waveA.md, " + META_DIR + "/MODEL_NUMERICS.md, " + META_DIR + "/PYVISTA_NOTES.md, " + ROOT + "/hetero_tests/test3.py (the verified Genesis per-element write), and " + ROOT + "/research/genesis-heterogeneity-2026-06-09.md.\n\n" +
  "Context digests:\n--- SPEC CHECKLIST ---\n" + specPreDigest + "\n--- PAPER NUMERICS ---\n" + paperDigest + "\n--- PYVISTA NOTES ---\n" + pyvistaDigest + "\n\n" +
  "Formally specify (inputs, outputs, bounds, invariants) these three sub-problems:\n" +
  "(a) THE SINGLE-SOURCE-OF-TRUTH E-MAP — the mapping between two domains: Genesis element ordering (entity el_start offset into solver arrays, el2v connectivity, init_positions -> tet centroids) and PyVista UnstructuredGrid cell ordering. The contract: exactly ONE function builds the centroid-ordered (n_elements,) E array; Genesis from_numpy (after E,nu -> mu,lam Lame conversion — state the formulas) and PyVista cell_data consume the IDENTICAL array with the IDENTICAL tet ordering; no recomputation anywhere. State the off-by-el_start failure mode explicitly and the invariant that prevents it (e.g. slice [el_start : el_start+n_el] consistently on every solver array, and feed the knife the same el2v/vertex arrays used for centroids).\n" +
  "(b) MAXVOLUME CM-SCALE LAW — tetgen maxvolume is an ABSOLUTE volume; hetero_tests/test3.py used a 0.2 m box, so scaling to a cm-scale cube of edge L requires maxvolume scaled by (L/0.2)^3 (about 1.25e-4x), targeting ~1e-9 to 1e-10 m^3. Invariant: the spherical inclusion of radius r must capture >= 50 tet centroids; derive the expected captured-tet count as (4/3)pi r^3 / maxvolume and give the tuning rule when the invariant fails. Note nobisect=False is required for fine Box-morph meshes.\n" +
  "(c) CEILING-VALIDATOR CLAMP MATH — hard E bounds [E_floor, E_ceiling] within the simulation-safe envelope (ceiling near 1e6 Pa per the research notes/checklist), contrast cap: max(applied E)/min(applied E) <= 100 hard cap with 10x the default, clamp-and-warn (never reject silently, never error on clampable input), and provenance: every E in the output spec carries BOTH requested and applied. Define the exact clamp order of operations (bounds first, then contrast cap) and prove idempotence (re-validating an already-applied spec changes nothing).\n\n" +
  "Write the formal contract to a NEW file " + META_DIR + "/FORMAL_CONTRACT.md. Return a compact digest of the three contracts.\n\n" + GUARDRAILS,
  { label: "formal-decompose", phase: "Formal decomposition" }
);

const contractDigest = contract || ("(formal-decompose agent failed; read " + META_DIR + "/FORMAL_CONTRACT.md if present, else derive the contract from hetero_tests/test3.py before coding)");

// ---------------------------------------------------------------------------
// Phase 4 — Implementation (three lean, sequential modules)
// ---------------------------------------------------------------------------
phase("Implementation");

const implCommon =
  "\n\nContext digests:\n--- FORMAL CONTRACT ---\n" + contractDigest +
  "\n--- PAPER NUMERICS ---\n" + paperDigest +
  "\n--- SPEC CHECKLIST ---\n" + specPreDigest +
  "\n\nAlso read the full files " + META_DIR + "/FORMAL_CONTRACT.md, " + META_DIR + "/MODEL_NUMERICS.md, and " + META_DIR + "/SPEC_CHECKLIST_3vL_waveA.md before writing code.\n\n" + GUARDRAILS;

const implSchema = await agent(
  "Implement the sample-spec schema, the stiffness-ceiling validator, and the two library entries for rung 3-vL Wave A. All NEW files under " + SAMPLES + "/.\n\n" +
  "1. " + SAMPLES + "/sample_schema.json — JSON Schema for the sample spec: { name, outer_geometry (e.g. 'box'), dimensions, E_matrix, nu, inclusions: [ { shape ('sphere' etc.), pose (center, plus radius/size), E } ], route (enum: fem_internals | mpm_two_entity | mpm_rigid_inclusion), boundary (e.g. bottom_face_fixed: true), provenance/notes }. E fields must accommodate the requested/applied pair.\n" +
  "2. " + SAMPLES + "/ceiling_validator.py — lean module, one job: validate-and-clamp a spec dict per the formal contract: hard E bounds within the simulation-safe envelope (ceiling ~1e6 Pa unless the checklist says otherwise), contrast cap 100x hard with 10x default, clamp + emit warnings (never silently mutate, never hard-error on clampable input), and write BOTH requested and applied values for every E (matrix and each inclusion) into the returned spec. Idempotent. Include a __main__ self-test: (i) an in-bounds spec passes through untouched (applied == requested, no warnings); (ii) an over-ceiling spec gets clamped, warns, and records both values; (iii) re-validating output (ii) is a no-op. Run the self-test with " + VENV_PY + " and make it pass.\n" +
  "3. Author the two library entries replicating the Tactile Elastography paper's simulated Models 1 & 2, using the page-cited numerics from MODEL_NUMERICS.md: " + SAMPLES + "/specs/model1_shallow.json (cubic model, spherical hard inclusion at the SHALLOW position) and " + SAMPLES + "/specs/model2_deep.json (same cube, inclusion at the DEEP position); ~10x E contrast, cm-scale, bottom face fixed, route 'fem_internals', provenance notes citing pages (or chosen-value rationale). IMPORTANT: produce the final JSON files BY RUNNING THEM THROUGH ceiling_validator.py so each on-disk spec already contains both requested and applied E values, and validate both against sample_schema.json with jsonschema (" + VENV_PY + ").\n" +
  "Return a summary: files written, self-test result, validator warnings (expected: none for these in-envelope specs), and the final applied E values per entry." + implCommon,
  { label: "schema + validator + specs", phase: "Implementation" }
);
log("Schema/validator/specs: " + String(implSchema).slice(0, 300));

const implBuilder = await agent(
  "Implement the Genesis builder for rung 3-vL Wave A: " + SAMPLES + "/builder.py. FIRST read " + ROOT + "/hetero_tests/test3.py in full — it is the empirically verified pattern you must follow, not reinvent — plus " + ROOT + "/research/genesis-heterogeneity-2026-06-09.md and " + ROOT + "/research/genesis-api-findings-2026-06-09.md for API caveats. Read " + SAMPLES + "/ceiling_validator.py and the spec JSONs from the previous step.\n\n" +
  "builder.py contract (lean, importable, plus CLI `" + VENV_PY + " " + SAMPLES + "/builder.py <spec.json>`):\n" +
  "1. Load spec JSON -> run through ceiling_validator (use applied values).\n" +
  "2. gs.init on GPU backend; scene with IMPLICIT FEM solver, dt=1/60, gravity on; Box morph sized/positioned from the spec (cm-scale, in meters), with nobisect=False and maxvolume per the formal contract's cubic scaling law (target ~1e-9 to 1e-10 m^3); material linear_corotated with matrix E (applied) and nu; bottom face fixed per spec (use the verified API from the research notes/test scripts for fixing/pinning the bottom vertices).\n" +
  "3. scene.build(); then STRICTLY BEFORE THE FIRST scene.step() do the Route-1 internals write exactly as in test3.py: read solver elements_i mu/lam via to_numpy, slice this entity's element range via its el_start offset, compute tet centroids from el2v + initial vertex positions, analytic sphere mask per inclusion (center, radius from spec), convert each region's applied E,nu -> (mu, lam) with the Lame formulas from the contract, write back via from_numpy. Holes (if any spec ever uses them) = near-zero-E regions, since tetgen fills cavities.\n" +
  "4. Record inclusion_tet_count (centroids inside the sphere). INVARIANT: >= 50. If violated, tune maxvolume down per the contract's rule and rebuild — bounded to at most 4 tuning iterations inside one builder run; persist the working maxvolume into the build log entry.\n" +
  "5. Save the SINGLE-SOURCE-OF-TRUTH arrays to " + SAMPLES + "/cache/<entry>_mesh.npz: vertices (initial positions), tets (el2v, entity-local, same order as the E-map), emap (per-element applied E array — the IDENTICAL array whose mu/lam image was written into Genesis). The knife will consume ONLY this npz; no recomputation.\n" +
  "6. settle(n_steps): run n gravity-settle steps with a per-step NaN guard on positions (to_numpy, np.isnan check). Default 60 steps.\n" +
  "7. Append/update an entry in " + SAMPLES + "/build_log.json: { entry, built: true/false, route: 'fem_internals', maxvolume, n_elements, inclusion_tet_count, settle: { steps, solver: 'implicit', dt }, nan_detected, requested_vs_applied summary, timestamp from the shell }.\n\n" +
  "Remember: first kernel compile takes ~22 s — never kill a run before ~120 s. SMOKE-TEST now: build model1_shallow end-to-end (build + internals write + npz + 60-step settle + log entry) and report n_elements, inclusion_tet_count, maxvolume used, and nan_detected. Tune until the >=50 invariant holds.\n" +
  "Return a summary with those numbers." + implCommon,
  { label: "builder.py", phase: "Implementation" }
);
log("Builder: " + String(implBuilder).slice(0, 300));

const implKnife = await agent(
  "Implement the knife viewer and the verifier for rung 3-vL Wave A. Read " + META_DIR + "/PYVISTA_NOTES.md (validated recipes — follow them, do not guess PyVista APIs), the formal contract, and " + SAMPLES + "/builder.py (to match the npz cache format exactly).\n\n" +
  "PyVista digest:\n--- PYVISTA NOTES ---\n" + pyvistaDigest + "\n\n" +
  "1. " + SAMPLES + "/knife.py — lean clip-plane cross-section tool. CLI: `" + VENV_PY + " " + SAMPLES + "/knife.py <entry>` consumes ONLY " + SAMPLES + "/cache/<entry>_mesh.npz (vertices, tets, emap — the identical array fed to Genesis; never recompute it). Build a pv.UnstructuredGrid from the tets in their stored order, assign grid.cell_data['E'] = emap (ordering guarantee per PYVISTA_NOTES), and render three preset cross-sections clipping through the inclusion center: axial (z-normal), sagittal (x-normal), coronal (y-normal). Color by E with a fixed clim spanning matrix-to-inclusion E so the contrast is visible; add a scalar bar. Headless screenshots per the validated recipe (off_screen / start_xvfb as PYVISTA_NOTES concluded for this box, DISPLAY=:1) to " + SAMPLES + "/screenshots/<entry>_axial.png, _sagittal.png, _coronal.png — each must be a non-blank render > 10 KB. Also include an --interactive flag using add_mesh_clip_plane for human use (not exercised here).\n" +
  "2. " + SAMPLES + "/verify_all.py — the stopping-criterion verifier, asserting EXACTLY this from disk and exiting 0 on success / 1 on failure with a printed per-check report:\n" + CRITERION + "\n(Resolve all paths relative to the project root = parent directory of the samples/ dir containing the script, so `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py` works.)\n" +
  "3. SMOKE-TEST: run knife.py on model1_shallow (its npz exists from the builder smoke test); verify the three PNGs exist and are > 10 KB; Read one PNG yourself to confirm the inclusion is visibly a distinct-colored sphere region near the top/shallow side. Then run verify_all.py and report its (expected partially-failing, since model2 is not built yet) per-check output.\n" +
  "Return a summary: files written, PNG sizes, what the eyeball check showed, verify_all.py current per-check status." + implCommon,
  { label: "knife.py + verify_all.py", phase: "Implementation" }
);
log("Knife/verifier: " + String(implKnife).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 5 — Bounded verify loop (the stopping criterion is self-verifiable)
// ---------------------------------------------------------------------------
phase("Verify loop");

const CAP = 5;
let done = false;
let n = 0;
let lastReason = "verify loop not yet run";

while (!done && n < CAP) {
  n++;
  await agent(
    "Attempt " + n + "/" + CAP + ". Do the next step toward this stopping criterion:\n" + CRITERION + "\n\n" +
    "Current state lives in " + SAMPLES + "/ (build_log.json, cache/, screenshots/, specs/). Workflow so far: schema+validator+specs done; builder.py smoke-built model1_shallow; knife.py rendered model1 PNGs.\n" +
    "Steps:\n" +
    "1. Run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py` and read its per-check report.\n" +
    "2. For every failing check, fix the ROOT CAUSE and re-run the relevant pipeline stage with " + VENV_PY + ":\n" +
    "   - missing model2_deep build -> `" + VENV_PY + " " + SAMPLES + "/builder.py " + SAMPLES + "/specs/model2_deep.json` (build + internals write + npz + 60-step implicit settle + log entry);\n" +
    "   - missing/blank screenshots -> `" + VENV_PY + " " + SAMPLES + "/knife.py <entry>` (consult " + META_DIR + "/PYVISTA_NOTES.md for headless rendering fixes; PNGs must exceed 10 KB);\n" +
    "   - inclusion_tet_count < 50 -> tighten maxvolume per " + META_DIR + "/FORMAL_CONTRACT.md scaling rule and rebuild;\n" +
    "   - NaNs during settle at the paper's E values (matrix ~1e5 / inclusion ~1e6 Pa) -> keep the implicit solver and >=60 steps (both are criterion requirements); legal knobs: substeps, damping, settle ramp — consult the research notes; do NOT silently lower E below the spec's applied values to pass.\n" +
    "3. After each fix re-run verify_all.py. Also Read at least one new screenshot to confirm the inclusion is visible at the correct depth (model1 shallow vs model2 deep).\n" +
    "Remember the ~22 s first-kernel-compile (never kill a run before ~120 s) and run everything with " + VENV_PY + " from \"" + ROOT + "\".\n\n" + GUARDRAILS,
    { label: "execute attempt " + n, phase: "Verify loop" }
  );

  const v = await agent(
    "You are the evaluator. Run exactly: `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py; echo EXIT_CODE:$?` and paste its output. Based ONLY on that output, is this criterion met (met=true iff EXIT_CODE:0)?\n" + CRITERION + "\nIf verify_all.py itself is missing or crashes, met=false with the error as the reason.",
    { label: "evaluate attempt " + n, phase: "Verify loop", schema: MET_SCHEMA }
  );
  done = !!(v && v.met);
  lastReason = v ? v.reason : "evaluator returned nothing";
  log("Verify attempt " + n + ": " + (done ? "PASSED" : "not yet — " + lastReason));
}

if (!done) {
  log("Verify loop exhausted after " + CAP + " attempts — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "samples/verify_all.py never reached exit 0 within " + CAP + " bounded build/render/settle attempts. Last evaluator reason: " + lastReason +
      ". Partial artifacts and the per-check failure report remain under " + SAMPLES + "/ and " + META_DIR + "/ for diagnosis."
  };
}

// ---------------------------------------------------------------------------
// Phase 6 — Post spec-check (advisory, with one bounded remediation round)
// ---------------------------------------------------------------------------
phase("Post spec-check");

const post = await agent(
  "Use the /spec-check skill in POST-implementation mode. Compare the delivered rung 3-vL Wave A artifacts against the pre-implementation checklist " + META_DIR + "/SPEC_CHECKLIST_3vL_waveA.md, item by item.\n" +
  "Deliverables to inspect: " + SAMPLES + "/sample_schema.json, " + SAMPLES + "/ceiling_validator.py, " + SAMPLES + "/specs/model1_shallow.json, " + SAMPLES + "/specs/model2_deep.json, " + SAMPLES + "/builder.py, " + SAMPLES + "/knife.py, " + SAMPLES + "/verify_all.py, " + SAMPLES + "/build_log.json, and ALL six PNGs in " + SAMPLES + "/screenshots/ (Read each PNG; confirm the inclusion is visible, at the SHALLOW position for model1 and the DEEP position for model2, with a reasonably sharp boundary — note staircasing as a deferred refinement, not a failure).\n" +
  "Write the comparison to a NEW file " + META_DIR + "/SPEC_CHECK_POST.md. Be honest about deviations. pass=true only if no deviation breaks a checklist requirement (cosmetic notes are fine).\n\n" + GUARDRAILS,
  {
    label: "spec-check post",
    phase: "Post spec-check",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        pass: { type: "boolean" },
        deviations: { type: "string" },
        summary: { type: "string" }
      },
      required: ["pass", "deviations", "summary"]
    }
  }
);

let specNote = post ? post.summary : "spec-check post unavailable (agent failed); deliverables still verified by samples/verify_all.py exit 0";

if (post && !post.pass) {
  log("Post spec-check found deviations — one bounded remediation round.");
  await agent(
    "Remediate ONLY these spec-check deviations in the rung 3-vL Wave A deliverables under " + SAMPLES + "/ (full report: " + META_DIR + "/SPEC_CHECK_POST.md):\n" + post.deviations + "\n\n" +
    "NON-NEGOTIABLE: after every change, re-run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py`. You MUST leave it exiting 0 — if a fix would regress it, revert that fix and record the deviation as accepted in " + META_DIR + "/SPEC_CHECK_POST.md instead.\n\n" + GUARDRAILS,
    { label: "remediation", phase: "Post spec-check" }
  );
  const recheck = await agent(
    "Run exactly: `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py; echo EXIT_CODE:$?` and paste the output. met=true iff EXIT_CODE:0.",
    { label: "post-remediation verify", phase: "Post spec-check", schema: MET_SCHEMA }
  );
  if (!(recheck && recheck.met)) {
    await agent(
      "The remediation round regressed the verifier. Restore green: run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py`, read the failing checks, and revert/fix the most recent changes under " + SAMPLES + "/ until it exits 0 again. Do not touch anything outside samples/ and " + META_DIR + "/.\n\n" + GUARDRAILS,
      { label: "restore green", phase: "Post spec-check" }
    );
    const finalCheck = await agent(
      "Run exactly: `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py; echo EXIT_CODE:$?` and paste the output. met=true iff EXIT_CODE:0.",
      { label: "final verify", phase: "Post spec-check", schema: MET_SCHEMA }
    );
    if (!(finalCheck && finalCheck.met)) {
      return {
        status: "no_solution",
        why: "Stopping criterion was met, but the post spec-check remediation regressed samples/verify_all.py and one bounded restore attempt could not return it to exit 0. Reason: " + (finalCheck ? finalCheck.reason : "final verify agent returned nothing") + ". Artifacts and " + META_DIR + "/SPEC_CHECK_POST.md remain on disk for diagnosis."
      };
    }
  }
  specNote = specNote + " [deviations remediated; verifier re-confirmed green]";
}

// ---------------------------------------------------------------------------
// Phase 7 — Wrap up: clean terminal ready screen
// ---------------------------------------------------------------------------
phase("Wrap up");

const screen = [
  "================================================================",
  " RUNG 3-vL WAVE A — GENESIS PHANTOM SAMPLE LIBRARY: COMPLETE",
  "================================================================",
  " Verified: .venv/bin/python samples/verify_all.py exits 0",
  "   - both specs parse, route=fem_internals, requested+applied E recorded",
  "   - 6/6 knife screenshots present (>10 KB each)",
  "   - both entries built, inclusion_tet_count >= 50, 60+ implicit settle",
  "     steps, no NaNs",
  "",
  " Artifacts (project root: " + ROOT + ")",
  "   samples/sample_schema.json          spec JSON schema",
  "   samples/ceiling_validator.py        stiffness-ceiling validator (self-tested)",
  "   samples/specs/model1_shallow.json   Tactile Elastography Model 1 (shallow)",
  "   samples/specs/model2_deep.json      Tactile Elastography Model 2 (deep)",
  "   samples/builder.py                  spec -> Genesis FEM (Route-1 internals write)",
  "   samples/knife.py                    PyVista clip-plane viewer (axial/sagittal/coronal)",
  "   samples/screenshots/                6 knife cross-sections",
  "   samples/build_log.json              build + settle log",
  "   samples/verify_all.py               re-runnable verification",
  "   meta/build-rung-3-vl-wave-a-lm7i03/ checklist, numerics, PyVista notes,",
  "                                       formal contract, post spec-check",
  "",
  " Spec-check (post): " + specNote,
  "",
  " Optional next moves (no action required):",
  "   re-verify : cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py",
  "   inspect   : " + VENV_PY + " samples/knife.py model1_shallow --interactive",
  "================================================================"
].join("\n");

log(screen);

return {
  status: "done",
  screen: screen,
  minimal_human_action: "None — all deliverables are built and verified on disk. Optionally open samples/screenshots/ or run the interactive knife to enjoy the cross-sections.",
  verify_command: 'cd "' + ROOT + '" && .venv/bin/python samples/verify_all.py',
  attempts_used: n,
  spec_check: specNote
};
