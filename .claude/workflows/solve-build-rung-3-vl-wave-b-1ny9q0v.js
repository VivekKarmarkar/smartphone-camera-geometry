export const meta = {
  name: "solve-build-rung-3-vl-wave-b-1ny9q0v",
  description: "Rung 3-vL Wave B.1 of smartphone-camera-geometry: GUI redesign + fidelity fixes per Vivek's live-test punch list (2026-06-10). Evolves the SHIPPED Wave A+B artifacts (gui_sample_library.py, knife.py, builder.py, prompt_to_spec.py, geometry_wave_b.py, sample_schema.json, specs x14) additively: instant Default composite view + [Default|Axial|Sagittal|Coronal] buttons, chatbot-style prompt area with in-entry mic, tag system (B benchmark / C custom) with filter + undeletable benchmarks + confirm-delete customs, uncluttered kPa knife legend, feature-adaptive mesh sizing (>=3 elements across the smallest inclusion), true sphere outer, loud interpretation-warning banner (never silently reinterpret), Mickey few-shot fidelity. Terminal state: verify_all.py && verify_wave_b.py (byte-identical to shipped) && NEW verify_wave_b1.py exit 0 plus HUMAN_CHECKPOINT.md handing the GUI walkthrough to Vivek (done), or a credential ready-screen (done), or clean no_solution.",
  phases: [
    { title: "Feasibility gate", detail: "Verify pinned venv (torch 2.11.0+cu128, genesis 1.1.1, pyvista 0.48.4), GPU, all shipped Wave A+B files, BOTH shipped verifiers green as the baseline, sha256-snapshot the two shipped verifiers (byte-identical requirement), GTK3 on system python3, DISPLAY, arecord, claude CLI auth, OPENAI_API_KEY. Auto-quit no_solution if the environment is broken; credential ready-screen if ONLY a credential died." },
    { title: "Probes", detail: "P1 sphere-on-plane settle (icosphere R~1cm, Contract-G picker with sphere tau prior, N_pinned>=8, 60-step NaN-free, no roll); P2 high-tet cost curve (~30k/60k/1e5/2e5 tets, wall time + GPU memory on the 8GB RTX 2000 Ada -> data-driven cap); P3 Gtk.Entry icon-press/icon-release granularity (Gtk.Overlay fallback ready) + PyVista 0.48.4 scalar_bar_args placement kwargs. /niche-library-research ONLY if a probe contradicts expectations." },
    { title: "Formal contract", detail: "/formal-decompose -> WAVE_B1_CONTRACT.md BEFORE engine code: feature_min_radius per shape, adaptive V_max formula, the explicit >=3-across vs tet-cap PRECEDENCE rule (cap frozen from P2 data) with the loud-warning degraded mode, sphere-on-plane pinned-patch BC contract, kPa display-only conversion preserving A-C2, tag/category semantics + trash-staged delete." },
    { title: "Schema + tag migration", detail: "sample_schema.json additive: optional tag/category, sphere outer enum + dims branch. Migrate all 14 specs (12 manifest ids -> tag B category B; 2 live-test saves -> category C, default custom tag = entry name, flagged for confirmation). Shipped verifiers re-run green after every edit." },
    { title: "Thin modules", detail: "NEW samples/library_meta.py (no gi: tag/category read, benchmark roster from manifest, is_deletable, delete_entry with hard category-B guard at the lowest level + samples/trash/ staging). geometry_wave_b.py gains sphere_outer, feature_min_radius, adaptive_maxvolume + numpy self-tests. builder.py gains the additive adaptive-sizing hook, co-scaled factory surface resolution, sphere dispatch." },
    { title: "Builds + rebuild cascade", detail: "Author + build the sphere entry (category C, custom tag); compute feature_min_radius for all 14 specs vs achieved mean tet edge from each npz; rebuild every violator (Mickey with 1.5mm ears is certain) sequentially on the single GPU with verifier + sanity-band check after each; build_log.json gains the paper-fidelity note (paper used 1,130-3,130 tets, mean edge <=10% bbox diagonal, printed p. 3727 + Table I — we already exceed paper fidelity; this rung fixes small-feature resolution and visual quality)." },
    { title: "Knife kPa + legend", detail: "knife.py: display-scaled emap/1e3 with E (kPa) titles at both scalar_bar sites (lines ~126/153), placement constants moving the bar clear of the mesh per probe/contract; npz emap and cell_data E stay in Pa (A-C2). Regenerate ALL preset PNGs so every screenshot matches the shipped renderer." },
    { title: "Prompt fidelity few-shots", detail: "prompt_to_spec.py: canonical Mickey few-shot (ears tangent-or-separated, ear/head ratio per the canonical silhouette), sphere-outer example, mandatory interpretation-note discipline (NEVER silently reinterpret). Scripted N-prompt acceptance run asserting geometric predicates. Credential checkpoint if the claude CLI died." },
    { title: "GUI evolution + Default-view smoke", detail: "Evolve gui_sample_library.py (GTK3, system python3, thin dispatcher; policy via library_meta): instant Default composite view on selection, [Default|Axial|Sagittal|Coronal], NO Build for library items, Interactive Knife + confirm-delete for customs, tag column + All/Benchmark/Custom filter, in-entry mic emoji (press-hold-release arecord), Generate Spec, much shorter validator panel, Build below it gated to fresh specs, loud Gtk.InfoBar interpretation banner, save prompts for custom tag. Headless capture -> samples/screenshots/gui_smoke_default.png (>10KB); old gui_smoke.png contract never flickers." },
    { title: "Verifier", detail: "Write NEW samples/verify_wave_b1.py (composes Report from verify_all; pure-disk asserts) for criterion items (a)-(f); the two shipped verifiers stay byte-identical." },
    { title: "Verify loop", detail: "Bounded fix/build/render loop until sha-check && verify_all && verify_wave_b && verify_wave_b1 exit 0, with honest credential-wall detection (never fake artifacts)." },
    { title: "Human checkpoint + wrap up", detail: "Write HUMAN_CHECKPOINT.md (GUI walkthrough pending Vivek at the keyboard: instant default view, chatbot prompt box + mic, tags/filter/delete-with-confirm, kPa legend, real sphere + proper 3-blob Mickey, confirm the 2 migrated custom tags), print the clean ready screen, return done." }
  ]
};

// ---------------------------------------------------------------------------
// Constants (absolute paths everywhere — agents start with arbitrary cwd)
// ---------------------------------------------------------------------------
const ROOT = "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry";
const VENV_PY = ROOT + "/.venv/bin/python";
const SAMPLES = ROOT + "/samples";
const META = ROOT + "/meta/build-rung-3-vl-wave-b-1ny9q0v";
const META_B = ROOT + "/meta/build-rung-3-vl-wave-b-rs8dxo";
const META_A = ROOT + "/meta/build-rung-3-vl-wave-a-lm7i03";
const GUI_PY = SAMPLES + "/gui_sample_library.py";
const KNIFE = SAMPLES + "/knife.py";
const BUILDER = SAMPLES + "/builder.py";
const P2S = SAMPLES + "/prompt_to_spec.py";
const GEOM = SAMPLES + "/geometry_wave_b.py";
const SCHEMA_JSON = SAMPLES + "/sample_schema.json";
const MANIFEST = SAMPLES + "/wave_b_manifest.json";
const LIB_META = SAMPLES + "/library_meta.py";
const VERIFY_B1 = SAMPLES + "/verify_wave_b1.py";
const TRASH = SAMPLES + "/trash";
const SMOKE_DEFAULT = SAMPLES + "/screenshots/gui_smoke_default.png";
const SMOKE_OLD = SAMPLES + "/screenshots/gui_smoke.png";
const SHAS = META + "/SHIPPED_VERIFIER_SHAS.txt";
const CONTRACT_MD = META + "/WAVE_B1_CONTRACT.md";
const PROBE_MD = META + "/PROBE_NOTES_B1.md";
const GUI_MD = META + "/GUI_NOTES_B1.md";
const CHECKPOINT_MD = META + "/HUMAN_CHECKPOINT.md";
const ACCEPT_DIR = META + "/acceptance";
const TRANSCRIBE = "/home/vivekkarmarkar/Python Files/garmin-to-code/transcribe.py";

// The two live-test saves whose tag migration is confirmed at the human checkpoint.
const LIVE_TEST_SPECS = "hemisphere_deep_sphere, hemisphere_mickey_mouse_inclusion";

const SHA_CHECK = 'cd "' + ROOT + '" && sha256sum --check --quiet "' + SHAS + '"';
const VERIFY_CMD = 'cd "' + ROOT + '" && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_wave_b1.py';
const FULL_CHECK = SHA_CHECK + " && " + VERIFY_CMD;
const SHIPPED_CHECK = 'cd "' + ROOT + '" && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py';

const CRITERION =
  "Running `" + FULL_CHECK + "; echo EXIT_CODE:$?` prints EXIT_CODE:0 — i.e. (i) samples/verify_all.py and samples/verify_wave_b.py are BYTE-IDENTICAL to their shipped Wave A/B versions (sha256sum --check against the gate-recorded " + SHAS + " passes) and both still exit 0, and (ii) the NEW " + VERIFY_B1 + " exits 0, asserting purely from artifacts on disk:\n" +
  "(a) TAGS — every spec in " + SAMPLES + "/specs/*.json carries tag + category; all 12 ids in " + MANIFEST + " have tag 'B' and category 'B'; every non-manifest spec (the 2 live-test saves " + LIVE_TEST_SPECS + ", plus the new sphere entry) has category 'C' and a non-empty custom tag;\n" +
  "(b) UNDELETABLE GUARD — library_meta.delete_entry() refuses (raises) for EVERY benchmark id and all 12 benchmark spec/cache/screenshot sets still exist afterwards; a custom-id delete round-trip stages to " + TRASH + "/ (NO unlink) and restores cleanly;\n" +
  "(c) SPHERE OUTER — a sphere-outer spec exists, validates (jsonschema + ceiling_validator), " + SAMPLES + "/build_log.json records a NaN-free >=60-step settle with N_pinned >= 8, and the npz bbox/volume matches (4/3)*pi*R^3 within the Contract-F tolerance;\n" +
  "(d) ADAPTIVE SIZING — for every built entry, mean tet edge <= feature_min_radius/3 (>=3 elements across the smallest feature) OR build_log.json carries that entry's explicit loud cap-bound warning per the WAVE_B1_CONTRACT precedence rule — including the rebuilt Mickey whose smallest feature is the 1.5 mm ear;\n" +
  "(e) kPa — both knife.py scalar-bar titles read 'E (kPa)' in source, scalar-bar placement constants are off-mesh per the contract, stored npz emap values remain in the Pa band for known entries, and ALL regenerated preset PNGs exist and are >10 KB;\n" +
  "(f) DEFAULT-VIEW SMOKE — " + SMOKE_DEFAULT + " exists and is >10 KB (the old " + SMOKE_OLD + " >10 KB contract stays untouched as its own check).\n" +
  "The rung's full terminal state additionally requires " + CHECKPOINT_MD + " to exist stating the GUI walkthrough is pending Vivek at the keyboard (written by this workflow in its final phase).";

const GUARDRAILS =
  "HARD GUARDRAILS (Cardinal Rule: never touch anything that works; this punch list EXPLICITLY mandates evolving a fixed file set — nothing else):\n" +
  "- READ-ONLY zones — never create/modify/delete anything in: " + ROOT + "/hetero_tests/, " + ROOT + "/research/, " + ROOT + "/papers/, any *_reconstruction/ directory, " + ROOT + "/RUNGS.md, the prior audit trails " + META_A + "/ and " + META_B + "/ (read them freely), and " + META + "/THOUGHTS.md + " + META + "/PLAN.md.\n" +
  "- NEVER edit " + SAMPLES + "/verify_all.py, " + SAMPLES + "/verify_wave_b.py, or " + SAMPLES + "/ceiling_validator.py — the two shipped verifiers must stay BYTE-IDENTICAL (sha256-checked against " + SHAS + "). After EVERY stage run `" + SHIPPED_CHECK + "; echo EXIT:$?` — it MUST print EXIT:0; if an edit regresses it, revert that edit immediately.\n" +
  "- EVOLVE ONLY (the punch-list mandate): " + GUI_PY + ", " + KNIFE + ", " + BUILDER + ", " + P2S + ", " + GEOM + ", " + SCHEMA_JSON + ", " + SAMPLES + "/specs/*.json (x14 + the new sphere spec), plus regenerated PNGs/npz for rebuilt entries. All changes ADDITIVE/EVOLUTIONARY: existing spec fields, the bit-identical re-validation witnesses verify_wave_b relies on, and all prior screenshots remain valid or are regenerated to match the shipped renderer.\n" +
  "- NEW files only: " + LIB_META + " (NO gi import — importable from the .venv), " + VERIFY_B1 + ", " + TRASH + "/ (runtime staging), one sphere spec, probe/acceptance scripts + notes under " + META + "/. Lean, modular, one job each (Unix philosophy). The GUI stays a THIN DISPATCHER: policy lives in library_meta.py; the GUI never imports the engine; every action is a subprocess of an already-verified CLI.\n" +
  "- NEVER reinstall/upgrade/downgrade torch (pinned 2.11.0+cu128), genesis-world (1.1.1), or pyvista (0.48.4). NO new installs anywhere — venv or system.\n" +
  "- Engine/python work runs with " + VENV_PY + ". The GTK3 GUI runs on SYSTEM python3 (PyGObject) — GTK3 STAYS; evolve the existing file, never rewrite from scratch, never switch toolkits.\n" +
  "- ONE GPU (8 GB RTX 2000 Ada): never run two Genesis builds concurrently. First kernel compile ~22 s — never kill a Genesis run before ~120 s.\n" +
  "- kPa is DISPLAY-ONLY: npz emap and grid.cell_data['E'] stay in Pa (Wave A Contract A-C2 identical-array contract); kPa exists only at render/format time in knife.py and GUI panels.\n" +
  "- The benchmark-undeletable guard lives at the LOWEST level (library_meta.delete_entry raises on category 'B') — the GUI hiding the button is necessary but NOT sufficient. Deletes stage to " + TRASH + "/ — never os.unlink/shutil.rmtree on library artifacts.\n" +
  "- NEVER silently reinterpret geometry: unsupported requests surface a LOUD interpretation warning (GUI banner + spec notes). NEVER fabricate verification artifacts (specs, PNGs, log entries, transcripts) to satisfy a verifier. If a credential (claude CLI auth / OPENAI_API_KEY) has died, report it honestly and stop that path. The final GUI walkthrough is a designated HUMAN CHECKPOINT — never simulate it, never claim it ran.";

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
    " RUNG 3-vL WAVE B.1 — PAUSED AT A CREDENTIAL CHECKPOINT",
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
    "   2. Re-run this workflow: /solve-build-rung-3-vl-wave-b-1ny9q0v",
    "      (completed artifacts are cached on disk; it will skip ahead)",
    "",
    " Nothing was faked to get past the wall. State + notes:",
    "   " + META + "/  and  " + SAMPLES + "/",
    "================================================================"
  ].join("\n");
}

// ---------------------------------------------------------------------------
// Phase 1 — Feasibility gate (FIRST step; auto-quit cleanly if not viable)
// ---------------------------------------------------------------------------
phase("Feasibility gate");

const gate = await agent(
  "You are the preflight feasibility gate for rung 3-vL Wave B.1 (GUI redesign + fidelity fixes) in " + ROOT + ". Run these checks IN ORDER and report honestly (no fixing beyond what is listed; just probe):\n" +
  "1. GPU: `nvidia-smi` — an NVIDIA GPU must be visible; record free memory.\n" +
  '2. Pinned stack: `"' + VENV_PY + '" -c "import torch; print(torch.__version__, torch.cuda.is_available())"` — must print 2.11.0...cu128 and True. Also `"' + VENV_PY + '" -c "import genesis, pyvista, trimesh, jsonschema, tetgen; import manifold3d; print(pyvista.__version__)"` — all must import (pyvista 0.48.x).\n' +
  "3. Shipped Wave A+B artifacts on disk: test -f for " + GUI_PY + ", " + KNIFE + ", " + BUILDER + ", " + P2S + ", " + GEOM + ", " + SCHEMA_JSON + ", " + MANIFEST + ", " + SAMPLES + "/verify_all.py, " + SAMPLES + "/verify_wave_b.py, " + SAMPLES + "/ceiling_validator.py, " + SAMPLES + "/build_log.json, " + SMOKE_OLD + ". Count specs: `ls " + SAMPLES + "/specs/*.json | wc -l` (expect 14: 12 manifest ids + " + LIVE_TEST_SPECS + "). Count preset PNGs: `ls " + SAMPLES + "/screenshots/*_axial.png " + SAMPLES + "/screenshots/*_sagittal.png " + SAMPLES + "/screenshots/*_coronal.png | wc -l` (expect 42).\n" +
  "4. BASELINE (load-bearing regression anchor): run `" + SHIPPED_CHECK + "; echo EXIT:$?` — must print EXIT:0 BEFORE anything else happens in this build.\n" +
  '5. BYTE-IDENTICAL SNAPSHOT: `cd "' + ROOT + '" && sha256sum samples/verify_all.py samples/verify_wave_b.py > "' + SHAS + '"` then `' + SHA_CHECK + '; echo SHA:$?` — must print SHA:0. These two files may NEVER change for the rest of the build.\n' +
  "6. Plan inputs: " + META + "/PLAN.md and " + META + "/THOUGHTS.md exist; prior contracts " + META_B + "/WAVE_B_CONTRACT.md and " + META_A + "/FORMAL_CONTRACT.md exist (read-only references).\n" +
  '7. GUI stack: system python3 imports GTK3: `python3 -c "import gi; gi.require_version(\'Gtk\',\'3.0\'); from gi.repository import Gtk; print(\'gtk3 ok\')"`. Display: `DISPLAY=:1 xdpyinfo | head -1` — record whether a real X server answers on :1 (NON-fatal; the smoke test can fall back to a fresh Xvfb display, record that note). Record whether `arecord` exists (NON-fatal; the live mic is the human checkpoint anyway).\n' +
  "8. CREDENTIAL probe 1 — claude CLI auth: run `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p \"Reply with exactly: OK\" --model claude-haiku-4-5` with a ~60s timeout — must return output containing OK.\n" +
  "9. CREDENTIAL probe 2 — OPENAI_API_KEY: run `bash -lc 'printenv OPENAI_API_KEY | head -c 7'` (sources the profile) — must be non-empty (do NOT print the full key).\n" +
  "10. Prepare scratch dirs (allowed writes): `mkdir -p \"" + TRASH + "\" \"" + ACCEPT_DIR + "\" \"" + META + "/probes\"`.\n\n" +
  "env_ok=true iff checks 1-3, 6, 7(gtk3), 10 all pass. baseline_green=true iff check 4 printed EXIT:0 AND check 5 printed SHA:0. claude_cli_ok / openai_key_ok per probes 8/9. viable = env_ok AND baseline_green AND claude_cli_ok AND openai_key_ok. Put every failure detail in why.\n\n" + GUARDRAILS,
  {
    label: "preflight",
    phase: "Feasibility gate",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        viable: { type: "boolean" },
        env_ok: { type: "boolean" },
        baseline_green: { type: "boolean" },
        claude_cli_ok: { type: "boolean" },
        openai_key_ok: { type: "boolean" },
        display_note: { type: "string" },
        why: { type: "string" }
      },
      required: ["viable", "env_ok", "baseline_green", "claude_cli_ok", "openai_key_ok", "display_note", "why"]
    }
  }
);

if (!gate || !gate.env_ok || !gate.baseline_green) {
  log("Feasibility gate FAILED (environment / shipped Wave A+B baseline) — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "Preflight gate failed: " + (gate ? gate.why : "gate agent returned nothing") +
      ". Either the pinned GPU/torch/genesis/pyvista stack, the shipped Wave A+B artifact set (engine + GUI + 14 specs + 42 preset PNGs), or the shipped-verifier baseline (verify_all.py && verify_wave_b.py must exit 0 and be sha-snapshotted before any Wave B.1 work) is not in the verified state this rung evolves from. Proceeding would risk corrupting a working, shipped system — violating the Cardinal Rule."
  };
}

if (!gate.claude_cli_ok || !gate.openai_key_ok) {
  // Credential wall at the very start: environment is fine, a credential died.
  const screen0 = credScreen(
    "Feasibility gate (before any build work)",
    (gate.claude_cli_ok ? "" : "`claude -p` CLI auth probe failed. ") +
    (gate.openai_key_ok ? "" : "OPENAI_API_KEY missing from the profile environment. ") + gate.why,
    "   - Environment + shipped Wave A+B baseline verified green (both verifiers exit 0)\n" +
    "   - Shipped-verifier sha256 snapshot recorded (" + SHAS + ")\n" +
    "   - No Wave B.1 artifacts touched yet"
  );
  log(screen0);
  return {
    status: "done",
    screen: screen0,
    minimal_human_action: "Re-auth the dead credential (`claude login` and/or re-export OPENAI_API_KEY), then re-run /solve-build-rung-3-vl-wave-b-1ny9q0v."
  };
}
log("Preflight passed; shipped baseline green and sha-snapshotted. Display note: " + gate.display_note);

// ---------------------------------------------------------------------------
// Phase 2 — Probes (GPU probes serialized in one agent; GTK probe in parallel)
// ---------------------------------------------------------------------------
phase("Probes");

const [gpuProbes, gtkProbe] = await parallel([
  () => agent(
    "Run the two GPU probes + the PyVista placement probe for Wave B.1, STRICTLY SEQUENTIALLY (one GPU). Write standalone scripts under " + META + "/probes/ (NEW files only; never touch shipped files in this phase) and run them with " + VENV_PY + ". Append all findings to " + PROBE_MD + ".\n" +
    "P1 — SPHERE-ON-PLANE SETTLE: standalone Genesis script: trimesh icosphere R~0.01 m, bake the spec frame into the STL vertices (pos=(0,0,0), nobisect=False) exactly as " + BUILDER + " does for Mesh outers; pin a bottom tangent PATCH of vertices using the Contract-G z-min picker with a sphere-specific tau prior (start TAU_CAP=5e-4, widen only if N_pinned < 8 and record the widened value); assert N_pinned >= 8; run a 60-step implicit settle NaN-free; assert no roll/drift (bbox center xy displacement below a small tolerance). Record N_pinned, tau used, n_elements, displacement. This decides whether pinned-tangent-patch is the right reading of 'gravity-settle on plane is fine' (genuine FEM-plane contact was never used in Waves A/B — do NOT introduce it).\n" +
    "P2 — HIGH-TET-COUNT COST CURVE: with the existing Wave A box+sphere geometry, run builds at ~30k / 60k / 1e5 / 2e5 tets (drive via maxvolume). For each: wall time, peak GPU memory (nvidia-smi polling), NaN-free 10-step settle yes/no. Worst-case Mickey arithmetic for reference: 1.5 mm ears in an R~1 cm body need ~3.2e5 tets for 3-elements-across. From the measured curve pick a SANE TET-COUNT CAP for this 8 GB GPU (protecting build times and memory) and state it explicitly with the supporting numbers. First kernel compile ~22 s; never kill before ~120 s; one build at a time.\n" +
    "P3b — PYVISTA SCALAR BAR PLACEMENT: off-screen render of an existing knife npz (read " + KNIFE + " for the load path — do NOT edit it) testing pyvista 0.48.4 scalar_bar_args placement kwargs (position_x/position_y/width/height/vertical) to find values that put the bar fully clear of the mesh in the preset camera framing. Record the working kwarg set.\n" +
    "ESCALATION (conditional): if and ONLY if a probe CONTRADICTS expectations — e.g. Genesis OOMs/behaves nonlinearly in a way that defies the cost-curve read, or pyvista 0.48.4 rejects the documented placement kwargs — use the /niche-library-research skill scoped STRICTLY to that single question (genesis-world 1.1.1 or pyvista 0.48.4). If probes match expectations, do NOT invoke it.\n" +
    "Return a compact digest: P1 N_pinned/tau/NaN verdict, P2 cost table + the chosen cap, P3b working kwargs, any escalation outcome.\n\n" + GUARDRAILS,
    { label: "GPU probes P1+P2 + pyvista placement", phase: "Probes" }
  ),
  () => agent(
    "Run probe P3 — GTK ENTRY MIC-ICON GRANULARITY — for Wave B.1. Write a standalone micro-probe under " + META + "/probes/ (NEW file; never touch " + GUI_PY + " in this phase) on SYSTEM python3 with DISPLAY=:1 (gate note: " + gate.display_note + "; fall back to a fresh Xvfb display if :1 is unusable and record that): a Gtk.Entry with a secondary icon (mic emoji), connect 'icon-press' AND 'icon-release', synthesize/log events to determine whether THIS GTK3 build+theme delivers BOTH press and release with usable granularity for press-hold-release recording semantics. If release is unreliable, prototype the fallback: a Gtk.Overlay placing a small mic Gtk.Button INSIDE the entry's right edge, using the existing pressed/released signal path verbatim (the shipped GUI already uses pressed/released for push-to-talk). Decide the WINNER (entry-icon vs overlay-button) and append the verdict + minimal working snippet to " + PROBE_MD + ".\n" +
    "ESCALATION (conditional): if and ONLY if the probe behavior contradicts both expected paths, use the /niche-library-research skill scoped STRICTLY to GTK3/PyGObject entry-icon event semantics. Otherwise do NOT invoke it.\n" +
    "Return a compact digest: winner, event granularity observed, fallback status.\n\n" + GUARDRAILS,
    { label: "GTK mic-icon probe P3", phase: "Probes" }
  )
]);

const probeDigest =
  "--- GPU PROBES (P1 sphere settle, P2 cost curve + cap, P3b pyvista placement) ---\n" + (gpuProbes || ("(gpu probe agent failed; read " + PROBE_MD + " if present before relying on the cap)")) +
  "\n--- GTK PROBE (P3 mic widget) ---\n" + (gtkProbe || ("(gtk probe agent failed; read " + PROBE_MD + " if present; default to the Gtk.Overlay fallback)"));
log("Probes complete.");

// ---------------------------------------------------------------------------
// Phase 3 — Formal contract (formal-decompose BEFORE any engine code)
// ---------------------------------------------------------------------------
phase("Formal contract");

const contract = await agent(
  "Use the /formal-decompose skill on the Wave B.1 constraint set BEFORE any engine code is written — this is exactly the skill's trigger (competing constraints, spatial/geometric computation). Read first: " + META + "/THOUGHTS.md sections 3-5, " + META + "/PLAN.md, " + PROBE_MD + " (probe results below), " + META_B + "/WAVE_B_CONTRACT.md and " + META_A + "/FORMAL_CONTRACT.md (read-only; B.1 extends their contract letters), " + BUILDER + ", " + GEOM + ", " + SCHEMA_JSON + ", " + MANIFEST + ".\n" +
  "Write " + CONTRACT_MD + " formally specifying (inputs, outputs, bounds, invariants):\n" +
  "(a) feature_min_radius(region) per shape — smallest blob radius / cone tip scale / torus minor radius / thinnest cake tier / sphere radius — with the exact formula per schema shape, and the per-SPEC minimum over all regions;\n" +
  "(b) the ADAPTIVE-SIZING formula: target edge <= r_feat/3 -> V_max ~ fill*(r_feat/3)^3/(6*sqrt(2)), plus factory surface-resolution co-scaling so STL facets do not bottleneck the tet sizing;\n" +
  "(c) the PRECEDENCE RULE for the punch list's internal conflict — the >=3-elements-across target vs the sane tet-count cap, with the CAP VALUE FROZEN from the P2 measured data — including the loud-warning degraded mode (exact build_log.json warning schema) and the explicit decision of which side " + VERIFY_B1 + " asserts: mean tet edge <= feature_min_radius/3 OR explicit cap-bound loud warning present (the decision must be documented here, not discovered later);\n" +
  "(d) the SPHERE-ON-PLANE BC contract: pinned tangent patch via the Contract-G picker, sphere-specific tau prior (value from P1), N_pinned >= 8 floor, the (4/3)*pi*R^3 Contract-F volume rule + tolerance, no-roll displacement bound;\n" +
  "(e) the kPa DISPLAY-ONLY conversion rule preserving Wave A Contract A-C2: npz emap and grid.cell_data['E'] stay in Pa; kPa exists only at render/format time (knife.py display array = emap/1e3, GUI panel formatting); plus the scalar-bar OFF-MESH placement constants from P3b;\n" +
  "(f) TAG/CATEGORY semantics: tag+category are SCHEMA-OPTIONAL properties (presence enforced by verify_wave_b1 + GUI, keeping verify_wave_b's bit-identical re-validation witnesses calm); benchmark roster = the 12 manifest ids, tag 'B' category 'B'; customs = category 'C' with non-empty user tag; delete is trash-staged (move to " + TRASH + "/, restorable, never unlink) with the hard category-'B' refusal at the lowest level of library_meta.delete_entry().\n" +
  "Return a compact digest of the six clauses including the frozen cap value and the verify-side precedence decision.\n\nProbe results:\n" + probeDigest + "\n\n" + GUARDRAILS,
  { label: "formal-decompose -> WAVE_B1_CONTRACT", phase: "Formal contract" }
);

const contractDigest = contract || ("(formal-decompose agent failed; read " + CONTRACT_MD + " if present, else re-run /formal-decompose before coding)");
log("Contract written.");

const CONTEXT =
  "\n\nContext digests:\n--- WAVE_B1_CONTRACT ---\n" + contractDigest +
  "\n--- PROBES ---\n" + String(probeDigest).slice(0, 1500) +
  "\n\nAlso read the full files " + CONTRACT_MD + " and " + PROBE_MD + " before writing code or specs.\n\n" + GUARDRAILS;

// ---------------------------------------------------------------------------
// Phase 4 — Schema + tag migration (additive; shipped verifiers stay green)
// ---------------------------------------------------------------------------
phase("Schema + tag migration");

const migration = await agent(
  "Evolve the schema and migrate the spec library tags for Wave B.1 (additive only).\n" +
  "1. " + SCHEMA_JSON + " — additive: OPTIONAL 'tag' (non-empty string) and 'category' (enum B|C) properties per WAVE_B1_CONTRACT clause (f); 'sphere' added to the outer-geometry enum with its dims allOf branch (radius). Existing specs must validate EXACTLY as before — prove it by re-validating ALL 14 existing specs with jsonschema via " + VENV_PY + " after the edit.\n" +
  "2. TAG MIGRATION of all 14 specs in " + SAMPLES + "/specs/: the 12 ids in " + MANIFEST + " get tag 'B', category 'B'; the 2 live-test saves (" + LIVE_TEST_SPECS + ") get category 'C' with default custom tag = the entry name (this default is FLAGGED for confirmation at the human checkpoint — note it in " + META + "/MIGRATION_NOTES.md). Make the additions purely additive to each JSON (no reordering/reformatting beyond the added keys) so the bit-identical re-validation witnesses in verify_wave_b stay valid.\n" +
  "3. REGRESSION GATE: after the schema edit AND after the migration run `" + SHIPPED_CHECK + "; echo EXIT:$?` — must stay EXIT:0 both times. If it regresses, revert immediately and take a more conservative additive path (e.g. deepcopy pass-through in any validation code path that the witnesses flow through).\n" +
  "Return: files touched, the two EXIT codes, and any witness-compatibility note." + CONTEXT,
  { label: "schema + tag migration", phase: "Schema + tag migration" }
);
log("Migration: " + String(migration).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 5 — Thin modules (library_meta + geometry + builder hooks)
// ---------------------------------------------------------------------------
phase("Thin modules");

const modules = await agent(
  "Build the Wave B.1 thin modules per " + CONTRACT_MD + " (read it in full first).\n" +
  "1. NEW " + LIB_META + " — lean, NO gi import, importable from the .venv AND from system python3: tag/category readers for " + SAMPLES + "/specs/*.json; benchmark roster derived from " + MANIFEST + "; is_deletable(entry_id); delete_entry(entry_id) with the HARD category-'B' refusal (raise) at the lowest level + trash-staged move of spec/cache/screenshot artifacts to " + TRASH + "/<entry_id>/ (no unlink) + restore_entry(entry_id) undo; a filter helper (all/benchmark/custom). Unit-test with plain asserts via " + VENV_PY + ": every benchmark id refuses; a TEMPORARY throwaway custom entry (create under a scratch name, never touching the real customs) round-trips delete->restore; clean up the scratch entry afterwards.\n" +
  "2. EVOLVE " + GEOM + " (additive): sphere_outer(radius) trimesh icosphere factory baking the spec frame into vertices per contract clause (d) with co-scalable surface subdivision; feature_min_radius(spec) per clause (a); adaptive_maxvolume(spec) per clauses (b)+(c) returning (V_max, capped: bool, warning: str|None). Add plain-numpy self-tests (no Genesis) covering each shape's feature_min_radius and the cap-precedence branch.\n" +
  "3. EVOLVE " + BUILDER + " (additive): adaptive-sizing hook beside the existing F-C4 preflight (existing fixed-maxvolume behavior preserved for specs the formula maps to the same value; the hook computes adaptive_maxvolume per spec and records target edge, achieved mean edge, capped flag + the loud warning into build_log.json per clause (c)); sphere outer dispatch (factory -> STL -> gs.morphs.Mesh pos=(0,0,0) nobisect=False, pinned tangent patch per clause (d), N_pinned >= 8 assert, (4/3)*pi*R^3 volume guard per Contract-F); co-scaled factory surface resolution.\n" +
  "4. REGRESSION GATE after EVERY file edit: `" + SHIPPED_CHECK + "; echo EXIT:$?` must stay EXIT:0; revert any regressing edit immediately. No GPU builds in this phase beyond what the existing verifiers already exercise.\n" +
  "Return: files touched, self-test results, EXIT codes observed." + CONTEXT,
  { label: "library_meta + geometry + builder hooks", phase: "Thin modules" }
);
log("Modules: " + String(modules).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 6 — Builds + rebuild cascade (sequential GPU; verifiers after each)
// ---------------------------------------------------------------------------
phase("Builds + rebuild cascade");

const builds = await agent(
  "Run the Wave B.1 build wave — STRICTLY SEQUENTIALLY on the single GPU (never two Genesis builds at once; ~22 s first kernel compile; never kill before ~120 s).\n" +
  "1. SPHERE ENTRY: author ONE new sphere-outer spec in " + SAMPLES + "/specs/ (cm-scale radius, category 'C', a sensible non-empty custom tag like 'sphere-demo', interpretation notes if anything was approximated); validate via jsonschema + " + SAMPLES + "/ceiling_validator.py; build via `" + VENV_PY + " " + BUILDER + " <spec>` — NaN-free >=60-step settle, N_pinned >= 8, volume guard green; then render its three knife preset PNGs via `" + VENV_PY + " " + KNIFE + " <entry>`.\n" +
  "2. AFFECTED-ENTRY AUDIT: for ALL 14 pre-existing specs compute feature_min_radius (import " + GEOM + ") and the achieved mean tet edge from each entry's npz cache; list every entry violating mean_edge <= feature_min_radius/3 (hemisphere_mickey_mouse_inclusion with its 1.5 mm ears is CERTAIN; check fig4g and the fig5* entries carefully). Write the audit table to " + META + "/REBUILD_AUDIT.md.\n" +
  "3. REBUILD CASCADE: rebuild each violator with the adaptive sizing (cap + loud warning per WAVE_B1_CONTRACT clause (c) if the >=3-across target exceeds the frozen cap), one at a time; after EACH rebuild run `" + SHIPPED_CHECK + "; echo EXIT:$?` (must stay EXIT:0 — the F-I3 sanity bands and witnesses must hold) and re-render that entry's three knife preset PNGs.\n" +
  "4. BUILD LOG NOTE: ensure " + SAMPLES + "/build_log.json carries (additively) the paper-fidelity note: the Tactile Elastography paper itself used 1,130-3,130 tetrahedra with average edge <=10% of the bbox diagonal (printed p. 3727 + Table I) — we already exceed paper fidelity; this rung's adaptive sizing fixes small-feature resolution and visual quality. Plus per-entry: target edge, achieved mean edge, capped flag, loud warning where applicable.\n" +
  "5. Visual sanity: read one rebuilt Mickey PNG — the ears must now read as DISTINCT blobs, not a merged mass (subjective polish is the human checkpoint's job; gross merging is yours to fix via the sizing, never by faking).\n" +
  "Return: sphere entry id + N_pinned + volume check, the audit table digest, rebuilt entry list with tet counts/mean edges/capped flags, and all EXIT codes." + CONTEXT,
  { label: "sphere build + rebuild cascade", phase: "Builds + rebuild cascade" }
);
log("Builds: " + String(builds).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 7 — Knife kPa + legend placement (then regenerate ALL preset PNGs)
// ---------------------------------------------------------------------------
phase("Knife kPa + legend");

const knife = await agent(
  "Evolve " + KNIFE + " for the kPa + legend punch-list items, per WAVE_B1_CONTRACT clause (e) and the P3b probe kwargs in " + PROBE_MD + ".\n" +
  "1. Both scalar_bar sites (currently scalar_bar_args={\"title\": \"E (Pa)\"} at lines ~126 and ~153): switch the DISPLAYED array to a display-scaled copy (emap/1e3) titled 'E (kPa)' — the npz emap and grid.cell_data['E'] MUST stay in Pa (A-C2 identical-array contract; verify by re-reading one npz after a render). Use a separate display array/scalars name so the stored data is untouched.\n" +
  "2. Scalar-bar placement: apply the probe-validated placement kwargs so the bar sits fully CLEAR of the mesh in all three preset framings and the interactive view.\n" +
  "3. Regenerate ALL preset PNGs (every entry x axial/sagittal/coronal, including the sphere entry) via `" + VENV_PY + " " + KNIFE + " <entry>` sequentially, so every screenshot on disk matches the shipped renderer. Each PNG must be >10 KB.\n" +
  "4. REGRESSION GATE: `" + SHIPPED_CHECK + "; echo EXIT:$?` must stay EXIT:0 after the edits and the regeneration (verify_wave_b's PNG checks must pass on the regenerated set).\n" +
  "Return: the exact two title lines as now in source, placement kwargs applied, PNG count + min size, npz Pa-band confirmation, EXIT code." + CONTEXT,
  { label: "knife kPa + legend + PNG regen", phase: "Knife kPa + legend" }
);
log("Knife: " + String(knife).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 8 — Prompt fidelity few-shots + acceptance run (credential-sensitive)
// ---------------------------------------------------------------------------
phase("Prompt fidelity few-shots");

const accept = await agent(
  "Evolve " + P2S + " for the fidelity punch-list items and run the scripted acceptance pass.\n" +
  "1. FEW-SHOTS (evolve, additive): (i) a canonical MICKEY-MOUSE example with properly DISTINCT ears — ears tangent-or-separated from the head (center distance >= r_head + r_ear within the contract tolerance band), ear/head radius ratio per the canonical silhouette band frozen in " + CONTRACT_MD + "; (ii) a SPHERE-OUTER example (the schema now supports it — Vivek asked for a sphere and got a silent hemisphere reinterpretation; that must never happen again); (iii) MANDATORY interpretation-note discipline: the prompt instructs that ANY reinterpretation/substitution/approximation MUST be disclosed in the spec's notes field — never silent. Keep the existing env-scrubbed `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p ... --model claude-haiku-4-5` shell-out, schema validation, bounded retries, and the machine-readable validator/clamp surface (the GUI consumes it).\n" +
  "2. ACCEPTANCE RUN: write a NEW script under " + ACCEPT_DIR + "/ that fires N>=6 scripted prompts (>=3 Mickey variants, >=2 sphere-outer requests, >=1 generic) through " + P2S + " and asserts GEOMETRIC PREDICATES on each returned spec (read the bands from " + CONTRACT_MD + "): Mickey -> exactly 3 spherical regions, ears tangent-or-separated, ratio in band; sphere requests -> outer_geometry == sphere (NOT hemisphere); any reinterpretation -> non-empty notes. LLM output is probabilistic: require a pass rate >= 5/6 with up to 2 bounded re-rolls per failed prompt; the deterministic GUI banner is the safety net for residual misses. Save all transcripts + specs + the pass/fail table under " + ACCEPT_DIR + "/.\n" +
  "3. REGRESSION GATE: `" + SHIPPED_CHECK + "; echo EXIT:$?` must stay EXIT:0 (the shipped verify_wave_b voice/prompt artifacts must remain valid).\n" +
  "HONESTY: if the claude CLI returns an AUTH error, set claude_cli_ok=false and STOP the acceptance run — do NOT fake transcripts or specs; distinguish credential death from code bugs (retry transient errors once).\n" +
  "Return flags + a digest of the pass/fail table." + CONTEXT,
  {
    label: "few-shots + acceptance run",
    phase: "Prompt fidelity few-shots",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        claude_cli_ok: { type: "boolean" },
        acceptance_ok: { type: "boolean" },
        notes: { type: "string" }
      },
      required: ["claude_cli_ok", "acceptance_ok", "notes"]
    }
  }
);

let credWall = false;
let credDetail = "";
if (accept && !accept.claude_cli_ok) {
  credWall = true;
  credDetail = "claude CLI auth died during the few-shot acceptance run. " + accept.notes;
  log("CREDENTIAL WALL detected mid-build — continuing with all credential-independent work (GUI, verifier, verify loop are pure-disk), then stopping at a clean checkpoint (never powering through, never faking).");
} else {
  log("Acceptance: " + (accept ? (accept.acceptance_ok ? "PASS — " : "soft-fail (GUI banner is the safety net) — ") + accept.notes.slice(0, 250) : "agent returned nothing — few-shot quality falls to the GUI banner safety net"));
}

// ---------------------------------------------------------------------------
// Phase 9 — GUI evolution + headless Default-view smoke
// ---------------------------------------------------------------------------
phase("GUI evolution + Default-view smoke");

const gui = await agent(
  "EVOLVE " + GUI_PY + " (GTK3, system python3 — same file, same toolkit, thin dispatcher; ALL policy via " + LIB_META + " which works on system python3 too; the GUI never imports the engine) per the live-test punch list. Read the current file in full first, plus " + PROBE_MD + " (P3 mic-widget winner) and " + CONTRACT_MD + ".\n" +
  "1. LIBRARY UX: replace the dropdown with a TreeView/ListBox showing entry name + TAG column; on selection-changed INSTANTLY auto-load the new DEFAULT view — a composite pane housing all three cross-sections side by side (3 GtkImages fed from the PREBUILT preset PNGs: <entry>_axial/_sagittal/_coronal.png — pure file loading, no subprocess, hence instant); view buttons become [Default | Axial | Sagittal | Coronal]; library items are prebuilt so REMOVE the Build button for them — only Interactive Knife (subprocess `" + VENV_PY + " " + KNIFE + " <entry> --interactive`) and Delete where allowed.\n" +
  "2. TAGS + FILTER + DELETE: a filter control (All / Benchmark / Custom) over the list via library_meta's filter helper; benchmark entries show NO delete button (and library_meta's hard guard backs it in code); custom entries get a Delete button with a Gtk.MessageDialog are-you-sure confirmation that calls library_meta.delete_entry (trash-staged). Save-to-library PROMPTS for a custom tag (non-empty required; category 'C' forced).\n" +
  "3. PROMPT AREA, chatbot-style: the push-to-talk becomes a mic-emoji button INSIDE/attached to the text entry per the P3 winner (entry secondary icon, or the Gtk.Overlay fallback) — press-hold-release semantics KEPT via the existing arecord -> `python3 \"" + TRANSCRIBE + "\" <wav>` path verbatim; below the entry: Generate Spec (subprocess " + P2S + "); the validator-surface text panel MUCH SHORTER in height (a few lines + scroll); below the validator panel: the Build button — gated to FRESHLY GENERATED specs only, never library items (subprocess `" + VENV_PY + " " + BUILDER + " <spec>` async via GLib, window never freezes). E values shown in GUI panels formatted in kPa (display-only).\n" +
  "4. LOUD INTERPRETATION BANNER: a prominent colored Gtk.InfoBar ABOVE the validator panel that displays the spec's interpretation notes AND any reinterpretation warning from the prompt_to_spec surface — exactly what was changed and why; hidden when there is nothing to disclose. NEVER silently reinterpret.\n" +
  "5. HEADLESS DEFAULT-VIEW SMOKE: extend the smoke path with a NEW flag (e.g. --smoke-default) that programmatically selects a prebuilt entry, shows the Default composite view, and captures the window to " + SMOKE_DEFAULT + " (>10 KB) on DISPLAY=:1 (gate note: " + gate.display_note + "; Xvfb fallback allowed, record it). The OLD --smoke-test path and " + SMOKE_OLD + " contract must keep working unchanged — verify_wave_b checks it. Run BOTH smoke captures and report sizes.\n" +
  "6. Record the evolved-UI map, the mic-widget decision, the smoke commands, and the normal launch command (`python3 \"" + GUI_PY + "\"`) in " + GUI_MD + ". REGRESSION GATE: `" + SHIPPED_CHECK + "; echo EXIT:$?` must stay EXIT:0.\n" +
  "Return: punch-list coverage map (items 1-4 + banner), both smoke PNG sizes, EXIT code." + CONTEXT,
  { label: "GUI evolution + smoke", phase: "GUI evolution + Default-view smoke" }
);
log("GUI: " + String(gui).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 10 — Verifier (NEW verify_wave_b1.py; shipped verifiers untouched)
// ---------------------------------------------------------------------------
phase("Verifier");

const verifier = await agent(
  "Write the Wave B.1 stopping-criterion verifier: NEW " + VERIFY_B1 + " — re-runnable, composes Report from verify_all (the established extension pattern; import it read-only, NEVER edit it), prints a per-check report, exits 0 only if ALL pass / 1 otherwise, resolving paths relative to the project root so `" + VERIFY_CMD + "` works. PURE DISK + importable-module asserts — no GPU, no network, no fresh renders (the kPa checks are static source asserts + npz band reads + PNG sizes by deliberate design). It must assert EXACTLY items (a)-(f):\n" + CRITERION + "\n" +
  "Implementation notes: read " + MANIFEST + " as the benchmark roster source of truth; import " + LIB_META + " for the (b) guard test — exercise delete_entry against every benchmark id expecting a raise, then a SCRATCH custom entry (created + cleaned by the verifier itself in a temp namespace, never touching real customs) for the trash round-trip; import " + GEOM + " for feature_min_radius in (d); read mean tet edges from the npz caches; for (e) grep " + KNIFE + " source for the two 'E (kPa)' titles + the off-mesh placement constants per " + CONTRACT_MD + " and check npz emap Pa-band for known entries + all preset PNG sizes; for (f) stat " + SMOKE_DEFAULT + " and " + SMOKE_OLD + ".\n" +
  "Then run `" + FULL_CHECK + "; echo EXIT:$?` once and report the per-check pass/fail map honestly (failures expected if earlier phases left gaps).\n" +
  "Return: file written, the per-check map, and the compound exit code." + CONTEXT,
  { label: "verify_wave_b1", phase: "Verifier" }
);
log("Verifier: " + String(verifier).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 11 — Bounded verify loop (THE loop; safe under an outer /goal without
// double-looping — the criterion is self-verifiable via the compound command)
// ---------------------------------------------------------------------------
phase("Verify loop");

const CAP = 6;
let done = false;
let n = 0;
let lastReason = "verify loop not yet run";

while (!done && n < CAP) {
  n++;
  await agent(
    "Attempt " + n + "/" + CAP + ". Do the next step toward this stopping criterion:\n" + CRITERION + "\n\n" +
    "Current state: schema+tags migrated, library_meta/geometry/builder modules in, sphere built + rebuild cascade attempted, knife kPa + all PNGs regenerated, few-shots upgraded (acceptance: " + (accept ? "claude_cli_ok=" + accept.claude_cli_ok + " acceptance_ok=" + accept.acceptance_ok : "agent returned nothing") + "), GUI evolved + both smokes attempted, verify_wave_b1 written. Last evaluator reason: " + lastReason + "\n" +
    "Steps:\n" +
    "1. Run `" + FULL_CHECK + "; echo EXIT:$?` and read the per-check report.\n" +
    "2. For every failing check, fix the ROOT CAUSE honestly:\n" +
    "   - sha mismatch on a shipped verifier -> a forbidden edit happened: restore the file to its shipped content so sha256sum --check against " + SHAS + " passes (NEVER regenerate the sha file to match a changed verifier);\n" +
    "   - (a) tag/category gap -> fix the spec JSONs additively (manifest ids: tag 'B' category 'B'; non-manifest: category 'C' + non-empty tag);\n" +
    "   - (b) guard failure -> fix " + LIB_META + " (the raise must live at the lowest level; trash-staged moves only);\n" +
    "   - (c) sphere failure -> rebuild via `" + VENV_PY + " " + BUILDER + " <sphere spec>` per WAVE_B1_CONTRACT clause (d) (one GPU; never kill before ~120 s; tau prior + N_pinned >= 8; legal knobs only — never fake a log entry);\n" +
    "   - (d) sizing violation -> rebuild that entry with adaptive sizing, or if the >=3-across target exceeds the FROZEN cap ensure the explicit loud cap-bound warning is in build_log.json per the contract precedence rule (the warning is the documented degraded mode, NOT a loophole to skip feasible rebuilds);\n" +
    "   - (e) kPa/PNG failure -> fix " + KNIFE + " display path (npz stays Pa) and re-render the affected preset PNGs via `" + VENV_PY + " " + KNIFE + " <entry>`;\n" +
    "   - (f) smoke failure -> re-run the smoke commands in " + GUI_MD + " (DISPLAY=:1 or recorded Xvfb fallback), fixing the GUI or capture mechanism — the OLD " + SMOKE_OLD + " contract outranks new features if they conflict;\n" +
    "   - shipped-verifier regression (verify_all/verify_wave_b exit nonzero) -> restore shipped behavior FIRST; the regression gate outranks every Wave B.1 feature.\n" +
    "3. Re-run `" + FULL_CHECK + "; echo EXIT:$?` after each fix.\n\n" + GUARDRAILS,
    { label: "execute attempt " + n, phase: "Verify loop" }
  );

  const v = await agent(
    "You are the evaluator. Run exactly: `" + FULL_CHECK + "; echo EXIT_CODE:$?` and paste its full output. met=true iff it printed EXIT_CODE:0. Criterion for reference:\n" + CRITERION + "\n" +
    "cred_wall=true ONLY if met=false AND the remaining failures all trace to a dead credential (claude CLI auth error, or OPENAI_API_KEY invalid/missing) — verify by probing `env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p \"Reply OK\" --model claude-haiku-4-5` and `bash -lc 'printenv OPENAI_API_KEY | head -c 7'` if and only if credential-dependent artifacts are what is missing (note: verify_wave_b1 itself is pure-disk, so cred_wall here should be rare). Otherwise cred_wall=false. If a verifier script is missing or crashes, met=false, cred_wall=false, with the error as reason.",
    { label: "evaluate attempt " + n, phase: "Verify loop", schema: MET_SCHEMA }
  );
  done = !!(v && v.met);
  if (v && !v.met && v.cred_wall) {
    credWall = true;
    credDetail = credDetail + " Detected during the verify loop (attempt " + n + "): " + v.reason;
    lastReason = v.reason;
    log("Verify attempt " + n + ": CREDENTIAL WALL — " + v.reason);
    break;
  }
  lastReason = v ? v.reason : "evaluator returned nothing";
  log("Verify attempt " + n + ": " + (done ? "PASSED" : "not yet — " + lastReason));
}

if (!done && !credWall) {
  log("Verify loop exhausted after " + CAP + " attempts — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "The compound check `" + FULL_CHECK + "` never reached exit 0 within " + CAP + " bounded fix/build/render attempts. Last evaluator reason: " + lastReason +
      ". All partial artifacts (migrated specs, library_meta.py, rebuilt entries, regenerated PNGs, evolved GUI, verify_wave_b1.py, the rebuild audit and contract) remain under " + SAMPLES + "/ and " + META + "/ for diagnosis; the shipped Wave A/B verifier state (byte-identical requirement included) is reported in the same output."
  };
}

// ---------------------------------------------------------------------------
// Phase 12 — Human checkpoint note + clean terminal ready screen
// ---------------------------------------------------------------------------
phase("Human checkpoint + wrap up");

const checkpointNote = await agent(
  "Write " + CHECKPOINT_MD + " — the designated human-checkpoint note for rung 3-vL Wave B.1. Content, in plain simple English:\n" +
  "1. STATUS: " + (credWall
    ? "all credential-independent Wave B.1 work is complete on disk, but a credential died mid-build (" + credDetail.slice(0, 400) + "); the few-shot acceptance run could not finish (the deterministic GUI interpretation banner remains as the safety net). Re-auth steps: `claude login` for the claude CLI and/or re-export OPENAI_API_KEY (lives in ~/.bashrc), then re-run /solve-build-rung-3-vl-wave-b-1ny9q0v (cached artifacts make the re-run fast)."
    : "the full scriptable Wave B.1 stopping criterion is GREEN — `" + FULL_CHECK + "` exits 0 (shipped verifiers byte-identical and green; tags/guard/sphere/adaptive-sizing/kPa/default-view-smoke all asserted from disk by verify_wave_b1.py, verify-loop attempt " + n + "/" + CAP + ").") + "\n" +
  "2. THE GUI WALKTHROUGH IS PENDING VIVEK AT THE KEYBOARD (this file must state exactly that — it is the rung's true finish line; scriptable verification is necessary but not sufficient, and it was deliberately never simulated). Exact steps: open a terminal, run `python3 \"" + GUI_PY + "\"`, then confirm each punch-list item: (i) click a library item -> the Default composite view (axial+sagittal+coronal side by side) appears INSTANTLY, view buttons read [Default | Axial | Sagittal | Coronal], no Build button on library items; (ii) the chatbot-style prompt box has the mic emoji inside the entry — press-hold-release records and transcribes; Generate Spec, the short validator panel, and Build (fresh specs only) sit below it; (iii) tags show in the list, the All/Benchmark/Custom filter works, benchmarks have no delete button, deleting a custom asks are-you-sure; (iv) the knife legend reads E (kPa) and sits clear of the mesh; (v) ask for a sphere with a Mickey-Mouse inclusion -> a REAL sphere outer with three distinct blobs (ears tangent-or-separated), and any reinterpretation appears in the loud colored banner; (vi) confirm or change the 2 migrated custom tags (" + LIVE_TEST_SPECS + " — defaults = entry names, see " + META + "/MIGRATION_NOTES.md). Each item is a YES/NO check, nothing to configure.\n" +
  "3. Pointers: GUI notes + smoke commands in " + GUI_MD + "; contract in " + CONTRACT_MD + "; rebuild audit in " + META + "/REBUILD_AUDIT.md; re-verify anytime with `" + FULL_CHECK + "`.\n" +
  "Also re-run `" + FULL_CHECK + "; echo EXIT:$?` one final time and include the exit code verbatim in the note. Return a one-paragraph confirmation that the file exists with the final exit code.\n\n" + GUARDRAILS,
  { label: "HUMAN_CHECKPOINT.md", phase: "Human checkpoint + wrap up" }
);
log("Checkpoint note: " + String(checkpointNote).slice(0, 200));

if (credWall) {
  const screenC = credScreen(
    "Few-shot acceptance run (after all credential-independent work)",
    credDetail.slice(0, 500),
    "   - Schema + tag migration done (12x benchmark 'B', 2 customs flagged for tag confirmation)\n" +
    "   - library_meta.py guard + trash-staged delete in place and verifier-exercised\n" +
    "   - Sphere outer built; adaptive-sizing rebuild cascade run (see " + META + "/REBUILD_AUDIT.md)\n" +
    "   - knife.py kPa + off-mesh legend; ALL preset PNGs regenerated\n" +
    "   - GUI evolved (Default view, chatbot prompt + mic, tags/filter/delete, loud banner) + smokes\n" +
    "   - verify_wave_b1.py written; shipped verifiers byte-identical (sha-checked)\n" +
    "   - " + CHECKPOINT_MD + " written (cred re-auth + GUI walkthrough pending Vivek)"
  );
  log(screenC);
  return {
    status: "done",
    screen: screenC,
    minimal_human_action: "Re-auth the dead credential (`claude login` and/or re-export OPENAI_API_KEY), then re-run /solve-build-rung-3-vl-wave-b-1ny9q0v — it resumes from cached artifacts and finishes the acceptance run; the GUI walkthrough steps are in " + CHECKPOINT_MD + "."
  };
}

const screen = [
  "================================================================",
  " RUNG 3-vL WAVE B.1 — GUI REDESIGN + FIDELITY FIXES: COMPLETE",
  "================================================================",
  " Verified: " + VERIFY_CMD,
  "           exits 0  (attempt " + n + "/" + CAP + "; shipped verifiers BYTE-IDENTICAL, sha-checked)",
  "   - (a) 15 specs tagged: 12 benchmarks 'B', customs 'C' with custom tags",
  "   - (b) benchmarks UNDELETABLE (hard guard, verifier-exercised);",
  "         custom delete round-trips via samples/trash/ (no unlink)",
  "   - (c) REAL sphere outer: NaN-free settle, N_pinned>=8, (4/3)*pi*R^3 volume",
  "   - (d) adaptive sizing: >=3 elements across the smallest feature",
  "         (or documented cap-bound loud warning) — Mickey's 1.5mm ears resolved",
  "   - (e) knife legend: E (kPa), clear of the mesh; npz stays in Pa;",
  "         ALL preset PNGs regenerated to match the shipped renderer",
  "   - (f) Default-view smoke: " + SMOKE_DEFAULT,
  "",
  " Evolved (punch-list mandate): gui_sample_library.py, knife.py, builder.py,",
  "   prompt_to_spec.py, geometry_wave_b.py, sample_schema.json, specs x15",
  " New: samples/library_meta.py, samples/verify_wave_b1.py, samples/trash/,",
  "   " + META + "/ (contract, probes, audits, notes)",
  "",
  " ONE thing left, and it needs YOU at the keyboard (deliberately never faked):",
  "   GUI WALKTHROUGH — launch the GUI:",
  "       python3 \"" + GUI_PY + "\"",
  "   then click through the punch list: instant Default view, chatbot prompt",
  "   box with in-entry mic, tags + filter + delete-with-confirm, uncluttered",
  "   kPa legend, and ask for a sphere with a Mickey — expect a real sphere",
  "   and three distinct blobs. Also confirm the 2 migrated custom tags.",
  "   Each item is YES/NO. Script: " + CHECKPOINT_MD,
  "================================================================"
].join("\n");

log(screen);

return {
  status: "done",
  screen: screen,
  minimal_human_action: "Run `python3 \"" + GUI_PY + "\"` and walk the punch list (instant Default view on click, chatbot prompt box + mic, tags/filter/delete-with-confirm, uncluttered kPa legend, real sphere + 3-blob Mickey, confirm the 2 migrated tags) — each item a YES/NO; steps in " + CHECKPOINT_MD + ". Everything else is built and machine-verified.",
  verify_command: FULL_CHECK,
  attempts_used: n,
  human_checkpoint: CHECKPOINT_MD
};
