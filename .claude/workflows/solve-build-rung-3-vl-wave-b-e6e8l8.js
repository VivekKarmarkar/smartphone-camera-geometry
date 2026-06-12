export const meta = {
  name: "solve-build-rung-3-vl-wave-b-e6e8l8",
  description: "Rung 3-vL Wave B.2 of smartphone-camera-geometry: the perceptual-loss validation gate that scores the phantom-factory renders against the figures of Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024, plus the Normal<->Impressionist render mode. Deliverables: (1) NEW samples/impressionist.py (translucent volumetric scatter mimicking the paper's 3D point-cloud idiom) + surgical additive toggle hook in gui_sample_library.py; (2) perceptual_loss/manifest.json mapping all 15 extracted figures -> subplots (classified gt|recon|apparatus|plot, page-cited) -> library entries -> matched camera views, with GT-subplots-only as scoring targets (recon panels are the source inverse solver's OUTPUT — excluded, reserved as the future 5a baseline report card); (3) cylinder + sphere outer re-confirmation (tet-volume vs analytic, zero NaNs); (4) atomized comparison gallery in perceptual_loss/ (our impressionist render LEFT | paper crop RIGHT | loss + metric definition header) + scoreboard JSON/markdown, SSIM-based (1-SSIM loss; zero-install metric; LPIPS strictly optional and args-gated per the pip landmine protocol). Terminal state: samples/verify_wave_b2.py (NEW; shipped verifiers byte-identical + still green) exits 0, gallery delivered at the terminal via SendUserFile (Telegram is DISCONNECTED this session), HUMAN_CHECKPOINT.md hands Vivek the gallery review -> B.1 GUI checklist ordering (done), or clean no_solution.",
  phases: [
    { title: "Feasibility gate", detail: "Verify pinned venv (torch 2.11.0+cu128 + CUDA, pyvista 0.48.4, scikit-image 0.25.2, NO lpips/torchvision expected), 15 figure crops, paper PDF + per-page raw text, factory files + 15 specs + cached meshes, three shipped verifiers baseline green, SHA snapshot to SHIPPED_VERIFIER_SHAS_B2.txt, offscreen pyvista render probe. Auto-quit no_solution if the environment is not in the verified state this wave depends on. NO pip runs — probes are read-only." },
    { title: "Manifest", detail: "Single-threaded sweep (cross-figure consistency of the gt|recon|apparatus|plot call is the gravest correctness risk): Read all 15 crops, classify every subplot, record pixel crop boxes (bounded auto-segmentation spike on the fig-4 grid; manual boxes unless precision is 100%), map gt subplots -> library entries -> camera intent, page-cite from the per-page raw text, verify the load-bearing gt-vs-recon classification claims with /find-evidence-in-paper (never deliver an inference in citation voice). Emit perceptual_loss/manifest.json." },
    { title: "Impressionist + outer reconfirm", detail: "In parallel (disjoint outputs, no Genesis): (A) /niche-library-research bounded dispatch on pyvista 0.48 translucent point-scatter API, then NEW samples/impressionist.py (npz cell-centroid cloud, translucent scatter, offscreen) + surgical additive toggle hook in gui_sample_library.py + both-mode screenshots for >=2 benchmark entries; (B) load cached meshes for fig4e_cylinder_hole_inclusion and sphere_demo, tet-volume-vs-analytic + NaN scan, record JSON+md; rebuild (serial, Genesis) only on failure." },
    { title: "Metric freeze", detail: "/formal-decompose the crop->preprocess->SSIM mapping and the atom layout (LEFT render | RIGHT crop | header band) BEFORE scorer code; pilot one matched pair (fig-4 group a) AND one deliberately mismatched pair to calibrate the 1-SSIM noise floor; freeze the documented preprocessing — the frozen definition is the metric text printed in every atom header." },
    { title: "Full scoring run", detail: "For every gt atom: by-eye camera-match iteration (final camera params recorded in the manifest), impressionist render, composed atom into perceptual_loss/, per-sample scoreboard JSON + markdown with the matched-vs-mismatched calibration row and the recorded metric. /swarm optionally fans out the per-entry loops AFTER the rubric is frozen (swarm agents never run pip, never touch shipped files); skip if the serial loop is fast enough per the pilot timing." },
    { title: "Verifier", detail: "Write NEW samples/verify_wave_b2.py asserting (a)-(f) from on-disk artifacts: manifest coverage + classifications + page citations, gt-atom gallery completeness + zero recon-target leakage, scoreboard existence + metric record, outer re-confirmation artifact, shipped-verifier byte-identity vs the SHA snapshot + all three still exit 0, impressionist importability + GUI hook string + both-mode screenshots." },
    { title: "Verify loop", detail: "Bounded fix/render/compose loop until verify_wave_b2.py AND the three shipped verifiers all exit 0. Never fake artifacts; never edit shipped verifiers to make them pass." },
    { title: "Optional LPIPS", detail: "ONLY if args.enable_lpips is true and only after the SSIM scoreboard is archived: torchvision from the cu128 index, mandatory post-checks (torch still 2.11.0+cu128, CUDA still available); any anomaly -> uninstall torchvision/lpips, SSIM stands. A second scoreboard column, never a blocker. Default: skipped entirely." },
    { title: "Delivery + human checkpoint", detail: "SendUserFile the composed-atom gallery + scoreboard + both-mode screenshots at the terminal (Telegram is DISCONNECTED — never attempt it); write HUMAN_CHECKPOINT.md directing Vivek: review gallery + scoreboard, THEN walk the B.1 GUI checklist (B.2 validates B.1 — that ordering is the point); print the clean ready screen; return done." }
  ]
};

// ---------------------------------------------------------------------------
// Constants (absolute paths everywhere — agents start with arbitrary cwd)
// ---------------------------------------------------------------------------
const ROOT = "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry";
const VENV_PY = ROOT + "/.venv/bin/python";
const SAMPLES = ROOT + "/samples";
const PL = ROOT + "/perceptual_loss";
const META_B2 = ROOT + "/meta/build-rung-3-vl-wave-b-e6e8l8";
const FIGS = ROOT + "/extracted_figures";
const PAGES = ROOT + "/tactile_elastography_reconstruction";
const PAPER = ROOT + "/papers/10.1109_tro.2025.3577024.pdf";
const JOURNAL = PAGES + "/find-evidence-in-paper_tactile_elastography.md";
const IMP_PY = SAMPLES + "/impressionist.py";
const GUI_PY = SAMPLES + "/gui_sample_library.py";
const B2_PY = SAMPLES + "/verify_wave_b2.py";
const SHAS = META_B2 + "/SHIPPED_VERIFIER_SHAS_B2.txt";
const MANIFEST = PL + "/manifest.json";
const RECONF = META_B2 + "/OUTER_RECONFIRM_B2.json";
const METRIC_SPEC = META_B2 + "/METRIC_SPEC_B2.md";

// Benchmark roster relevant to figure matching (library_meta.py is the source
// of truth for tags; these ids are the candidates for gt-subplot mapping).
const BENCH = "fig4a_cube_cake, fig4b_cube_torus, fig4c_cube_cone_hard, fig4d_cube_cone_soft, fig4e_cylinder_hole_inclusion, fig4f_hyperboloid_inclusion, fig4g_hemisphere_blobs, fig5a_hetero_cube1, fig5b_hetero_cube2, fig5c_hetero_hemisphere, model1_shallow, model2_deep, sphere_demo, hemisphere_mickey_mouse_inclusion";

const B2_CMD = 'cd "' + ROOT + '" && .venv/bin/python samples/verify_wave_b2.py';
const COMPOUND_CMD = 'cd "' + ROOT + '" && .venv/bin/python samples/verify_wave_b2.py && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_wave_b1.py';

const CRITERION =
  "Running `" + COMPOUND_CMD + "` exits 0, where " + B2_PY + " (a NEW verifier; the three shipped verifiers are NEVER edited) machine-asserts from artifacts on disk: " +
  "(a) " + MANIFEST + " exists and covers ALL 15 figures " + FIGS + "/tactile_elastography_fig1..15.png, with every subplot carrying a classification in {gt, recon, apparatus, plot}, a page citation against the paper's per-page raw text, a pixel crop box, and — for gt subplots — a library-entry id plus matched camera parameters; " +
  "(b) every gt-classified atom has a composed comparison image in " + PL + "/ whose header embeds the loss value + the frozen metric definition, and ZERO recon-classified subplots appear as scoring targets (explicit target-leakage assertion — recon panels are the source inverse solver's OUTPUT, reserved as the future 5a baseline report card); " +
  "(c) scoreboard JSON + markdown exist in " + PL + "/ with per-sample scores, the matched-vs-mismatched calibration row, and a record of WHICH metric was used with its definition; " +
  "(d) the outer re-confirmation artifact " + RECONF + " exists and records tet-volume-vs-analytic agreement and zero NaNs for both fig4e_cylinder_hole_inclusion and sphere_demo; " +
  "(e) " + SAMPLES + "/verify_all.py, " + SAMPLES + "/verify_wave_b.py, " + SAMPLES + "/verify_wave_b1.py are byte-identical to the SHA snapshot " + SHAS + " AND all three still exit 0; " +
  "(f) " + IMP_PY + " imports cleanly under " + VENV_PY + ", the impressionist dispatch hook string is present in " + GUI_PY + ", and both-mode (Normal + Impressionist) screenshots exist on disk for at least 2 benchmark entries.";

const GUARDRAILS =
  "HARD GUARDRAILS (Cardinal Rule: never touch anything that works):\n" +
  "- FRAMING: ALL prose artifacts (manifest notes, scoreboard markdown, atom headers, checkpoint notes, commit-style messages) stay in continuum-mechanics / applied-math / engineering framing. Refer to the source paper ONLY as 'Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024'. Legacy identifiers in file paths (tactile_elastography_figN.png, tactile_elastography_pageN_raw.txt) are fixed strings quoted verbatim — never paraphrased into prose.\n" +
  "- READ-ONLY zones — never create/modify/delete anything in: " + ROOT + "/papers/, " + FIGS + "/ (the 15 crops are validated inputs — never overwrite), " + PAGES + "/ EXCEPT the per-paper journals which the find-evidence-in-paper / ask-question-about-paper skills append to under their own contract, " + ROOT + "/hetero_tests/, " + ROOT + "/research/, " + ROOT + "/RUNGS.md, all PRIOR meta dirs (" + ROOT + "/meta/build-rung-3-vl-wave-a-lm7i03/, .../build-rung-3-vl-wave-b-rs8dxo/, .../build-rung-3-vl-wave-b-1ny9q0v/), and " + META_B2 + "/THOUGHTS.md + " + META_B2 + "/PLAN.md.\n" +
  "- NEVER edit these shipped files: " + SAMPLES + "/builder.py, knife.py, ceiling_validator.py, geometry_wave_b.py, library_meta.py, prompt_to_spec.py, sample_schema.json, wave_b_manifest.json, build_log.json, specs/*.json, verify_all.py, verify_wave_b.py, verify_wave_b1.py. The three shipped verifiers must remain BYTE-IDENTICAL to " + SHAS + " — sha256sum-check after any phase that went near samples/.\n" +
  "- " + GUI_PY + " gets EXACTLY ONE surgical additive hook: one toggle/slider widget + one dispatch constant + one branch that shells to the NEW impressionist module. No refactor, no renames, no behavior change on any existing path. If the hook regresses the GUI smoke behavior, revert the hook and re-approach more conservatively.\n" +
  "- PIP LANDMINE: NO pip install/uninstall/upgrade of ANY package in the default plan. torch==2.11.0+cu128 is PINNED (default-index torch is cu130 and silently kills the GPU on this driver). SSIM comes from scikit-image 0.25.2 which is ALREADY installed. The optional LPIPS upgrade runs ONLY in its own args-gated phase under its exact protocol — never anywhere else.\n" +
  "- DELIVERY: the Telegram channel is DISCONNECTED this session. NEVER attempt Telegram MCP delivery. Delivery = files on disk + the SendUserFile tool at the terminal, full stop.\n" +
  "- CRITICAL TARGET RULE: only gt-classified subplots become scoring targets. The paper's reconstruction panels are their inverse solver's OUTPUT — matching them would replicate that solver's errors. recon subplots are EXCLUDED from targets and reserved as the future 5a baseline report card. The manifest marks every subplot gt|recon|apparatus|plot and the verifier asserts zero recon leakage.\n" +
  "- Prior figure-inspection findings are SETTLED — consume, do not re-derive: the paper's ground-truth slice views ARE faceted element-wise; their 3D views are translucent scatter; their reconstructions look diffuse because the inverse solution is diffuse; tetgen FILLS cavities so holes are near-zero-E elements.\n" +
  "- RENDERING: pyvista renders OFFSCREEN per the established verify-script pattern; rendering does NOT need Genesis. The GUI runs on DISPLAY=:1. If a mesh rebuild is ever required (outer re-confirmation failure only), Genesis runs SERIALLY on the one GPU; first kernel compile ~22 s — never kill a Genesis run before ~120 s.\n" +
  "- NEVER fabricate verification artifacts (manifest entries, page citations, loss numbers, screenshots, scoreboard rows) to satisfy a verifier. A loss number exists only if the scorer actually computed it from the two images on disk.\n" +
  "- NEW files only (besides the single GUI hook): " + IMP_PY + ", " + B2_PY + ", optional NEW lean helper modules under " + SAMPLES + "/ with fresh names (e.g. perceptual_score.py, atomize.py), everything under " + PL + "/, and notes under " + META_B2 + "/. Lean, modular, one job each (Unix philosophy).";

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
  "You are the preflight feasibility gate for rung 3-vL Wave B.2 (perceptual-loss validation gate + Normal<->Impressionist render mode) in " + ROOT + ". Run these checks IN ORDER and report honestly (probe only; fix nothing beyond the listed allowed writes; NO pip commands of any kind):\n" +
  '1. Pinned stack (read-only probes): `"' + VENV_PY + '" -c "import torch; print(torch.__version__, torch.cuda.is_available())"` must print 2.11.0...cu128 and True. `"' + VENV_PY + '" -c "import pyvista, skimage, numpy; print(pyvista.__version__, skimage.__version__)"` must import (pyvista 0.48.x, scikit-image 0.25.x). `"' + ROOT + '/.venv/bin/pip" list 2>/dev/null | grep -Ei \'^(torch|torchvision|lpips|scikit-image|pyvista) \'` — record the lines; lpips/torchvision are EXPECTED ABSENT (their absence is fine — SSIM is the default metric; their unexpected presence is a note, not a failure).\n' +
  "2. Inputs on disk: all 15 of " + FIGS + "/tactile_elastography_fig1.png .. fig15.png exist; \"" + PAPER + "\" exists; per-page raw text " + PAGES + "/tactile_elastography_page1_raw.txt exists (spot-check 2-3 pages); the per-paper evidence journal \"" + JOURNAL + "\" exists.\n" +
  "3. Factory on disk: test -f for " + SAMPLES + "/builder.py, knife.py, geometry_wave_b.py, library_meta.py, " + GUI_PY + ", verify_all.py, verify_wave_b.py, verify_wave_b1.py, build_log.json; the 15 spec JSONs in " + SAMPLES + "/specs/ (including fig4a..g, fig5a..c, model1_shallow, model2_deep, sphere_demo, hemisphere_mickey_mouse_inclusion); cached mesh/npz artifacts present in " + SAMPLES + "/cache/ for fig4e_cylinder_hole_inclusion and sphere_demo (list what the cache holds for them).\n" +
  '4. SHIPPED BASELINE (load-bearing regression anchor): run `cd "' + ROOT + '" && .venv/bin/python samples/verify_all.py; echo A:$?` then verify_wave_b.py (echo B:$?) then verify_wave_b1.py (echo B1:$?) — ALL must print exit 0 BEFORE anything else happens in this wave.\n' +
  "5. SHA SNAPSHOT (allowed write): `mkdir -p \"" + META_B2 + "\" \"" + PL + "\"` then `cd \"" + ROOT + "\" && sha256sum samples/verify_all.py samples/verify_wave_b.py samples/verify_wave_b1.py > \"" + SHAS + "\"` and confirm the file has exactly 3 lines.\n" +
  "6. OFFSCREEN RENDER probe: render ONE existing entry offscreen via the established pattern (e.g. `" + VENV_PY + " " + SAMPLES + "/knife.py fig4a_cube_cake` or whatever invocation the verify scripts already use — read them read-only to find it) and confirm a PNG lands on disk >10 KB. Also record whether `DISPLAY=:1 xdpyinfo | head -1` answers (NON-fatal; offscreen is the render path, :1 only matters for the GUI smoke later).\n" +
  "7. THIS wave's meta inputs: " + META_B2 + "/PLAN.md and " + META_B2 + "/THOUGHTS.md exist (read-only).\n\n" +
  "viable=true iff checks 1, 2, 3, 4, 5 ALL pass and check 6 produced a >10 KB PNG. Put every failure detail in why. NO credentials are involved in this wave (all inputs local, metric is zero-install).\n\n" + GUARDRAILS,
  {
    label: "preflight",
    phase: "Feasibility gate",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        viable: { type: "boolean" },
        baseline_green: { type: "boolean" },
        stack_note: { type: "string" },
        display_note: { type: "string" },
        why: { type: "string" }
      },
      required: ["viable", "baseline_green", "stack_note", "display_note", "why"]
    }
  }
);

if (!gate || !gate.viable || !gate.baseline_green) {
  log("Feasibility gate FAILED — auto-quitting cleanly.");
  return {
    status: "no_solution",
    why: "Preflight gate failed: " + (gate ? gate.why : "gate agent returned nothing") +
      ". Either the pinned venv stack (torch 2.11.0+cu128 / pyvista 0.48.4 / scikit-image 0.25.2), the 15 figure crops + paper page text, the shipped factory files + cached meshes, the three-verifier green baseline, or the offscreen render path is not in the verified state Wave B.2 depends on. Proceeding would risk corrupting a working system, violating the Cardinal Rule. Nothing was modified except the SHA snapshot + empty scratch dirs."
  };
}
log("Preflight passed; shipped baseline green; SHA snapshot recorded. Stack: " + gate.stack_note + " | Display: " + gate.display_note);

// ---------------------------------------------------------------------------
// Phase 2 — Manifest (Stage 1; deliberately SINGLE-THREADED: cross-figure
// consistency of the gt|recon|apparatus|plot call is the gravest risk)
// ---------------------------------------------------------------------------
phase("Manifest");

const manifestDigest = await agent(
  "Build the figure->subplot->entry->camera mapping MANIFEST for Wave B.2. This stage is SINGLE-THREADED by design — one judgment sweeps all 15 figures so the gt|recon|apparatus|plot classification stays mutually consistent. Steps:\n" +
  "1. Read EVERY crop " + FIGS + "/tactile_elastography_fig1.png .. fig15.png with the Read tool (the captions are included in the crops). For each figure, enumerate its subplots and classify EACH subplot as exactly one of: gt (a prescribed ground-truth modulus distribution / phantom rendering), recon (the source inverse solver's OUTPUT — diffuse-looking reconstruction panels), apparatus (hardware/setup photos or schematics), plot (curves, bar charts, tables-as-images, colorbars-as-panels). Prior SETTLED findings to consume, not re-derive: in the benchmark figures the ground-truth rows are faceted element-wise renderings, the 3D views are translucent scatter, and the reconstruction rows look diffuse because the inverse solution is diffuse.\n" +
  "2. PAGE CITATIONS: for each figure, locate its caption/discussion in the per-page raw text " + PAGES + "/tactile_elastography_pageN_raw.txt (grep for the figure number) and record the page number(s) in the manifest. Never cite a page you did not verify in the raw text.\n" +
  "3. CROP BOXES: record a pixel crop box [x0,y0,x1,y1] for every subplot. Bounded spike (<= 30 minutes of effort): try automated whitespace/projection-profile segmentation with scikit-image on the fig-4 grid via " + VENV_PY + "; adopt it ONLY if you visually confirm 100% precision on fig 4 by rendering the boxes and Reading the overlay; otherwise fall back to manual boxes read off the crop images (auditable beats fast). Record which method was used per figure.\n" +
  "4. GT MAPPING: for each gt subplot, map it to the matching library entry among: " + BENCH + " (read " + SAMPLES + "/library_meta.py and the spec JSONs read-only to confirm shapes), and record the camera-view INTENT (slice view vs 3D scatter view, approximate azimuth/elevation) — final numeric camera params get refined in the scoring stage and written back into the manifest then. gt subplots with NO buildable library counterpart are marked gt with mapping: null and an honest note (they are excluded from scoring but still counted in coverage).\n" +
  "5. LOAD-BEARING VERIFICATION: the gt-vs-recon row assignments and the claim that the authors themselves report SSIM-class image metrics are load-bearing, page-cited claims (the CRITICAL TARGET RULE rides on them). Use the /find-evidence-in-paper skill against \"" + PAPER + "\" for AT LEAST: (i) the claim that the benchmark figures' upper/labeled panels depict prescribed ground-truth modulus distributions while the counterpart panels depict the inverse solver's reconstruction output; (ii) the claim that the authors report SSIM (or kin) as an evaluation metric. The skill appends to the existing journal \"" + JOURNAL + "\" — that is its contract and the ONLY allowed write inside " + PAGES + "/. Record the journal entry indices in the manifest provenance block. Standing rule: never deliver an inference in citation voice — anything the paper does not literally state stays marked as visual-inspection inference in the manifest.\n" +
  "6. Emit " + MANIFEST + " (machine-readable JSON): per figure -> figure file, page citation(s), subplot list (id, crop box, classification, caption gloss, and for gt: entry id or null, camera intent); plus a provenance block (classification method per figure, evidence journal indices, the CRITICAL TARGET RULE stated verbatim as a field). Also write a short human-readable companion " + PL + "/manifest_notes.md in engineering framing.\n" +
  "Return a compact digest: per-figure subplot counts by class, total gt-atom count, how many gt atoms have entry mappings, page citations used, and any judgment calls.\n\n" + GUARDRAILS,
  { label: "manifest sweep (single-threaded)", phase: "Manifest" }
);
log("Manifest: " + String(manifestDigest).slice(0, 400));

if (!manifestDigest) {
  return {
    status: "no_solution",
    why: "Manifest agent returned null (skipped or terminal error). The manifest is the source of truth for every downstream stage; aborting before any shipped-file edit. Nothing in samples/ was modified."
  };
}

const CONTEXT =
  "\n\nContext digest — MANIFEST (source of truth: " + MANIFEST + ", read it in full before acting):\n" + String(manifestDigest).slice(0, 1500) + "\n\n" + GUARDRAILS;

// ---------------------------------------------------------------------------
// Phase 3 — Impressionist module + GUI hook || outer re-confirmation
// (parallel; disjoint outputs; neither needs Genesis on the happy path)
// ---------------------------------------------------------------------------
phase("Impressionist + outer reconfirm");

const [impDigest, reconfDigest] = await parallel([
  () => agent(
    "Build the Normal<->Impressionist render mode. Normal = the existing honest element-wise faceted rendering (what " + SAMPLES + "/knife.py does today — UNTOUCHED). Impressionist = translucent volumetric scatter mimicking the 3D point-cloud idiom of the figures in Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024 (settled finding: their 3D views are translucent scatter). Steps:\n" +
    "1. Use the /niche-library-research skill, ONE bounded dispatch, scoped STRICTLY to: pyvista 0.48.4 translucent point-cloud scatter rendering OFFSCREEN — the exact, verified-in-0.48.4 option names for style='points_gaussian', per-point scalar opacity / opacity transfer, emissive points, render_points_as_spheres, point_size semantics, and any interaction with off_screen plotting. Do NOT re-research the already-validated offscreen recipe (knife.py and the verify scripts are the in-repo template — read them read-only first and tell the skill what is already known).\n" +
    "2. Write NEW " + IMP_PY + " — lean, importable, NO Genesis import: loads an entry's cached npz (same source knife.py reads), builds the cell-centroid point cloud colored by the per-element E-map, renders a translucent volumetric scatter offscreen to PNG (CLI: `" + VENV_PY + " " + IMP_PY + " <entry> [--camera az,el,zoom] [-o out.png]`), with the camera fully parameterizable (the scoring stage will drive it). Expose a python API (render_impressionist(entry, camera, out_path)) too. Tune point size/opacity/density against ONE figure crop (read it) until the idiom visually matches; record the chosen knobs in " + META_B2 + "/IMPRESSIONIST_NOTES.md.\n" +
    "3. SURGICAL GUI HOOK in " + GUI_PY + " (the ONLY shipped-file edit in this wave; additive only): one Normal<->Impressionist toggle (or slider) widget + one module-level dispatch constant (a greppable hook string such as IMPRESSIONIST_DISPATCH) + one branch that shells out to `" + VENV_PY + " " + IMP_PY + " <entry>` and displays the resulting PNG in the existing preview pane (reuse the pane — cheapest additive path; a new slot only if reuse is truly impossible). NO refactor, NO renames, NO change to any existing code path. After the edit, confirm the GUI still constructs headlessly (its existing smoke path) — if anything regresses, revert the hook and re-approach.\n" +
    "4. BOTH-MODE EVIDENCE: for at least 2 benchmark entries (e.g. fig4a_cube_cake and sphere_demo), produce paired screenshots — Normal (knife.py preset, regenerate if missing) and Impressionist (new module) — saved under " + SAMPLES + "/screenshots/ or " + PL + "/mode_evidence/ with self-describing names; each >10 KB. Read one pair and confirm the two idioms are visibly distinct (faceted slice vs translucent scatter).\n" +
    "Return: files written, hook string used, knob summary, screenshot paths + sizes." + CONTEXT,
    { label: "impressionist module + GUI hook", phase: "Impressionist + outer reconfirm" }
  ),
  () => agent(
    "Re-confirm the two Wave-B outers build correctly from their CACHED artifacts (deliverable 3; no Genesis on the happy path). For BOTH fig4e_cylinder_hole_inclusion (cylinder outer) and sphere_demo (true sphere outer):\n" +
    "1. Load the cached mesh/npz for the entry (the same artifacts knife.py and the verify scripts consume — read them read-only to find the exact paths/keys; " + SAMPLES + "/cache/ and " + SAMPLES + "/build_log.json are the map).\n" +
    "2. TET-VOLUME CHECK: sum signed tetrahedron volumes over all elements and compare to the analytic outer volume (cylinder pi*r^2*h; sphere 4/3*pi*r^3 — pull dimensions from the entry's spec JSON, read-only; use the volume helpers in " + SAMPLES + "/geometry_wave_b.py read-only if they exist). Record the relative agreement and PASS/FAIL against a stated tolerance consistent with the tet resolution recorded in build_log.json.\n" +
    "3. NaN SCAN: zero NaN/inf across vertex coordinates and the per-element E-map; also record element count and E-range.\n" +
    "4. Write " + RECONF + " (machine-readable: per-entry analytic volume, tet-volume sum, relative error, tolerance, nan_count=0, element count, PASS/FAIL) plus a 5-line " + META_B2 + "/OUTER_RECONFIRM_B2.md summary in engineering framing.\n" +
    "5. ONLY IF a check FAILS: rebuild that one entry via `" + VENV_PY + " " + SAMPLES + "/builder.py " + SAMPLES + "/specs/<entry>.json` (Genesis, SERIAL, one GPU; first kernel compile ~22 s — never kill before ~120 s), then re-run the checks and re-record. Never edit builder.py or the spec.\n" +
    "Return: per-entry volume agreement, NaN verdict, PASS/FAIL, and whether a rebuild was needed." + CONTEXT,
    { label: "cylinder + sphere outer re-confirmation", phase: "Impressionist + outer reconfirm" }
  )
]);
log("Impressionist: " + String(impDigest).slice(0, 250));
log("Outer reconfirm: " + String(reconfDigest).slice(0, 250));

if (!impDigest || !reconfDigest) {
  return {
    status: "no_solution",
    why: "Parallel phase returned null (" + (!impDigest ? "impressionist agent" : "") + (!impDigest && !reconfDigest ? " AND " : "") + (!reconfDigest ? "outer re-confirmation agent" : "") + " skipped or died). Downstream scoring depends on both; aborting cleanly. Partial artifacts remain on disk for diagnosis."
  };
}

// ---------------------------------------------------------------------------
// Phase 4 — Metric freeze (formal-decompose + pilot pair; every downstream
// score inherits this spec, so it is specified before scorer code exists)
// ---------------------------------------------------------------------------
phase("Metric freeze");

const metricDigest = await agent(
  "Freeze the perceptual-metric pipeline BEFORE any scoring code is written. Steps:\n" +
  "1. Use the /formal-decompose skill on the crop->preprocess->score mapping and the atom-composition layout. The two image domains: (A) our offscreen impressionist render (known resolution, controlled background), (B) a pixel-box crop from a published figure (arbitrary resolution/aspect, white page background, possible embedded colorbar slivers). Competing constraints to specify formally (inputs, outputs, bounds, invariants): aspect-preserving common resize vs SSIM window size vs smallest crop dimension; grayscale conversion vs paper-matched colormap applied FOR SCORING ONLY; background normalization; the composed-atom layout LEFT our render | RIGHT paper crop | header band carrying loss value + metric definition (readable at gallery size, fixed header height, no overlap). Write the result to " + METRIC_SPEC + ".\n" +
  "2. Implement the frozen spec as a NEW lean module (e.g. " + SAMPLES + "/perceptual_score.py): preprocess(imageA, imageB) -> aligned arrays; score = 1 - SSIM (skimage.metrics.structural_similarity, scikit-image 0.25.2, ALREADY installed — zero pip); compose_atom(render_png, crop_png, loss, metric_text, out_png). The metric definition text printed in every atom header is the frozen one-liner from " + METRIC_SPEC + " (loss = 1 - SSIM, with the exact preprocessing named). Field-native justification recorded: the authors of Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024 themselves report SSIM-class metrics (cite the evidence-journal index from the manifest provenance).\n" +
  "3. PILOT + NOISE FLOOR: run ONE matched pair (the fig-4 group-a gt atom vs its library entry render, camera per the manifest intent, iterating the camera by eye a few rounds) AND one DELIBERATELY MISMATCHED pair (same render vs a different figure's gt crop). Record both losses in " + METRIC_SPEC + " — the matched loss is the achievable floor, the mismatched loss is the separation scale; the scoreboard will carry this calibration row. If matched and mismatched are NOT clearly separated, adjust ONLY the preprocessing (per the formal spec's free parameters), re-freeze, and re-run the pilot — bounded to 3 freeze iterations, then take the best separation honestly.\n" +
  "4. Record pilot wall-clock per atom (render + match + compose) in " + METRIC_SPEC + " — the scoring stage uses it to decide serial vs swarm.\n" +
  "Return: the frozen metric one-liner, matched vs mismatched pilot losses, per-atom wall-clock, files written." + CONTEXT,
  { label: "formal-decompose + pilot + freeze", phase: "Metric freeze" }
);
log("Metric freeze: " + String(metricDigest).slice(0, 300));

if (!metricDigest) {
  return {
    status: "no_solution",
    why: "Metric-freeze agent returned null — the frozen rubric is embedded verbatim in every scoring prompt; aborting rather than scoring against an undefined metric. Partial artifacts remain on disk."
  };
}

// ---------------------------------------------------------------------------
// Phase 5 — Full scoring run (atomized gallery + scoreboard; swarm optional
// and scoped ONLY here, after the rubric is frozen)
// ---------------------------------------------------------------------------
phase("Full scoring run");

const scoringDigest = await agent(
  "Execute the full perceptual-loss scoring run over EVERY gt atom in " + MANIFEST + " that has a library-entry mapping. The rubric is FROZEN: " + METRIC_SPEC + " + the scorer/compositor module from the metric-freeze phase + the pilot losses (" + String(metricDigest).slice(0, 600) + "). Per gt atom:\n" +
  "1. CAMERA MATCH: render the mapped entry with " + IMP_PY + " (impressionist mode for 3D-scatter targets; for gt subplots that are faceted SLICE views, use the existing knife.py preset output instead — knife.py is the Normal mode and is UNTOUCHED; the manifest's camera-intent field says which). Iterate camera params by eye (Read render vs crop side by side) up to ~5 rounds per atom; write the FINAL camera params back into " + MANIFEST + " for that atom.\n" +
  "2. SCORE + COMPOSE: compute loss = 1 - SSIM via the frozen pipeline; compose ONE atom image — our render LEFT | paper crop RIGHT | header with the loss number + the frozen metric definition — saved to " + PL + "/atom_<figN>_<subplot>_<entry>.png.\n" +
  "3. PARALLELISM DECISION: if the pilot per-atom wall-clock times the gt-atom count exceeds ~40 minutes of serial agent work, use the /swarm skill to fan out the per-entry render-match-compose loops across the gt atoms, giving each swarm agent the frozen rubric verbatim and these scope locks: NEVER run pip, NEVER edit shipped files, write ONLY " + PL + "/atom_*.png + per-atom JSON fragments + manifest camera params for their assigned atoms. Otherwise run the serial loop and record that the swarm was skipped (and why). The manifest itself stays frozen either way — classifications are NOT revisitable here.\n" +
  "4. SCOREBOARD: aggregate into " + PL + "/scoreboard.json and " + PL + "/scoreboard.md — per-sample (per gt atom) loss, grouped per library entry, the matched-vs-mismatched calibration row from the pilot, the metric record (name, definition, library + version, preprocessing), and a driven-toward-zero reading (which atoms are closest to the calibration floor, which lag and why — engineering framing).\n" +
  "5. VISUAL PASS: Read every composed atom once; flag any atom whose two halves are obviously mis-paired (wrong entry/crop) — fix the pairing or honestly mark it in the scoreboard; never delete a bad score to look better.\n" +
  "Return: gt-atom count scored, loss range, best/worst atoms, swarm-or-serial decision, files written." + CONTEXT,
  { label: "scoring run (swarm optional)", phase: "Full scoring run" }
);
log("Scoring: " + String(scoringDigest).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 6 — Verifier (NEW verify_wave_b2.py; shipped verifiers untouched)
// ---------------------------------------------------------------------------
phase("Verifier");

const verifierDigest = await agent(
  "Write the Wave B.2 stopping-criterion verifier: NEW " + B2_PY + " — re-runnable, no GPU, no network, pure disk asserts + subprocess runs of the three shipped verifiers; prints a per-check report; exits 0 only if ALL pass, else 1; resolves paths relative to the project root so `" + B2_CMD + "` works. It must assert EXACTLY:\n" + CRITERION + "\n" +
  "Implementation notes: (a)-coverage check iterates fig1..fig15 against the manifest and validates every subplot's classification field is in {gt,recon,apparatus,plot} with a page citation and crop box; the target-leakage assertion in (b) cross-checks that every atom PNG in " + PL + "/ traces to a gt-classified subplot id in the manifest and that no recon subplot id appears in the scoreboard; (e) reads " + SHAS + " and sha256-compares, then subprocess-runs the three shipped verifiers and requires exit 0 from each; (f) does `" + VENV_PY + " -c \"import importlib.util; ...\"` style import of " + IMP_PY + ", greps " + GUI_PY + " for the dispatch hook string (read the hook string out of the GUI file's new block — coordinate with " + META_B2 + "/IMPRESSIONIST_NOTES.md), and stats the both-mode screenshot pairs (>=2 entries, each file >10 KB).\n" +
  "The three shipped verifiers are NEVER edited — " + B2_PY + " composes around them.\n" +
  "Then run `" + COMPOUND_CMD + "; echo EXIT:$?` ONCE and report the per-check pass/fail map honestly (failures are expected if earlier phases left gaps — do not patch over them here).\n" +
  "Return: file written, the per-check map, the compound exit code." + CONTEXT,
  { label: "write verify_wave_b2.py", phase: "Verifier" }
);
log("Verifier: " + String(verifierDigest).slice(0, 300));

// ---------------------------------------------------------------------------
// Phase 7 — Bounded verify loop (THE loop; safe under an outer /goal wrapper
// because completion = the same self-verifiable exit-0 state)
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
    "Last evaluator reason: " + lastReason + "\n" +
    "Steps:\n" +
    "1. Run `" + COMPOUND_CMD + "; echo EXIT:$?` and read the per-check report from verify_wave_b2.py.\n" +
    "2. For every failing check, fix the ROOT CAUSE honestly:\n" +
    "   - manifest gap (missing figure/subplot/citation/crop box) -> extend " + MANIFEST + " by actually Reading the crop and the page raw text — classifications stay consistent with the existing sweep; if a classification must change, re-justify it against the evidence journal (use /find-evidence-in-paper if the claim is load-bearing), never silently flip;\n" +
    "   - missing/bad atom -> re-render via " + IMP_PY + " (or knife.py preset for slice-view atoms), re-score with the FROZEN pipeline, re-compose; never hand-edit a loss number;\n" +
    "   - scoreboard inconsistency -> regenerate from the per-atom records;\n" +
    "   - outer re-confirmation gap -> re-run the volume/NaN checks; rebuild via builder.py ONLY on real failure (serial Genesis, never kill before ~120 s);\n" +
    "   - shipped-verifier SHA mismatch -> THIS IS A CARDINAL-RULE BREACH: restore the shipped file to its snapshotted content immediately (the SHAs in " + SHAS + " are the truth) and re-run;\n" +
    "   - impressionist import / GUI hook / screenshot gap -> fix the NEW module or the single additive hook; never widen the GUI edit;\n" +
    "   - verify_wave_b2.py itself buggy (asserts something the spec does not say, or misses something it does) -> fix the NEW verifier to match the criterion EXACTLY — never weaken a check to pass.\n" +
    "3. Re-run `" + COMPOUND_CMD + "; echo EXIT:$?` after each fix.\n" +
    "NO pip commands. Telegram stays untouched." + CONTEXT,
    { label: "execute attempt " + n, phase: "Verify loop" }
  );

  const v = await agent(
    "You are the evaluator. Run exactly: `" + COMPOUND_CMD + "; echo EXIT_CODE:$?` and paste its full output. met=true iff it printed EXIT_CODE:0. Criterion for reference (the verifier encodes it):\n" + CRITERION + "\n" +
    "If a verifier script is missing or crashes, met=false with the error as reason. Do not fix anything — evaluate only.",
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
    why: "The compound check `" + COMPOUND_CMD + "` never reached exit 0 within " + CAP + " bounded fix/render/compose attempts. Last evaluator reason: " + lastReason +
      ". All partial artifacts (manifest, atoms, scoreboard, impressionist module, outer re-confirmation, metric spec) remain under " + PL + "/, " + SAMPLES + "/, and " + META_B2 + "/ for diagnosis; the three shipped verifiers were kept byte-identical to " + SHAS + " throughout (any breach was restored immediately). No deliverable was faked to force a pass."
  };
}

// ---------------------------------------------------------------------------
// Phase 8 — OPTIONAL guarded LPIPS upgrade (args-gated; default SKIPPED;
// runs only after the SSIM scoreboard is green and archived on disk)
// ---------------------------------------------------------------------------
phase("Optional LPIPS");

if (args && args.enable_lpips === true) {
  const lpips = await agent(
    "OPTIONAL guarded LPIPS upgrade (explicitly enabled via args; the SSIM scoreboard is already green and archived — this adds a second scoreboard column and is NEVER a blocker). Execute the pip landmine protocol EXACTLY:\n" +
    "1. Archive first: copy " + PL + "/scoreboard.json and scoreboard.md to " + PL + "/scoreboard_ssim_archive.{json,md} (the SSIM result stands regardless of what follows).\n" +
    "2. Check the cu128 index for a torchvision wheel exactly compatible with torch 2.11.0+cu128: `" + ROOT + "/.venv/bin/pip install --dry-run --index-url https://download.pytorch.org/whl/cu128 torchvision` — if the dry run would touch torch IN ANY WAY, ABORT here (SSIM stands).\n" +
    "3. If safe: `" + ROOT + "/.venv/bin/pip install --index-url https://download.pytorch.org/whl/cu128 torchvision` then `" + ROOT + "/.venv/bin/pip install lpips` (lpips is pure-python; if ITS resolver tries to touch torch/torchvision, abort + uninstall).\n" +
    "4. MANDATORY post-checks: `" + ROOT + "/.venv/bin/pip list | grep -E \'^torch \'` must still show 2.11.0+cu128 AND `" + VENV_PY + " -c \"import torch; assert torch.cuda.is_available(); print(torch.__version__)\"` must pass. If ANYTHING is off: `" + ROOT + "/.venv/bin/pip uninstall -y torchvision lpips`, re-run the post-checks to confirm restoration, and stop — SSIM stands.\n" +
    "5. If green: compute LPIPS over the SAME frozen preprocessed pairs, add an lpips column to " + PL + "/scoreboard.json/.md (clearly labeled as a secondary metric with its definition; atom headers stay SSIM — they are already composed and verified), and re-run `" + COMPOUND_CMD + "; echo EXIT:$?` to confirm the gate is STILL green (the verifier must not be edited for this).\n" +
    "Return: attempted/aborted/succeeded, post-check outputs, and whether the compound gate is still green." + CONTEXT,
    { label: "guarded LPIPS (args-gated)", phase: "Optional LPIPS" }
  );
  log("LPIPS (optional): " + String(lpips).slice(0, 300));
} else {
  log("LPIPS upgrade SKIPPED by default (args.enable_lpips not set) — SSIM is the recorded metric, per the pip landmine protocol.");
}

// ---------------------------------------------------------------------------
// Phase 9 — Delivery (disk + SendUserFile at the terminal; Telegram is
// DISCONNECTED) + human checkpoint note + clean ready screen
// ---------------------------------------------------------------------------
phase("Delivery + human checkpoint");

const delivery = await agent(
  "Deliver Wave B.2 to Vivek at the terminal and write the human-checkpoint note. The Telegram channel is DISCONNECTED this session — do NOT attempt any Telegram tool; disk + the SendUserFile tool IS the delivery path.\n" +
  "1. Write " + META_B2 + "/HUMAN_CHECKPOINT.md in plain simple English, engineering framing:\n" +
  "   - STATUS: the full Wave B.2 stopping criterion is GREEN — `" + COMPOUND_CMD + "` exits 0 (manifest covers all 15 figures with every subplot classified and page-cited; every gt atom has a composed comparison image with its loss in the header; zero recon panels used as targets — they are reserved as the future 5a baseline report card; scoreboard JSON+md on disk with the recorded metric; cylinder + sphere outers re-confirmed volume-true and NaN-free; shipped verifiers byte-identical and green; impressionist module + GUI toggle live with both-mode screenshots).\n" +
  "   - THE REVIEW ORDER (the point of B.2): first review the gallery (" + PL + "/atom_*.png) + scoreboard (" + PL + "/scoreboard.md) at the terminal; THEN walk the B.1 GUI checklist — B.2's scoreboard is the validation evidence for B.1. Include the GUI launch command (python3 \"" + GUI_PY + "\") and one line on where the Normal<->Impressionist toggle sits.\n" +
  "   - Re-verify anytime: `" + COMPOUND_CMD + "`.\n" +
  "2. Re-run `" + COMPOUND_CMD + "; echo EXIT:$?` one final time and include the exit line verbatim in the note.\n" +
  "3. SEND: deliver via the SendUserFile tool (status: proactive): " + PL + "/scoreboard.md, " + PL + "/scoreboard.json, the both-mode screenshot pairs, and the composed atom gallery. If the atom count makes a single send unwieldy, FIRST build one stitched contact-sheet PNG of all atoms (new file " + PL + "/gallery_contact_sheet.png, generated with the venv's image stack — no pip) and send the contact sheet + scoreboard + screenshots, with a caption pointing at " + PL + "/ for the full-resolution atoms. Retry a failed send ONCE.\n" +
  "Return JSON flags: sent (SendUserFile ultimately returned success), checkpoint_written, final_exit_line, notes." + CONTEXT,
  {
    label: "SendUserFile delivery + HUMAN_CHECKPOINT.md",
    phase: "Delivery + human checkpoint",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        sent: { type: "boolean" },
        checkpoint_written: { type: "boolean" },
        final_exit_line: { type: "string" },
        notes: { type: "string" }
      },
      required: ["sent", "checkpoint_written", "final_exit_line", "notes"]
    }
  }
);

const sentOk = !!(delivery && delivery.sent);
const screen = [
  "================================================================",
  " RUNG 3-vL WAVE B.2 — PERCEPTUAL-LOSS VALIDATION GATE: COMPLETE",
  "================================================================",
  " Verified: " + B2_CMD,
  "           exits 0 (plus verify_all / verify_wave_b / verify_wave_b1",
  "           all green and byte-identical to the wave-start snapshot)",
  "   - manifest: all 15 figures, every subplot gt|recon|apparatus|plot,",
  "     page-cited; GT-only targets (recon excluded -> future 5a baseline)",
  "   - gallery: one composed atom per gt subplot (render LEFT | crop",
  "     RIGHT | loss + metric in header) in " + PL + "/",
  "   - scoreboard: " + PL + "/scoreboard.{json,md}",
  "     metric = 1 - SSIM (scikit-image), calibration row included",
  "   - outers re-confirmed: cylinder (fig4e) + sphere (sphere_demo),",
  "     tet-volume vs analytic OK, zero NaNs (" + RECONF + ")",
  "   - render modes: Normal (knife.py, untouched) <-> Impressionist",
  "     (NEW samples/impressionist.py + one additive GUI toggle),",
  "     both-mode screenshots on disk for >= 2 entries",
  (sentOk
    ? "   - delivery: gallery + scoreboard sent to your terminal via"
    : "   - delivery: SendUserFile did not confirm; everything is on disk"),
  (sentOk
    ? "     SendUserFile (Telegram deliberately untouched — disconnected)"
    : "     at " + PL + "/ (Telegram deliberately untouched — disconnected)"),
  "",
  " YOUR REVIEW, IN THIS ORDER (B.2 validates B.1 — that is the point):",
  "   1. Look over the gallery + scoreboard just delivered (also at",
  "      " + PL + "/ and " + META_B2 + "/HUMAN_CHECKPOINT.md).",
  "   2. THEN walk the B.1 GUI checklist:  python3 \"" + GUI_PY + "\"",
  "      (the Normal<->Impressionist toggle is in the preview pane).",
  " That is the whole remaining action — a review, nothing to configure.",
  "================================================================"
].join("\n");

log(screen);

return {
  status: "done",
  screen: screen,
  minimal_human_action: "Review the delivered gallery + scoreboard (" + PL + "/scoreboard.md), then walk the B.1 GUI checklist via python3 \"" + GUI_PY + "\" — B.2's scoreboard is the validation evidence for B.1, so review it first.",
  verify_command: COMPOUND_CMD,
  attempts_used: n,
  delivery_sent: sentOk,
  human_checkpoint: META_B2 + "/HUMAN_CHECKPOINT.md"
};
