"""verify_wave_b3 — the rung 3-vL Wave B.3 stopping-criterion verifier.

One job: assert the Wave-B.3 deliverables EXACTLY, from artifacts on disk,
with a printed per-check report. Exit 0 iff every check passes, else 1.
PURE DISK asserts + bounded subprocess runs (one meshless CLI render into a
tempdir, one headless GUI construction, the four SHIPPED verifiers — which
this script composes around and NEVER edits): no GPU mesh builds, no network.
Source paper referenced throughout as Xiang et al., IEEE T-RO 2025,
DOI 10.1109/tro.2025.3577024.

Asserted, items (a)-(h) (PLAN stopping criterion, this wave's meta dir
meta/build-rung-3-vl-wave-b-rkek7z):
  (a) samples/meshless.py imports cleanly under .venv/bin/python
      (importlib.util in a subprocess) and CLI-renders a flat, normal-on
      in-plane modulus cross-section at a NAMED plane+depth
      (model2_deep, plane z, depth 0.7 cm — the calibration-pilot atom)
      with the documented empirically-sampled LUT
      (meta/.../lut_gt_slices_shared.npy, passed explicitly). The scored
      frame is machine-checked CLEAN: long raster side = --px + 2*--margin
      exactly (no legend strip), the full margin ring is pure white (no
      scalar bar / title / axis ink), and every non-white interior pixel
      sits on the sampled LUT ramp (max nearest-LUT RGB distance <= 0.05
      in unit floats — black/gray annotation ink would violate this).
  (b) the MESHLESS_DISPATCH hook is present in samples/gui_sample_library.py
      (constant + dispatch use, >= 2 occurrences). An additive-diff check
      against an 8-file SHA snapshot is NOT applicable to the GUI (it is
      hook-extensible by contract, not byte-frozen); instead the GUI must
      CONSTRUCT headlessly under SYSTEM python3 (GTK/cairo are system
      packages; DISPLAY defaults to :1): SampleLibraryWindow() builds, and
      the Meshless toggle + both AI buttons + the batch spin exist with
      their shipped labels.
  (c) perceptual_loss/manifest.json carries provenance.revision_log (the
      Phase-1 crop-box re-audit record: wave, date, pixel-measured method,
      whole-set audit-coverage statement, per-box changes). Every flagged
      misregistered box is REPAIRED: for each change record the manifest's
      CURRENT box_px equals box_px_revised and differs from
      box_px_original, with a written measured reason. Re-snipped crops on
      disk in perceptual_loss/crops_b3/: exactly one fig<N>_<id>_crop.png
      per gt atom (no orphans), each crop's pixel size equal to its
      manifest box. crops_b2/ is never consulted nor touched.
  (d) every slice-family gt atom (camera_intent.view == "planar_slice"
      with a promoted library-entry mapping) has a composed v3 comparison
      image perceptual_loss/atoms_b3/atom_fig<N>_<id>_<entry>.png, a v3
      fragment (fragments_b3/) with bit-equal loss, and a scoreboard
      atoms_v3 row (loss finite in [0,2], key + loss carried in
      scoreboard.md). scoreboard.json + scoreboard.md exist; the B.2 board
      is archived byte-readably at perceptual_loss/scoreboard_b2_archive
      .{json,md}; the slice-family calibration row (calibration_slice_v2:
      matched floor < mismatched scale, separation = scale - floor) is
      included with its values in the markdown; ALL B.2 rows are carried
      over bit-identical (every top-level archive JSON key deep-equals the
      live board's value, and the archived markdown appears verbatim
      inside the live markdown). Promoted gt slice views with
      camera_intent.view == "3d_with_crossing_slice_planes" are excluded
      EXPLICITLY (listed in totals_v3), never silently dropped.
  (e) the AI-suggestion pipeline left >= 3 built customs on disk (one
      single-run entry plus a batch of >= 2): specs tagged "ai_suggested"
      with category "C" (CUSTOM), each with a samples/build_log.json
      record showing built == true and ZERO NaNs (nan_detected false,
      nan_step null), none a member of the 12-entry benchmark roster
      (wave_b_manifest.json), roster itself intact at 12.
  (f) the Meshless checkbox and both AI buttons exist as ADDITIVE hook
      blocks in the GUI source (widget constructor lines + the
      "Wave B.3 additive hook" block markers), and screenshot evidence is
      on disk under the wave meta dir (>= 2 gui_b3*.png, each > 10 KB:
      the full window with the new controls, and the live Meshless view).
  (g) samples/verify_all.py, verify_wave_b.py, verify_wave_b1.py,
      verify_wave_b2.py all exit 0 when re-run as subprocesses of the
      pinned .venv interpreter from the project root, AND all 8 files of
      the wave-start snapshot (the four verifiers + knife.py, builder.py,
      prompt_to_spec.py, perceptual_score.py) are SHA-256 byte-identical
      to meta/.../SHA_SNAPSHOT.json.
  (h) meta/.../DELIVERY_RECEIPT.json exists and records the SendUserFile
      proactive delivery: "files" a non-empty list of paths each present
      on disk, "status" == "proactive". The --skip-delivery-check flag
      omits ONLY this check (pre-delivery iteration); the no-flag default
      runs all of (a)-(h).

Paths resolve relative to the project root (= parent of the samples/ dir
containing this script), so it works from any cwd:
  cd "<project-root>" && .venv/bin/python samples/verify_wave_b3.py
  cd "<project-root>" && .venv/bin/python samples/verify_wave_b3.py --skip-delivery-check

This verifier writes nothing except files in a tempfile.TemporaryDirectory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
VENV_PY = ROOT / ".venv" / "bin" / "python"
PL = ROOT / "perceptual_loss"
META = ROOT / "meta" / "build-rung-3-vl-wave-b-rkek7z"
LUT_PATH = META / "lut_gt_slices_shared.npy"

HOOK_STRING = "MESHLESS_DISPATCH"
SLICE_VIEW = "planar_slice"
CROSSING_VIEW = "3d_with_crossing_slice_planes"

# the named plane+depth for the (a) CLI render: the calibration-pilot atom
RENDER_ENTRY, RENDER_PLANE, RENDER_DEPTH_CM = "model2_deep", "z", "0.7"
RENDER_PX, RENDER_MARGIN = 420, 16          # meshless.py CLI defaults
LUT_MAX_DIST = 0.05                         # unit-float RGB; ink detector

SNAPSHOT_FILES = [
    "samples/knife.py", "samples/builder.py", "samples/prompt_to_spec.py",
    "samples/perceptual_score.py", "samples/verify_all.py",
    "samples/verify_wave_b.py", "samples/verify_wave_b1.py",
    "samples/verify_wave_b2.py",
]
SHIPPED_VERIFIERS = ["samples/verify_all.py", "samples/verify_wave_b.py",
                     "samples/verify_wave_b1.py", "samples/verify_wave_b2.py"]

MIN_AI_CUSTOMS = 3            # one single run + a batch of >= 2
BENCHMARK_ROSTER_SIZE = 12
MIN_SCREENSHOT_BYTES = 10 * 1024
MIN_SCREENSHOTS = 2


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


def _gt_atoms(manifest):
    """-> [(fig_n, subplot_dict)] for every gt-classified subplot."""
    return [(fig["figure"], sp)
            for fig in manifest.get("figures", [])
            for sp in fig.get("subplots", []) if sp.get("class") == "gt"]


def _slice_family(manifest):
    """Promoted planar-slice gt atoms: the Wave-B.3 rescoring family.
    -> {atom_key: (fig_n, subplot_dict)} with atom_key = fig<N>_<id>."""
    fam = {}
    for fig_n, sp in _gt_atoms(manifest):
        if sp.get("camera_intent", {}).get("view") != SLICE_VIEW:
            continue
        if not sp.get("mapping", {}).get("entry"):
            continue
        fam[f"fig{fig_n}_{sp['id']}"] = (fig_n, sp)
    return fam


def _import_check(module_path, interpreter, timeout_s):
    """Import a module by file path in a subprocess. -> (ok, detail)."""
    code = ("import importlib.util\n"
            f"spec = importlib.util.spec_from_file_location("
            f"'{module_path.stem}', {str(module_path)!r})\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            "print('IMPORT_OK')\n")
    try:
        proc = subprocess.run([str(interpreter), "-c", code], cwd=str(ROOT),
                              capture_output=True, text=True,
                              timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return False, f"import timed out after {timeout_s} s"
    if proc.returncode != 0 or "IMPORT_OK" not in proc.stdout:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
        return False, f"exit {proc.returncode}; tail: {tail}"
    return True, "clean import"


# --------------------------------------------------------------------------
# (a) meshless imports under .venv; CLI render at a named plane+depth with
#     the documented LUT; scored frame clean (white margins, LUT-only ink)
# --------------------------------------------------------------------------
def check_a():
    fails, info = [], []
    mod = SAMPLES / "meshless.py"
    if not mod.is_file():
        return [f"missing {mod}"], info
    ok, detail = _import_check(mod, VENV_PY, 300)
    if not ok:
        fails.append(f"meshless.py does not import cleanly under "
                     f"{VENV_PY}: {detail}")
    else:
        info.append("samples/meshless.py imports cleanly under the pinned "
                    ".venv interpreter")

    if not LUT_PATH.is_file():
        fails.append(f"documented empirical LUT missing: {LUT_PATH}")
        return fails, info

    try:
        import numpy as np
        from PIL import Image
    except Exception as exc:  # noqa: BLE001 — report, don't crash the gate
        return fails + [f"numpy/PIL unavailable to the verifier: {exc}"], info

    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "scored_frame.png"
        cmd = [str(VENV_PY), str(mod), "--entry", RENDER_ENTRY,
               "--plane", RENDER_PLANE, "--depth", RENDER_DEPTH_CM,
               "--lut", str(LUT_PATH), "--out", str(out)]
        try:
            proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True,
                                  text=True, timeout=300)
        except subprocess.TimeoutExpired:
            return fails + ["meshless.py CLI render timed out after 300 s"], \
                info
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
            return fails + [f"meshless.py CLI render exit "
                            f"{proc.returncode}; tail: {tail}"], info
        if not out.is_file():
            return fails + ["meshless.py exited 0 but wrote no PNG"], info
        info.append(f"CLI render OK: --entry {RENDER_ENTRY} --plane "
                    f"{RENDER_PLANE} --depth {RENDER_DEPTH_CM} (cm) with "
                    f"the documented LUT {LUT_PATH.name}")

        img = np.asarray(Image.open(out).convert("RGB")).astype(float) / 255.0
        h, w, _ = img.shape
        expected_long = RENDER_PX + 2 * RENDER_MARGIN
        if max(h, w) != expected_long:
            fails.append(f"scored frame long side {max(h, w)} != "
                         f"--px + 2*--margin = {expected_long} (a legend/"
                         f"scalar-bar strip would change the geometry)")
        m = RENDER_MARGIN
        ring = np.concatenate([img[:m].reshape(-1, 3),
                               img[-m:].reshape(-1, 3),
                               img[:, :m].reshape(-1, 3),
                               img[:, -m:].reshape(-1, 3)])
        if not (ring == 1.0).all():
            fails.append(f"margin ring is not pure white (min {ring.min():.4f})"
                         f" — scalar bar / title / axis ink in the scored "
                         f"frame")
        lut = np.load(LUT_PATH)
        if lut.shape != (256, 3):
            fails.append(f"LUT shape {lut.shape} != (256, 3)")
        interior = img[m:-m, m:-m].reshape(-1, 3)
        nonwhite = interior[(interior < 1.0).any(axis=1)]
        if len(nonwhite) == 0:
            fails.append("scored frame interior is entirely white "
                         "(no rendered field)")
        elif lut.shape == (256, 3):
            colors = np.unique((nonwhite * 255).round().astype(np.uint8),
                               axis=0).astype(float) / 255.0
            d = np.sqrt(((colors[:, None, :] - lut[None, :, :]) ** 2)
                        .sum(-1)).min(1)
            if d.max() > LUT_MAX_DIST:
                fails.append(f"{(d > LUT_MAX_DIST).sum()} of "
                             f"{len(colors)} distinct non-white interior "
                             f"colors are off the sampled LUT ramp (max "
                             f"nearest-LUT distance {d.max():.4f} > "
                             f"{LUT_MAX_DIST}) — annotation ink or a "
                             f"non-documented colormap")
            else:
                info.append(f"scored frame clean: long side "
                            f"{expected_long} px, margin ring pure white, "
                            f"{len(nonwhite)} field pixels all on the "
                            f"sampled LUT ramp (max nearest-LUT distance "
                            f"{d.max():.4f} <= {LUT_MAX_DIST})")
    return fails, info


# --------------------------------------------------------------------------
# (b) MESHLESS_DISPATCH hook present; GUI constructs headlessly under
#     SYSTEM python3 (the GUI's own interpreter contract)
# --------------------------------------------------------------------------
def check_b():
    fails, info = [], []
    gui = SAMPLES / "gui_sample_library.py"
    try:
        n_hits = gui.read_text().count(HOOK_STRING)
    except OSError as exc:
        return [f"cannot read {gui}: {exc}"], info
    if n_hits < 2:  # constant definition + dispatch use
        fails.append(f"dispatch hook string {HOOK_STRING!r} found {n_hits} "
                     f"time(s) in gui_sample_library.py; expected the "
                     f"constant + its dispatch use (>= 2)")
    else:
        info.append(f"dispatch hook {HOOK_STRING!r} present in "
                    f"gui_sample_library.py ({n_hits} occurrences)")

    system_py = shutil.which("python3")
    if not system_py:
        return fails + ["no system python3 on PATH (GUI interpreter "
                        "contract unverifiable)"], info
    code = ("import importlib.util\n"
            f"spec = importlib.util.spec_from_file_location("
            f"'gui_sample_library', {str(gui)!r})\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(mod)\n"
            "assert hasattr(mod, 'MESHLESS_DISPATCH'), "
            "'MESHLESS_DISPATCH constant missing'\n"
            "win = mod.SampleLibraryWindow()\n"
            "for attr in ('meshless_toggle', 'ai_suggest_btn', "
            "'ai_batch_btn', 'ai_batch_spin'):\n"
            "    assert hasattr(win, attr), 'window lacks ' + attr\n"
            "assert win.meshless_toggle.get_label() == 'Meshless'\n"
            "assert win.ai_suggest_btn.get_label() == 'AI suggestion'\n"
            "assert win.ai_batch_btn.get_label() == 'AI batch'\n"
            "print('GUI_CONSTRUCT_OK')\n")
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":1")
    try:
        proc = subprocess.run([system_py, "-c", code], cwd=str(ROOT),
                              capture_output=True, text=True, timeout=180,
                              env=env)
    except subprocess.TimeoutExpired:
        return fails + ["headless GUI construction timed out after 180 s"], \
            info
    if proc.returncode != 0 or "GUI_CONSTRUCT_OK" not in proc.stdout:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-4:]
        fails.append(f"GUI does not construct headlessly under system "
                     f"python3 ({system_py}, DISPLAY="
                     f"{env.get('DISPLAY')}): {tail}")
    else:
        info.append(f"SampleLibraryWindow constructs headlessly under "
                    f"system python3 ({system_py}); Meshless toggle + AI "
                    f"suggestion/AI batch buttons + batch spin present "
                    f"with shipped labels")
    return fails, info


# --------------------------------------------------------------------------
# (c) manifest provenance revision_log; flagged boxes repaired in place;
#     re-snipped crops on disk in crops_b3/ (size-exact, no orphans)
# --------------------------------------------------------------------------
def check_c(manifest):
    fails, info = [], []
    if manifest is None:
        return ["manifest.json missing or unparseable"], info

    rlog = manifest.get("provenance", {}).get("revision_log")
    if not isinstance(rlog, dict):
        return ["manifest provenance.revision_log absent (the Phase-1 "
                "crop-box re-audit record is required)"], info
    for key in ("wave", "date_utc", "method", "audit_coverage", "changes"):
        if not rlog.get(key):
            fails.append(f"revision_log.{key} missing/empty")
    changes = rlog.get("changes") or []
    if not isinstance(changes, list) or not changes:
        return fails + ["revision_log.changes is not a non-empty list"], info

    # index the manifest's CURRENT boxes
    current = {(fig["figure"], sp["id"]): sp.get("box_px")
               for fig in manifest.get("figures", [])
               for sp in fig.get("subplots", [])}
    n_repaired = 0
    for ch in changes:
        key = (ch.get("figure"), ch.get("subplot_id"))
        tag = f"fig{key[0]}/{key[1]}"
        orig, rev = ch.get("box_px_original"), ch.get("box_px_revised")
        for name, box in (("box_px_original", orig), ("box_px_revised", rev)):
            if not (isinstance(box, list) and len(box) == 4):
                fails.append(f"{tag}: revision_log {name} malformed: {box}")
        if orig == rev:
            fails.append(f"{tag}: revision_log change with identical "
                         f"original/revised boxes (no repair recorded)")
        if not (isinstance(ch.get("reason"), str) and len(ch["reason"]) >= 10):
            fails.append(f"{tag}: revision_log change lacks a written "
                         f"measured reason")
        if key not in current:
            fails.append(f"{tag}: revision_log names a subplot absent from "
                         f"the manifest")
        elif current[key] != rev:
            fails.append(f"{tag}: NOT REPAIRED — manifest box_px "
                         f"{current[key]} != revision_log box_px_revised "
                         f"{rev}")
        else:
            n_repaired += 1
    info.append(f"revision_log present ({rlog.get('wave')!r}); "
                f"{n_repaired}/{len(changes)} flagged misregistered boxes "
                f"repaired in place, each with a measured reason; "
                f"audit-coverage statement recorded")

    try:
        from PIL import Image
    except Exception as exc:  # noqa: BLE001
        return fails + [f"PIL unavailable to the verifier: {exc}"], info
    crops_dir = PL / "crops_b3"
    gt = _gt_atoms(manifest)
    expected = {}
    for fig_n, sp in gt:
        expected[f"fig{fig_n}_{sp['id']}_crop.png"] = sp.get("box_px")
    actual = {p.name for p in crops_dir.glob("*.png")}
    missing = sorted(set(expected) - actual)
    orphans = sorted(actual - set(expected))
    if missing:
        fails.append(f"{len(missing)} gt atoms lack a re-snipped crop in "
                     f"crops_b3/: {missing[:5]}...")
    if orphans:
        fails.append(f"{len(orphans)} crops_b3 PNGs do not trace to a gt "
                     f"atom: {orphans[:5]}")
    n_size_ok = 0
    for name, box in sorted(expected.items()):
        if name not in actual or not (isinstance(box, list) and len(box) == 4):
            continue
        try:
            w, h = Image.open(crops_dir / name).size
        except Exception as exc:  # noqa: BLE001
            fails.append(f"{name}: unreadable crop: {exc}")
            continue
        x0, y0, x1, y1 = box
        if (w, h) != (x1 - x0, y1 - y0):
            fails.append(f"{name}: crop size {(w, h)} != manifest box dims "
                         f"{(x1 - x0, y1 - y0)} (stale snip)")
        else:
            n_size_ok += 1
    if not missing and not orphans:
        info.append(f"crops_b3/: {len(expected)} gt crops on disk, no "
                    f"orphans, {n_size_ok}/{len(expected)} size-exact "
                    f"against the (repaired) manifest boxes")
    return fails, info


# --------------------------------------------------------------------------
# (d) slice-family v3 atoms composed; scoreboard v3 JSON+md; B.2 archive;
#     slice calibration row; B.2 rows carried over bit-identical
# --------------------------------------------------------------------------
def check_d(manifest, scoreboard):
    fails, info = [], []
    md_path = PL / "scoreboard.md"
    arc_json_path = PL / "scoreboard_b2_archive.json"
    arc_md_path = PL / "scoreboard_b2_archive.md"
    if manifest is None:
        fails.append("manifest unavailable")
    if scoreboard is None:
        fails.append("scoreboard.json missing or unparseable")
    if not md_path.is_file():
        fails.append("scoreboard.md missing")
    if not arc_md_path.is_file():
        fails.append("scoreboard_b2_archive.md missing")
    archive = _load_json(arc_json_path, fails, "(d) scoreboard_b2_archive")
    if fails:
        return fails, info
    md = md_path.read_text()

    # slice family from the manifest <-> atoms_v3 rows, one composed image each
    family = _slice_family(manifest)
    rows = {row.get("atom_key"): row
            for row in scoreboard.get("atoms_v3", [])}
    missing = sorted(set(family) - set(rows))
    orphans = sorted(set(rows) - set(family))
    if missing:
        fails.append(f"{len(missing)} slice-family gt atoms have no "
                     f"atoms_v3 row: {missing[:5]}...")
    if orphans:
        fails.append(f"{len(orphans)} atoms_v3 rows do not trace to a "
                     f"promoted planar-slice gt atom: {orphans[:5]}")
    n_ok = 0
    for key in sorted(set(family) & set(rows)):
        fig_n, sp = family[key]
        entry = sp["mapping"]["entry"]
        row = rows[key]
        loss = row.get("loss")
        composed = PL / "atoms_b3" / f"atom_{key}_{entry}.png"
        row_png = row.get("atom_png")
        bad = False
        if not composed.is_file():
            fails.append(f"{key}: composed v3 image missing: {composed}")
            bad = True
        if row_png != f"perceptual_loss/atoms_b3/atom_{key}_{entry}.png":
            fails.append(f"{key}: atoms_v3 atom_png {row_png!r} does not "
                         f"point into atoms_b3/")
            bad = True
        if not (_finite(loss) and 0.0 <= loss <= 2.0):
            fails.append(f"{key}: atoms_v3 loss invalid: {loss!r}")
            bad = True
        else:
            frag = _load_json(PL / "fragments_b3" / f"{key}.json", fails,
                              f"(d) fragment {key}")
            if frag and abs(frag.get("loss", float("nan")) - loss) > 1e-9:
                fails.append(f"{key}: atoms_v3 loss {loss} != fragment "
                             f"loss {frag.get('loss')}")
                bad = True
            if key not in md:
                fails.append(f"{key}: atom key absent from scoreboard.md")
                bad = True
            elif f"{loss:.4f}" not in md:
                fails.append(f"{key}: loss {loss:.4f} absent from "
                             f"scoreboard.md")
                bad = True
        if not bad:
            n_ok += 1
    info.append(f"slice family (promoted planar-slice gt atoms): "
                f"{len(family)}; {n_ok} with composed atoms_b3 image + "
                f"bit-equal fragment loss + key/loss in scoreboard.md")

    # crossing-plane views excluded EXPLICITLY, never silently dropped
    crossing = [f"fig{fig_n}_{sp['id']}" for fig_n, sp in _gt_atoms(manifest)
                if sp.get("camera_intent", {}).get("view") == CROSSING_VIEW
                and sp.get("mapping", {}).get("entry")]
    excluded = {e.get("atom_key") for e in scoreboard.get("totals_v3", {})
                .get("slice_atoms_excluded_crossing_plane_views", [])}
    for key in crossing:
        if key not in excluded:
            fails.append(f"{key}: crossing-plane gt view neither rescored "
                         f"nor explicitly listed in totals_v3 exclusions "
                         f"(silently dropped)")
    totals = scoreboard.get("totals_v3", {})
    if totals.get("slice_atoms_rescored") != len(family):
        fails.append(f"totals_v3.slice_atoms_rescored "
                     f"{totals.get('slice_atoms_rescored')} != "
                     f"manifest-derived family size {len(family)}")

    # v2 metric record carried verbatim in the markdown
    metric_v2 = scoreboard.get("metric_v2", {})
    definition = metric_v2.get("definition")
    if not (isinstance(definition, str) and definition):
        fails.append("metric_v2.definition missing (WHICH v2 metric is "
                     "unrecorded)")
    elif definition not in md:
        fails.append("scoreboard.md does not carry the v2 metric "
                     "definition verbatim")

    # slice-family calibration row
    cal = scoreboard.get("calibration_slice_v2", {})
    floor, scale, sep = (cal.get("matched_floor"),
                         cal.get("mismatched_scale"), cal.get("separation"))
    if not all(_finite(v) for v in (floor, scale, sep)):
        fails.append(f"slice-family calibration row incomplete: {cal}")
    else:
        if abs((scale - floor) - sep) > 1e-6:
            fails.append(f"slice calibration separation {sep} != "
                         f"mismatched - matched = {scale - floor}")
        if not floor < scale:
            fails.append(f"slice calibration not separated: matched {floor} "
                         f">= mismatched {scale}")
        for v in (floor, scale):
            if f"{v:.4f}" not in md:
                fails.append(f"slice calibration value {v:.4f} absent from "
                             f"scoreboard.md")
        info.append(f"slice-family calibration row: matched {floor:.6f} < "
                    f"mismatched {scale:.6f} (separation +{sep:.6f})")

    # B.2 archive exists; every B.2 row/key carried over bit-identical
    if archive is not None:
        drifted = [k for k in archive if scoreboard.get(k) != archive[k]]
        if drifted:
            fails.append(f"B.2 board NOT carried over bit-identical: "
                         f"top-level keys drifted vs scoreboard_b2_archive"
                         f".json: {drifted}")
        else:
            n_b2 = len(archive.get("atoms", []))
            info.append(f"scoreboard_b2_archive.json+md exist; all "
                        f"{len(archive)} archived top-level keys "
                        f"(incl. {n_b2} B.2 atom rows) bit-identical in "
                        f"the live board")
        if arc_md_path.read_text() not in md:
            fails.append("archived B.2 markdown is not carried verbatim "
                         "inside the live scoreboard.md")
    return fails, info


# --------------------------------------------------------------------------
# (e) AI-suggested customs: >= 3 built (one single + a batch of >= 2),
#     zero NaNs, CUSTOM category, benchmark roster untouched
# --------------------------------------------------------------------------
def check_e():
    fails, info = [], []
    build_log = _load_json(SAMPLES / "build_log.json", fails, "(e) build_log")
    wave_manifest = _load_json(SAMPLES / "wave_b_manifest.json", fails,
                               "(e) wave_b_manifest")
    if build_log is None or wave_manifest is None:
        return fails, info
    roster = [e.get("id") for e in wave_manifest.get("entries", [])]
    if len(roster) != BENCHMARK_ROSTER_SIZE:
        fails.append(f"benchmark roster size {len(roster)} != "
                     f"{BENCHMARK_ROSTER_SIZE} (roster drifted)")

    ai_entries = []
    for spec_path in sorted((SAMPLES / "specs").glob("*.json")):
        try:
            spec = json.loads(spec_path.read_text())
        except (json.JSONDecodeError, OSError) as exc:
            fails.append(f"(e) unreadable spec {spec_path.name}: {exc}")
            continue
        if spec.get("tag") != "ai_suggested":
            continue
        name = spec_path.stem
        ai_entries.append(name)
        if spec.get("category") != "C":
            fails.append(f"{name}: ai_suggested spec category "
                         f"{spec.get('category')!r} != 'C' (CUSTOM)")
        if name in roster:
            fails.append(f"{name}: ai_suggested entry sits in the "
                         f"benchmark roster (must be deletable CUSTOM)")
        rec = build_log.get(name)
        if not isinstance(rec, dict):
            fails.append(f"{name}: no build_log.json record")
            continue
        if rec.get("built") is not True:
            fails.append(f"{name}: build_log built = {rec.get('built')!r}")
        if rec.get("nan_detected") is not False:
            fails.append(f"{name}: build_log nan_detected = "
                         f"{rec.get('nan_detected')!r}, expected false")
        if rec.get("nan_step") is not None:
            fails.append(f"{name}: build_log nan_step = "
                         f"{rec.get('nan_step')!r}, expected null")

    if len(ai_entries) < MIN_AI_CUSTOMS:
        fails.append(f"only {len(ai_entries)} ai_suggested customs on disk; "
                     f">= {MIN_AI_CUSTOMS} required (one single run plus a "
                     f"batch of >= 2): {ai_entries}")
    elif not fails:
        info.append(f"{len(ai_entries)} ai_suggested customs built with "
                    f"zero NaNs, category 'C', none in the "
                    f"{BENCHMARK_ROSTER_SIZE}-entry benchmark roster: "
                    f"{', '.join(sorted(ai_entries))}")
    return fails, info


# --------------------------------------------------------------------------
# (f) Meshless checkbox + both AI buttons as additive blocks;
#     screenshot evidence in the wave meta dir
# --------------------------------------------------------------------------
def check_f():
    fails, info = [], []
    gui = SAMPLES / "gui_sample_library.py"
    try:
        src = gui.read_text()
    except OSError as exc:
        return [f"cannot read {gui}: {exc}"], info
    widget_lines = {
        "Meshless checkbox": 'Gtk.CheckButton(label="Meshless")',
        "AI suggestion button": 'Gtk.Button(label="AI suggestion")',
        "AI batch button": 'Gtk.Button(label="AI batch")',
    }
    for label, needle in widget_lines.items():
        if needle not in src:
            fails.append(f"{label} constructor line absent from "
                         f"gui_sample_library.py: {needle!r}")
    n_blocks = src.count("Wave B.3 additive hook")
    if n_blocks < 1:
        fails.append("no 'Wave B.3 additive hook' block markers in "
                     "gui_sample_library.py (additive-block discipline "
                     "unevidenced)")
    if not fails:
        info.append(f"Meshless checkbox + AI suggestion/AI batch buttons "
                    f"present; {n_blocks} 'Wave B.3 additive hook' block "
                    f"markers in the GUI source")

    shots = sorted(META.glob("gui_b3*.png"))
    big = [p for p in shots if p.stat().st_size > MIN_SCREENSHOT_BYTES]
    if len(big) < MIN_SCREENSHOTS:
        fails.append(f"screenshot evidence in {META}: {len(big)} gui_b3*.png "
                     f"> 10 KB, expected >= {MIN_SCREENSHOTS}")
    else:
        names = ", ".join(f"{p.name} ({p.stat().st_size // 1024} KB)"
                          for p in big)
        info.append(f"screenshot evidence on disk: {names}")
    return fails, info


# --------------------------------------------------------------------------
# (g) the four shipped verifiers exit 0 AND all 8 snapshot files are
#     SHA-256 byte-identical to SHA_SNAPSHOT.json
# --------------------------------------------------------------------------
def check_g():
    fails, info = [], []
    snapshot = _load_json(META / "SHA_SNAPSHOT.json", fails,
                          "(g) SHA_SNAPSHOT")
    if snapshot is None:
        return fails, info
    if sorted(snapshot) != sorted(SNAPSHOT_FILES):
        fails.append(f"SHA snapshot does not pin exactly the 8 wave-start "
                     f"files: {sorted(snapshot)}")

    n_same = 0
    for rel in SNAPSHOT_FILES:
        path = ROOT / rel
        if not path.is_file():
            fails.append(f"{rel}: missing on disk")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        pinned = snapshot.get(rel)
        if pinned and digest != pinned:
            fails.append(f"{rel}: sha256 {digest[:12]}... != snapshot "
                         f"{pinned[:12]}... (BYTE-FROZEN FILE EDITED — "
                         f"restore from meta/.../shipped_backup/)")
        elif pinned:
            n_same += 1
    if n_same:
        info.append(f"{n_same}/{len(SNAPSHOT_FILES)} snapshot files "
                    f"SHA-256 byte-identical to SHA_SNAPSHOT.json")

    for rel in SHIPPED_VERIFIERS:
        if not (ROOT / rel).is_file():
            continue
        try:
            proc = subprocess.run([str(VENV_PY), rel], cwd=str(ROOT),
                                  capture_output=True, text=True,
                                  timeout=3600)
        except subprocess.TimeoutExpired:
            fails.append(f"{rel}: timed out after 3600 s")
            continue
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
            fails.append(f"{rel}: exit {proc.returncode}; tail: {tail}")
        else:
            info.append(f"{rel}: re-run exit 0")
    return fails, info


# --------------------------------------------------------------------------
# (h) delivery receipt: SendUserFile proactive delivery recorded
#     (files list + status); omitted ONLY under --skip-delivery-check
# --------------------------------------------------------------------------
def check_h():
    fails, info = [], []
    receipt = _load_json(META / "DELIVERY_RECEIPT.json", fails,
                         "(h) DELIVERY_RECEIPT")
    if receipt is None:
        return fails, info
    files = receipt.get("files")
    if not (isinstance(files, list) and files
            and all(isinstance(f, str) for f in files)):
        fails.append(f"receipt 'files' is not a non-empty list of paths: "
                     f"{files!r}")
    else:
        for f in files:
            p = Path(f) if Path(f).is_absolute() else ROOT / f
            if not p.is_file():
                fails.append(f"receipt-listed delivered file missing on "
                             f"disk: {f}")
    status = receipt.get("status")
    if status != "proactive":
        fails.append(f"receipt 'status' = {status!r}, expected 'proactive' "
                     f"(the SendUserFile delivery contract)")
    if not fails:
        info.append(f"DELIVERY_RECEIPT.json records a proactive "
                    f"SendUserFile delivery of {len(files)} file(s), all "
                    f"present on disk")
    return fails, info


# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Wave B.3 stopping-criterion verifier (disk asserts + "
                    "bounded subprocess runs; never edits shipped files).")
    ap.add_argument("--skip-delivery-check", action="store_true",
                    help="omit ONLY check (h) (delivery receipt) for "
                         "pre-delivery iteration; (a)-(g) always run")
    args = ap.parse_args(argv)

    print("=" * 72)
    print("verify_wave_b3 — Wave B.3 stopping-criterion verifier")
    print(f"project root: {ROOT}")
    print("=" * 72)

    boot_fails = []
    manifest = _load_json(PL / "manifest.json", boot_fails, "manifest")
    scoreboard = _load_json(PL / "scoreboard.json", boot_fails, "scoreboard")

    checks = [
        ("a", "meshless imports under .venv; CLI slice render at a named "
              "plane+depth, documented LUT, clean scored frame", check_a),
        ("b", "MESHLESS_DISPATCH hook present; GUI constructs headlessly "
              "under system python3", check_b),
        ("c", "manifest provenance revision_log; flagged boxes repaired; "
              "re-snipped crops_b3", lambda: check_c(manifest)),
        ("d", "slice-family v3 atoms composed; scoreboard v3 JSON+md; B.2 "
              "archive + calibration row + bit-identical carry-over",
         lambda: check_d(manifest, scoreboard)),
        ("e", "AI-suggested customs (single + batch >= 2) built, zero "
              "NaNs, CUSTOM category", check_e),
        ("f", "Meshless checkbox + AI buttons as additive blocks; "
              "screenshot evidence in the wave meta dir", check_f),
        ("g", "four shipped verifiers exit 0; 8 snapshot files SHA-256 "
              "byte-identical", check_g),
    ]
    if args.skip_delivery_check:
        skipped_h = True
    else:
        skipped_h = False
        checks.append(("h", "delivery receipt records the SendUserFile "
                            "proactive delivery (files + status)", check_h))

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
    if skipped_h:
        print("\n[SKIP] (h) delivery receipt — omitted by "
              "--skip-delivery-check (pre-delivery iteration only)")

    print("\n" + "=" * 72)
    summary = "  ".join(f"({k})={'PASS' if v else 'FAIL'}"
                        for k, v in results.items())
    if skipped_h:
        summary += "  (h)=SKIPPED"
    n_ok = sum(results.values())
    overall = n_ok == len(results)
    print(summary)
    print(f"OVERALL: {'PASS' if overall else 'FAIL'} "
          f"({n_ok}/{len(results)} checks run"
          f"{'; (h) skipped' if skipped_h else ''})")
    print("=" * 72)
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
