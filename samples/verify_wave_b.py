"""verify_wave_b — the rung 3-vL Wave B stopping-criterion verifier.

One job: assert the Wave-B deliverables EXACTLY, from artifacts on disk,
with a printed per-check report. Exit 0 iff every check passes, else 1.
Pure disk asserts: no GPU work, no network, no Genesis import.

Source of truth for the entry list: samples/wave_b_manifest.json
(the 2 Wave A entries + the 10 Wave B paper replicas). Asserted:
  (a) every manifest entry has a spec in samples/specs/ that passes
      jsonschema (samples/sample_schema.json, draft 2020-12) AND
      ceiling_validator (read-only import; re-validation is bit-identical
      with zero clamp warnings — the C-I6/H.3 idempotence witness), and
      samples/build_log.json records built:true with a NaN-free settle of
      >= 60 steps for that entry. Hole-bearing entries additionally satisfy
      H-C2: hole E pinned at 1e3 Pa, all applied E inside [1e3, 1e5] Pa.
  (b) axial, sagittal and coronal knife screenshots exist in
      samples/screenshots/ for every entry, each > 10 KB.
  (c) the headless GUI smoke-test screenshot
      samples/screenshots/gui_smoke.png exists and is > 10 KB.
  (d) the voice-path artifact samples/voice_test/voice_spec.json exists and
      passes jsonschema + ceiling_validator, and
      samples/voice_test/voice_report.json names the source .oga file and
      its transcript.

Composition, not modification (WAVE_B_CONTRACT I-C7): imports the shipped
`Report` helper from verify_all and the untouched `ceiling_validator`.

Paths resolve relative to the project root (= parent of the samples/ dir
containing this script), so it works from any cwd:
  cd "<project-root>" && .venv/bin/python samples/verify_wave_b.py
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
SCHEMA_PATH = SAMPLES_DIR / "sample_schema.json"
MANIFEST_PATH = SAMPLES_DIR / "wave_b_manifest.json"
GUI_SMOKE_PATH = SCREENSHOT_DIR / "gui_smoke.png"
VOICE_SPEC_PATH = SAMPLES_DIR / "voice_test" / "voice_spec.json"
VOICE_REPORT_PATH = SAMPLES_DIR / "voice_test" / "voice_report.json"

sys.path.insert(0, str(SAMPLES_DIR))  # read-only imports of shipped modules
import ceiling_validator               # noqa: E402  (untouched, H-C1)
from verify_all import Report, _is_number  # noqa: E402  (I-C7 composition)

import jsonschema                      # noqa: E402  (.venv dependency)

PLANES = ("axial", "sagittal", "coronal")
PNG_MIN_BYTES = 10 * 1024               # each screenshot must be LARGER than 10 KB
MIN_SETTLE_STEPS = 60                   # NaN-free implicit-solver gravity settle
N_ENTRIES_EXPECTED = 12                 # 2 Wave A + 10 Wave B paper replicas
WAVE_A_IDS = ("model1_shallow", "model2_deep")
HOLE_E_APPLIED = ceiling_validator.E_FLOOR   # 1e3 Pa — I-C1: hole at the validator floor
MAX_E_APPLIED_IF_HOLE = 1.0e5                # H-C2: hole-anchored 100x contrast cap


def _load_json(path):
    """Returns (obj, error_string). obj is None on any failure."""
    if not path.exists():
        return None, "file missing"
    try:
        with open(path) as f:
            return json.load(f), None
    except (json.JSONDecodeError, OSError) as e:
        return None, f"unparseable: {e}"


def check_manifest(rep):
    """Entry source of truth: manifest parses, 12 entries, both Wave A ids, 10 Wave B."""
    rel = MANIFEST_PATH.relative_to(PROJECT_ROOT)
    manifest, err = _load_json(MANIFEST_PATH)
    entries = manifest.get("entries") if isinstance(manifest, dict) else None
    if not rep.check(f"manifest {rel} exists and parses as JSON with an 'entries' list",
                     isinstance(entries, list) and bool(entries), err or f"entries={type(entries).__name__}"):
        return []

    ids = [e.get("id") for e in entries if isinstance(e, dict)]
    n_wave_b = sum(1 for e in entries if isinstance(e, dict) and e.get("wave") == "B")
    rep.check(f"manifest: {N_ENTRIES_EXPECTED} entries = 2 Wave A ({', '.join(WAVE_A_IDS)}) + 10 Wave B",
              len(ids) == N_ENTRIES_EXPECTED and all(a in ids for a in WAVE_A_IDS) and n_wave_b == 10,
              f"{len(ids)} entries, {n_wave_b} wave-B: {ids}")
    return [e for e in entries if isinstance(e, dict) and isinstance(e.get("id"), str)]


def check_schema(rep):
    """sample_schema.json loads and is itself a valid draft 2020-12 schema."""
    rel = SCHEMA_PATH.relative_to(PROJECT_ROOT)
    schema, err = _load_json(SCHEMA_PATH)
    if schema is not None:
        try:
            jsonschema.Draft202012Validator.check_schema(schema)
        except jsonschema.SchemaError as e:
            schema, err = None, f"invalid schema: {e.message}"
    if not rep.check(f"schema {rel} exists and is a valid draft 2020-12 JSON Schema",
                     schema is not None, err or ""):
        return None
    return jsonschema.Draft202012Validator(schema)


def check_spec_file(rep, label, path, validator):
    """Shared (a)/(d) spec gauntlet: parse -> jsonschema -> ceiling_validator.

    The ceiling_validator pass requires bit-identical re-validation with zero
    clamp warnings (idempotence on the post-validated on-disk spec; value-free
    advisories like CONTRAST_ABOVE_DEFAULT may legitimately re-fire).
    Returns the parsed spec dict, or None if it could not be read.
    """
    rel = path.relative_to(PROJECT_ROOT)
    spec, err = _load_json(path)
    if not rep.check(f"{label}: spec {rel} exists and parses as JSON", spec is not None, err or ""):
        rep.check(f"{label}: spec passes jsonschema", False, "spec unavailable")
        rep.check(f"{label}: spec passes ceiling_validator (bit-identical re-validation)",
                  False, "spec unavailable")
        return None

    if validator is None:
        rep.check(f"{label}: spec passes jsonschema", False, "schema unavailable")
    else:
        errors = list(validator.iter_errors(spec))
        rep.check(f"{label}: spec passes jsonschema", not errors,
                  "0 errors" if not errors else f"{len(errors)} error(s); first: {errors[0].message}")

    try:
        revalidated, warnings = ceiling_validator.validate_spec(spec)
    except Exception as e:  # SpecValidationError or anything else: a loud fail
        rep.check(f"{label}: spec passes ceiling_validator (bit-identical re-validation)",
                  False, f"{type(e).__name__}: {e}")
        return spec
    clamps = ceiling_validator.clamp_warnings(warnings)
    ok = revalidated == spec and not clamps
    rep.check(f"{label}: spec passes ceiling_validator (bit-identical re-validation)", ok,
              "V(s) == s, zero clamp warnings" if ok
              else f"identical={revalidated == spec}, clamp_warnings={[w['code'] for w in clamps]}")
    return spec


def check_hole_anchor(rep, label, spec):
    """H-C2 for hole-bearing entries: hole E == 1e3 Pa pins the anchor; all applied <= 1e5 Pa."""
    name = f"{label}: hole E == {HOLE_E_APPLIED:g} Pa, all applied E in " \
           f"[{HOLE_E_APPLIED:g}, {MAX_E_APPLIED_IF_HOLE:g}] Pa (H-C2)"
    try:
        incs = spec["inclusions"]
        applied = [spec["E_matrix"]["applied"]] + [inc["E"]["applied"] for inc in incs]
        holes_app = [inc["E"]["applied"] for inc in incs if inc.get("role") == "hole"]
        holes_req = [inc["E"]["requested"] for inc in incs if inc.get("role") == "hole"]
    except (KeyError, TypeError) as e:
        rep.check(name, False, f"E provenance unreadable: {type(e).__name__}: {e}")
        return
    ok = (bool(holes_app)
          and all(h == HOLE_E_APPLIED for h in holes_app)
          and all(r == HOLE_E_APPLIED for r in holes_req)
          and min(applied) == HOLE_E_APPLIED
          and max(applied) <= MAX_E_APPLIED_IF_HOLE)
    rep.check(name, ok,
              f"hole applied={holes_app}, requested={holes_req}, "
              f"min={min(applied):g}, max={max(applied):g}")


def check_build_record(rep, eid, log):
    """(a) build side: built:true with a NaN-free settle of >= 60 steps."""
    rec = log.get(eid) if isinstance(log, dict) else None
    if not rep.check(f"build_log[{eid}] present", isinstance(rec, dict),
                     "" if isinstance(rec, dict) else "record missing"):
        for tail in ("built == true", f"settle steps >= {MIN_SETTLE_STEPS}",
                     "nan_detected == false (NaN-free settle)"):
            rep.check(f"build_log[{eid}]: {tail}", False, "record unavailable")
        return
    rep.check(f"build_log[{eid}]: built == true", rec.get("built") is True,
              f"built={rec.get('built')!r}")
    settle = rec.get("settle") if isinstance(rec.get("settle"), dict) else {}
    steps = settle.get("steps")
    rep.check(f"build_log[{eid}]: settle steps >= {MIN_SETTLE_STEPS}",
              _is_number(steps) and steps >= MIN_SETTLE_STEPS, f"steps={steps!r}")
    rep.check(f"build_log[{eid}]: nan_detected == false (NaN-free settle)",
              rec.get("nan_detected") is False, f"nan_detected={rec.get('nan_detected')!r}")


def check_knife_screenshots(rep, entry):
    """(b): the manifest lists exactly the 3 knife planes; each PNG exists and is > 10 KB."""
    eid = entry["id"]
    expected = {f"{eid}_{plane}.png" for plane in PLANES}
    listed = set(entry.get("screenshots") or [])
    rep.check(f"manifest[{eid}]: lists exactly the 3 knife planes (axial/sagittal/coronal)",
              listed == expected, f"listed={sorted(listed)}")
    for plane in PLANES:
        path = SCREENSHOT_DIR / f"{eid}_{plane}.png"
        rel = path.relative_to(PROJECT_ROOT)
        size = path.stat().st_size if path.exists() else None
        rep.check(f"screenshot {rel} exists and > 10 KB",
                  size is not None and size > PNG_MIN_BYTES,
                  "file missing" if size is None else f"{size} bytes")


def check_gui_smoke(rep):
    """(c): the headless GUI smoke-test screenshot exists and is > 10 KB."""
    rel = GUI_SMOKE_PATH.relative_to(PROJECT_ROOT)
    size = GUI_SMOKE_PATH.stat().st_size if GUI_SMOKE_PATH.exists() else None
    rep.check(f"GUI smoke screenshot {rel} exists and > 10 KB",
              size is not None and size > PNG_MIN_BYTES,
              "file missing" if size is None else f"{size} bytes")


def check_voice_path(rep, validator):
    """(d): voice_spec passes the spec gauntlet; voice_report names the .oga and transcript."""
    check_spec_file(rep, "voice", VOICE_SPEC_PATH, validator)

    rel = VOICE_REPORT_PATH.relative_to(PROJECT_ROOT)
    report, err = _load_json(VOICE_REPORT_PATH)
    if not rep.check(f"voice report {rel} exists and parses as JSON", report is not None, err or ""):
        rep.check("voice report: names the source .oga file", False, "report unavailable")
        rep.check("voice report: contains the transcript", False, "report unavailable")
        return
    oga = report.get("source_oga")
    rep.check("voice report: names the source .oga file",
              isinstance(oga, str) and oga.strip().endswith(".oga"), f"source_oga={oga!r}")
    transcript = report.get("transcript")
    rep.check("voice report: contains the transcript",
              isinstance(transcript, str) and bool(transcript.strip()),
              f"{len(transcript)} chars" if isinstance(transcript, str) else f"transcript={transcript!r}")


def main():
    rep = Report()

    entries = check_manifest(rep)
    validator = check_schema(rep)

    rel = BUILD_LOG_PATH.relative_to(PROJECT_ROOT)
    log, err = _load_json(BUILD_LOG_PATH)
    rep.check(f"{rel} exists and parses as JSON", log is not None, err or "")

    # (a) + (b), driven entirely by the manifest entry list.
    for entry in entries:
        eid = entry["id"]
        spec_file = entry.get("spec_file") or f"{eid}.json"
        spec = check_spec_file(rep, f"entry {eid}", SPECS_DIR / spec_file, validator)
        if entry.get("has_hole") and spec is not None:
            check_hole_anchor(rep, f"entry {eid}", spec)
        check_build_record(rep, eid, log)
        check_knife_screenshots(rep, entry)

    # (c) + (d)
    check_gui_smoke(rep)
    check_voice_path(rep, validator)

    total = len(rep.results)
    failed = rep.n_failed
    print(f"\n{'=' * 60}\nverify_wave_b: {total - failed}/{total} checks passed"
          + ("" if failed == 0 else f", {failed} FAILED"))
    if failed:
        print("FAILED checks:")
        for ok, name, detail in rep.results:
            if not ok:
                print(f"  - {name}" + (f" ({detail})" if detail else ""))
        return 1
    print("ALL CHECKS PASSED — Wave B stopping criterion satisfied")
    return 0


if __name__ == "__main__":
    sys.exit(main())
