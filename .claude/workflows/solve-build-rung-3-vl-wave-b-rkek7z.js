export const meta = {
  name: "solve-build-rung-3-vl-wave-b-rkek7z",
  description: "Wave B.3 of the smartphone-camera-geometry rung 3-vL build: close the slice-family perceptual-validation gap (flat in-plane meshless cross-section renderer with the empirically matched paper colormap, crop-box repair with a manifest revision log, formally decomposed v2 registration prep, scoreboard v3 with the B.2 scoreboard archived) and add AI-originated sample generation (AI-suggestion and AI-batch GUI buttons backed by a headless claude -p module). Shipped files stay byte-frozen; all new functionality lives in new modules; done means samples/verify_wave_b3.py exits 0 (checks a-h), the four shipped verifiers stay green and byte-identical, and the deliverables are proactively sent to Vivek with a minimal ready screen.",
  phases: [
    { title: "Feasibility gate", detail: "Verify every on-disk precondition (inputs, venv stack, claude -p CLI, GPU, system GTK, npz caches) and auto-quit cleanly if no viable path exists." },
    { title: "Baseline freeze", detail: "SHA-256 snapshot plus byte backup of the 8 byte-frozen shipped files, all four shipped verifiers green at wave start, GPU check, slice-family npz caches confirmed or regenerated via shipped code paths only." },
    { title: "Crop repair and colormap", detail: "Visually re-audit all gt crop boxes (fig7/fig8 exhaustive), repair misregistrations with a manifest provenance revision log and re-snipped crops_b3, settle the fig7 aspect question, and empirically determine the paper slice-panel colormap into sampled LUTs with archived evidence." },
    { title: "Registration decomposition", detail: "Run the formal-decompose skill on the domain-cross-section-to-printed-crop mapping BEFORE any prep code, freeze the METRIC_SPEC_B3 slice addendum, and implement the additive slice_prep_v2 module with perceptual_score.py untouched." },
    { title: "Meshless renderer", detail: "Write samples/meshless.py: flat in-plane modulus rasterizer with parameterizable plane and depth, paper-matched LUT, clean scored frame plus display variant; niche-library-research gates any uncertain pyvista interpolation API; confirm the depth convention against the printed depth stacks before freezing." },
    { title: "Slice re-score and scoreboard v3", detail: "Slice-family matched/mismatched calibration pilot under the v2 prep, re-score every slice-family gt atom at its per-atom manifest depth with bounded refinement, compose atoms_b3 images, archive the B.2 scoreboard, write scoreboard v3 as a backward-compatible superset that keeps verify_wave_b2.py green." },
    { title: "AI sample generation", detail: "Write samples/ai_suggest.py reusing the shipped claude -p pathway; verify for real one AI-suggested custom entry end-to-end plus a serial batch of 2 with zero NaNs in build_log.json." },
    { title: "GUI hooks", detail: "Additive MESHLESS_DISPATCH checkbox plus AI-suggestion and AI-batch buttons in gui_sample_library.py mirroring the shipped dispatch pattern; headless construction test under system python3; screenshot evidence on display :1." },
    { title: "Verify loop", detail: "Write samples/verify_wave_b3.py covering criteria (a) through (h) and iterate, bounded, until it (pre-delivery mode) and the four byte-identical shipped verifiers all exit 0." },
    { title: "Delivery", detail: "SendUserFile proactive delivery of scoreboard v3, sample meshless atoms and the GUI screenshot; DELIVERY_RECEIPT.json; final full verifier run; minimal ready screen telling Vivek the one relaunch command for the live checkpoint." }
  ]
};

// ---------------------------------------------------------------------------
// Constants (deterministic; no time, no randomness anywhere in this body).
// ---------------------------------------------------------------------------
const ROOT = "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry";
const META = ROOT + "/meta/build-rung-3-vl-wave-b-rkek7z";
const PL = ROOT + "/perceptual_loss";
const VENVPY = ROOT + "/.venv/bin/python";
const PAPER = "Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024";

const FRAME = [
  "GROUND RULES (binding for everything you do and write in this task):",
  '- Project root: "' + ROOT + '" (the path contains a space: quote it in every shell command; your cwd resets between calls, so use absolute paths only).',
  "- ALL prose you produce (specs, notes, scoreboard text, code comments, commit-style messages) stays in continuum-mechanics / applied-math / engineering framing. Refer to the source paper ONLY as '" + PAPER + "'.",
  "- CARDINAL RULE (never violated): samples/knife.py, samples/builder.py, samples/prompt_to_spec.py, samples/perceptual_score.py, samples/verify_all.py, samples/verify_wave_b.py, samples/verify_wave_b1.py, samples/verify_wave_b2.py are byte-frozen. NEVER edit them (running them, importing from them, and reading them is fine). samples/gui_sample_library.py receives ONLY additive hook blocks: new lines only, never modify or delete a shipped line. Every other piece of new functionality is a NEW module.",
  "- venv at " + ROOT + "/.venv has torch==2.11.0+cu128 PINNED: NO pip installs of anything, ever. scikit-image 0.25.2, pyvista 0.48.4, PIL, scipy, matplotlib are already present; verify by import, never by installing.",
  "- Render/score/build subprocesses use " + VENVPY + ". The GUI itself runs on SYSTEM python3 (GTK/cairo are system packages; the venv interpreter fails on missing cairo) with DISPLAY=:1.",
  "- Genesis GPU builds are SERIAL (one at a time); first kernel compile takes ~22 s; never kill a build before ~120 s.",
  "- New artifacts land at NEW paths only: perceptual_loss/crops_b3/, renders_b3/, atoms_b3/, fragments_b3/, pilot_b3/, scoreboard_b2_archive.*, and the wave meta dir " + META + ". NEVER overwrite perceptual_loss/crops_b2/, renders_b2/, pilot_b2/, or the root B.2 atom_*.png files. Any rewrite of perceptual_loss/scoreboard.{json,md} must keep samples/verify_wave_b2.py green (read its checks first).",
  "- Telegram tools are not exposed in this session: never attempt them. Delivery to Vivek is via the SendUserFile tool only.",
  "- Do not write stray report/summary markdown outside the artifacts this wave explicitly defines."
].join("\n");

const OKWHY = {
  type: "object",
  additionalProperties: false,
  properties: { ok: { type: "boolean" }, why: { type: "string" } },
  required: ["ok", "why"]
};

// ---------------------------------------------------------------------------
// Phase: Feasibility gate (FIRST step; auto-quit cleanly if no viable path).
// ---------------------------------------------------------------------------
phase("Feasibility gate");

const gate = await agent(
  FRAME + "\n\n" +
  "You are the FEASIBILITY GATE for Wave B.3. Check ALL preconditions below with Bash/Read. FIX NOTHING; report honestly.\n" +
  "1. Inputs exist: " + PL + "/manifest.json, " + PL + "/manifest_notes.md, " + PL + "/scoreboard.json, " + PL + "/scoreboard.md, " + PL + "/crops_b2/, " + PL + "/renders_b2/, " + PL + "/pilot_b2/, " + ROOT + "/meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md, " + ROOT + "/meta/build-rung-3-vl-wave-b-e6e8l8/OUTER_RECONFIRM_B2.json, the figures " + ROOT + "/extracted_figures/tactile_elastography_fig*.png (expect fig1..fig15), the paper page text dir " + ROOT + "/tactile_elastography_reconstruction/, and the samples factory: knife.py, builder.py, prompt_to_spec.py, perceptual_score.py, gui_sample_library.py, library_meta.py, impressionist.py, build_log.json, specs/, cache/, verify_all.py, verify_wave_b.py, verify_wave_b1.py, verify_wave_b2.py (all under " + ROOT + "/samples/).\n" +
  "2. " + VENVPY + " exists and '" + VENVPY + " -c \"import torch,skimage,pyvista,PIL,scipy,matplotlib; print(torch.__version__, skimage.__version__, pyvista.__version__)\"' succeeds reporting torch 2.11.0+cu128, skimage 0.25.2, pyvista 0.48.4. An import failure is a GATE FAILURE, not an install opportunity.\n" +
  "3. 'command -v claude' resolves (the shipped claude -p pathway; the exact invocation pattern lives at samples/prompt_to_spec.py around lines 301-321; confirm that block exists by reading it).\n" +
  "4. 'nvidia-smi' works and reports an NVIDIA GPU.\n" +
  "5. SYSTEM python3 (not the venv) can construct GTK: read gui_sample_library.py's import block to learn the GTK major version it requires, then run a matching 'python3 -c \"import gi; gi.require_version(...); from gi.repository import Gtk\"' probe.\n" +
  "6. npz caches for the 9 slice-family entries (fig4a..fig4g, model1_shallow, model2_deep): read samples/knife.py's cache-path logic (do not edit it) to learn where caches live, then list which of the 9 exist and which are missing. Missing caches are NOT a gate failure IF the shipped knife.py/builder.py CLI path can regenerate them (running shipped code is allowed). fig4a-f are believed present; model1_shallow / model2_deep / fig4g must be CHECKED, not assumed.\n" +
  "7. The IMPRESSIONIST_DISPATCH additive template exists in gui_sample_library.py (anchors near lines 80, 409-417, 575-580, 615-644) and a prompt-entry set_text precedent exists near line 805.\n" +
  "8. The manifest carries per-atom plane/depth fields for the fig7/fig8 depth-stack atoms (spot-check 3 atoms in manifest.json).\n" +
  "Return feasible=false ONLY for absences that cannot be fixed within the hard constraints (missing inputs, broken venv stack, no claude CLI, no GPU, no system GTK).",
  {
    label: "feasibility-gate",
    phase: "Feasibility gate",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        feasible: { type: "boolean" },
        why: { type: "string" },
        npz_missing: { type: "array", items: { type: "string" } },
        gtk_version: { type: "string" },
        notes: { type: "string" }
      },
      required: ["feasible", "why", "npz_missing"]
    }
  }
);

if (!gate || !gate.feasible) {
  const why = gate ? gate.why : "feasibility-gate agent returned no result";
  log("Wave B.3 gate failed: " + why);
  return { status: "no_solution", why: "Precondition gate failed; no viable path within the hard constraints (no installs, shipped files frozen). Detail: " + why };
}
log("Gate passed. npz missing (regenerable): " + JSON.stringify(gate.npz_missing));

// ---------------------------------------------------------------------------
// Phase: Baseline freeze.
// ---------------------------------------------------------------------------
phase("Baseline freeze");

const baseline = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 0: freeze the baseline BEFORE anything changes.\n" +
  "1. mkdir -p '" + META + "' and '" + META + "/shipped_backup' and '" + META + "/tools'.\n" +
  "2. Compute SHA-256 of the 8 byte-frozen shipped files (samples/knife.py, builder.py, prompt_to_spec.py, perceptual_score.py, verify_all.py, verify_wave_b.py, verify_wave_b1.py, verify_wave_b2.py) and Write " + META + "/SHA_SNAPSHOT.json mapping project-relative path -> sha256. Also byte-copy each of the 8 files into " + META + "/shipped_backup/ (restoration insurance; this directory is read-only thereafter). ADDITIONALLY byte-copy samples/gui_sample_library.py into " + META + "/shipped_backup/ as a DIFF REFERENCE ONLY — it is deliberately NOT in the SHA snapshot (it legitimately receives additive hook blocks this wave); its backup exists so later phases can diff-confirm that gui edits are pure additions and restore shipped lines if one ever drifts.\n" +
  "3. From the project root run each of the four shipped verifiers with " + VENVPY + " (verify_all.py, verify_wave_b.py, verify_wave_b1.py, verify_wave_b2.py). ALL must exit 0 NOW; record exit codes.\n" +
  "4. nvidia-smi: confirm the GPU is usable. If another compute process occupies it, do NOT kill anything; just record it (builds queue serially behind it).\n" +
  "5. Ensure npz caches exist for ALL 9 slice-family entries (fig4a..g, model1_shallow, model2_deep). These were reported missing by the gate: " + JSON.stringify(gate.npz_missing) + ". Regenerate any missing ones ONLY by running shipped code paths (knife.py / builder.py CLI) with " + VENVPY + ", serially, never killing a Genesis build before ~120 s.\n" +
  "Return ok=false with why if any shipped verifier is non-green at baseline or a required cache cannot be produced via shipped paths.",
  {
    label: "baseline-freeze",
    phase: "Baseline freeze",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        why: { type: "string" },
        verifiers_green: { type: "boolean" },
        snapshot_path: { type: "string" },
        npz_ready: { type: "boolean" }
      },
      required: ["ok", "why", "verifiers_green", "npz_ready"]
    }
  }
);

if (!baseline || !baseline.ok) {
  const why = baseline ? baseline.why : "baseline-freeze agent returned no result";
  log("Baseline freeze failed: " + why);
  return { status: "no_solution", why: "Wave-start baseline is broken (shipped verifiers not green or slice-family caches unproducible) before any B.3 change; refusing to build on a red baseline. Detail: " + why };
}
log("Baseline frozen: verifiers green, SHA snapshot + shipped backups written, npz caches ready.");

// ---------------------------------------------------------------------------
// Phase: Crop repair and colormap (independent file sets -> parallel).
// ---------------------------------------------------------------------------
phase("Crop repair and colormap");

const cropPrompt =
  FRAME + "\n\n" +
  "Wave B.3 Phase 1: gt crop-box re-audit and repair. Consume " + PL + "/manifest.json + manifest_notes.md and the B.2 audit trail in " + ROOT + "/meta/build-rung-3-vl-wave-b-e6e8l8/ (OUTER_RECONFIRM_B2.json, IMPRESSIONIST_NOTES.md). Known flags: at least 2 fig8 model1 atoms are misregistered (score-header text contaminating the crop). Vivek's verdict: some of the final samples in the paper were snipped incorrectly; fig7/fig8 are the final-sample depth stacks, so audit those EXHAUSTIVELY; audit every other gt atom at overlay level.\n" +
  "Steps:\n" +
  "1. Write a small throwaway overlay tool (NEW file " + META + "/tools/overlay_boxes.py, run with " + VENVPY + ") that draws every gt atom's box_px onto its source figure from " + ROOT + "/extracted_figures/ and saves per-figure overlay images under " + META + "/audit_overlays/.\n" +
  "2. READ (vision) every overlay image against its figure. For fig7/fig8 inspect every single gt box individually (zoomed sub-overlays if needed). Decide corrected box_px for every misregistered box.\n" +
  "3. Revise the misregistered box_px values IN PLACE in " + PL + "/manifest.json. Classifications (gt|recon|apparatus|plot) are FROZEN; only boxes/crops may change. Before editing, Read samples/verify_wave_b2.py to confirm its manifest check is structural-only, so the in-place box edit cannot break it.\n" +
  "4. Re-snip EVERY gt atom crop from the (possibly revised) boxes into " + PL + "/crops_b3/ using the same filename scheme as crops_b2/, so all B.3 scoring consumes crops_b3 exclusively. NEVER touch " + PL + "/crops_b2/.\n" +
  "5. Append a revision_log to the manifest provenance block: for every changed box record original box, revised box, and the reason; also record that every gt atom was inspected (audit coverage statement).\n" +
  "6. Settle the fig7 aspect question: fig7 gt crops were ~34x17 px (2:1) for what should be a square cross-section of a cubic domain. Determine by inspection whether the printed thumbnails are genuinely non-square or those boxes were misregistered; fix accordingly; state the answer explicitly (the Phase-3 registration decomposition consumes it).\n" +
  "7. Re-run '" + VENVPY + " samples/verify_wave_b2.py' from the project root; it must still exit 0.\n" +
  "Return JSON: ok, boxes_revised (count), fig7_aspect_answer (one-paragraph engineering statement), why.";

const colormapPrompt =
  FRAME + "\n\n" +
  "Wave B.3 Phase 2: empirical colormap determination. Determine the colormap of the paper's gt slice panels EMPIRICALLY by sampling pixel values from the printed panels and/or colorbars in " + ROOT + "/extracted_figures/ (consult " + PL + "/manifest.json for which figure regions are gt slice panels). The fig4 family and the fig7/fig8 family may use different ramps; determine per family. Do NOT guess a named matplotlib colormap; CONSUME THE SAMPLED RAMP DIRECTLY as LUT file(s), median-filtering the ramp samples against JPEG ringing at print resolution.\n" +
  "Deliverables (all under " + META + "/): one or more LUT files (e.g. lut_fig4.npy, lut_fig78.npy, or one shared file if the families demonstrably match), an evidence image per family (sampled strip vs reconstructed ramp side by side), and COLORMAP_EVIDENCE.md documenting the determination with the evidence (where sampled, how filtered, family comparison verdict). Use " + VENVPY + " for all scripting (matplotlib is available in the venv; verify by import, never install). This md is a defined wave artifact, engineering framing, paper named only as '" + PAPER + "'.\n" +
  "Return JSON: ok, families (count of distinct ramps), lut_paths (absolute paths), why.";

const [cropRaw, cmapRaw] = await parallel([
  () => agent(cropPrompt, {
    label: "crop-reaudit-repair",
    phase: "Crop repair and colormap",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        boxes_revised: { type: "integer" },
        fig7_aspect_answer: { type: "string" },
        why: { type: "string" }
      },
      required: ["ok", "boxes_revised", "fig7_aspect_answer", "why"]
    }
  }),
  () => agent(colormapPrompt, {
    label: "colormap-determination",
    phase: "Crop repair and colormap",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        families: { type: "integer" },
        lut_paths: { type: "array", items: { type: "string" } },
        why: { type: "string" }
      },
      required: ["ok", "families", "lut_paths", "why"]
    }
  })
]);

let crop = cropRaw;
if (!crop || !crop.ok) {
  log("Crop re-audit needs one sequential retry: " + (crop ? crop.why : "task thrown/null"));
  crop = await agent(cropPrompt + "\n\nNOTE: a previous attempt did not complete cleanly (reason: " + (cropRaw ? cropRaw.why : "task error") + "). Inspect partial state in " + META + "/audit_overlays/ and " + PL + "/crops_b3/ first, then finish the job idempotently.", {
    label: "crop-reaudit-retry",
    phase: "Crop repair and colormap",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        boxes_revised: { type: "integer" },
        fig7_aspect_answer: { type: "string" },
        why: { type: "string" }
      },
      required: ["ok", "boxes_revised", "fig7_aspect_answer", "why"]
    }
  });
}

let cmap = cmapRaw;
if (!cmap || !cmap.ok) {
  log("Colormap determination needs one sequential retry: " + (cmap ? cmap.why : "task thrown/null"));
  cmap = await agent(colormapPrompt + "\n\nNOTE: a previous attempt did not complete cleanly (reason: " + (cmapRaw ? cmapRaw.why : "task error") + "). Inspect partial state in " + META + "/ first, then finish idempotently.", {
    label: "colormap-retry",
    phase: "Crop repair and colormap",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        families: { type: "integer" },
        lut_paths: { type: "array", items: { type: "string" } },
        why: { type: "string" }
      },
      required: ["ok", "families", "lut_paths", "why"]
    }
  });
}

const cropOk = !!(crop && crop.ok);
const cmapOk = !!(cmap && cmap.ok);
const fig7Answer = crop && crop.fig7_aspect_answer ? crop.fig7_aspect_answer : "UNRESOLVED by Phase 1 - re-derive from the overlays in " + META + "/audit_overlays/ before freezing the spec";
log("Crop repair ok=" + cropOk + " (boxes revised: " + (crop ? crop.boxes_revised : "?") + "); colormap ok=" + cmapOk + " (families: " + (cmap ? cmap.families : "?") + ")");

// ---------------------------------------------------------------------------
// Phase: Registration decomposition (formal-decompose, BEFORE any prep code).
// ---------------------------------------------------------------------------
phase("Registration decomposition");

const spec = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 3: v2 slice-registration metric-prep freeze. FIRST, use the /formal-decompose skill (Skill tool) on this problem BEFORE writing any prep code:\n" +
  "'Map a rendered flat in-plane elastic-modulus cross-section (known physical extent in cm, square pixels, white outside-domain background, empirical-LUT colors) onto a printed paper gt slice crop (small pixel box, possibly non-square, JPEG-degraded, unknown content offset) so that loss = 1 - SSIM is computed over registered content. Define: variables; the content-bbox alignment constraints; aspect handling; the physical-extent -> crop-frame affine; the common resampling grid; invariants; degenerate cases (tiny ~34x17 px source crops; upscaling order vs SSIM window size).'\n" +
  "Feed the decomposition these settled facts: (i) Phase-1 fig7 aspect finding: " + fig7Answer + " (ii) the baseline rubric is the frozen B.2 spec at " + ROOT + "/meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md (read it; EXTEND it, never edit it); (iii) repaired crops live in " + PL + "/crops_b3/; (iv) the empirical LUT evidence is " + META + "/COLORMAP_EVIDENCE.md.\n" +
  "THEN: (1) Write " + META + "/METRIC_SPEC_B3.md, the slice addendum whose mathematical core IS the skill's decomposition output, plus the per-atom-depth rule (depth-stack atoms render at the per-atom depth recorded in the manifest plane field) and the LUT reference. (2) Implement the additive preprocess-variant module " + ROOT + "/samples/slice_prep_v2.py implementing exactly that spec (importable functions + small CLI self-test). samples/perceptual_score.py stays byte-identical; its skimage SSIM core gets imported/reused by downstream drivers, never modified.\n" +
  "Return JSON: ok, spec_path, module_path, why.",
  {
    label: "formal-decompose-registration",
    phase: "Registration decomposition",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        spec_path: { type: "string" },
        module_path: { type: "string" },
        why: { type: "string" }
      },
      required: ["ok", "why"]
    }
  }
);
const specOk = !!(spec && spec.ok);
log("Registration decomposition ok=" + specOk);

// ---------------------------------------------------------------------------
// Phase: Meshless renderer.
// ---------------------------------------------------------------------------
phase("Meshless renderer");

const meshless = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 4: write " + ROOT + "/samples/meshless.py, a NEW lean module (NO Genesis import) rendering FLAT in-plane meshless cross-section views matching the paper's gt slice-panel idiom. Approach: direct field rasterizer, no 3D camera. Read samples/knife.py (without editing) to confirm the exact npz cache keys (vertices/tets/emap or actual names) and cache paths, and read " + META + "/METRIC_SPEC_B3.md for the physical-extent conventions.\n" +
  "UNCERTAINTY GATE (mandatory): if you are not fully certain of the exact pyvista 0.48.4 API semantics for interpolating a per-tet (cell) modulus field onto arbitrary in-plane probe points (probe filter / sample / cell_data_to_point_data option names and behavior), use the /niche-library-research skill on those pyvista APIs FIRST, before writing the interpolation code. Do not guess API parameters; a scipy Delaunay/point-in-tet barycentric fallback is acceptable if research shows it is more robust.\n" +
  "Requirements: (a) normal-on flat 2D in-plane modulus map (NOT an oblique 3D clip), smooth/meshless appearance: no tet facet edges, no wireframe; (b) clip plane AND DEPTH fully parameterizable so fig7/fig8 depth-stack atoms can render at the per-atom depth recorded in the manifest plane field (10-14 distinct depths, never one preset); (c) colors strictly via the empirical LUT file(s) under " + META + "/ (paper-matched, documented in COLORMAP_EVIDENCE.md); (d) the SCORED frame contains NO scalar bar, no title, no axis ink; provide a separate --display variant with a legend for the GUI; (e) white outside-domain background; proper physical scaling so slice_prep_v2 can register it. CLI: '" + VENVPY + " samples/meshless.py --entry <name> --plane <spec> --depth <cm> --out <png> [--display]' (flag names may vary; document them in --help).\n" +
  "DEPTH CONVENTION: working hypothesis z_plane = H - d (depth d measured down from the top contact face; model 1 inclusion center 0.25 cm deep, model 2 about 0.75 cm). CONFIRM against inclusion visibility across the printed fig7/fig8 depth stacks (render a depth sweep, compare visually to the printed stacks via Read) BEFORE freezing; record the confirmation with evidence in " + META + "/MESHLESS_NOTES.md.\n" +
  "Smoke test: render at least one fig4 slice and one fig7 depth atom; Read the output PNGs to confirm flat in-plane appearance, LUT colors, clean frame.\n" +
  "Return JSON: ok, module_path, depth_convention (one sentence), why.",
  {
    label: "meshless-renderer",
    phase: "Meshless renderer",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        module_path: { type: "string" },
        depth_convention: { type: "string" },
        why: { type: "string" }
      },
      required: ["ok", "why"]
    }
  }
);
const meshlessOk = !!(meshless && meshless.ok);
log("Meshless renderer ok=" + meshlessOk + (meshless && meshless.depth_convention ? " | depth: " + meshless.depth_convention : ""));

// ---------------------------------------------------------------------------
// Phase: Slice re-score and scoreboard v3.
// ---------------------------------------------------------------------------
phase("Slice re-score and scoreboard v3");

const rescore = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 5: slice calibration pilot, full slice re-score, scoreboard v3. All scoring runs from the project root with " + VENVPY + ". Write a NEW driver script (" + META + "/tools/rescore_slices_b3.py) instead of hand-looping; it reuses samples/perceptual_score.py's skimage SSIM core unmodified (import, never edit), samples/slice_prep_v2.py for the v2 registration prep, and samples/meshless.py for renders.\n" +
  "1. CALIBRATION PILOT (the designed detector for SSIM meaningfulness at ~34 px source crops): a matched pilot (meshless render of an entry vs its OWN repaired crop from " + PL + "/crops_b3/) and a deliberately mismatched pilot (same render vs a DIFFERENT entry's crop) under the v2 prep. Save pilot artifacts to " + PL + "/pilot_b3/. Record both losses; matched must beat mismatched with clear separation, and this pair becomes the scoreboard's new slice-family calibration row.\n" +
  "2. RE-SCORE every slice-family gt atom enumerated from " + PL + "/manifest.json (derive the exact atom set from the manifest family/plane fields; do not hardcode a count). Per atom: meshless render at the PER-ATOM manifest depth (fig7/fig8 depth stacks span 10-14 distinct depths, never one preset), v2 prep, loss = 1 - SSIM, then bounded refinement of nuisance parameters (depth/extent/registration) of AT MOST 5 rounds per atom keeping the best, mirroring B.2's bounded camera refinement. Renders -> " + PL + "/renders_b3/, prep fragments -> " + PL + "/fragments_b3/.\n" +
  "3. COMPOSE per-atom comparison images: meshless render LEFT | repaired crops_b3 crop RIGHT | header carrying the v2 loss value and the v2 metric definition line -> " + PL + "/atoms_b3/atom_*.png. Do NOT touch the root B.2 atom_*.png files.\n" +
  "4. SCOREBOARD v3: FIRST byte-copy " + PL + "/scoreboard.json -> " + PL + "/scoreboard_b2_archive.json and " + PL + "/scoreboard.md -> " + PL + "/scoreboard_b2_archive.md (archive BEFORE any overwrite). Read samples/verify_wave_b2.py to learn exactly what its checks assert about scoreboard content, then write v3 scoreboard.json + scoreboard.md as a backward-compatible SUPERSET: every B.2 atom row carried over bit-identical, the frozen B.2 METRIC_LINE and B.2 calibration retained verbatim, the 3D-scatter family scores AS-IS (impressionist already matches at grade - do NOT re-score them), NEW keys (atoms_v3, calibration_slice_v2, metric_v2) for the slice family, and an honest engineering reading of what moved and what remains (which atoms improved vs the B.2 0.64-1.10 anticorrelated band, which still lag, and the mechanical reason). Then re-run '" + VENVPY + " samples/verify_wave_b2.py'; it must still exit 0.\n" +
  "Continuum-mechanics framing throughout; the paper is named only as '" + PAPER + "'.\n" +
  "Return JSON: ok, atoms_scored, best_slice_loss, matched_pilot, mismatched_pilot, why.",
  {
    label: "slice-rescore-scoreboard-v3",
    phase: "Slice re-score and scoreboard v3",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        atoms_scored: { type: "integer" },
        best_slice_loss: { type: "number" },
        matched_pilot: { type: "number" },
        mismatched_pilot: { type: "number" },
        why: { type: "string" }
      },
      required: ["ok", "why"]
    }
  }
);
const rescoreOk = !!(rescore && rescore.ok);
log("Slice re-score ok=" + rescoreOk + (rescore && rescore.ok ? " | atoms=" + rescore.atoms_scored + " best=" + rescore.best_slice_loss + " pilot " + rescore.matched_pilot + " vs " + rescore.mismatched_pilot : ""));

// ---------------------------------------------------------------------------
// Phase: AI sample generation (headless first).
// ---------------------------------------------------------------------------
phase("AI sample generation");

const ai = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 6: write " + ROOT + "/samples/ai_suggest.py (NEW module) and verify it for REAL, headlessly. Read samples/prompt_to_spec.py around lines 290-330 first and copy its EXACT shipped claude -p invocation pattern (env-scrubbed subprocess, model choice, flags) - that file is byte-frozen, reuse the pattern in your new module.\n" +
  "Module contract: (1) single mode calls claude -p with a creative-brief instruction to emit ONE novel sample description distinct from existing library entries; build the diversity context by passing the current entry list (enumerate samples/specs/ and use samples/library_meta.py category semantics: customs are the deletable category, benchmarks protected). (2) Bounded retry (max 3) if a generated prompt fails the existing spec validation; surface a clean error after that, never an infinite loop. (3) '--batch N --build' chains the EXISTING spec -> validate -> build -> knife flow by running the shipped modules as-is, STRICTLY SERIALLY: one GPU, one Genesis build at a time, first kernel compile ~22 s, never kill a build before ~120 s; every entry lands in the CUSTOM category with a build_log.json record and zero NaNs. (4) CLI shape: '" + VENVPY + " samples/ai_suggest.py' for one suggestion (prints the prompt text), plus '--build' to also build it, plus '--batch N --build' for the serial batch.\n" +
  "REAL VERIFICATION (mandatory, GPU): check nvidia-smi first; then run ONE single AI-suggested entry end-to-end (suggest -> spec -> validate -> build -> knife) AND one real batch of 2 (batch default in the GUI stays 5; 2 here keeps GPU time sane). Confirm all three new entries appear in samples/build_log.json with zero NaNs and the CUSTOM category.\n" +
  "Return JSON: ok, single_entry (name), batch_entries (names), nans_found, why.",
  {
    label: "ai-suggest-module",
    phase: "AI sample generation",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        single_entry: { type: "string" },
        batch_entries: { type: "array", items: { type: "string" } },
        nans_found: { type: "boolean" },
        why: { type: "string" }
      },
      required: ["ok", "why"]
    }
  }
);
const aiOk = !!(ai && ai.ok);
log("AI suggestion pathway ok=" + aiOk + (ai && ai.ok ? " | single=" + ai.single_entry + " batch=" + JSON.stringify(ai.batch_entries) : ""));

// ---------------------------------------------------------------------------
// Phase: GUI hooks (additive only).
// ---------------------------------------------------------------------------
phase("GUI hooks");

const gui = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 7: additive hooks in samples/gui_sample_library.py. CARDINAL: additive blocks ONLY - never modify or delete a shipped line. Read the shipped IMPRESSIONIST_DISPATCH template first (module-level constant near line 80; dispatch branch 409-417; checkbox wiring 575-580; background-job render with cached PNG 615-644) and the voice-path prompt_entry.set_text precedent near line 805 - mirror that exact pattern.\n" +
  "UNCERTAINTY GATE (mandatory): if you are not fully certain of GTK CheckButton 'toggled' cross-untoggle semantics (recursion guards when handler A untoggles B and vice versa) for the additive mutual-exclusion block, use the /niche-library-research skill on the GTK 3 CheckButton/ToggleButton signal API FIRST.\n" +
  "Hooks to add:\n" +
  "(i) MESHLESS_DISPATCH module-level constant + a 'Meshless' Gtk.CheckButton placed NEXT TO the existing 'Impressionist' one + one dispatch branch + a background-job render via '" + VENVPY + " samples/meshless.py' (display variant for the GUI) with cached PNG. Impressionist/Meshless are mutually exclusive via cross-untoggle handlers living ENTIRELY in the new block; document in a code comment that this is the cheapest additive UX (a Gtk radio group would require touching shipped lines, which is forbidden).\n" +
  "(ii) 'AI suggestion' Gtk.Button next to the existing prompt box: on click, subprocess '" + VENVPY + " samples/ai_suggest.py' in the background, then POPULATE the existing text box with the generated prompt via set_text (visible to Vivek - he watches the AI fill his own input), then trigger the EXISTING generate path automatically. Auto-build past the modal tag dialog via a NEW additive save helper that supplies an AI tag WITHOUT the dialog, chained through the existing busy_proc/done serialization so Genesis builds stay serial.\n" +
  "(iii) 'AI batch' Gtk.Button + Gtk.SpinButton (default 5, range 1-20): N suggestions generated and built SERIALLY through the same chain, progress narrated in the GUI log pane.\n" +
  "Tests (in order):\n" +
  "1. Diff discipline: confirm via diff against " + META + "/shipped_backup/ that gui edits are pure additions (no shipped line modified or deleted).\n" +
  "2. Headless construction test under SYSTEM python3 - read samples/verify_wave_b2.py to mirror its exact headless GUI-construction check; it must pass.\n" +
  "3. Live screenshot: check first whether any gui_sample_library.py process is already running (leave any pre-existing one alone - it is Vivek's). Launch a fresh GUI with 'DISPLAY=:1 python3 samples/gui_sample_library.py' (SYSTEM python3, never the venv), wait for the window, screenshot showing the Meshless checkbox + both AI buttons using an existing tool (import/scrot/gnome-screenshot/xwd - whichever is installed, NO new installs) -> " + META + "/gui_b3_screenshot.png. If cheap, also tick Meshless on a slice entry and screenshot the rendered view -> " + META + "/gui_b3_meshless_view.png. Then cleanly terminate ONLY the GUI process you launched.\n" +
  "Also run the four shipped verifiers again; all must still exit 0.\n" +
  "Return JSON: ok, hooks_added (names), screenshot_path, preexisting_gui_running, why.",
  {
    label: "gui-additive-hooks",
    phase: "GUI hooks",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        hooks_added: { type: "array", items: { type: "string" } },
        screenshot_path: { type: "string" },
        preexisting_gui_running: { type: "boolean" },
        why: { type: "string" }
      },
      required: ["ok", "why"]
    }
  }
);
const guiOk = !!(gui && gui.ok);
log("GUI hooks ok=" + guiOk + (gui && gui.screenshot_path ? " | screenshot: " + gui.screenshot_path : ""));

// ---------------------------------------------------------------------------
// Phase: Verify loop (bounded; targets pre-delivery green: checks a-g).
// ---------------------------------------------------------------------------
phase("Verify loop");

const phaseOutcomes = {
  crop: { ok: cropOk, why: crop ? crop.why : "null" },
  colormap: { ok: cmapOk, why: cmap ? cmap.why : "null" },
  registration_spec: { ok: specOk, why: spec ? spec.why : "null" },
  meshless: { ok: meshlessOk, why: meshless ? meshless.why : "null" },
  rescore: { ok: rescoreOk, why: rescore ? rescore.why : "null" },
  ai_suggest: { ok: aiOk, why: ai ? ai.why : "null" },
  gui: { ok: guiOk, why: gui ? gui.why : "null" }
};

const CRITERIA =
  "verify_wave_b3.py machine-checks: (a) samples/meshless.py imports cleanly under " + VENVPY + " and CLI-renders a flat in-plane slice at a named plane+depth with the documented paper-matched LUT and a clean scored frame (no scalar bar/title/axis ink); (b) MESHLESS_DISPATCH hook present in gui_sample_library.py, edits purely additive vs " + META + "/shipped_backup/gui baseline is NOT applicable (gui is not in the 8-file snapshot) - instead assert hook presence AND that the GUI constructs headlessly under system python3; (c) manifest provenance revision_log present, all flagged misregistered boxes repaired, re-snipped crops on disk in " + PL + "/crops_b3/; (d) every slice-family gt atom has a composed v3 image in " + PL + "/atoms_b3/, scoreboard v3 JSON+md exist, " + PL + "/scoreboard_b2_archive.json and .md exist, the slice-family calibration row is included, and all B.2 atom rows are carried over bit-identical; (e) at least one AI-suggested custom entry plus a batch of >=2 present in samples/build_log.json with zero NaNs, CUSTOM category; (f) Meshless checkbox + both AI buttons present as additive blocks, screenshot evidence file(s) on disk under " + META + "/; (g) verify_all.py, verify_wave_b.py, verify_wave_b1.py, verify_wave_b2.py all exit 0 (run as subprocesses) AND their files plus the other 4 snapshot files are SHA-256 byte-identical to " + META + "/SHA_SNAPSHOT.json; (h) " + META + "/DELIVERY_RECEIPT.json exists and records the SendUserFile proactive delivery (files list + status). The verifier MUST support a --skip-delivery-check flag that omits ONLY check (h) for pre-delivery iteration; the no-flag default runs all of (a)-(h).";

let done = false;
let n = 0;
let lastReason = "first pass: verifier not yet written";
const CAP = 8;

while (!done && n < CAP) {
  n++;
  if (n === 1) {
    await agent(
      FRAME + "\n\n" +
      "Wave B.3 Phase 8, iteration 1: write " + ROOT + "/samples/verify_wave_b3.py (NEW file; the four shipped verifiers stay byte-frozen). Model its structure and tone on samples/verify_wave_b2.py (read it first). " + CRITERIA + "\n" +
      "Phase outcome summary from the build phases (anything marked ok=false is YOURS to finish before green is possible): " + JSON.stringify(phaseOutcomes) + "\n" +
      "After writing the verifier, run \"cd '" + ROOT + "' && " + VENVPY + " samples/verify_wave_b3.py --skip-delivery-check\" and fix failures by completing/correcting B.3 artifacts and NEW modules only. If a shipped file ever drifted, restore it byte-identical from " + META + "/shipped_backup/. Genesis builds (if any are needed to finish check e) stay serial, never killed before ~120 s.",
      { label: "verify-b3-write-and-fix-1", phase: "Verify loop" }
    );
  } else {
    await agent(
      FRAME + "\n\n" +
      "Wave B.3 Phase 8, fix iteration " + n + " of " + CAP + ". The pre-delivery verification is NOT green. Evaluator reason from the last run: " + lastReason + "\n" +
      "Target: " + CRITERIA + "\n" +
      "Phase outcome summary: " + JSON.stringify(phaseOutcomes) + "\n" +
      "Do the NEXT focused fix only (smallest change that addresses the first failing check), then re-run \"cd '" + ROOT + "' && " + VENVPY + " samples/verify_wave_b3.py --skip-delivery-check\" plus any shipped verifier the fix could touch. Fix B.3 artifacts and NEW modules only; restore any drifted shipped file byte-identical from " + META + "/shipped_backup/. If the verifier itself asserts something stricter than the criteria above, correct the verifier (it is a NEW file); never weaken a check below the stated criteria.",
      { label: "verify-b3-fix-" + n, phase: "Verify loop" }
    );
  }

  const v = await agent(
    "You are the EVALUATOR for Wave B.3 pre-delivery green. From the project root (\"cd '" + ROOT + "'\"), run, capturing exit codes: (1) " + VENVPY + " samples/verify_wave_b3.py --skip-delivery-check; (2) " + VENVPY + " samples/verify_all.py; (3) " + VENVPY + " samples/verify_wave_b.py; (4) " + VENVPY + " samples/verify_wave_b1.py; (5) " + VENVPY + " samples/verify_wave_b2.py; (6) sha256sum of the 8 files listed in " + META + "/SHA_SNAPSHOT.json compared against the snapshot values. Report met=true ONLY if commands (1)-(5) ALL exit 0 AND every SHA in check (6) matches. In reason, quote the FIRST failing check's verifier output verbatim (or 'all green'). Judge based ONLY on what these commands actually print - no charity.",
    {
      label: "verify-b3-eval-" + n,
      phase: "Verify loop",
      schema: {
        type: "object",
        additionalProperties: false,
        properties: { met: { type: "boolean" }, reason: { type: "string" } },
        required: ["met", "reason"]
      }
    }
  );
  done = !!(v && v.met);
  lastReason = v ? v.reason : "evaluator agent returned no result";
  log("Verify loop " + n + "/" + CAP + ": met=" + done + " | " + lastReason);
}

if (!done) {
  return {
    status: "no_solution",
    why: "Wave B.3 could not reach pre-delivery green within " + CAP + " bounded fix iterations. Last evaluator reason: " + lastReason + ". Phase outcomes: " + JSON.stringify(phaseOutcomes) + ". Partial artifacts live under " + META + "/ and " + PL + "/{crops_b3,renders_b3,atoms_b3,fragments_b3,pilot_b3}/; shipped files remain byte-frozen (verified against " + META + "/SHA_SNAPSHOT.json), so the B.2 state is intact."
  };
}

// ---------------------------------------------------------------------------
// Phase: Delivery (SendUserFile proactive) + final full verification.
// ---------------------------------------------------------------------------
phase("Delivery");

const delivery = await agent(
  FRAME + "\n\n" +
  "Wave B.3 Phase 9: delivery + receipt + final full green.\n" +
  "1. Select the delivery set: " + PL + "/scoreboard.md (v3), the 2-3 most informative meshless-vs-paper comparison images from " + PL + "/atoms_b3/ (include at least one fig7 or fig8 depth-stack atom), and the GUI screenshot " + (gui && gui.screenshot_path ? gui.screenshot_path : META + "/gui_b3_screenshot.png") + ".\n" +
  "2. Send ALL of them in ONE SendUserFile call with status='proactive' and a caption summarizing, in engineering terms: slice-family v2 loss movement (best/median vs the B.2 0.64-1.10 band), the calibration separation (matched " + (rescore && typeof rescore.matched_pilot === "number" ? rescore.matched_pilot : "(see scoreboard)") + " vs mismatched " + (rescore && typeof rescore.mismatched_pilot === "number" ? rescore.mismatched_pilot : "(see scoreboard)") + "), and the new GUI controls (Meshless checkbox, AI suggestion, AI batch). Telegram tools are NOT exposed - do not attempt them.\n" +
  "3. Check with ps whether any gui_sample_library.py process is currently running (the wave spec mentioned PID 622208, which may be stale - verify, handle both states).\n" +
  "4. IMMEDIATELY after the SendUserFile call, Write " + META + "/DELIVERY_RECEIPT.json recording: the delivered file list, status 'proactive', the caption, gui_process_state ('running pid N' or 'not running'), and the relaunch note for Vivek: close any open Sample Library window, then from the project root run DISPLAY=:1 python3 samples/gui_sample_library.py (SYSTEM python3, never .venv/bin/python - cairo/GTK are system packages) to pick up the new Meshless checkbox + AI buttons.\n" +
  "5. Run \"cd '" + ROOT + "' && " + VENVPY + " samples/verify_wave_b3.py\" with NO flag - the full (a)-(h) run must now exit 0. If the delivery-receipt check fails on format only, fix the receipt (or the receipt-parsing in the NEW verifier - never a shipped file) and re-run; at most 3 attempts.\n" +
  "Return JSON: ok, delivered_files, gui_running, final_verifier_exit0, why.",
  {
    label: "delivery-and-receipt",
    phase: "Delivery",
    schema: {
      type: "object",
      additionalProperties: false,
      properties: {
        ok: { type: "boolean" },
        delivered_files: { type: "array", items: { type: "string" } },
        gui_running: { type: "boolean" },
        final_verifier_exit0: { type: "boolean" },
        why: { type: "string" }
      },
      required: ["ok", "delivered_files", "gui_running", "final_verifier_exit0", "why"]
    }
  }
);

// Final full-criterion confirmation, small bounded repair loop (receipt-side only).
let fullGreen = !!(delivery && delivery.ok && delivery.final_verifier_exit0);
let m = 0;
let finalReason = delivery ? delivery.why : "delivery agent returned no result";
const FINAL_CAP = 3;
while (!fullGreen && m < FINAL_CAP) {
  m++;
  await agent(
    FRAME + "\n\n" +
    "Wave B.3 final repair " + m + " of " + FINAL_CAP + ": the FULL stopping criterion (\"cd '" + ROOT + "' && " + VENVPY + " samples/verify_wave_b3.py\" exits 0, all checks a-h including the delivery receipt) is not yet green. Last reason: " + finalReason + ". If the SendUserFile delivery itself never happened, perform it now (status='proactive', files: " + PL + "/scoreboard.md, 2-3 atoms_b3 images, the GUI screenshot under " + META + "/) and write/repair " + META + "/DELIVERY_RECEIPT.json. Fix B.3 artifacts and NEW modules only; shipped files stay byte-identical to " + META + "/shipped_backup/. Then re-run the unflagged verifier.",
    { label: "final-repair-" + m, phase: "Delivery" }
  );
  const fv = await agent(
    "FINAL EVALUATOR: from \"cd '" + ROOT + "'\" run " + VENVPY + " samples/verify_wave_b3.py (NO flags) and the four shipped verifiers, plus the SHA comparison against " + META + "/SHA_SNAPSHOT.json. met=true ONLY if everything exits 0 and SHAs match. Quote the first failure verbatim in reason, or 'all green'.",
    {
      label: "final-eval-" + m,
      phase: "Delivery",
      schema: {
        type: "object",
        additionalProperties: false,
        properties: { met: { type: "boolean" }, reason: { type: "string" } },
        required: ["met", "reason"]
      }
    }
  );
  fullGreen = !!(fv && fv.met);
  finalReason = fv ? fv.reason : "final evaluator returned no result";
  log("Final check " + m + "/" + FINAL_CAP + ": met=" + fullGreen + " | " + finalReason);
}

if (!fullGreen) {
  return {
    status: "no_solution",
    why: "Wave B.3 reached pre-delivery green (checks a-g) but the full criterion including the delivery receipt could not be closed within " + FINAL_CAP + " bounded attempts. Last reason: " + finalReason + ". All build artifacts are on disk (scoreboard v3 at " + PL + "/scoreboard.md, atoms at " + PL + "/atoms_b3/, B.2 archived at " + PL + "/scoreboard_b2_archive.*) and shipped files remain byte-frozen."
  };
}

// ---------------------------------------------------------------------------
// SUCCESS: clean ready screen (the only human action is the live checkpoint).
// ---------------------------------------------------------------------------
const guiState = delivery && delivery.gui_running
  ? "An old Sample Library window IS currently open - close it first; it predates the new hooks."
  : "No Sample Library window is currently running.";

const relaunch = 'cd "' + ROOT + '" && DISPLAY=:1 python3 samples/gui_sample_library.py';

const screen = [
  "==================== WAVE B.3 - READY ====================",
  "Slice-family validation gap closed + AI-originated sample",
  "generation shipped. Stopping criterion green:",
  "  .venv/bin/python samples/verify_wave_b3.py -> exit 0 (checks a-h)",
  "  + all four shipped verifiers green, byte-identical to the wave-start snapshot.",
  "",
  "Already delivered to you (proactive): scoreboard v3, sample",
  "meshless-vs-paper atoms, and the GUI screenshot.",
  "  Scoreboard v3: perceptual_loss/scoreboard.md  (B.2 archived at scoreboard_b2_archive.*)",
  "  Slice spec:    meta/build-rung-3-vl-wave-b-rkek7z/METRIC_SPEC_B3.md",
  "  Colormap:      meta/build-rung-3-vl-wave-b-rkek7z/COLORMAP_EVIDENCE.md",
  "",
  "ONE action for the live checkpoint (single paste):",
  "  " + relaunch,
  "(" + guiState + " System python3, not .venv - cairo/GTK are system",
  " packages. The relaunched GUI has the Meshless checkbox next to",
  " Impressionist, the AI suggestion button, and AI batch with spin count.)",
  "=========================================================="
].join("\n");

log(screen);

return {
  status: "done",
  screen: screen,
  minimal_human_action: "Paste once: " + relaunch + "  (close any old Sample Library window first), then review scoreboard v3 and the new Meshless/AI controls live."
};
