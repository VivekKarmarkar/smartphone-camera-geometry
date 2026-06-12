"""verify_all — the rung 3-vL Wave A stopping-criterion verifier.

One job: assert the Wave-A deliverables EXACTLY, from artifacts on disk,
with a printed per-check report. Exit 0 iff every check passes, else 1.

Asserted (PLAN stopping criteria 1-3; SPEC_CHECKLIST items 39-40):
  1. samples/specs/model1_shallow.json and samples/specs/model2_deep.json
     exist, parse as JSON, declare route "fem_internals", and contain BOTH
     requested and applied E values for matrix and inclusion(s).
  2. Six knife screenshots samples/screenshots/<entry>_{axial,sagittal,
     coronal}.png exist for both entries, each larger than 10 KB.
  3. samples/build_log.json records, for both entries: built true,
     inclusion_tet_count >= 50, settle steps >= 60 (implicit solver),
     nan_detected false.

Paths resolve relative to the project root (= parent of the samples/ dir
containing this script), so it works from any cwd:
  cd "<project-root>" && .venv/bin/python samples/verify_all.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = PROJECT_ROOT / "samples"
SPECS_DIR = SAMPLES_DIR / "specs"
SCREENSHOT_DIR = SAMPLES_DIR / "screenshots"
BUILD_LOG_PATH = SAMPLES_DIR / "build_log.json"

ENTRIES = ("model1_shallow", "model2_deep")
PLANES = ("axial", "sagittal", "coronal")
PNG_MIN_BYTES = 10 * 1024   # each screenshot must be LARGER than 10 KB
MIN_INCLUSION_TETS = 50     # FORMAL_CONTRACT B-C3
MIN_SETTLE_STEPS = 60       # implicit-solver gravity settle


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Report:
    def __init__(self):
        self.results = []  # (ok, name, detail)

    def check(self, name, ok, detail=""):
        self.results.append((bool(ok), name, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
        return bool(ok)

    @property
    def n_failed(self):
        return sum(1 for ok, _, _ in self.results if not ok)


def _load_json(path):
    """Returns (obj, error_string). obj is None on any failure."""
    if not path.exists():
        return None, "file missing"
    try:
        with open(path) as f:
            return json.load(f), None
    except (json.JSONDecodeError, OSError) as e:
        return None, f"unparseable: {e}"


def check_specs(rep):
    """Criterion 1: both spec JSONs, route, and {requested, applied} E provenance."""
    for entry in ENTRIES:
        path = SPECS_DIR / f"{entry}.json"
        rel = path.relative_to(PROJECT_ROOT)
        spec, err = _load_json(path)
        if not rep.check(f"spec {rel} exists and parses as JSON", spec is not None, err or str(rel)):
            for tail in ("route == 'fem_internals'", "E_matrix has requested+applied",
                         "every inclusion E has requested+applied"):
                rep.check(f"spec {entry}: {tail}", False, "spec unavailable")
            continue

        rep.check(f"spec {entry}: route == 'fem_internals'",
                  spec.get("route") == "fem_internals", f"route={spec.get('route')!r}")

        em = spec.get("E_matrix")
        em_ok = isinstance(em, dict) and _is_number(em.get("requested")) and _is_number(em.get("applied"))
        rep.check(f"spec {entry}: E_matrix has requested+applied", em_ok, f"E_matrix={em!r}")

        incs = spec.get("inclusions")
        if not isinstance(incs, list) or not incs:
            rep.check(f"spec {entry}: every inclusion E has requested+applied", False,
                      f"inclusions={incs!r} (need a non-empty list)")
            continue
        bad = []
        for i, inc in enumerate(incs):
            e = inc.get("E") if isinstance(inc, dict) else None
            if not (isinstance(e, dict) and _is_number(e.get("requested")) and _is_number(e.get("applied"))):
                bad.append(i)
        rep.check(f"spec {entry}: every inclusion E has requested+applied",
                  not bad, f"{len(incs)} inclusion(s)" if not bad else f"bad inclusion indices {bad}")


def check_screenshots(rep):
    """Criterion 2: six knife PNGs, each > 10 KB."""
    for entry in ENTRIES:
        for plane in PLANES:
            path = SCREENSHOT_DIR / f"{entry}_{plane}.png"
            rel = path.relative_to(PROJECT_ROOT)
            size = path.stat().st_size if path.exists() else None
            rep.check(f"screenshot {rel} exists and > 10 KB",
                      size is not None and size > PNG_MIN_BYTES,
                      "file missing" if size is None else f"{size} bytes")


def check_build_log(rep):
    """Criterion 3: build_log.json per-entry build/resolution/settle/NaN records."""
    rel = BUILD_LOG_PATH.relative_to(PROJECT_ROOT)
    log, err = _load_json(BUILD_LOG_PATH)
    if not rep.check(f"{rel} exists and parses as JSON", log is not None, err or str(rel)):
        for entry in ENTRIES:
            rep.check(f"build_log[{entry}]: built/inclusion_tets/settle/NaN", False, "log unavailable")
        return

    for entry in ENTRIES:
        rec = log.get(entry)
        if not rep.check(f"build_log[{entry}] present", isinstance(rec, dict),
                         "" if isinstance(rec, dict) else f"entries on disk: {sorted(log.keys())}"):
            for tail in ("built == true", f"inclusion_tet_count >= {MIN_INCLUSION_TETS}",
                         f"settle steps >= {MIN_SETTLE_STEPS} (implicit solver)", "nan_detected == false"):
                rep.check(f"build_log[{entry}]: {tail}", False, "record unavailable")
            continue

        rep.check(f"build_log[{entry}]: built == true", rec.get("built") is True,
                  f"built={rec.get('built')!r}")

        n_inc = rec.get("inclusion_tet_count")
        rep.check(f"build_log[{entry}]: inclusion_tet_count >= {MIN_INCLUSION_TETS}",
                  _is_number(n_inc) and n_inc >= MIN_INCLUSION_TETS,
                  f"inclusion_tet_count={n_inc!r}")

        settle = rec.get("settle") if isinstance(rec.get("settle"), dict) else {}
        steps, solver = settle.get("steps"), settle.get("solver")
        rep.check(f"build_log[{entry}]: settle steps >= {MIN_SETTLE_STEPS} (implicit solver)",
                  _is_number(steps) and steps >= MIN_SETTLE_STEPS and solver == "implicit",
                  f"steps={steps!r}, solver={solver!r}")

        rep.check(f"build_log[{entry}]: nan_detected == false", rec.get("nan_detected") is False,
                  f"nan_detected={rec.get('nan_detected')!r}")


# ---------------------------------------------------------------------------
# Wave B ADDITIVE extension (WAVE_B_CONTRACT.md Contract I, I-C7/I-C8/I-C9).
# Everything above this line is the shipped Wave A verifier, byte-identical
# (I-C6): ENTRIES, check_specs, check_screenshots, check_build_log and their
# call order are unchanged, so the #001/#002 PASS lines are unchanged.
# WAVE_B_EXPECTATIONS is declarative DATA — outer geometry, ordered regions
# with roles, hole anchoring, and the E-C5 unique-E witness — consumed only
# by the NEW check functions appended below (data, not logic).
# ---------------------------------------------------------------------------

MIN_REGION_TETS = 50            # F-C3/I-C4: every region (holes included) >= 50 tets
HOLE_E_APPLIED = 1.0e3          # I-C1/H-C2: a hole sits at the validator E-floor (Pa)
MAX_E_APPLIED_IF_HOLE = 1.0e5   # H-C2: hole-anchored 100x contrast cap (Pa)

WAVE_B_EXPECTATIONS = {
    # entry: {outer_geometry, route, regions [(shape, role) in spec order],
    #         has_hole, n_unique_E}.  Values per APPROXIMATION_TABLE.md +
    #         WAVE_B_CONTRACT.md (meta/build-rung-3-vl-wave-b-rs8dxo/).
    "fig4a_cube_cake": {
        "outer_geometry": "box", "route": "fem_internals",
        "regions": [("cake", "inclusion")], "has_hole": False, "n_unique_E": 2,
    },
    "fig4b_cube_torus": {
        "outer_geometry": "box", "route": "fem_internals",
        "regions": [("torus", "inclusion")], "has_hole": False, "n_unique_E": 2,
    },
    "fig4c_cube_cone_hard": {
        "outer_geometry": "box", "route": "fem_internals",
        "regions": [("cone", "inclusion")], "has_hole": False, "n_unique_E": 2,
    },
    "fig4d_cube_cone_soft": {
        "outer_geometry": "box", "route": "fem_internals",
        "regions": [("cone", "inclusion")], "has_hole": False, "n_unique_E": 2,
    },
    "fig4e_cylinder_hole_inclusion": {
        "outer_geometry": "cylinder", "route": "fem_internals",
        "regions": [("sphere", "inclusion"), ("cake", "hole")],
        "has_hole": True, "n_unique_E": 3,
    },
    "fig4f_hyperboloid_inclusion": {
        "outer_geometry": "hyperboloid", "route": "fem_internals",
        "regions": [("sphere", "inclusion")], "has_hole": False, "n_unique_E": 2,
    },
    "fig4g_hemisphere_blobs": {
        "outer_geometry": "hemisphere", "route": "fem_internals",
        "regions": [("blobs", "inclusion")], "has_hole": False, "n_unique_E": 2,
    },
    "fig5a_hetero_cube1": {
        "outer_geometry": "box", "route": "fem_internals",
        "regions": [("sphere", "inclusion")] * 6, "has_hole": False, "n_unique_E": 7,
    },
    "fig5b_hetero_cube2": {
        "outer_geometry": "box", "route": "fem_internals",
        "regions": [("sphere", "inclusion")] * 6, "has_hole": False, "n_unique_E": 7,
    },
    "fig5c_hetero_hemisphere": {
        "outer_geometry": "hemisphere", "route": "fem_internals",
        "regions": [("sphere", "inclusion")] * 5, "has_hole": False, "n_unique_E": 6,
    },
}


def check_wave_b_specs(rep):
    """I-C8: Wave B spec expectations — outer geometry, ordered regions+roles,
    {requested, applied} E provenance for every region, hole anchoring (H-C2)."""
    for entry, exp in WAVE_B_EXPECTATIONS.items():
        path = SPECS_DIR / f"{entry}.json"
        rel = path.relative_to(PROJECT_ROOT)
        spec, err = _load_json(path)
        if not rep.check(f"wave-b spec {rel} exists and parses as JSON", spec is not None,
                         err or str(rel)):
            continue

        rep.check(f"wave-b spec {entry}: route == {exp['route']!r}",
                  spec.get("route") == exp["route"], f"route={spec.get('route')!r}")
        rep.check(f"wave-b spec {entry}: outer_geometry == {exp['outer_geometry']!r}",
                  spec.get("outer_geometry") == exp["outer_geometry"],
                  f"outer_geometry={spec.get('outer_geometry')!r}")

        incs = spec.get("inclusions") if isinstance(spec.get("inclusions"), list) else []
        got = [(inc.get("shape"), inc.get("role", "inclusion"))
               for inc in incs if isinstance(inc, dict)]
        rep.check(f"wave-b spec {entry}: regions (shape, role) match in spec order",
                  got == exp["regions"], f"expected {exp['regions']}, got {got}")

        provs = [spec.get("E_matrix")] + [inc.get("E") for inc in incs if isinstance(inc, dict)]
        prov_ok = bool(provs) and all(
            isinstance(e, dict) and _is_number(e.get("requested")) and _is_number(e.get("applied"))
            for e in provs)
        rep.check(f"wave-b spec {entry}: every E (matrix + {len(incs)} region(s)) "
                  f"has requested+applied", prov_ok,
                  f"{len(provs)} E field(s)" if prov_ok else f"E fields={provs!r}")

        if not exp["has_hole"]:
            continue
        if not prov_ok:
            rep.check(f"wave-b spec {entry}: hole applied == {HOLE_E_APPLIED:g} Pa and all "
                      f"applied E <= {MAX_E_APPLIED_IF_HOLE:g} Pa (H-C2)",
                      False, "E provenance unavailable")
            continue
        applied = [e["applied"] for e in provs]
        holes = [inc["E"]["applied"] for inc in incs if inc.get("role") == "hole"]
        rep.check(f"wave-b spec {entry}: hole applied == {HOLE_E_APPLIED:g} Pa and all "
                  f"applied E <= {MAX_E_APPLIED_IF_HOLE:g} Pa (H-C2)",
                  bool(holes) and all(h == HOLE_E_APPLIED for h in holes)
                  and min(applied) == HOLE_E_APPLIED
                  and max(applied) <= MAX_E_APPLIED_IF_HOLE,
                  f"hole applied={holes}, min={min(applied):g}, max={max(applied):g}")


def check_wave_b_build_log(rep):
    """I-C9: Wave B build_log expectations — built, per-region tet counts (holes
    included, spec order, min >= 50), settle, NaN, outer geometry, unique-E witness."""
    log, err = _load_json(BUILD_LOG_PATH)
    if log is None:
        for entry in WAVE_B_EXPECTATIONS:
            rep.check(f"wave-b build_log[{entry}]: built/regions/settle/NaN/unique-E",
                      False, err or "log unavailable")
        return

    for entry, exp in WAVE_B_EXPECTATIONS.items():
        n_regions = len(exp["regions"])
        rec = log.get(entry)
        if not rep.check(f"wave-b build_log[{entry}] present", isinstance(rec, dict),
                         "" if isinstance(rec, dict) else f"entries on disk: {sorted(log.keys())}"):
            for tail in ("built == true",
                         f"{n_regions} region tet count(s), min >= {MIN_REGION_TETS}",
                         f"settle steps >= {MIN_SETTLE_STEPS} (implicit solver)",
                         "nan_detected == false",
                         f"outer_geometry == {exp['outer_geometry']!r}",
                         f"n_unique_E == {exp['n_unique_E']}"):
                rep.check(f"wave-b build_log[{entry}]: {tail}", False, "record unavailable")
            continue

        rep.check(f"wave-b build_log[{entry}]: built == true", rec.get("built") is True,
                  f"built={rec.get('built')!r}")

        counts = rec.get("inclusion_tet_counts")
        counts_ok = (isinstance(counts, list) and len(counts) == n_regions
                     and all(_is_number(c) and c >= MIN_REGION_TETS for c in counts))
        rep.check(f"wave-b build_log[{entry}]: {n_regions} region tet count(s), "
                  f"min >= {MIN_REGION_TETS}", counts_ok, f"inclusion_tet_counts={counts!r}")

        settle = rec.get("settle") if isinstance(rec.get("settle"), dict) else {}
        steps, solver = settle.get("steps"), settle.get("solver")
        rep.check(f"wave-b build_log[{entry}]: settle steps >= {MIN_SETTLE_STEPS} (implicit solver)",
                  _is_number(steps) and steps >= MIN_SETTLE_STEPS and solver == "implicit",
                  f"steps={steps!r}, solver={solver!r}")

        rep.check(f"wave-b build_log[{entry}]: nan_detected == false",
                  rec.get("nan_detected") is False, f"nan_detected={rec.get('nan_detected')!r}")

        rep.check(f"wave-b build_log[{entry}]: outer_geometry == {exp['outer_geometry']!r}",
                  rec.get("outer_geometry") == exp["outer_geometry"],
                  f"outer_geometry={rec.get('outer_geometry')!r}")

        rep.check(f"wave-b build_log[{entry}]: n_unique_E == {exp['n_unique_E']} (E-C5 witness)",
                  rec.get("n_unique_E") == exp["n_unique_E"],
                  f"n_unique_E={rec.get('n_unique_E')!r}")


def main():
    rep = Report()
    check_specs(rep)
    check_screenshots(rep)
    check_build_log(rep)
    check_wave_b_specs(rep)       # Wave B additive checks (I-C7..I-C9), appended
    check_wave_b_build_log(rep)   # after the frozen Wave A checks above (I-C6)

    total = len(rep.results)
    failed = rep.n_failed
    print(f"\n{'=' * 60}\nverify_all: {total - failed}/{total} checks passed"
          + ("" if failed == 0 else f", {failed} FAILED"))
    if failed:
        print("FAILED checks:")
        for ok, name, detail in rep.results:
            if not ok:
                print(f"  - {name}" + (f" ({detail})" if detail else ""))
        return 1
    print("ALL CHECKS PASSED — Wave A stopping criterion satisfied")
    return 0


if __name__ == "__main__":
    sys.exit(main())
