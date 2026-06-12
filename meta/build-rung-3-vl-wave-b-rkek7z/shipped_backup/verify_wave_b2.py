"""verify_wave_b2 — the rung 3-vL Wave B.2 stopping-criterion verifier.

One job: assert the Wave-B.2 deliverables EXACTLY, from artifacts on disk,
with a printed per-check report. Exit 0 iff every check passes, else 1.
PURE DISK asserts + subprocess runs of the three SHIPPED verifiers (which
this script composes around and NEVER edits): no GPU work, no network, no
Genesis import, no fresh renders. Source paper referenced throughout as
Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

Asserted, items (a)-(f) (PLAN stopping criterion, this wave's meta dir):
  (a) perceptual_loss/manifest.json exists and covers ALL 15 figures
      extracted_figures/tactile_elastography_fig1..15.png; every subplot
      carries a classification in {gt, recon, apparatus, plot}, a page
      citation resolved against the per-page raw text
      (tactile_elastography_reconstruction/tactile_elastography_pageN_raw.txt
      must exist AND contain "Fig. N"), and an in-bounds pixel crop box
      [x0,y0,x1,y1]. Every gt subplot carries a mapping record: either a
      library-entry id (spec JSON on disk) PLUS matched camera parameters
      (camera_final with concrete impressionist az/el/zoom or a knife
      preset, render PNG on disk), or — per the manifest's own contract —
      an explicit WITHHELD record (entry null + written justification:
      "mapping withheld"/"no buildable counterpart"). Promoted vs withheld
      counts are reconciled against the manifest coverage block and the
      scoreboard totals; nothing is silently skipped.
  (b) every gt-classified atom promoted to scoring has a composed
      comparison image perceptual_loss/atom_fig<N>_<id>_<entry>.png whose
      header embeds the loss value + the FROZEN metric definition. Proven
      by deterministic pixel-exact recomposition: compose_atom (the frozen
      composer, samples/perceptual_score.py) is re-run on the recorded
      render + crop + loss + METRIC_LINE and the result must equal the
      on-disk atom pixel-for-pixel — the header text (loss, metric line)
      and both panels are thereby machine-verified, no OCR. TARGET-LEAKAGE
      assertion: the set of atom_*.png files equals exactly the promoted
      gt atom set (so withheld gt subplots have NO atom), and ZERO
      recon-classified subplot ids appear in the scoreboard — recon panels
      are the source inverse solver's OUTPUT, reserved as the future 5a
      baseline report card, never scoring targets.
  (c) perceptual_loss/scoreboard.json + scoreboard.md exist with
      per-sample scores (one row per promoted atom, loss finite in [0,2],
      bit-equal to the per-atom fragment record), the matched-vs-mismatched
      calibration row (floor < scale, separation = scale - floor), and a
      record of WHICH metric was used with its definition (must equal the
      frozen METRIC_LINE; the markdown carries the definition verbatim,
      the calibration numbers, and every per-atom key + loss).
  (d) meta/build-rung-3-vl-wave-b-e6e8l8/OUTER_RECONFIRM_B2.json exists
      and records tet-volume-vs-analytic agreement (relative error
      recomputed here from the recorded volumes, within the recorded
      tolerance) and zero NaNs for BOTH fig4e_cylinder_hole_inclusion and
      sphere_demo.
  (e) samples/verify_all.py, samples/verify_wave_b.py,
      samples/verify_wave_b1.py are byte-identical (sha256) to the
      snapshot meta/build-rung-3-vl-wave-b-e6e8l8/SHIPPED_VERIFIER_SHAS_B2.txt
      AND all three still exit 0 when run as subprocesses of the pinned
      .venv interpreter from the project root.
  (f) samples/impressionist.py imports cleanly under .venv/bin/python
      (importlib.util in a subprocess), the impressionist dispatch hook
      string IMPRESSIONIST_DISPATCH is present in
      samples/gui_sample_library.py, and both-mode (Normal + Impressionist)
      screenshots exist in perceptual_loss/mode_evidence/ for at least 2
      benchmark entries, each file > 10 KB.

Paths resolve relative to the project root (= parent of the samples/ dir
containing this script), so it works from any cwd:
  cd "<project-root>" && .venv/bin/python samples/verify_wave_b2.py

Environment pin note: the (b) recomposition equality is exact on the pinned
.venv (PIL + DejaVu fonts); the venv is pinned by the wave's no-pip rule.
This verifier writes nothing except files in a tempfile.TemporaryDirectory.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
VENV_PY = ROOT / ".venv" / "bin" / "python"
PL = ROOT / "perceptual_loss"
META = ROOT / "meta" / "build-rung-3-vl-wave-b-e6e8l8"
FIG_DIR = ROOT / "extracted_figures"
RAW_DIR = ROOT / "tactile_elastography_reconstruction"

CLASSES = {"gt", "recon", "apparatus", "plot"}
WITHHELD_MARKERS = ("mapping withheld", "no buildable")
CAMERA_MODES = {"impressionist", "normal_knife_preset"}
SHIPPED = ["samples/verify_all.py", "samples/verify_wave_b.py",
           "samples/verify_wave_b1.py"]
HOOK_STRING = "IMPRESSIONIST_DISPATCH"
MIN_SCREENSHOT_BYTES = 10 * 1024
MIN_MODE_PAIRS = 2


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def _load_json(path, fails, label):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        fails.append(f"{label}: missing file {path}")
    except (json.JSONDecodeError, OSError) as exc:
        fails.append(f"{label}: unreadable/unparseable {path}: {exc}")
    return None


def _manifest_gt_split(manifest):
    """-> (promoted, withheld): promoted = [(fig_n, subplot)], withheld same."""
    promoted, withheld = [], []
    for fig in manifest.get("figures", []):
        for sp in fig.get("subplots", []):
            if sp.get("class") != "gt":
                continue
            if sp.get("mapping", {}).get("entry"):
                promoted.append((fig["figure"], sp))
            else:
                withheld.append((fig["figure"], sp))
    return promoted, withheld


def _recon_ids(manifest):
    return {(fig["figure"], sp["id"])
            for fig in manifest.get("figures", [])
            for sp in fig.get("subplots", []) if sp.get("class") == "recon"}


# --------------------------------------------------------------------------
# (a) manifest coverage: 15 figures, classifications, citations, boxes,
#     gt mapping records (library-entry id + matched camera | withheld)
# --------------------------------------------------------------------------
def check_a(manifest):
    fails, info = [], []
    if manifest is None:
        return ["manifest.json missing or unparseable"], info

    figures = manifest.get("figures", [])
    seen = sorted(f.get("figure") for f in figures)
    if seen != list(range(1, 16)):
        fails.append(f"figure coverage != 1..15 exactly once: {seen}")

    n_sub, class_counts = 0, {}
    for fig in figures:
        n = fig.get("figure")
        tag = f"fig{n}"
        expected_file = f"tactile_elastography_fig{n}.png"
        if fig.get("file") != expected_file:
            fails.append(f"{tag}: file is {fig.get('file')!r}, "
                         f"expected {expected_file!r}")
        if not (FIG_DIR / expected_file).is_file():
            fails.append(f"{tag}: {FIG_DIR / expected_file} missing on disk")

        size = fig.get("size_px")
        if not (isinstance(size, list) and len(size) == 2
                and all(isinstance(v, int) and v > 0 for v in size)):
            fails.append(f"{tag}: bad size_px {size}")
            size = None

        # page citation against the per-page raw text
        cites = fig.get("page_citations", {})
        cap = cites.get("caption_page_pdf")
        pages = [cap] + list(cites.get("mention_pages_pdf", []))
        if not (isinstance(cap, int) and cap >= 1):
            fails.append(f"{tag}: caption_page_pdf invalid: {cap!r}")
        for p in pages:
            raw = RAW_DIR / f"tactile_elastography_page{p}_raw.txt"
            if not (isinstance(p, int) and raw.is_file()):
                fails.append(f"{tag}: cited page {p!r} has no raw text {raw}")
        if isinstance(cap, int):
            raw = RAW_DIR / f"tactile_elastography_page{cap}_raw.txt"
            if raw.is_file() and f"Fig. {n}" not in raw.read_text(
                    errors="replace"):
                fails.append(f"{tag}: caption page {cap} raw text does not "
                             f"mention 'Fig. {n}'")

        subplots = fig.get("subplots", [])
        if not subplots:
            fails.append(f"{tag}: no subplots recorded")
        ids = [sp.get("id") for sp in subplots]
        if len(ids) != len(set(ids)):
            fails.append(f"{tag}: duplicate subplot ids")
        for sp in subplots:
            n_sub += 1
            sid = f"{tag}/{sp.get('id')}"
            cls = sp.get("class")
            class_counts[cls] = class_counts.get(cls, 0) + 1
            if cls not in CLASSES:
                fails.append(f"{sid}: classification {cls!r} not in "
                             f"{sorted(CLASSES)}")
            box = sp.get("box_px")
            if not (isinstance(box, list) and len(box) == 4
                    and all(isinstance(v, (int, float)) for v in box)):
                fails.append(f"{sid}: bad crop box {box}")
            elif size is not None:
                x0, y0, x1, y1 = box
                if not (0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1]):
                    fails.append(f"{sid}: crop box {box} out of bounds "
                                 f"for size_px {size}")
            if cls == "gt":
                fails.extend(_check_gt_mapping(sid, sp))

    promoted, withheld = _manifest_gt_split(manifest)
    info.append(f"15 figures, {n_sub} subplots; class counts {class_counts}")
    info.append(f"gt mapping records: {len(promoted)} promoted "
                f"(entry + matched camera), {len(withheld)} withheld "
                f"(explicit written justification, NOT scoring targets)")

    cov = manifest.get("coverage", {})
    if cov.get("subplot_total") != n_sub:
        fails.append(f"coverage.subplot_total {cov.get('subplot_total')} "
                     f"!= counted {n_sub}")
    if cov.get("gt_atoms_total") != class_counts.get("gt", 0):
        fails.append(f"coverage.gt_atoms_total {cov.get('gt_atoms_total')} "
                     f"!= counted gt {class_counts.get('gt', 0)}")
    pf = cov.get("per_figure_class_counts", {})
    for fig in figures:
        counted = {}
        for sp in fig.get("subplots", []):
            counted[sp.get("class")] = counted.get(sp.get("class"), 0) + 1
        if pf.get(f"fig{fig['figure']}") != counted:
            fails.append(f"coverage per-figure counts for fig{fig['figure']} "
                         f"disagree with subplot recount")
    return fails, info


def _check_gt_mapping(sid, sp):
    fails = []
    mapping = sp.get("mapping")
    if not isinstance(mapping, dict):
        return [f"{sid}: gt subplot has no mapping record"]
    entry = mapping.get("entry")
    if entry:  # promoted: library-entry id + matched camera parameters
        if not isinstance(entry, str):
            fails.append(f"{sid}: entry not a string: {entry!r}")
        elif not (SAMPLES / "specs" / f"{entry}.json").is_file():
            fails.append(f"{sid}: library entry {entry!r} has no spec "
                         f"samples/specs/{entry}.json")
        cam = sp.get("camera_final")
        if not isinstance(cam, dict):
            fails.append(f"{sid}: promoted gt subplot lacks camera_final")
            return fails
        mode = cam.get("mode")
        if mode not in CAMERA_MODES:
            fails.append(f"{sid}: camera_final.mode {mode!r} not in "
                         f"{sorted(CAMERA_MODES)}")
        if mode == "impressionist":
            for k in ("azimuth_deg", "elevation_deg", "zoom"):
                if not _finite(cam.get(k)):
                    fails.append(f"{sid}: camera_final.{k} not a finite "
                                 f"number: {cam.get(k)!r}")
        if mode == "normal_knife_preset" and not cam.get("preset"):
            fails.append(f"{sid}: normal_knife_preset camera without preset")
        render = cam.get("render_png")
        if not (isinstance(render, str) and (ROOT / render).is_file()):
            fails.append(f"{sid}: camera_final.render_png missing on disk: "
                         f"{render!r}")
    else:      # withheld: explicit, written justification required
        status = mapping.get("status") or ""
        if not (isinstance(status, str) and len(status) >= 20
                and any(m in status for m in WITHHELD_MARKERS)):
            fails.append(f"{sid}: gt subplot has neither a library-entry id "
                         f"nor an explicit withheld justification "
                         f"(status={status!r})")
    return fails


# --------------------------------------------------------------------------
# (b) composed atoms: header embeds loss + frozen metric (pixel-exact
#     recomposition); target-leakage: atoms == promoted gt set, zero recon
# --------------------------------------------------------------------------
def check_b(manifest, scoreboard):
    fails, info = [], []
    if manifest is None:
        return ["manifest unavailable"], info
    try:
        sys.path.insert(0, str(SAMPLES))
        import numpy as np
        from PIL import Image
        from perceptual_score import METRIC_LINE, compose_atom
    except Exception as exc:  # noqa: BLE001 — report, don't crash the gate
        return [f"cannot import frozen composer samples/perceptual_score.py:"
                f" {exc}"], info

    promoted, withheld = _manifest_gt_split(manifest)
    expected_atoms = {}
    for fig_n, sp in promoted:
        entry = sp["mapping"]["entry"]
        expected_atoms[f"atom_fig{fig_n}_{sp['id']}_{entry}.png"] = (fig_n, sp)

    actual_atoms = {p.name for p in PL.glob("atom_*.png")}
    missing = sorted(set(expected_atoms) - actual_atoms)
    orphans = sorted(actual_atoms - set(expected_atoms))
    if missing:
        fails.append(f"{len(missing)} promoted gt atoms lack a composed "
                     f"comparison image: {missing[:5]}...")
    if orphans:
        fails.append(f"{len(orphans)} atom PNGs do not trace to a promoted "
                     f"gt subplot id in the manifest (leakage/withheld "
                     f"violation): {orphans[:5]}")

    n_exact = 0
    with tempfile.TemporaryDirectory() as td:
        recomposed = Path(td) / "recomposed.png"
        for name, (fig_n, sp) in sorted(expected_atoms.items()):
            sid = f"fig{fig_n}_{sp['id']}"
            frag_path = PL / "fragments_b2" / f"{sid}.json"
            frag = _load_json(frag_path, fails, f"(b) fragment {sid}")
            if frag is None or name not in actual_atoms:
                continue
            if frag.get("metric") != METRIC_LINE:
                fails.append(f"{sid}: fragment metric != frozen METRIC_LINE")
                continue
            loss = frag.get("loss")
            if not (_finite(loss) and 0.0 <= loss <= 2.0):
                fails.append(f"{sid}: fragment loss invalid: {loss!r}")
                continue
            render = ROOT / frag.get("render_png", "")
            crop = ROOT / frag.get("crop_png", "")
            if not (render.is_file() and crop.is_file()):
                fails.append(f"{sid}: recorded render/crop missing on disk")
                continue
            try:
                compose_atom(str(render), str(crop), loss, METRIC_LINE,
                             recomposed,
                             atom_id=f"{sid} | {frag.get('entry')}")
                got = np.asarray(Image.open(PL / name).convert("RGB"))
                ref = np.asarray(Image.open(recomposed).convert("RGB"))
            except Exception as exc:  # noqa: BLE001
                fails.append(f"{sid}: recomposition errored: {exc}")
                continue
            if got.shape != ref.shape or not np.array_equal(got, ref):
                fails.append(f"{sid}: atom PNG is NOT the pixel-exact "
                             f"composition of recorded render+crop+loss+"
                             f"metric header")
            else:
                n_exact += 1
    info.append(f"{n_exact}/{len(expected_atoms)} atoms pixel-exact against "
                f"recomposition (header embeds loss + frozen metric line)")

    # zero recon-classified subplots as scoring targets
    recon = _recon_ids(manifest)
    leaked = []
    rows = (scoreboard or {}).get("atoms", [])
    for row in rows:
        key = (row.get("fig"), row.get("subplot"))
        if key in recon:
            leaked.append(key)
    recon_keys = {f"fig{f}_{i}" for f, i in recon}
    leaked += [row.get("atom_key") for row in rows
               if row.get("atom_key") in recon_keys]
    if leaked:
        fails.append(f"TARGET LEAKAGE: recon subplot ids appear in the "
                     f"scoreboard: {leaked}")
    else:
        info.append(f"target-leakage assertion: 0 of {len(recon)} recon "
                    f"subplot ids appear in the scoreboard or atom set "
                    f"(recon = inverse-solver output, reserved as the "
                    f"future 5a baseline report card)")
    info.append(f"{len(withheld)} withheld gt subplots verified to have "
                f"NO composed atom (not scored without a backed mapping)")
    return fails, info


# --------------------------------------------------------------------------
# (c) scoreboard JSON + markdown: per-sample scores, calibration row,
#     metric record with definition
# --------------------------------------------------------------------------
def check_c(manifest, scoreboard):
    fails, info = [], []
    md_path = PL / "scoreboard.md"
    if scoreboard is None:
        fails.append("scoreboard.json missing or unparseable")
    if not md_path.is_file():
        fails.append("scoreboard.md missing")
    if fails:
        return fails, info
    md = md_path.read_text()

    try:
        sys.path.insert(0, str(SAMPLES))
        from perceptual_score import METRIC_LINE
    except Exception as exc:  # noqa: BLE001
        return [f"cannot import frozen METRIC_LINE: {exc}"], info

    metric = scoreboard.get("metric", {})
    if not metric.get("name"):
        fails.append("metric record has no name (WHICH metric is unrecorded)")
    if metric.get("definition") != METRIC_LINE:
        fails.append("metric.definition != frozen METRIC_LINE "
                     "(samples/perceptual_score.py)")
    if METRIC_LINE not in md:
        fails.append("scoreboard.md does not carry the frozen metric "
                     "definition verbatim")

    cal = scoreboard.get("calibration", {})
    floor, scale, sep = (cal.get("matched_floor"),
                         cal.get("mismatched_scale"), cal.get("separation"))
    if not all(_finite(v) for v in (floor, scale, sep)):
        fails.append(f"calibration row incomplete: {cal}")
    else:
        if abs((scale - floor) - sep) > 1e-6:
            fails.append(f"calibration separation {sep} != "
                         f"mismatched - matched = {scale - floor}")
        if not floor < scale:
            fails.append(f"calibration not separated: matched {floor} "
                         f">= mismatched {scale}")
        for v in (floor, scale):
            if f"{v:.4f}" not in md:
                fails.append(f"calibration value {v:.4f} absent from "
                             f"scoreboard.md")
        info.append(f"calibration row: matched {floor:.6f} < mismatched "
                    f"{scale:.6f} (separation +{sep:.6f})")

    promoted, withheld = _manifest_gt_split(manifest) if manifest else ([], [])
    rows = scoreboard.get("atoms", [])
    if len(rows) != len(promoted):
        fails.append(f"per-sample rows {len(rows)} != promoted gt atoms "
                     f"{len(promoted)}")
    for row in rows:
        key = row.get("atom_key") or f"fig{row.get('fig')}_{row.get('subplot')}"
        loss = row.get("loss")
        if not (_finite(loss) and 0.0 <= loss <= 2.0):
            fails.append(f"{key}: per-sample loss invalid: {loss!r}")
            continue
        frag = _load_json(PL / "fragments_b2" / f"{key}.json", fails,
                          f"(c) fragment {key}")
        if frag and abs(frag.get("loss", float("nan")) - loss) > 1e-9:
            fails.append(f"{key}: scoreboard loss {loss} != fragment loss "
                         f"{frag.get('loss')}")
        atom_png = row.get("atom_png")
        if not (isinstance(atom_png, str) and (ROOT / atom_png).is_file()):
            fails.append(f"{key}: scoreboard atom_png missing: {atom_png!r}")
        if key not in md:
            fails.append(f"{key}: per-sample key absent from scoreboard.md")
        elif f"{loss:.4f}" not in md:
            fails.append(f"{key}: per-sample loss {loss:.4f} absent from "
                         f"scoreboard.md")

    totals = scoreboard.get("totals", {})
    recon_pairs = (("gt_atoms_total", len(promoted) + len(withheld)),
                   ("gt_atoms_scored", len(promoted)),
                   ("gt_atoms_mapping_null", len(withheld)))
    for k, expected in recon_pairs:
        if totals.get(k) != expected:
            fails.append(f"totals.{k} = {totals.get(k)} != manifest-derived "
                         f"{expected}")
    if not fails:
        info.append(f"{len(rows)} per-sample scores, all finite, bit-equal "
                    f"to fragments, all present in scoreboard.md; totals "
                    f"reconcile ({totals.get('gt_atoms_total')} = "
                    f"{totals.get('gt_atoms_scored')} scored + "
                    f"{totals.get('gt_atoms_mapping_null')} withheld)")
    return fails, info


# --------------------------------------------------------------------------
# (d) outer re-confirmation: tet-volume vs analytic + zero NaNs, both entries
# --------------------------------------------------------------------------
def check_d():
    fails, info = [], []
    art = _load_json(META / "OUTER_RECONFIRM_B2.json", fails,
                     "(d) OUTER_RECONFIRM_B2.json")
    if art is None:
        return fails, info
    entries = art.get("entries", {})
    for name in ("fig4e_cylinder_hole_inclusion", "sphere_demo"):
        ent = entries.get(name)
        if not isinstance(ent, dict):
            fails.append(f"{name}: no entry in OUTER_RECONFIRM_B2.json")
            continue
        ana, tet = ent.get("analytic_volume_m3"), ent.get("tet_volume_sum_m3")
        tol, rel = ent.get("tolerance_relative"), ent.get("relative_error")
        if not all(_finite(v) and v > 0 for v in (ana, tet, tol)):
            fails.append(f"{name}: volumes/tolerance not finite positive: "
                         f"analytic={ana!r} tet={tet!r} tol={tol!r}")
            continue
        recomputed = abs(tet - ana) / ana
        if not (_finite(rel) and abs(recomputed - rel) <= 1e-9):
            fails.append(f"{name}: recorded relative_error {rel} != "
                         f"recomputed {recomputed}")
        if recomputed > tol:
            fails.append(f"{name}: tet-vs-analytic disagreement "
                         f"{recomputed:.3e} > tolerance {tol:.3e}")
        for k in ("nan_count", "nan_count_vertices", "nan_count_emap"):
            if ent.get(k) != 0:
                fails.append(f"{name}: {k} = {ent.get(k)!r}, expected 0")
        for k in ("volume_check", "nan_check", "overall"):
            if ent.get(k) != "PASS":
                fails.append(f"{name}: {k} = {ent.get(k)!r}, expected PASS")
        if not fails:
            info.append(f"{name}: |{tet:.6e} - {ana:.6e}|/analytic = "
                        f"{recomputed:.2e} <= {tol:.0e}, zero NaNs")
    return fails, info


# --------------------------------------------------------------------------
# (e) shipped verifiers: byte-identical to the SHA snapshot AND still exit 0
# --------------------------------------------------------------------------
def check_e():
    fails, info = [], []
    sha_path = META / "SHIPPED_VERIFIER_SHAS_B2.txt"
    try:
        lines = [ln for ln in sha_path.read_text().splitlines() if ln.strip()]
    except OSError as exc:
        return [f"SHA snapshot unreadable: {exc}"], info
    snapshot = {}
    for ln in lines:
        m = re.match(r"^([0-9a-f]{64})\s+(\S+)$", ln.strip())
        if not m:
            fails.append(f"malformed snapshot line: {ln!r}")
            continue
        snapshot[m.group(2)] = m.group(1)
    if sorted(snapshot) != sorted(SHIPPED):
        fails.append(f"snapshot does not pin exactly the three shipped "
                     f"verifiers: {sorted(snapshot)}")

    for rel in SHIPPED:
        path = ROOT / rel
        if not path.is_file():
            fails.append(f"{rel}: missing on disk")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if snapshot.get(rel) and digest != snapshot[rel]:
            fails.append(f"{rel}: sha256 {digest[:12]}... != snapshot "
                         f"{snapshot[rel][:12]}... (SHIPPED VERIFIER EDITED)")
        elif snapshot.get(rel):
            info.append(f"{rel}: byte-identical to snapshot "
                        f"({digest[:12]}...)")

    for rel in SHIPPED:
        if not (ROOT / rel).is_file():
            continue
        try:
            proc = subprocess.run([str(VENV_PY), rel], cwd=str(ROOT),
                                  capture_output=True, text=True,
                                  timeout=1200)
        except subprocess.TimeoutExpired:
            fails.append(f"{rel}: timed out after 1200 s")
            continue
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
            fails.append(f"{rel}: exit {proc.returncode}; tail: {tail}")
        else:
            info.append(f"{rel}: re-run exit 0")
    return fails, info


# --------------------------------------------------------------------------
# (f) impressionist module imports, GUI dispatch hook present,
#     both-mode screenshots for >= 2 benchmark entries
# --------------------------------------------------------------------------
def check_f():
    fails, info = [], []
    mod = SAMPLES / "impressionist.py"
    if not mod.is_file():
        fails.append(f"missing {mod}")
    else:
        code = ("import importlib.util\n"
                f"spec = importlib.util.spec_from_file_location("
                f"'impressionist', {str(mod)!r})\n"
                "module = importlib.util.module_from_spec(spec)\n"
                "spec.loader.exec_module(module)\n"
                "print('IMPORT_OK')\n")
        try:
            proc = subprocess.run([str(VENV_PY), "-c", code], cwd=str(ROOT),
                                  capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            proc = None
            fails.append("impressionist.py import timed out after 300 s")
        if proc is not None:
            if proc.returncode != 0 or "IMPORT_OK" not in proc.stdout:
                tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
                fails.append(f"impressionist.py does not import cleanly "
                             f"under {VENV_PY}: {tail}")
            else:
                info.append("samples/impressionist.py imports cleanly under "
                            "the pinned .venv interpreter")

    gui = SAMPLES / "gui_sample_library.py"
    try:
        n_hits = gui.read_text().count(HOOK_STRING)
    except OSError as exc:
        n_hits = 0
        fails.append(f"cannot read {gui}: {exc}")
    if n_hits < 2:  # constant definition + dispatch use
        fails.append(f"dispatch hook string {HOOK_STRING!r} found {n_hits} "
                     f"time(s) in gui_sample_library.py; expected the "
                     f"constant + its dispatch use (>= 2)")
    else:
        info.append(f"dispatch hook {HOOK_STRING!r} present in "
                    f"gui_sample_library.py ({n_hits} occurrences)")

    ev_dir = PL / "mode_evidence"
    pairs = []
    for normal in sorted(ev_dir.glob("*_normal_*.png")):
        entry = normal.name.split("_normal_")[0]
        for imp in sorted(ev_dir.glob(f"{entry}_impressionist_*.png")):
            if (normal.stat().st_size > MIN_SCREENSHOT_BYTES
                    and imp.stat().st_size > MIN_SCREENSHOT_BYTES):
                pairs.append((entry, normal.name, imp.name))
            break
    if len(pairs) < MIN_MODE_PAIRS:
        fails.append(f"both-mode screenshot pairs in {ev_dir}: "
                     f"{len(pairs)} < {MIN_MODE_PAIRS}")
    else:
        names = ", ".join(p[0] for p in pairs)
        info.append(f"both-mode (Normal + Impressionist) screenshots for "
                    f"{len(pairs)} benchmark entries (each > 10 KB): {names}")
    return fails, info


# --------------------------------------------------------------------------
def main():
    print("=" * 72)
    print("verify_wave_b2 — Wave B.2 stopping-criterion verifier")
    print(f"project root: {ROOT}")
    print("=" * 72)

    boot_fails = []
    manifest = _load_json(PL / "manifest.json", boot_fails, "manifest")
    scoreboard = _load_json(PL / "scoreboard.json", boot_fails, "scoreboard")

    checks = [
        ("a", "manifest covers fig1..15; classes/citations/boxes; "
              "gt entry+camera mapping records", lambda: check_a(manifest)),
        ("b", "composed atoms embed loss + frozen metric; zero recon "
              "target leakage", lambda: check_b(manifest, scoreboard)),
        ("c", "scoreboard JSON+md: per-sample scores, calibration row, "
              "metric record", lambda: check_c(manifest, scoreboard)),
        ("d", "outer re-confirmation: tet-vs-analytic volume + zero NaNs",
         check_d),
        ("e", "shipped verifiers byte-identical to snapshot AND exit 0",
         check_e),
        ("f", "impressionist imports; GUI dispatch hook; both-mode "
              "screenshots", check_f),
    ]

    results = {}
    for key, title, fn in checks:
        try:
            fails, info = fn()
        except Exception as exc:  # noqa: BLE001 — a crash is a failure
            fails, info = [f"verifier check crashed: {exc!r}"], []
        ok = not fails
        results[key] = ok
        print(f"\n[{'PASS' if ok else 'FAIL'}] ({key}) {title}")
        for line in info:
            print(f"    . {line}")
        for line in fails:
            print(f"    ! {line}")

    print("\n" + "=" * 72)
    summary = "  ".join(f"({k})={'PASS' if v else 'FAIL'}"
                        for k, v in results.items())
    n_ok = sum(results.values())
    overall = n_ok == len(results)
    print(summary)
    print(f"OVERALL: {'PASS' if overall else 'FAIL'} "
          f"({n_ok}/{len(results)} checks)")
    print("=" * 72)
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
