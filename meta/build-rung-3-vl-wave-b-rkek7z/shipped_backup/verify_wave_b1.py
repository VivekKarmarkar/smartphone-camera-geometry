"""verify_wave_b1 — the rung 3-vL Wave B.1 stopping-criterion verifier.

One job: assert the Wave-B.1 deliverables EXACTLY, from artifacts on disk,
with a printed per-check report. Exit 0 iff every check passes, else 1.
PURE DISK + importable-module asserts: no GPU work, no network, no Genesis
import, no fresh renders.

Binding contract: meta/build-rung-3-vl-wave-b-1ny9q0v/WAVE_B1_CONTRACT.md
(Contracts J-O). Asserted, items (a)-(f):
  (a) TAGS (O-C2/O-C3/O-C4/O-I3) — every samples/specs/*.json carries
      tag + category; all 12 wave_b_manifest.json roster ids have tag 'B'
      and category 'B'; every non-roster spec has category 'C' and a
      non-empty custom tag.
  (b) UNDELETABLE GUARD (O-C5/O-C6/O-C7, O-I1/O-I2) —
      library_meta.delete_entry() raises PermissionError for EVERY roster
      id and all 12 artifact sets are intact afterwards; a SCRATCH custom
      entry (temp namespace, created + fully cleaned by this verifier)
      round-trips delete -> samples/trash/ staging (NO unlink) -> restore
      bit-identically, build_log record included.
  (c) SPHERE OUTER (Contract M, M.4) — a sphere-outer spec exists and
      validates (jsonschema + ceiling_validator bit-identical
      re-validation); build_log.json records a NaN-free >= 60-step settle
      with N_pinned >= 8 at tau == 5e-4 and xy_drift <= 1e-4 m; the npz
      tet-volume sum / ((4/3)*pi*R^3) is in [0.99, 1.005] and the AABB
      matches the baked tangent frame (M-C4/M-C5).
  (d) ADAPTIVE SIZING (L.4) — for every built entry the DISJUNCTION:
      E_mean(npz) <= feature_min_radius/3 OR the explicit loud
      ADAPTIVE_SIZING_CAP_BOUND warning is present (L-V2); plus
      n_elements <= TET_CAP unconditionally (L-V1), warning <=> cap_bound
      consistency (L-V3), and npz-recomputed E_mean == logged
      mean_tet_edge_m at rtol 1e-9 (L-V4). Includes the rebuilt Mickey
      (1.5 mm ear, J.3 fixture).
  (e) kPa (Contract N) — knife.py's two scalar_bar_args sites both read
      'E (kPa)' with the FROZEN off-mesh placement constants (N-C3/N-C4),
      zero 'E (Pa)' remains (N-I3); every cached npz emap stays in the Pa
      band [1e3, 1e6] (N-I1); ALL preset PNGs exist and are > 10 KB (N-C5).
  (f) DEFAULT-VIEW SMOKE — samples/screenshots/gui_smoke_default.png
      exists and is > 10 KB (the old gui_smoke.png > 10 KB contract stays
      untouched as its own check).

Composition, not modification (the I-C7 extension pattern): imports the
shipped `Report` helper from verify_all read-only, the untouched
ceiling_validator, and the SHARED Contract-J/K arithmetic from
geometry_wave_b (feature_min_radius, mean_tet_edge — J-I1/K-I2: the same
functions the builder used). The roster comes from library_meta (runtime
single source of truth, O.1). verify_all.py / verify_wave_b.py are NEVER
edited.

Paths resolve relative to the project root (= parent of the samples/ dir
containing this script), so it works from any cwd:
  cd "<project-root>" && .venv/bin/python samples/verify_wave_b1.py
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = PROJECT_ROOT / "samples"
SPECS_DIR = SAMPLES_DIR / "specs"
CACHE_DIR = SAMPLES_DIR / "cache"
SCREENSHOT_DIR = SAMPLES_DIR / "screenshots"
BUILD_LOG_PATH = SAMPLES_DIR / "build_log.json"
SCHEMA_PATH = SAMPLES_DIR / "sample_schema.json"
KNIFE_PATH = SAMPLES_DIR / "knife.py"
GUI_SMOKE_DEFAULT_PATH = SCREENSHOT_DIR / "gui_smoke_default.png"
GUI_SMOKE_PATH = SCREENSHOT_DIR / "gui_smoke.png"

sys.path.insert(0, str(SAMPLES_DIR))    # read-only imports of shipped modules
import ceiling_validator                 # noqa: E402  (untouched, H-C1)
import geometry_wave_b as gwb            # noqa: E402  (shared J/K arithmetic, J-I1/K-I2)
import library_meta as lm                # noqa: E402  (Contract O policy, O-C8)
from verify_all import Report, _is_number  # noqa: E402  (I-C7 composition)

import jsonschema                        # noqa: E402  (.venv dependency)

PLANES = ("axial", "sagittal", "coronal")
PNG_MIN_BYTES = 10 * 1024            # each screenshot must be LARGER than 10 KB
MIN_SETTLE_STEPS = 60                # NaN-free implicit-solver gravity settle
ROSTER_SIZE = 12                     # the wave_b_manifest.json benchmark roster (O.1)
TAU_SPHERE = gwb.TAU_BC["sphere"]    # 5e-4 m — FROZEN sphere tau prior (M.1/M-C2)
N_PIN_MIN = gwb.N_PIN_MIN            # 8 (G-C1, carried by M-C2)
DRIFT_TOL = gwb.DRIFT_TOL            # 1e-4 m — no-roll bound (M-C6)
VOL_RATIO_BAND = (0.99, 1.005)       # sum tet vol / ((4/3)*pi*R^3) (M-C4)
ZMIN_ATOL = 1e-6                     # m — baked tangency band (M-C5)
BBOX_RTOL = 0.01                     # x R — faceting chordal deficit band (M-C5)
EDGE_RTOL = 1e-9                     # L-V4 log-vs-npz E_mean agreement
PA_BAND = (1e3, 1e6)                 # Pa — N-I1 stored-emap band (C-C1 envelope)
MICKEY_ID = "hemisphere_mickey_mouse_inclusion"
MICKEY_R_FEAT = 1.5e-3               # m — the 1.5 mm ear (J.3 binding fixture)
CAP_WARNING_CODE = "ADAPTIVE_SIZING_CAP_BOUND"   # exact L.3 schema
SCRATCH_ID = "zz_verify_b1_scratch"  # temp namespace — never a real custom

# N-C4 FROZEN placement, compared whitespace-insensitively against knife.py source.
FROZEN_BAR_NORM = ('scalar_bar_args={"title":"E(kPa)","vertical":True,'
                   '"position_x":0.88,"position_y":0.25,"width":0.06,"height":0.50}')


def _load_json(path):
    """Returns (obj, error_string). obj is None on any failure."""
    if not path.exists():
        return None, "file missing"
    try:
        with open(path) as f:
            return json.load(f), None
    except (json.JSONDecodeError, OSError) as e:
        return None, f"unparseable: {e}"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _png_size(path):
    return path.stat().st_size if path.exists() else None


def _load_mesh_npz(eid):
    """(vertices f64 (n,3), tets i64 (m,4), emap f64 (m,)) or raises."""
    with np.load(CACHE_DIR / f"{eid}_mesh.npz") as data:
        return (np.asarray(data["vertices"], dtype=np.float64),
                np.asarray(data["tets"], dtype=np.int64),
                np.asarray(data["emap"], dtype=np.float64))


# ---------------------------------------------------------------------------
# (a) TAGS — O-C2/O-C3/O-C4/O-I3
# ---------------------------------------------------------------------------

def check_tags(rep, roster, spec_ids):
    missing = [r for r in roster if r not in spec_ids]
    rep.check(f"b1 tags: all {ROSTER_SIZE} roster ids have specs in samples/specs/ (O-C4)",
              len(roster) == ROSTER_SIZE and not missing,
              f"roster={len(roster)} ids" + ("" if not missing else f", missing specs: {missing}"))
    for eid in spec_ids:
        spec, err = _load_json(SPECS_DIR / f"{eid}.json")
        tag = spec.get("tag") if isinstance(spec, dict) else None
        cat = spec.get("category") if isinstance(spec, dict) else None
        if eid in roster:
            rep.check(f"b1 tags[{eid}]: benchmark — tag == 'B' and category == 'B' (O-C2)",
                      tag == "B" and cat == "B",
                      err or f"tag={tag!r}, category={cat!r}")
        else:
            ok = isinstance(tag, str) and bool(tag.strip()) and cat == "C"
            rep.check(f"b1 tags[{eid}]: custom — non-empty tag and category == 'C' (O-C3)",
                      ok, err or f"tag={tag!r}, category={cat!r}")


# ---------------------------------------------------------------------------
# (b) UNDELETABLE GUARD — O-C5/O-C6/O-C7, O-I1/O-I2
# ---------------------------------------------------------------------------

def check_benchmark_guard(rep, roster):
    for eid in roster:
        before = lm.entry_artifacts(eid)
        raised, err = False, ""
        try:
            lm.delete_entry(eid)
        except PermissionError:
            raised = True
        except Exception as e:           # any other exception is NOT the contract
            err = f"{type(e).__name__}: {e}"
        rep.check(f"b1 guard[{eid}]: delete_entry raises PermissionError (O-C5)",
                  raised, err or ("PermissionError" if raised else "no exception raised"))

        after = lm.entry_artifacts(eid)
        core = [lm.spec_path(eid), CACHE_DIR / f"{eid}_mesh.npz"]
        core += [SCREENSHOT_DIR / f"{eid}_{p}.png" for p in PLANES]
        core_ok = all(p.exists() for p in core)
        rep.check(f"b1 guard[{eid}]: spec/cache/screenshot set intact after refused delete (O-I1)",
                  after == before and core_ok,
                  f"{len(after)} artifacts (spec+npz+3 PNGs present: {core_ok})")


def _scratch_files(eid):
    """The synthetic artifact set of the SCRATCH entry (paths -> payload bytes)."""
    return {
        lm.spec_path(eid): json.dumps(
            {"name": eid, "tag": "verify-b1-scratch", "category": "C"}, indent=2).encode(),
        CACHE_DIR / f"{eid}_mesh.npz": b"\x93NUMPY-verify-b1-scratch-npz",
        CACHE_DIR / f"{eid}_v1.000e-09.stl": b"solid scratch\nendsolid scratch\n",
        SCREENSHOT_DIR / f"{eid}_axial.png": b"\x89PNG-verify-b1-scratch-a",
        SCREENSHOT_DIR / f"{eid}_sagittal.png": b"\x89PNG-verify-b1-scratch-s",
        SCREENSHOT_DIR / f"{eid}_coronal.png": b"\x89PNG-verify-b1-scratch-c",
    }


def _cleanup_scratch(eid):
    """Remove every trace of the SCRATCH entry (scratch namespace ONLY — these
    are this verifier's own synthetic files, never library artifacts)."""
    for p in _scratch_files(eid):
        if p.exists():
            os.unlink(p)
    base = lm.TRASH_DIR / eid
    if base.is_dir():
        for d in sorted(base.rglob("*"), reverse=True):
            os.unlink(d) if d.is_file() else d.rmdir()
        base.rmdir()
    log = lm._read_build_log()
    if eid in log:
        del log[eid]
        lm._write_build_log(log)


def check_trash_roundtrip(rep):
    eid = SCRATCH_ID
    _cleanup_scratch(eid)                # pre-clean leftovers of a crashed prior run
    pre_log_bytes = BUILD_LOG_PATH.read_bytes()
    files = _scratch_files(eid)
    record = {"entry": eid, "built": False, "scratch": "verify_wave_b1 O-I2 round-trip"}
    del_ok = res_ok = False
    del_detail = res_detail = ""
    try:
        for p, payload in files.items():
            p.write_bytes(payload)
        log = lm._read_build_log()
        log[eid] = record
        lm._write_build_log(log)
        hashes = {p: _sha256(p) for p in files}

        manifest = lm.delete_entry(eid)
        ts = manifest["timestamp"]
        stage = lm.TRASH_DIR / eid / ts
        live_gone = not any(p.exists() for p in files)
        key_gone = eid not in lm._read_build_log()
        record_staged = (stage / lm.BUILD_LOG_STAGE_NAME).exists()
        staged_identical = all(
            (stage / p.relative_to(SAMPLES_DIR)).exists()
            and _sha256(stage / p.relative_to(SAMPLES_DIR)) == hashes[p]
            for p in files)
        del_ok = (live_gone and key_gone and record_staged and staged_identical
                  and len(manifest["staged"]) == len(files))
        del_detail = (f"staged {len(manifest['staged'])}/{len(files)} files under "
                      f"samples/trash/{eid}/; live_gone={live_gone}, log_key_gone={key_gone}, "
                      f"staged_bit_identical={staged_identical}, "
                      f"build_log_entry.json={record_staged}")

        result = lm.restore_entry(eid)
        back_identical = all(p.exists() and _sha256(p) == hashes[p] for p in files)
        record_back = lm._read_build_log().get(eid) == record
        marked = ((lm.TRASH_DIR / eid / (ts + lm.RESTORED_MARKER)).is_dir()
                  and lm.list_stagings(eid) == [])
        res_ok = (back_identical and record_back
                  and result["build_log_record_restored"] is True and marked)
        res_detail = (f"restored_bit_identical={back_identical}, "
                      f"build_log_record_restored={record_back}, "
                      f"staging_marked_.restored={marked}")
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
        del_detail = del_detail or err
        res_detail = res_detail or err
    finally:
        _cleanup_scratch(eid)

    rep.check(f"b1 trash[{eid}]: custom delete stages the full artifact set to "
              "samples/trash/ bit-identically, NO unlink (O-C6/O-I2)", del_ok, del_detail)
    rep.check(f"b1 trash[{eid}]: restore reverses the delete bit-identically, "
              "build_log record included (O-C7/O-I2)", res_ok, res_detail)

    post_log_bytes = BUILD_LOG_PATH.read_bytes()
    sem_equal = json.loads(post_log_bytes) == json.loads(pre_log_bytes)
    rep.check("b1 trash: live build_log.json unchanged after round-trip + cleanup",
              sem_equal,
              f"semantically_equal={sem_equal}, "
              f"byte_identical={post_log_bytes == pre_log_bytes}")


# ---------------------------------------------------------------------------
# (c) SPHERE OUTER — Contract M / M.4
# ---------------------------------------------------------------------------

def check_schema(rep):
    rel = SCHEMA_PATH.relative_to(PROJECT_ROOT)
    schema, err = _load_json(SCHEMA_PATH)
    if schema is not None:
        try:
            jsonschema.Draft202012Validator.check_schema(schema)
        except jsonschema.SchemaError as e:
            schema, err = None, f"invalid schema: {e.message}"
    if not rep.check(f"b1: schema {rel} exists and is a valid draft 2020-12 JSON Schema",
                     schema is not None, err or ""):
        return None
    return jsonschema.Draft202012Validator(schema)


def check_sphere_outer(rep, spec_ids, log, validator):
    sphere_ids = []
    for eid in spec_ids:
        spec, _ = _load_json(SPECS_DIR / f"{eid}.json")
        if isinstance(spec, dict) and spec.get("outer_geometry") == "sphere":
            sphere_ids.append(eid)
    if not rep.check("b1 sphere: a sphere-outer spec exists (Contract M)",
                     bool(sphere_ids), f"found={sphere_ids}"):
        for tail in ("passes jsonschema", "passes ceiling_validator",
                     f"NaN-free settle >= {MIN_SETTLE_STEPS} steps",
                     f"N_pinned >= {N_PIN_MIN} at tau == {TAU_SPHERE:g}",
                     "no-roll xy_drift", "npz volume vs (4/3)*pi*R^3", "npz AABB tangent frame"):
            rep.check(f"b1 sphere: {tail}", False, "no sphere-outer spec on disk")
        return

    for eid in sphere_ids:
        spec, err = _load_json(SPECS_DIR / f"{eid}.json")

        if validator is None:
            rep.check(f"b1 sphere[{eid}]: spec passes jsonschema", False, "schema unavailable")
        else:
            errors = list(validator.iter_errors(spec))
            rep.check(f"b1 sphere[{eid}]: spec passes jsonschema", not errors,
                      "0 errors" if not errors
                      else f"{len(errors)} error(s); first: {errors[0].message}")

        try:
            revalidated, warnings = ceiling_validator.validate_spec(spec)
            clamps = ceiling_validator.clamp_warnings(warnings)
            ok = revalidated == spec and not clamps
            rep.check(f"b1 sphere[{eid}]: spec passes ceiling_validator "
                      "(bit-identical re-validation)", ok,
                      "V(s) == s, zero clamp warnings" if ok
                      else f"identical={revalidated == spec}, "
                           f"clamp_warnings={[w['code'] for w in clamps]}")
        except Exception as e:
            rep.check(f"b1 sphere[{eid}]: spec passes ceiling_validator "
                      "(bit-identical re-validation)", False, f"{type(e).__name__}: {e}")

        rec = log.get(eid)
        rec = rec if isinstance(rec, dict) else {}
        settle = rec.get("settle") if isinstance(rec.get("settle"), dict) else {}
        steps = settle.get("steps")
        rep.check(f"b1 sphere[{eid}]: built, NaN-free settle >= {MIN_SETTLE_STEPS} steps (M.4)",
                  rec.get("built") is True and _is_number(steps)
                  and steps >= MIN_SETTLE_STEPS and rec.get("nan_detected") is False,
                  f"built={rec.get('built')!r}, steps={steps!r}, "
                  f"nan_detected={rec.get('nan_detected')!r}")

        bc = rec.get("bottom_bc") if isinstance(rec.get("bottom_bc"), dict) else {}
        n_pinned, tau_used = bc.get("n_pinned"), bc.get("tau_used")
        rep.check(f"b1 sphere[{eid}]: N_pinned >= {N_PIN_MIN} at tau == {TAU_SPHERE:g} m (M-C2)",
                  _is_number(n_pinned) and n_pinned >= N_PIN_MIN and tau_used == TAU_SPHERE,
                  f"n_pinned={n_pinned!r}, tau_used={tau_used!r}")

        sw = rec.get("settle_witness") if isinstance(rec.get("settle_witness"), dict) else {}
        drift = sw.get("xy_drift_m")
        rep.check(f"b1 sphere[{eid}]: no-roll xy_drift <= {DRIFT_TOL:g} m (M-C6)",
                  _is_number(drift) and abs(drift) <= DRIFT_TOL,
                  f"xy_drift_m={drift!r}, z_sag_m={sw.get('z_sag_m')!r}")

        try:
            R = float(spec["dimensions"]["radius_m"])
            verts, tets, _ = _load_mesh_npz(eid)
            corners = verts[tets]                       # (m, 4, 3)
            vols = np.abs(np.linalg.det(corners[:, 1:] - corners[:, :1])) / 6.0
            ratio = float(vols.sum()) / gwb.volume_sphere(R)
            rep.check(f"b1 sphere[{eid}]: npz tet volume / ((4/3)*pi*R^3) in "
                      f"[{VOL_RATIO_BAND[0]}, {VOL_RATIO_BAND[1]}] (M-C4, Contract-F rule)",
                      VOL_RATIO_BAND[0] <= ratio <= VOL_RATIO_BAND[1], f"ratio={ratio:.6f}")

            lo, hi = verts.min(axis=0), verts.max(axis=0)
            tol = BBOX_RTOL * R
            bbox_ok = (abs(lo[2]) <= ZMIN_ATOL
                       and abs(lo[0] + R) <= tol and abs(hi[0] - R) <= tol
                       and abs(lo[1] + R) <= tol and abs(hi[1] - R) <= tol
                       and abs(hi[2] - 2.0 * R) <= tol)
            rep.check(f"b1 sphere[{eid}]: npz AABB matches the baked tangent frame "
                      f"(z_min ~ 0 atol {ZMIN_ATOL:g}; extents ~ [-R,-R,0]x[R,R,2R] "
                      f"within {BBOX_RTOL:g}*R) (M-C5)", bbox_ok,
                      f"lo={np.round(lo, 6).tolist()}, hi={np.round(hi, 6).tolist()}, R={R:g}")
        except Exception as e:
            detail = f"{type(e).__name__}: {e}"
            rep.check(f"b1 sphere[{eid}]: npz tet volume / ((4/3)*pi*R^3) in "
                      f"[{VOL_RATIO_BAND[0]}, {VOL_RATIO_BAND[1]}] (M-C4, Contract-F rule)",
                      False, detail)
            rep.check(f"b1 sphere[{eid}]: npz AABB matches the baked tangent frame "
                      f"(z_min ~ 0 atol {ZMIN_ATOL:g}; extents ~ [-R,-R,0]x[R,R,2R] "
                      f"within {BBOX_RTOL:g}*R) (M-C5)", False, detail)


# ---------------------------------------------------------------------------
# (d) ADAPTIVE SIZING — L.4 (L-V1..L-V4) via the SHARED gwb arithmetic
# ---------------------------------------------------------------------------

def check_adaptive_sizing(rep, built_ids, log):
    mspec, merr = _load_json(SPECS_DIR / f"{MICKEY_ID}.json")
    try:
        m_rf = gwb.feature_min_radius(mspec) if isinstance(mspec, dict) else None
    except Exception as e:
        m_rf, merr = None, f"{type(e).__name__}: {e}"
    rep.check(f"b1 sizing: Mickey feature_min_radius == {MICKEY_R_FEAT:g} m "
              "(the 1.5 mm ear; J.3 binding fixture)", m_rf == MICKEY_R_FEAT,
              merr or f"feature_min_radius={m_rf!r}")
    rep.check("b1 sizing: built entries found in build_log.json", bool(built_ids),
              f"{len(built_ids)} built entries (incl. Mickey: {MICKEY_ID in built_ids})")

    for eid in built_ids:
        rec = log[eid]
        ads = rec.get("adaptive_sizing")
        ads = ads if isinstance(ads, dict) else None

        n_el = rec.get("n_elements")
        rep.check(f"b1 sizing[{eid}]: n_elements <= TET_CAP == {gwb.TET_CAP} (L-V1)",
                  _is_number(n_el) and n_el <= gwb.TET_CAP, f"n_elements={n_el!r}")

        spec, _ = _load_json(SPECS_DIR / f"{eid}.json")
        r_feat = e_mean = None
        derive_err = ""
        try:
            r_feat = gwb.feature_min_radius(spec)        # shared J-I1 function
            verts, tets, _ = _load_mesh_npz(eid)
            e_mean = gwb.mean_tet_edge(verts, tets)      # shared K-I2 definition
        except Exception as e:
            derive_err = f"{type(e).__name__}: {e}"

        warn = ads.get("warning") if ads else None
        cap_bound = ads.get("cap_bound") if ads else None
        loud = (cap_bound is True and isinstance(warn, dict)
                and warn.get("code") == CAP_WARNING_CODE)
        if derive_err:
            ok, detail = False, derive_err
        elif math.isinf(r_feat):
            ok, detail = True, "no regions — no feature constraint (K-C1)"
        else:
            rule_met = e_mean <= r_feat / 3.0
            ok = rule_met or loud
            detail = (f"E_mean={e_mean:.4e} m vs r_feat/3={r_feat / 3.0:.4e} m "
                      f"(rule_met={rule_met}); cap_bound={cap_bound!r}, loud_warning={loud}")
        rep.check(f"b1 sizing[{eid}]: E_mean <= feature_min_radius/3 OR explicit "
                  f"{CAP_WARNING_CODE} warning (L-V2 disjunction)", ok, detail)

        if ads is None:
            rep.check(f"b1 sizing[{eid}]: cap_bound == (v_max_final > v_max_feature) "
                      "and warning <=> cap_bound (L-V3)", False, "adaptive_sizing record missing")
            rep.check(f"b1 sizing[{eid}]: npz-recomputed E_mean == logged mean_tet_edge_m "
                      f"(rtol {EDGE_RTOL:g}, L-V4)", False, "adaptive_sizing record missing")
            continue

        v_final, v_feat = ads.get("v_max_final_m3"), ads.get("v_max_feature_m3")
        expect_cb = _is_number(v_final) and _is_number(v_feat) and v_final > v_feat
        lv3 = (ads.get("cap_bound") == expect_cb
               and (ads.get("warning") is not None) == bool(ads.get("cap_bound"))
               and (not loud or warn.get("tet_cap") == gwb.TET_CAP))
        rep.check(f"b1 sizing[{eid}]: cap_bound == (v_max_final > v_max_feature) "
                  "and warning <=> cap_bound (L-V3)", lv3,
                  f"cap_bound={ads.get('cap_bound')!r}, expected={expect_cb}, "
                  f"warning={'present' if ads.get('warning') is not None else 'null'}")

        logged = ads.get("mean_tet_edge_m")
        lv4 = (e_mean is not None and _is_number(logged)
               and abs(e_mean - logged) <= EDGE_RTOL * abs(logged))
        rep.check(f"b1 sizing[{eid}]: npz-recomputed E_mean == logged mean_tet_edge_m "
                  f"(rtol {EDGE_RTOL:g}, L-V4)", lv4,
                  derive_err or f"npz E_mean={e_mean!r}, logged={logged!r}")


# ---------------------------------------------------------------------------
# (e) kPa — Contract N (source witnesses + Pa-band + preset PNGs)
# ---------------------------------------------------------------------------

def check_kpa(rep, built_ids):
    rel = KNIFE_PATH.relative_to(PROJECT_ROOT)
    try:
        src = KNIFE_PATH.read_text()
    except OSError as e:
        src = None
        for tail in ("exactly 2 scalar_bar_args sites titled 'E (kPa)' (N-C3/N-I3)",
                     "both sites carry the FROZEN off-mesh placement (N-C4)",
                     "zero 'E (Pa)' occurrences remain (N-I3)"):
            rep.check(f"b1 kPa: {rel} {tail}", False, f"{type(e).__name__}: {e}")
    if src is not None:
        norm = re.sub(r"\s+", "", src)
        n_sites = norm.count("scalar_bar_args=")
        n_titles = norm.count('"title":"E(kPa)"')
        n_frozen = norm.count(FROZEN_BAR_NORM)
        rep.check(f"b1 kPa: {rel} has exactly 2 scalar_bar_args sites, both titled "
                  "'E (kPa)' (N-C3/N-I3)",
                  n_sites == 2 and n_titles == 2,
                  f"sites={n_sites}, 'E (kPa)' titles={n_titles}")
        rep.check(f"b1 kPa: {rel} carries the FROZEN off-mesh placement constants at both "
                  "sites (vertical, 0.88/0.25/0.06/0.50; N-C4/P3b)", n_frozen == 2,
                  f"frozen-constant sites={n_frozen}")
        rep.check(f"b1 kPa: zero 'E (Pa)' occurrences remain in {rel} (N-I3)",
                  "E (Pa)" not in src, f"occurrences={src.count('E (Pa)')}")

    for eid in built_ids:
        try:
            _, _, emap = _load_mesh_npz(eid)
            lo, hi = float(emap.min()), float(emap.max())
            rep.check(f"b1 kPa[{eid}]: npz emap stays in the Pa band "
                      f"[{PA_BAND[0]:g}, {PA_BAND[1]:g}] (N-I1)",
                      PA_BAND[0] <= lo and hi <= PA_BAND[1],
                      f"emap in [{lo:g}, {hi:g}] Pa")
        except Exception as e:
            rep.check(f"b1 kPa[{eid}]: npz emap stays in the Pa band "
                      f"[{PA_BAND[0]:g}, {PA_BAND[1]:g}] (N-I1)",
                      False, f"{type(e).__name__}: {e}")

        sizes = {p: _png_size(SCREENSHOT_DIR / f"{eid}_{p}.png") for p in PLANES}
        ok = all(s is not None and s > PNG_MIN_BYTES for s in sizes.values())
        rep.check(f"b1 kPa[{eid}]: all 3 regenerated preset PNGs exist and > 10 KB (N-C5)",
                  ok, ", ".join(f"{p}={s if s is not None else 'missing'}"
                                for p, s in sizes.items()))


# ---------------------------------------------------------------------------
# (f) DEFAULT-VIEW SMOKE
# ---------------------------------------------------------------------------

def check_default_view(rep):
    for path, label in ((GUI_SMOKE_DEFAULT_PATH, "default-view GUI smoke (B.1)"),
                        (GUI_SMOKE_PATH, "Wave B GUI smoke (untouched prior contract)")):
        rel = path.relative_to(PROJECT_ROOT)
        size = _png_size(path)
        rep.check(f"b1 gui: {label} screenshot {rel} exists and > 10 KB",
                  size is not None and size > PNG_MIN_BYTES,
                  "file missing" if size is None else f"{size} bytes")


# ---------------------------------------------------------------------------

def main():
    rep = Report()

    try:
        roster = lm.benchmark_roster()
    except Exception as e:
        roster = []
        rep.check("b1 roster: wave_b_manifest.json yields the 12-id benchmark roster (O.1)",
                  False, f"{type(e).__name__}: {e}")
    else:
        rep.check("b1 roster: wave_b_manifest.json yields the 12-id benchmark roster (O.1)",
                  len(roster) == ROSTER_SIZE, f"{len(roster)} ids")

    spec_ids = sorted(p.stem for p in SPECS_DIR.glob("*.json"))
    log, err = _load_json(BUILD_LOG_PATH)
    rep.check("b1: samples/build_log.json exists and parses as JSON", log is not None, err or "")
    log = log if isinstance(log, dict) else {}
    built_ids = [eid for eid in spec_ids
                 if isinstance(log.get(eid), dict) and log[eid].get("built") is True]

    check_tags(rep, roster, spec_ids)                    # (a)
    check_benchmark_guard(rep, roster)                   # (b) 12-id refusal + intact sets
    check_trash_roundtrip(rep)                           # (b) scratch round-trip
    validator = check_schema(rep)
    check_sphere_outer(rep, spec_ids, log, validator)    # (c)
    check_adaptive_sizing(rep, built_ids, log)           # (d)
    check_kpa(rep, built_ids)                            # (e)
    check_default_view(rep)                              # (f)

    total = len(rep.results)
    failed = rep.n_failed
    print(f"\n{'=' * 60}\nverify_wave_b1: {total - failed}/{total} checks passed"
          + ("" if failed == 0 else f", {failed} FAILED"))
    if failed:
        print("FAILED checks:")
        for ok, name, detail in rep.results:
            if not ok:
                print(f"  - {name}" + (f" ({detail})" if detail else ""))
        return 1
    print("ALL CHECKS PASSED — Wave B.1 stopping criterion satisfied")
    return 0


if __name__ == "__main__":
    sys.exit(main())
