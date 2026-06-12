export const meta = {
  name: "solve-build-rung-3-vl-wave-b-rs8dxo",
  description: "Rung 3-vL Wave B of smartphone-camera-geometry: sample-library GTK3 GUI (text prompt -> claude -p -> spec; push-to-talk voice via transcribe.py; specs dropdown -> builder -> knife presets + interactive clip plane) + the complete Tactile Elastography paper-replica library (Fig. 4(a)-(g) and Fig. 5(a)-(c), ~10 new spec JSONs requiring additive cylinder/hyperboloid/hemisphere outers and cone/torus/cake/blob/hole inclusion masks), on top of the SHIPPED Wave A engine. Terminal state: samples/verify_wave_b.py && samples/verify_all.py exit 0 plus a HUMAN_CHECKPOINT.md handing the live-mic push-to-talk test to Vivek (done), or a credential ready-screen (done), or clean no_solution.",
  phases: [
    { title: "Feasibility gate", detail: "Verify pinned venv (torch 2.11.0+cu128, genesis-world 1.1.1, pyvista 0.48.4, trimesh/manifold3d/tetgen), GPU, Wave A files + verify_all.py baseline green, paper PDF, .oga inbox, transcribe.py, system-python3 GTK, DISPLAY=:1, claude CLI auth, OPENAI_API_KEY. Auto-quit no_solution if the environment is broken; credential ready-screen if ONLY a credential died." },
    { title: "Figure grounding + formal contracts", detail: "In parallel: /extract-figures-from-paper on the T-RO PDF (output OUTSIDE read-only zones) -> per-entry approximation table with page citations; /formal-decompose -> WAVE_B_CONTRACT.md (frame convention, analytic SDFs, per-shape volumes, bottom-BC tolerances, hole-as-E_FLOOR, Fig. 4e contrast-cap anchor)." },
    { title: "Geometry probes", detail: "New samples/geometry_wave_b.py (trimesh factories + SDF masks) + standalone Genesis probes per new outer: frame witness, tet-cache behavior. /niche-library-research ONLY if a probe surprises." },
    { title: "Engine extension", detail: "Additive-only extension of sample_schema.json and builder.py (Box/sphere branches byte-identical); verify_all.py re-run green after every edit. knife.py and ceiling_validator.py untouched." },
    { title: "Spec authoring", detail: "Author the ~10 paper-replica specs through ceiling_validator + jsonschema with approximation:true page-cited provenance; write wave_b_manifest.json (source of truth for the verifier)." },
    { title: "Library builds", detail: "Sequential GPU builds in three batches: validate -> build -> NaN-free 60-step settle -> three knife preset PNGs per entry. Never parallelize Genesis on the single GPU." },
    { title: "Prompt-to-spec + voice path", detail: "New samples/prompt_to_spec.py (env-scrubbed claude -p shell-out, schema + few-shots incl. Mickey-Mouse 3-sphere, bounded retries, validator clamp+warn surface); voice CLI test from an existing .oga via transcribe.py. Credential checkpoint if either cred died." },
    { title: "GUI", detail: "New samples/gui_sample_library.py: GTK3 thin dispatcher on system python3 (prompt box, push-to-talk, dropdown, async build, knife preset images, interactive-knife companion window) + headless smoke test screenshot on DISPLAY=:1." },
    { title: "Verifier", detail: "Write samples/verify_wave_b.py asserting (a)-(d) from on-disk artifacts; extend verify_all.py additively with per-entry expectations while #001/#002 stay green." },
    { title: "Verify loop", detail: "Bounded fix/build/render loop until verify_wave_b.py && verify_all.py exit 0, with honest credential-wall detection (never fake artifacts)." },
    { title: "Human checkpoint + wrap up", detail: "Write HUMAN_CHECKPOINT.md (live-mic push-to-talk test pending Vivek, exact GUI launch command), print the clean ready screen, return done." }
  ]
};

// ---------------------------------------------------------------------------
// Constants (absolute paths everywhere — agents start with arbitrary cwd)
// ---------------------------------------------------------------------------
const ROOT = "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry";
const VENV_PY = ROOT + "/.venv/bin/python";
const SAMPLES = ROOT + "/samples";
const META_B = ROOT + "/meta/build-rung-3-vl-wave-b-rs8dxo";
const META_A = ROOT + "/meta/build-rung-3-vl-wave-a-lm7i03";
const FIG_DIR = META_B + "/figures";
const PAPER = ROOT + "/papers/10.1109_tro.2025.3577024.pdf";
const TRANSCRIBE = "/home/vivekkarmarkar/Python Files/garmin-to-code/transcribe.py";
const OGA_DIR = "/home/vivekkarmarkar/.claude/channels/telegram/inbox";
const MANIFEST = SAMPLES + "/wave_b_manifest.json";
const VOICE_DIR = SAMPLES + "/voice_test";
const GUI_SMOKE_PNG = SAMPLES + "/screenshots/gui_smoke.png";
const GUI_PY = SAMPLES + "/gui_sample_library.py";

// Canonical Wave B entry ids (10 new paper replicas; #001/#002 already shipped).
const NEW_ENTRIES = [
  "fig4a_cube_cake (cube + hard two-tier-cake inclusion, Fig. 4a)",
  "fig4b_cube_torus (cube + hard torus inclusion, Fig. 4b)",
  "fig4c_cube_cone_hard (cube + hard cone inclusion, Fig. 4c)",
  "fig4d_cube_cone_soft (cube + softer cone inclusion, Fig. 4d)",
  "fig4e_cylinder_hole_inclusion (cylinder outer + hole AND inclusion, Fig. 4e — E-range designed within [1e3,1e5] Pa per the contrast-cap anchor)",
  "fig4f_hyperboloid_inclusion (hyperboloid outer + inclusion, Fig. 4f)",
  "fig4g_hemisphere_blobs (hemisphere outer, dome-up, distributed multi-blob inclusions, Fig. 4g)",
  "fig5a_hetero_cube1 (heterogeneous cube 1, Fig. 5a)",
  "fig5b_hetero_cube2 (heterogeneous cube 2, Fig. 5b)",
  "fig5c_hetero_hemisphere (heterogeneous hemisphere, dome-up, Fig. 5c)"
];
const BATCH1 = "fig4a_cube_cake, fig4b_cube_torus, fig4c_cube_cone_hard, fig4d_cube_cone_soft (box outers — new masks only, lowest risk first)";
const BATCH2 = "fig4e_cylinder_hole_inclusion, fig4f_hyperboloid_inclusion, fig4g_hemisphere_blobs (new Mesh-morph outers)";
const BATCH3 = "fig5a_hetero_cube1, fig5b_hetero_cube2, fig5c_hetero_hemisphere (heterogeneous fields)";

const VERIFY_CMD = 'cd "' + ROOT + '" && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_all.py';

const CRITERION =
  "Running `" + VERIFY_CMD + "` exits 0, where samples/verify_wave_b.py asserts from artifacts on disk: " +
  "(a) every entry listed in " + MANIFEST + " (the 2 Wave A entries + the 10 Wave B paper replicas) has a spec in " + SAMPLES + "/specs/ that passes ceiling_validator + jsonschema, and " + SAMPLES + "/build_log.json records built:true with a NaN-free settle of >= 60 steps for that entry; " +
  "(b) axial, sagittal and coronal knife screenshots exist in " + SAMPLES + "/screenshots/ for every entry, each > 10 KB; " +
  "(c) the headless GUI smoke-test screenshot " + GUI_SMOKE_PNG + " exists and is > 10 KB; " +
  "(d) the voice-path artifact " + VOICE_DIR + "/voice_spec.json exists, passes jsonschema + ceiling_validator, and " + VOICE_DIR + "/voice_report.json names the source .oga file and its transcript; " +
  "AND samples/verify_all.py (additively extended) still exits 0 including the Wave A #001 (model1_shallow) / #002 (model2_deep) regression checks.";

const GUARDRAILS =
  "HARD GUARDRAILS (Cardinal Rule: never touch anything that works):\n" +
  "- READ-ONLY zones — never create/modify/delete anything in: " + ROOT + "/hetero_tests/, " + ROOT + "/research/, " + ROOT + "/RUNGS.md, " + ROOT + "/papers/, any *_reconstruction/ directory, the entire Wave A audit trail " + META_A + "/, and " + META_B + "/THOUGHTS.md + " + META_B + "/PLAN.md.\n" +
  "- NEVER modify " + SAMPLES + "/knife.py or " + SAMPLES + "/ceiling_validator.py — they are not on the additive-extension list; compose around them (CLI/import).\n" +
  "- " + SAMPLES + "/sample_schema.json, " + SAMPLES + "/builder.py, " + SAMPLES + "/verify_all.py may ONLY be extended ADDITIVELY: existing behavior byte-identical (Box outer branch, sphere mask branch, #001/#002 checks). After EVERY edit to any of them, re-run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py` — it MUST still exit 0; if an edit regresses it, revert that edit immediately.\n" +
  "- NEVER reinstall/upgrade/downgrade torch (pinned 2.11.0+cu128), genesis-world (1.1.1), or pyvista (0.48.4). No new venv installs unless truly unavoidable, additive, and torch re-verified unchanged afterwards.\n" +
  "- All engine/python work runs with " + VENV_PY + ". The GTK GUI runs on SYSTEM python3 (PyGObject) and must stay a THIN DISPATCHER: every action is a subprocess of an already-verified CLI; it never imports the engine.\n" +
  "- ONE GPU: never run two Genesis builds concurrently. First kernel compile ~22 s — never kill a Genesis run before ~120 s.\n" +
  "- Genesis Mesh morphs: pass nobisect=False EXPLICITLY (the default is True). tetgen FILLS cavities — holes are near-zero-E regions at the validator floor 1e3 Pa (project convention, verified in hetero_tests/test5.py). Use unique STL filenames per (entry, maxvolume) and/or force_retet=True against tet-cache staleness.\n" +
  "- Paper-derived values: where Fig. 4/5 underdetermine dimensions/E-values, approximate from figure + caption, cite printed page 3728 (raw page 7), and set approximation:true in the spec provenance — NEVER invent silently. Paper E values above the 1e6 Pa ceiling clamp with requested-vs-applied provenance (by design, not an error).\n" +
  "- NEVER fabricate verification artifacts (screenshots, specs, transcripts, log entries) to satisfy a verifier. If a credential (claude CLI auth / OPENAI_API_KEY) has died, report it honestly and stop that path. The LIVE-MIC push-to-talk test is a designated HUMAN CHECKPOINT — never simulate it, never claim it ran.\n" +
  "- NEW files only (besides the three additive-extension files): " + SAMPLES + "/geometry_wave_b.py, " + SAMPLES + "/prompt_to_spec.py, " + GUI_PY + ", " + SAMPLES + "/verify_wave_b.py, " + SAMPLES + "/specs/<entry>.json, " + SAMPLES + "/cache/*.stl, " + MANIFEST + ", " + VOICE_DIR + "/*, plus notes under " + META_B + "/. Lean, modular, one job each (Unix philosophy).";

const MET_SCHEMA = {
  type: "object",
  additionalProperties: false,
  properties: {
    met: { type: "boolean" },
    cred_wall: { type: "boolean" },
    reason: { type: "string" }
  },
  required: ["met", "cred_wall", "reason"]
};

// Shared credential ready-screen builder (clean SUCCESS ending: everything
// automatable was done; ONE human action remains; never a pestering loop).
function credScreen(stage, detail, doneSoFar) {
  return [
    "================================================================",
    " RUNG 3-vL WAVE B — PAUSED AT A CREDENTIAL CHECKPOINT",
    "================================================================",
    " Stage reached : " + stage,
    " What happened : " + detail,
    "",
    " Completed so far (all automatable work up to the wall):",
    doneSoFar,
    "",
    " YOUR ONE ACTION (then everything resumes automatically):",
    "   1. Re-auth the dead credential:",
    "        - claude CLI : run `claude login` in a terminal",
    "        - whisper    : re-export OPENAI_API_KEY (it lives in ~/.bashrc)",
    "   2. Re-run this workflow: /solve-build-rung-3-vl-wave-b-rs8dxo",
    "      (completed artifacts are cached on disk; it will skip ahead)",
    "",
    " Nothing was faked to get past the wall. State + notes:",
    "   " + META_B + "/  and  " + SAMPLES + "/",
    "================================================================"
  ].join("\n");
}

// ---------------------------------------------------------------------------
// Phase 1 — Feasibility gate (FIRST step; auto-quit cleanly if not viable)
// ---------------------------------------------------------------------------
phase("Feasibility gate");

const gate = await agent(
  "You are the preflight feasibility gate for building rung 3-vL Wave B (sample-library GUI + complete paper-replica library) in " + ROOT + ". Run these checks IN ORDER and report honestly (no fixing beyond what is listed; just probe):\n" +
  "1. GPU: `nvidia-smi` — an NVIDIA GPU must be visible.\n" +
  '2. Pinned stack: `"' + VENV_PY + '" -c "import torch; print(torch.__version__, torch.cuda.is_available())"` — must print 2.11.0...cu128 and True. Also `"' + VENV_PY + '" -c "import genesis, pyvista, trimesh, jsonschema, tetgen; import manifold3d; print(pyvista.__version__)"` — all must import (pyvista 0.48.x).\n' +
  "3. Wave A engine on disk: test -f for " + SAMPLES + "/sample_schema.json, " + SAMPLES + "/ceiling_validator.py, " + SAMPLES + "/builder.py, " + SAMPLES + "/knife.py, " + SAMPLES + "/verify_all.py, " + SAMPLES + "/specs/model1_shallow.json, " + SAMPLES + "/specs/model2_deep.json, " + SAMPLES + "/build_log.json.\n" +
  '4. WAVE A BASELINE (load-bearing regression anchor): run `cd "' + ROOT + '" && .venv/bin/python samples/verify_all.py; echo EXIT:$?` — must print EXIT:0 BEFORE anything else happens in this build.\n' +
  "5. Inputs on disk: test -f \"" + PAPER + "\"; test -f \"" + TRANSCRIBE + "\"; at least one .oga in " + OGA_DIR + "/ (ls " + OGA_DIR + "/*.oga | head -3); " + META_B + "/PLAN.md and " + META_B + "/THOUGHTS.md exist; Wave A audit trail " + META_A + "/FORMAL_CONTRACT.md and " + META_A + "/PYVISTA_NOTES.md exist.\n" +
  '6. GUI stack: system python3 imports GTK3: `python3 -c "import gi; gi.require_version(\'Gtk\',\'3.0\'); from gi.repository import Gtk; print(\'gtk3 ok\')"`.\n' +
  "7. Display: `DISPLAY=:1 xdpyinfo | head -1` — record whether a real X server answers on :1 (NON-fatal by itself; the GUI smoke test can fall back to a fresh Xvfb display, record that note). Also record whether `arecord` exists (NON-fatal; live mic is the human checkpoint anyway).\n" +
  "8. CREDENTIAL probe 1 — claude CLI auth: run `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p \"Reply with exactly: OK\" --model claude-haiku-4-5` with a ~60s timeout — must return output containing OK.\n" +
  "9. CREDENTIAL probe 2 — OPENAI_API_KEY: run `bash -lc 'printenv OPENAI_API_KEY | head -c 7'` (sources the profile) — must be non-empty (do NOT print the full key).\n" +
  "10. Prepare scratch dirs (allowed writes): `mkdir -p \"" + FIG_DIR + "\" \"" + VOICE_DIR + "\" \"" + SAMPLES + "/cache\" \"" + SAMPLES + "/screenshots\"`.\n\n" +
  "env_ok=true iff checks 1-3,5,6,10 all pass. wave_a_green=true iff check 4 printed EXIT:0. claude_cli_ok / openai_key_ok per probes 8/9. viable = env_ok AND wave_a_green AND claude_cli_ok AND openai_key_ok. Put every failure detail in why.\n\n" + GUARDRAILS,
  {
    label: "preflight",
    phase: "Feasibility gate",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        viable: { type: "boolean" },
        env_ok: { type: "boolean" },
        wave_a_green: { type: "boolean" },
        claude_cli_ok: { type: "boolean" },
        openai_key_ok: { type: "boolean" },
        display_note: { type: "string" },
        why: { type: "string" }
      },
      required: ["viable", "env_ok", "wave_a_green", "claude_cli_ok", "openai_key_ok", "display_note", "why"]
    }
  }
);

if (!gate || !gate.env_ok || !gate.wave_a_green) {
  log("Feasibility gate FAILED (environment / Wave A baseline) — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "Preflight gate failed: " + (gate ? gate.why : "gate agent returned nothing") +
      ". Either the pinned GPU/torch/genesis/pyvista stack, the shipped Wave A engine files, the paper/.oga/transcribe inputs, or the Wave A verify_all.py baseline (must exit 0 before any Wave B work) is not in the verified state this build depends on. Proceeding would risk corrupting a working system, violating the Cardinal Rule."
  };
}

if (!gate.claude_cli_ok || !gate.openai_key_ok) {
  // Credential wall at the very start: environment is fine, a credential died.
  // Per the plan this is a CLEAN credential checkpoint, never powered through.
  const screen0 = credScreen(
    "Feasibility gate (before any build work)",
    (gate.claude_cli_ok ? "" : "`claude -p` CLI auth probe failed. ") +
    (gate.openai_key_ok ? "" : "OPENAI_API_KEY missing from the profile environment. ") + gate.why,
    "   - Environment + Wave A baseline verified green (verify_all.py exit 0)\n" +
    "   - No Wave B artifacts touched yet"
  );
  log(screen0);
  return {
    status: "done",
    screen: screen0,
    minimal_human_action: "Re-auth the dead credential (`claude login` and/or re-export OPENAI_API_KEY), then re-run /solve-build-rung-3-vl-wave-b-rs8dxo."
  };
}
log("Preflight passed; Wave A baseline green. Display note: " + gate.display_note);

// ---------------------------------------------------------------------------
// Phase 2 — Figure grounding + formal contracts (parallel; read-only inputs,
// disjoint outputs)
// ---------------------------------------------------------------------------
phase("Figure grounding + formal contracts");

const [figTable, contract] = await parallel([
  () => agent(
    "Ground the Wave B paper-replica specs in the actual figure imagery. Steps:\n" +
    "1. Use the /extract-figures-from-paper skill on \"" + PAPER + "\" (the Tactile Elastography T-RO paper). CRITICAL: direct ALL of the skill's output OUTSIDE the read-only zones — into " + FIG_DIR + "/ (never into " + ROOT + "/papers/ or any *_reconstruction/ directory). If the skill's full-paper pass is heavy, you only strictly need Fig. 4 and Fig. 5 (printed page 3728, PDF page 7) — but run the skill, do not hand-crop ad hoc.\n" +
    "2. Read the crops for Fig. 4(a)-(g) and Fig. 5(a)-(c) (plus the caption text in " + ROOT + "/tactile_elastography_reconstruction/tactile_elastography_page7_raw.txt, read-only, and the PDF page itself via the Read tool if a crop is ambiguous).\n" +
    "3. Write " + META_B + "/APPROXIMATION_TABLE.md — one section per Wave B entry (" + NEW_ENTRIES.join("; ") + "). For each: outer geometry + dimensions in meters (cm-scale), inclusion shape with full SDF parameters (cone apex/axis/half-angle/height, torus center/axis/R/r, cake tier radii+heights, blob count/centers/radii for distributed + heterogeneous entries), E values (paper values where stated — note the paper uses ~0.2 MPa background and 5/7.5/10 MPa examples which EXCEED the 1e6 Pa ceiling and will clamp with requested-vs-applied provenance), placement, and bottom-BC note. FLAG every quantity not literally stated in the paper as approximation:true with the page citation (printed p. 3728 / raw page 7). For fig4e: design matrix/inclusion E inside [1e3, 1e5] Pa because the hole at the 1e3 Pa floor anchors the 100x contrast cap. Never invent silently.\n" +
    "Return a compact per-entry digest of the table.\n\n" + GUARDRAILS,
    { label: "extract-figures + approximation table", phase: "Figure grounding + formal contracts" }
  ),
  () => agent(
    "Use the /formal-decompose skill on the Wave B engine extension BEFORE any code is written — this is exactly the skill's trigger (spatial/geometric computation, coordinate-frame mapping, competing constraints). Inputs to read first: " + META_A + "/FORMAL_CONTRACT.md (Wave A contracts A/B/C — Wave B generalizes them), " + SAMPLES + "/builder.py and " + SAMPLES + "/sample_schema.json (shipped, to extend additively), " + ROOT + "/hetero_tests/test5.py (read-only; the verified trimesh->STL->gs.morphs.Mesh pattern), " + ROOT + "/research/genesis-heterogeneity-2026-06-09.md (read-only), and " + META_B + "/THOUGHTS.md sections 3-5.\n" +
    "Write " + META_B + "/WAVE_B_CONTRACT.md formally specifying (inputs, outputs, bounds, invariants):\n" +
    "(1) FRAME CONVENTION — bake the spec frame into the STL vertices and pass pos=(0,0,0) to gs.morphs.Mesh, so spec frame == world frame exactly as Wave A Contract A; define the per-entry FRAME WITNESS assert (ent.init_positions bounding box == analytic bounding box of the factory mesh, within tolerance) that every new-outer build must pass.\n" +
    "(2) ANALYTIC SDF/MASK FORMULAS on element centroids: cone, torus, stacked-cylinder cake (two tiers), multi-blob (union of spheres), hole mask; exact formulas, no library calls.\n" +
    "(3) PER-SHAPE VOLUME FUNCTIONS for the resolution guards (cone pi*r^2*h/3, torus 2*pi^2*R*r^2, cake = sum of cylinder volumes, blobs = sum of sphere volumes) generalizing Wave A's FILL_FACTOR=0.441 box+sphere empiric; keep the >=50-captured-tets floor and the <=4 maxvolume tuning iterations; state a relaxed sanity band for curved outers and how maxvolume scales.\n" +
    "(4) BOTTOM-BC per outer shape: tolerance for the z-min vertex picker per shape (box/cylinder/hemisphere-flat-face-down are planar; a hyperboloid bottom rim is an annulus and may need a larger tolerance) + a MINIMUM-PINNED-VERTEX-COUNT assert; hemisphere MUST be dome-up (flat face down — the paper presses from above).\n" +
    "(5) CONTRAST-CAP ANCHORING for hole+inclusion coexistence (Fig. 4e): the 100x cap anchors at the post-bounds MINIMUM applied E, so a hole at 1e3 Pa caps matrix/inclusion at 1e5 Pa — a designed-in, provenance-recorded choice; give the exact order of operations and prove validator idempotence still holds (ceiling_validator.py itself is untouched and already shape-agnostic).\n" +
    "(6) HOLE-AS-E_FLOOR convention (tetgen fills cavities; holes = elements at 1e3 Pa) and how verify_all.py per-entry expectations must encode hole-regions and heterogeneous fields WITHOUT changing #001/#002 checks.\n" +
    "Return a compact digest of the six contract clauses.\n\n" + GUARDRAILS,
    { label: "formal-decompose -> WAVE_B_CONTRACT", phase: "Figure grounding + formal contracts" }
  )
]);

const figDigest = figTable || ("(figure-grounding agent failed; read " + META_B + "/APPROXIMATION_TABLE.md if present, else re-run /extract-figures-from-paper on " + PAPER + " with output to " + FIG_DIR + "/ before authoring specs)");
const contractDigest = contract || ("(formal-decompose agent failed; read " + META_B + "/WAVE_B_CONTRACT.md if present, else derive contracts from " + META_A + "/FORMAL_CONTRACT.md + hetero_tests/test5.py before coding)");
log("Grounding complete (approximation table + Wave B contract).");

const CONTEXT =
  "\n\nContext digests:\n--- WAVE_B_CONTRACT ---\n" + contractDigest +
  "\n--- APPROXIMATION TABLE ---\n" + figDigest +
  "\n\nAlso read the full files " + META_B + "/WAVE_B_CONTRACT.md and " + META_B + "/APPROXIMATION_TABLE.md before writing code or specs.\n\n" + GUARDRAILS;

// ---------------------------------------------------------------------------
// Phase 3 — Geometry probes (standalone, before touching shipped files)
// ---------------------------------------------------------------------------
phase("Geometry probes");

const probes = await agent(
  "Build the Wave B geometry module and PROVE the two residual Genesis unknowns with standalone probes BEFORE any shipped file is touched.\n" +
  "1. Write NEW " + SAMPLES + "/geometry_wave_b.py — lean, importable, NO Genesis import at module top level. Contents: (i) trimesh outer-mesh factories: cylinder (trimesh.creation.cylinder), hemisphere dome-up flat-face-down (icosphere boolean-cut or slice + cap, watertight), hyperboloid (trimesh.creation.revolve of a hyperbola profile, capped, watertight) — each baking the spec frame into the vertices per WAVE_B_CONTRACT clause (1) and exporting STL to " + SAMPLES + "/cache/ with UNIQUE filenames encoding (entry, maxvolume-iteration); (ii) the analytic SDF mask functions on centroid arrays (sphere passthrough matching builder.py's existing one, cone, torus, two-tier cake, multi-blob, hole) per contract clause (2); (iii) per-shape volume functions per clause (3). Unit-test the masks and volumes with plain numpy asserts (no Genesis) via " + VENV_PY + ".\n" +
  "2. Write a NEW probe script (e.g. " + SAMPLES + "/probe_wave_b_outers.py) that for EACH new outer (cylinder, hemisphere, hyperboloid): builds ONE Genesis scene via gs.morphs.Mesh(file=<stl>, pos=(0,0,0), nobisect=False, maxvolume=<contract value>) with the implicit FEM solver exactly as builder.py does, asserts the FRAME WITNESS (init_positions bbox == analytic bbox within contract tolerance), asserts a minimum pinned-bottom-vertex count per clause (4), runs ~10 settle steps NaN-free, and prints n_elements. Run the three probes SEQUENTIALLY on the GPU (~22 s first kernel compile; never kill before ~120 s).\n" +
  "3. TET-CACHE probe: rebuild one outer with a changed maxvolume and a regenerated STL at the SAME path; check whether Genesis reuses stale tet results. Record the verdict and the chosen mitigation (unique filenames and/or force_retet=True) in " + META_B + "/PROBE_NOTES.md.\n" +
  "4. CONDITIONAL ESCALATION: if and ONLY if a probe CONTRADICTS expectations on (a) tet-result cache semantics across maxvolume changes / regenerated same-path STLs, or (b) trimesh.creation.revolve profile conventions for the hyperboloid, use the /niche-library-research skill scoped STRICTLY to that single question (genesis-world 1.1.1 or trimesh 4.12.2 respectively; never re-research what " + ROOT + "/research/genesis-*.md already verifies). If probes match expectations, do NOT invoke it.\n" +
  "Write all findings (frame witness results, pinned counts, n_elements, tet-cache verdict, any escalation outcome) to " + META_B + "/PROBE_NOTES.md and return a compact digest." + CONTEXT,
  { label: "geometry module + Genesis probes", phase: "Geometry probes" }
);
log("Probes: " + String(probes).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 4 — Additive engine extension (regression gate after every edit)
// ---------------------------------------------------------------------------
phase("Engine extension");

const ext = await agent(
  "Extend the Wave A engine ADDITIVELY for the Wave B shapes. Read first: " + SAMPLES + "/builder.py, " + SAMPLES + "/sample_schema.json, " + SAMPLES + "/geometry_wave_b.py, " + META_B + "/PROBE_NOTES.md (probe digest: " + String(probes).slice(0, 800) + ").\n" +
  "1. " + SAMPLES + "/sample_schema.json — additive only: new outer_geometry enum values (cylinder, hemisphere, hyperboloid) with shape-conditional dimension fields; new inclusion shape enum values (cone, torus, cake, blobs, hole) with their pose/parameter fields; optional provenance fields approximation (boolean) + page citation. Existing fields and the box/sphere shapes must validate EXACTLY as before — re-validate both Wave A specs against the new schema with jsonschema to prove it.\n" +
  "2. " + SAMPLES + "/builder.py — additive only: outer-geometry dispatch in the scene-construction path (Box branch byte-identical; Mesh branch delegates STL generation to geometry_wave_b.py, pos=(0,0,0), nobisect=False, unique STL names / force_retet per PROBE_NOTES, frame-witness assert per entry); mask-shape dispatch in build_e_map (sphere branch byte-identical; new shapes call geometry_wave_b mask functions); per-shape volume guard + maxvolume tuning per WAVE_B_CONTRACT clause (3); per-shape bottom-BC tolerance + minimum-pinned-count assert per clause (4); hole regions written at the 1e3 Pa floor.\n" +
  "3. " + SAMPLES + "/ceiling_validator.py and " + SAMPLES + "/knife.py: ZERO changes (verify with a diff/by not opening them for write).\n" +
  "4. REGRESSION GATE: after EVERY file edit run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py; echo EXIT:$?` — must stay EXIT:0. If it regresses, revert immediately and try a more conservative edit.\n" +
  "5. Smoke: rebuild model1_shallow through the extended builder (`" + VENV_PY + " " + SAMPLES + "/builder.py " + SAMPLES + "/specs/model1_shallow.json`) and confirm the build log + knife npz are refreshed identically in structure and verify_all.py stays green.\n" +
  "Return: files touched, the verify_all exit codes you observed after each edit, and any deviation." + CONTEXT,
  { label: "additive schema+builder extension", phase: "Engine extension" }
);
log("Engine extension: " + String(ext).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 5 — Author the ~10 paper-replica specs (no GPU builds yet)
// ---------------------------------------------------------------------------
phase("Spec authoring");

const specs = await agent(
  "Author the 10 Wave B paper-replica spec JSONs in " + SAMPLES + "/specs/, strictly from " + META_B + "/APPROXIMATION_TABLE.md (read it in full; never invent values silently — every approximated quantity carries approximation:true + the page citation, printed p. 3728). Canonical entries:\n- " + NEW_ENTRIES.join("\n- ") + "\n" +
  "Rules: cm-scale dimensions in meters; route fem_internals; bottom BC per spec; paper E values recorded as REQUESTED even when above 1e6 Pa (the validator clamps and records applied — that provenance pair must be present in the final on-disk spec, produced BY RUNNING each spec through " + SAMPLES + "/ceiling_validator.py); fig4e E-range designed inside [1e3,1e5] Pa per the contrast-cap anchor with the hole at the 1e3 Pa floor; hemisphere entries dome-up; heterogeneous entries (fig5a/b/c) expressed as multi-region inclusion lists per the schema extension.\n" +
  "Validate EVERY spec against " + SAMPLES + "/sample_schema.json with jsonschema (" + VENV_PY + ") and through ceiling_validator; the saved files must already contain requested+applied pairs.\n" +
  "Then write " + MANIFEST + " — the verifier's source of truth: JSON listing ALL 12 entries (model1_shallow, model2_deep, plus the 10 above) with for each: entry id, spec filename, outer geometry, inclusion shapes (including hole/heterogeneous markers), and expected screenshot basenames <entry>_axial/_sagittal/_coronal.png.\n" +
  "Do NOT run GPU builds in this step. Return: the 12 manifest ids, validator warnings observed (expected: clamp warnings for paper MPa values), and any value you had to approximate beyond the table." + CONTEXT,
  { label: "author specs + manifest", phase: "Spec authoring" }
);
log("Specs: " + String(specs).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 6 — Library builds (three sequential batches; GPU is serial)
// ---------------------------------------------------------------------------
phase("Library builds");

const batches = [BATCH1, BATCH2, BATCH3];
for (let b = 0; b < batches.length; b++) {
  const r = await agent(
    "Build Wave B library batch " + (b + 1) + "/3: " + batches[b] + ".\n" +
    "For EACH entry in this batch, SEQUENTIALLY (one GPU, never in parallel):\n" +
    "1. `" + VENV_PY + " " + SAMPLES + "/builder.py " + SAMPLES + "/specs/<entry>.json` — full pipeline: validate -> scene build (nobisect=False; Mesh outers per geometry_wave_b; frame witness + pinned-count asserts) -> Route-1 internals write BEFORE the first step -> per-shape volume guard with <=4 maxvolume tuning iterations -> 60-step implicit NaN-guarded settle -> npz cache -> build_log.json entry with built:true, n_elements, captured tet counts, maxvolume, nan_detected:false, requested-vs-applied summary. First kernel compile ~22 s; never kill before ~120 s.\n" +
    "2. `" + VENV_PY + " " + SAMPLES + "/knife.py <entry>` -> three preset PNGs in " + SAMPLES + "/screenshots/ (<entry>_axial/_sagittal/_coronal.png), each >10 KB. knife.py is UNTOUCHED — it consumes the npz cache as shipped.\n" +
    "3. Read ONE of the three PNGs per entry and sanity-check: the outer silhouette matches the spec geometry (cylinder/hemisphere/hyperboloid where applicable) and the inclusion/hole/heterogeneous regions are visibly distinct.\n" +
    "If an entry NaNs during settle: keep the implicit solver and >=60 steps (criterion requirements); legal knobs are substeps/damping/contrast-within-cap reduction recorded as provenance — NEVER silently lower E below the spec's applied values, never fake a log entry. If a frame witness or pinned-count assert fails, fix geometry_wave_b.py/builder dispatch, not the assert.\n" +
    "After the batch, re-run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py; echo EXIT:$?` — must stay EXIT:0.\n" +
    "Return per-entry: built true/false, n_elements, captured-tet counts, nan_detected, PNG sizes, and the verify_all exit code." + CONTEXT,
    { label: "build batch " + (b + 1), phase: "Library builds" }
  );
  log("Batch " + (b + 1) + ": " + String(r).slice(0, 300));
}

// ---------------------------------------------------------------------------
// Phase 7 — prompt_to_spec + voice CLI path (credential-sensitive)
// ---------------------------------------------------------------------------
phase("Prompt-to-spec + voice path");

const voice = await agent(
  "Build and test the natural-language -> spec path and the voice CLI path.\n" +
  "1. Write NEW " + SAMPLES + "/prompt_to_spec.py — lean module + CLI (`" + VENV_PY + " " + SAMPLES + "/prompt_to_spec.py \"<text>\" [-o out.json]`): (i) builds a prompt embedding " + SAMPLES + "/sample_schema.json plus FEW-SHOT examples — include the Wave A box+sphere spec, one new-outer example, and a MICKEY-MOUSE example showing a multi-overlapping-sphere composition (three spheres: head + two ears) so compositions are demonstrated, not hoped for; (ii) shells out via `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p <prompt> --model claude-haiku-4-5` (the locally-authenticated CLI; ~120s timeout); (iii) extracts the JSON block, validates with jsonschema, retries up to 3 times on invalid output (append the validation error to the retry prompt); (iv) passes the result through ceiling_validator and RETURNS spec + clamp/warn surface (machine-readable, for the GUI panel); (v) exits nonzero with a clear AUTH-vs-INVALID distinction if the CLI itself fails.\n" +
  "2. TEXT smoke test: run it on 'hemisphere with E=1 background and a Mickey-Mouse-shaped inclusion at E=10' — accept ANY schema-valid output (LLM nondeterminism; no golden string), require it to pass jsonschema + ceiling_validator. Save the result to " + SAMPLES + "/prompt_test/ (new dir).\n" +
  "3. VOICE CLI test (stopping-criterion item (d)): pick an existing .oga from " + OGA_DIR + "/ -> transcribe with `python3 \"" + TRANSCRIBE + "\" <file>` (system python3; uses OPENAI_API_KEY whisper-1) -> feed the transcript through prompt_to_spec (the few-shot prompt must instruct the model to ALWAYS emit a schema-valid spec, interpreting arbitrary speech loosely as a phantom description) -> validator. Save to " + VOICE_DIR + "/voice_spec.json (the validator-passed spec) and " + VOICE_DIR + "/voice_report.json (source .oga path, transcript text, validator warnings, attempts). If one .oga yields garbage after retries, try another (bounded: <=3 files).\n" +
  "HONESTY: if the claude CLI returns an auth error or transcribe.py fails on OPENAI_API_KEY, set the corresponding flag false and STOP that path — do NOT fake a transcript or spec. Distinguish credential death from code bugs (retry transient errors once).\n" +
  "Return flags + a note describing the artifacts." + CONTEXT,
  {
    label: "prompt_to_spec + voice CLI test",
    phase: "Prompt-to-spec + voice path",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        claude_cli_ok: { type: "boolean" },
        openai_key_ok: { type: "boolean" },
        text_path_ok: { type: "boolean" },
        voice_artifact_ok: { type: "boolean" },
        notes: { type: "string" }
      },
      required: ["claude_cli_ok", "openai_key_ok", "text_path_ok", "voice_artifact_ok", "notes"]
    }
  }
);

let credWall = false;
let credDetail = "";
if (voice && (!voice.claude_cli_ok || !voice.openai_key_ok)) {
  credWall = true;
  credDetail = (voice.claude_cli_ok ? "" : "claude CLI auth died mid-build. ") +
    (voice.openai_key_ok ? "" : "OPENAI_API_KEY became invalid/missing mid-build. ") + voice.notes;
  log("CREDENTIAL WALL detected mid-build — continuing with all credential-independent work, then stopping at a clean checkpoint (never powering through, never faking).");
} else {
  log("Prompt/voice path: " + (voice ? voice.notes.slice(0, 300) : "agent returned nothing — verify loop will re-check item (d)"));
}

// ---------------------------------------------------------------------------
// Phase 8 — GTK3 GUI (thin dispatcher) + headless smoke test
// ---------------------------------------------------------------------------
phase("GUI");

const gui = await agent(
  "Build the Wave B laptop GUI (LOCAL desktop app — explicitly NOT a website) and its headless smoke test. TOOLKIT DECISION (record it): GTK3 shell on SYSTEM python3 that launches knife.py's own PyVista window as a companion — chosen as the LOWEST-RISK option because (a) PyGObject/GTK3 is already proven on this machine and matches Vivek's existing dialog patterns, (b) it requires ZERO new packages in the pinned venv (PySide6/pyvistaqt embedding was rejected: heavyweight venv additions, unverified pyvistaqt-vs-pyvista-0.48.4 compatibility, and it would force re-implementing the unmodifiable knife.py in-process), (c) the task statement explicitly blesses the GTK-shell + companion-window architecture. Write this rationale into " + META_B + "/GUI_NOTES.md.\n" +
  "1. Write NEW " + GUI_PY + " — GTK3 (gi, Gtk 3.0), system python3, PURE THIN DISPATCHER (never imports the engine; every action is a subprocess):\n" +
  "   (a) TEXT PROMPT box + 'Generate spec' button -> subprocess `" + VENV_PY + " " + SAMPLES + "/prompt_to_spec.py <text>` -> show the clamp+warn surface (requested vs applied E) in a panel -> 'Save to library' writes the spec into " + SAMPLES + "/specs/ -> dropdown refreshes;\n" +
  "   (b) PUSH-TO-TALK button (press = start `arecord`/`pw-record` to a temp wav, release = stop) -> `python3 \"" + TRANSCRIBE + "\" <wav>` -> transcript into the same text path; show the transcript so the user sees what was heard;\n" +
  "   (c) LIBRARY DROPDOWN over " + SAMPLES + "/specs/*.json -> 'Build' button runs `" + VENV_PY + " " + SAMPLES + "/builder.py <spec>` ASYNC (GLib subprocess/idle callbacks — builds take minutes; the window must never freeze; show a spinner/log tail) -> when built, AXIAL/SAGITTAL/CORONAL preset buttons display the knife PNGs in a GtkImage (run `" + VENV_PY + " " + SAMPLES + "/knife.py <entry>` if PNGs are missing/stale) -> 'Interactive knife' button launches `" + VENV_PY + " " + SAMPLES + "/knife.py <entry> --interactive` as a companion PyVista window.\n" +
  "   Keep it lean and modular; helper functions, no engine logic. knife.py and ceiling_validator.py stay untouched.\n" +
  "2. HEADLESS SMOKE TEST on the live X display (DISPLAY=:1" + (gate.display_note ? "; gate probe said: " + gate.display_note : "") + "; if :1 is unusable, start a dedicated Xvfb display and record that): launch the GUI with a --smoke-test flag that programmatically selects a PREBUILT dropdown entry (model1_shallow — fast path, no rebuild), displays its axial knife PNG in the GtkImage, then captures the WINDOW to " + GUI_SMOKE_PNG + " (>10 KB). Pick ONE capture mechanism and PROVE it (candidates: GTK widget/window snapshot to PNG, `xwd -id <win> | convert`, ImageMagick `import -window`); record the winner + the exact smoke command in " + META_B + "/GUI_NOTES.md, plus the normal launch command for Vivek (`python3 \"" + GUI_PY + "\"`).\n" +
  "3. Do NOT attempt the live-mic path here — it is the designated HUMAN CHECKPOINT. The push-to-talk handler must exist and be wired, but only the human presses it.\n" +
  "Return: file written, capture mechanism chosen, smoke screenshot size in bytes, and any fallback used." + CONTEXT,
  { label: "GTK3 GUI + headless smoke", phase: "GUI" }
);
log("GUI: " + String(gui).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 9 — Verifier (verify_wave_b.py + additive verify_all extension)
// ---------------------------------------------------------------------------
phase("Verifier");

const verifier = await agent(
  "Write the Wave B stopping-criterion verifier.\n" +
  "1. NEW " + SAMPLES + "/verify_wave_b.py — re-runnable, prints a per-check report, exits 0 only if ALL pass / 1 otherwise, resolving paths relative to the project root (so `" + VERIFY_CMD + "` works). It must assert EXACTLY, from artifacts on disk:\n" + CRITERION + "\n" +
  "It reads " + MANIFEST + " as the entry source of truth and uses jsonschema + an import of ceiling_validator (read-only import is fine) for the spec checks. No GPU work, no network — pure disk asserts.\n" +
  "2. ADDITIVE extension of " + SAMPLES + "/verify_all.py: extend its hardcoded ENTRIES/expectations with per-entry expectation data for the 10 new entries (hole-regions expected at the 1e3 Pa floor for fig4e; heterogeneous multi-region fields for fig5a/b/c; new outer geometries) WITHOUT changing the #001/#002 checks in any way. After the edit run `cd \"" + ROOT + "\" && .venv/bin/python samples/verify_all.py; echo EXIT:$?` — if the Wave A checks regress, revert and re-approach.\n" +
  "3. Run the full compound check `" + VERIFY_CMD + "; echo EXIT:$?` once and report the per-check pass/fail map honestly (failures expected if earlier phases left gaps" + (credWall ? "; item (d) is EXPECTED to fail — a credential died and the artifact must NOT be faked" : "") + ").\n" +
  "Return: files written, the per-check map, and the compound exit code." + CONTEXT,
  { label: "verify_wave_b + verify_all extension", phase: "Verifier" }
);
log("Verifier: " + String(verifier).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 10 — Bounded verify loop (self-verifiable criterion; never double-
// looped on the outside /goal — this is THE loop)
// ---------------------------------------------------------------------------
phase("Verify loop");

const CAP = 6;
let done = false;
let n = 0;
let lastReason = "verify loop not yet run";

while (!done && !credWall && n < CAP) {
  n++;
  await agent(
    "Attempt " + n + "/" + CAP + ". Do the next step toward this stopping criterion:\n" + CRITERION + "\n\n" +
    "Current state: specs+manifest authored, three build batches attempted, prompt_to_spec + voice artifacts attempted (" + (voice ? "flags: claude_cli_ok=" + voice.claude_cli_ok + " openai_key_ok=" + voice.openai_key_ok + " voice_artifact_ok=" + voice.voice_artifact_ok : "voice agent returned nothing — re-run that path") + "), GUI + smoke attempted, verifiers written. Last evaluator reason: " + lastReason + "\n" +
    "Steps:\n" +
    "1. Run `" + VERIFY_CMD + "; echo EXIT:$?` and read the per-check report.\n" +
    "2. For every failing check, fix the ROOT CAUSE honestly:\n" +
    "   - unbuilt/NaN entry -> rebuild via `" + VENV_PY + " " + SAMPLES + "/builder.py " + SAMPLES + "/specs/<entry>.json` (implicit solver, >=60 settle steps are criterion requirements; legal knobs: substeps/damping/contrast-within-cap with provenance; ~22 s kernel compile — never kill before ~120 s; one build at a time);\n" +
    "   - tet-capture guard failing -> tune maxvolume per " + META_B + "/WAVE_B_CONTRACT.md (<=4 iterations, unique STL names/force_retet per " + META_B + "/PROBE_NOTES.md);\n" +
    "   - missing/small knife PNG -> `" + VENV_PY + " " + SAMPLES + "/knife.py <entry>` (consult " + META_A + "/PYVISTA_NOTES.md for headless rendering; knife.py itself is UNTOUCHABLE);\n" +
    "   - missing/small GUI smoke PNG -> re-run the smoke command in " + META_B + "/GUI_NOTES.md, fixing the GUI or capture mechanism;\n" +
    "   - missing voice artifact -> re-run the .oga -> transcribe.py -> prompt_to_spec -> validator path (another .oga if needed). If the failure is an AUTH error from the claude CLI or OPENAI_API_KEY, DO NOT fake anything — report it as a credential wall;\n" +
    "   - verify_all.py regression -> restore #001/#002 behavior FIRST; the regression gate outranks new features.\n" +
    "3. Re-run `" + VERIFY_CMD + "; echo EXIT:$?` after each fix.\n\n" + GUARDRAILS,
    { label: "execute attempt " + n, phase: "Verify loop" }
  );

  const v = await agent(
    "You are the evaluator. Run exactly: `" + VERIFY_CMD + "; echo EXIT_CODE:$?` and paste its full output. met=true iff it printed EXIT_CODE:0. Criterion for reference:\n" + CRITERION + "\n" +
    "cred_wall=true ONLY if met=false AND the remaining failures all trace to a dead credential (claude CLI auth error, or OPENAI_API_KEY invalid/missing) — verify by probing `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p \"Reply OK\" --model claude-haiku-4-5` and `bash -lc 'printenv OPENAI_API_KEY | head -c 7'` if and only if item (d) artifacts are what is missing. Otherwise cred_wall=false. If a verifier script is missing or crashes, met=false, cred_wall=false, with the error as reason.",
    { label: "evaluate attempt " + n, phase: "Verify loop", schema: MET_SCHEMA }
  );
  done = !!(v && v.met);
  if (v && !v.met && v.cred_wall) {
    credWall = true;
    credDetail = "Detected during the verify loop (attempt " + n + "): " + v.reason;
  }
  lastReason = v ? v.reason : "evaluator returned nothing";
  log("Verify attempt " + n + ": " + (done ? "PASSED" : (credWall ? "CREDENTIAL WALL — " : "not yet — ") + lastReason));
}

if (!done && !credWall) {
  log("Verify loop exhausted after " + CAP + " attempts — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "The compound check `" + VERIFY_CMD + "` never reached exit 0 within " + CAP + " bounded fix/build/render attempts. Last evaluator reason: " + lastReason +
      ". All partial artifacts (specs, build_log.json, screenshots, GUI, prompt_to_spec, voice_test) and the per-check failure report remain under " + SAMPLES + "/ and " + META_B + "/ for diagnosis; Wave A's verify_all.py regression state is reported in the same output."
  };
}

// ---------------------------------------------------------------------------
// Phase 11 — Human checkpoint note + clean terminal ready screen
// ---------------------------------------------------------------------------
phase("Human checkpoint + wrap up");

const checkpointNote = await agent(
  "Write " + META_B + "/HUMAN_CHECKPOINT.md — the designated human-checkpoint note for rung 3-vL Wave B. Content, in plain simple English:\n" +
  "1. STATUS: " + (credWall
    ? "all credential-independent Wave B work is complete on disk, but a credential died mid-build (" + credDetail.slice(0, 400) + "), so the prompt/voice path could not be finished; the verifier currently fails only on the credential-dependent item(s). Re-auth steps: `claude login` for the claude CLI and/or re-export OPENAI_API_KEY (lives in ~/.bashrc), then re-run the workflow /solve-build-rung-3-vl-wave-b-rs8dxo (cached artifacts make the re-run fast)."
    : "the full Wave B stopping criterion is GREEN — `" + VERIFY_CMD + "` exits 0 (all 12 entries validate+build NaN-free, all knife screenshots >10 KB, GUI smoke screenshot >10 KB, voice-path spec artifact validator-passed).") + "\n" +
  "2. THE ONE REMAINING HUMAN CHECK — the LIVE-MIC PUSH-TO-TALK TEST (designated human checkpoint; it was deliberately NEVER simulated): exact steps for Vivek — open a terminal, run `python3 \"" + GUI_PY + "\"`, hold the push-to-talk button, say a phantom description out loud (e.g. 'hemisphere with E=1 background and a Mickey Mouse shaped inclusion at E=10'), release, and confirm the transcript appears and a schema-valid spec with a requested-vs-applied panel shows up. Note it is a YES/NO confirmation, nothing to configure.\n" +
  "3. Pointers: GUI notes + smoke command in " + META_B + "/GUI_NOTES.md; re-verify anytime with `" + VERIFY_CMD + "`.\n" +
  "Also re-run `" + VERIFY_CMD + "; echo EXIT:$?` one final time and include the exit code verbatim in the note. Return a one-paragraph confirmation that the file exists with the final exit code.\n\n" + GUARDRAILS,
  { label: "HUMAN_CHECKPOINT.md", phase: "Human checkpoint + wrap up" }
);
log("Checkpoint note: " + String(checkpointNote).slice(0, 200));

if (credWall) {
  const screenC = credScreen(
    "Prompt-to-spec / voice path (after all credential-independent work)",
    credDetail.slice(0, 500),
    "   - All 10 paper-replica specs authored (approximation:true provenance, p. 3728 cited)\n" +
    "   - Library entries built + knifed as far as the GPU pipeline allows (see build_log.json)\n" +
    "   - geometry_wave_b.py, additive schema/builder extension (Wave A verify_all.py kept green)\n" +
    "   - GTK3 GUI written + headless smoke test attempted (" + GUI_SMOKE_PNG + ")\n" +
    "   - verify_wave_b.py + extended verify_all.py in place (re-runnable)\n" +
    "   - " + META_B + "/HUMAN_CHECKPOINT.md written (cred re-auth + live-mic test)"
  );
  log(screenC);
  return {
    status: "done",
    screen: screenC,
    minimal_human_action: "Re-auth the dead credential (`claude login` and/or re-export OPENAI_API_KEY), then re-run /solve-build-rung-3-vl-wave-b-rs8dxo — it resumes from cached artifacts and finishes the voice/prompt items."
  };
}

const screen = [
  "================================================================",
  " RUNG 3-vL WAVE B — SAMPLE-LIBRARY GUI + PAPER LIBRARY: COMPLETE",
  "================================================================",
  " Verified: " + VERIFY_CMD,
  "           exits 0  (attempt " + n + "/" + CAP + ")",
  "   - 12/12 entries validate + built, NaN-free 60-step settles",
  "   - 36 knife screenshots (axial/sagittal/coronal x 12), each >10 KB",
  "   - headless GUI smoke screenshot >10 KB (" + GUI_SMOKE_PNG + ")",
  "   - voice path: .oga -> transcribe.py -> prompt_to_spec -> validator",
  "     artifact on disk (" + VOICE_DIR + "/voice_spec.json)",
  "   - Wave A regression gate green (#001/#002 untouched behavior)",
  "",
  " New artifacts (project root: " + ROOT + ")",
  "   samples/specs/fig4a..fig5c (x10)    paper replicas, approximation:true + p. 3728 cited",
  "   samples/geometry_wave_b.py          outers (cylinder/hemisphere/hyperboloid) + SDF masks",
  "   samples/prompt_to_spec.py           claude -p -> schema-valid spec (few-shots, retries)",
  "   samples/gui_sample_library.py       GTK3 thin-dispatcher GUI (companion knife window)",
  "   samples/verify_wave_b.py            re-runnable Wave B verifier",
  "   samples/wave_b_manifest.json        12-entry source of truth",
  "   meta/build-rung-3-vl-wave-b-rs8dxo/ figures, approximation table, contracts, probe +",
  "                                       GUI notes, HUMAN_CHECKPOINT.md",
  "",
  " ONE thing left, and it needs YOUR voice (deliberately never faked):",
  "   LIVE-MIC PUSH-TO-TALK TEST — launch the GUI:",
  "       python3 \"" + GUI_PY + "\"",
  "   hold the Talk button, say a phantom description, release.",
  "   Transcript + spec panel appear?  That is the whole test (YES/NO).",
  "   Details: " + META_B + "/HUMAN_CHECKPOINT.md",
  "================================================================"
].join("\n");

log(screen);

return {
  status: "done",
  screen: screen,
  minimal_human_action: "Run `python3 \"" + GUI_PY + "\"`, hold the push-to-talk button, speak one phantom description, release, and confirm the transcript + spec panel appear (YES/NO). Everything else is built and machine-verified.",
  verify_command: VERIFY_CMD,
  attempts_used: n,
  human_checkpoint: META_B + "/HUMAN_CHECKPOINT.md"
};
