"""library_meta — tag/category/roster/delete POLICY for the sample library.

Binding contract: meta/build-rung-3-vl-wave-b-1ny9q0v/WAVE_B1_CONTRACT.md
Contract O (tag/category semantics, benchmark roster, trash-staged delete).

Design rules (O-C5..O-C8, HARD):
  * stdlib-only (json/os/pathlib/datetime) — NO gi, NO numpy, NO Genesis —
    importable by BOTH the GTK GUI (system python3) and verify_wave_b1
    (.venv). The GUI stays a thin dispatcher: ALL policy lives here.
  * The benchmark roster is the 12 `entries[].id` values of
    samples/wave_b_manifest.json, read at RUNTIME — never hardcoded a
    second time (single source of truth, O.1).
  * `delete_entry` HARD-raises PermissionError on roster membership OR
    spec category "B" at the LOWEST level, BEFORE any file op (O-C5).
    The GUI hiding the Delete button is necessary but NOT sufficient.
  * Deletes STAGE the artifact set to
    samples/trash/<id>/<UTC-ISO-timestamp>/<original-relative-path>
    via os.rename moves (same filesystem by construction). os.unlink /
    shutil.rmtree are NEVER applied to library artifacts; nothing here
    ever auto-empties samples/trash/ (O-C6).
  * `restore_entry` reverses the move bit-identically, build_log record
    included (O-C7). A consumed staging dir is renamed `<ts>.restored`
    (a marker, not a removal) so the newest-staging lookup skips it.

Self-test (plain asserts, zero library footprint afterwards):
    .venv/bin/python samples/library_meta.py
    python3 samples/library_meta.py
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent
SPECS_DIR = SAMPLES_DIR / "specs"
CACHE_DIR = SAMPLES_DIR / "cache"
SCREENSHOTS_DIR = SAMPLES_DIR / "screenshots"
TRASH_DIR = SAMPLES_DIR / "trash"
MANIFEST_PATH = SAMPLES_DIR / "wave_b_manifest.json"
BUILD_LOG_PATH = SAMPLES_DIR / "build_log.json"

BENCHMARK_CATEGORY = "B"
CUSTOM_CATEGORY = "C"
RESTORED_MARKER = ".restored"
BUILD_LOG_STAGE_NAME = "build_log_entry.json"


# =============================================================================
# Readers (tag / category / roster)
# =============================================================================

def benchmark_roster():
    """The 12 benchmark entry ids — read at runtime from wave_b_manifest.json (O.1)."""
    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)
    return [e["id"] for e in manifest["entries"]]


def spec_path(entry_id):
    return SPECS_DIR / f"{entry_id}.json"


def read_spec(entry_id):
    """Load the spec JSON for an entry (FileNotFoundError if absent)."""
    with open(spec_path(entry_id)) as f:
        return json.load(f)


def get_tag(entry_id):
    """The spec's `tag` (None if the key is absent — presence is verify_wave_b1's job)."""
    return read_spec(entry_id).get("tag")


def get_category(entry_id):
    """The spec's `category` ("B" | "C" | None if absent)."""
    return read_spec(entry_id).get("category")


def list_entries():
    """All entry ids with a spec on disk, sorted."""
    return sorted(p.stem for p in SPECS_DIR.glob("*.json"))


def filter_entries(which="all"):
    """Filter helper: "all" | "benchmark" | "custom" (O-C2/O-C3 semantics).

    benchmark :<=> roster member OR category "B" (either witness suffices,
    mirroring the O-C5 refusal disjunction); custom = the complement.
    """
    ids = list_entries()
    if which == "all":
        return ids
    roster = set(benchmark_roster())

    def _is_benchmark(eid):
        return eid in roster or read_spec(eid).get("category") == BENCHMARK_CATEGORY

    if which == "benchmark":
        return [eid for eid in ids if _is_benchmark(eid)]
    if which == "custom":
        return [eid for eid in ids if not _is_benchmark(eid)]
    raise ValueError(f"filter_entries: unknown filter {which!r} (use all|benchmark|custom)")


# =============================================================================
# Artifact set (O.1)
# =============================================================================

def entry_artifacts(entry_id):
    """The on-disk artifact set of an entry (existing files only), as absolute Paths.

    Per O.1: specs/<id>.json, cache/<id>_mesh.npz, cache/<id>_v*.stl,
    screenshots/<id>_{axial,sagittal,coronal}.png. The build_log.json
    record is handled separately (it is a key, not a file).
    """
    paths = [spec_path(entry_id), CACHE_DIR / f"{entry_id}_mesh.npz"]
    paths.extend(sorted(CACHE_DIR.glob(f"{entry_id}_v*.stl")))
    paths.extend(SCREENSHOTS_DIR / f"{entry_id}_{view}.png"
                 for view in ("axial", "sagittal", "coronal"))
    return [p for p in paths if p.exists()]


def _read_build_log():
    if BUILD_LOG_PATH.exists():
        with open(BUILD_LOG_PATH) as f:
            return json.load(f)
    return {}


def _write_build_log(log):
    # Exactly the builder._update_build_log serialization (indent=2): no churn.
    with open(BUILD_LOG_PATH, "w") as f:
        json.dump(log, f, indent=2)


# =============================================================================
# Delete / restore (O-C5..O-C7)
# =============================================================================

def is_deletable(entry_id):
    """False iff the entry is benchmark-protected (roster member OR category "B").

    Raises FileNotFoundError for a non-roster id with no spec on disk.
    """
    if entry_id in benchmark_roster():
        return False
    return read_spec(entry_id).get("category") != BENCHMARK_CATEGORY


def delete_entry(entry_id):
    """Trash-staged delete of a CUSTOM entry. Returns the staging manifest.

    O-C5 HARD guard, at the lowest level, BEFORE any file op: raises
    PermissionError if entry_id is in the benchmark roster OR its spec
    carries category "B" (belt and suspenders — either witness refuses).
    O-C6: artifacts are MOVED (os.rename) to
    samples/trash/<id>/<UTC-ISO-timestamp>/<original-relative-path>;
    the build_log.json record is staged as build_log_entry.json in the
    same dir and the key removed from the live log. Nothing is unlinked.
    """
    # ---- guard FIRST: no file op may precede it (O-C5) ----------------------
    if entry_id in benchmark_roster():
        raise PermissionError(
            f"refusing to delete {entry_id!r}: benchmark roster member "
            "(wave_b_manifest.json; WAVE_B1_CONTRACT O-C5)"
        )
    sp = spec_path(entry_id)
    if sp.exists() and read_spec(entry_id).get("category") == BENCHMARK_CATEGORY:
        raise PermissionError(
            f"refusing to delete {entry_id!r}: spec category 'B' "
            "(WAVE_B1_CONTRACT O-C5)"
        )

    artifacts = entry_artifacts(entry_id)
    log = _read_build_log()
    record = log.get(entry_id)
    if not artifacts and record is None:
        raise FileNotFoundError(f"delete_entry: no artifacts found for {entry_id!r}")

    timestamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
    stage = TRASH_DIR / entry_id / timestamp
    staged = []
    for art in artifacts:
        rel = art.relative_to(SAMPLES_DIR)
        dest = stage / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.rename(art, dest)                       # move, never unlink (O-C6)
        staged.append(str(rel))

    if record is not None:
        stage.mkdir(parents=True, exist_ok=True)   # artifact-less edge case
        with open(stage / BUILD_LOG_STAGE_NAME, "w") as f:
            json.dump(record, f, indent=2)
        del log[entry_id]
        _write_build_log(log)

    return {"entry": entry_id, "timestamp": timestamp, "staged": staged,
            "build_log_record_staged": record is not None}


def list_stagings(entry_id):
    """Available (un-restored) staging timestamps for an entry, oldest first."""
    base = TRASH_DIR / entry_id
    if not base.is_dir():
        return []
    return sorted(d.name for d in base.iterdir()
                  if d.is_dir() and not d.name.endswith(RESTORED_MARKER))


def restore_entry(entry_id, timestamp=None):
    """Undo a trash-staged delete bit-identically (O-C7). Default: newest staging.

    Moves every staged artifact back to its original relative path (refusing
    to overwrite), re-inserts the staged build_log record into the live log,
    then renames the consumed staging dir to <ts>.restored (marker — nothing
    is unlinked, samples/trash/ is never auto-emptied).
    """
    stagings = list_stagings(entry_id)
    if timestamp is None:
        if not stagings:
            raise FileNotFoundError(f"restore_entry: no stagings for {entry_id!r}")
        timestamp = stagings[-1]
    elif timestamp not in stagings:
        raise FileNotFoundError(
            f"restore_entry: staging {timestamp!r} not found for {entry_id!r} "
            f"(available: {stagings})"
        )
    stage = TRASH_DIR / entry_id / timestamp

    restored = []
    for f in sorted(p for p in stage.rglob("*") if p.is_file()):
        if f.name == BUILD_LOG_STAGE_NAME and f.parent == stage:
            continue                                # handled below
        rel = f.relative_to(stage)
        dest = SAMPLES_DIR / rel
        if dest.exists():
            raise FileExistsError(
                f"restore_entry: {dest} already exists — refusing to overwrite"
            )
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.rename(f, dest)                          # bit-identical move back
        restored.append(str(rel))

    record_restored = False
    bl_stage = stage / BUILD_LOG_STAGE_NAME
    if bl_stage.exists():
        with open(bl_stage) as f:
            record = json.load(f)
        log = _read_build_log()
        if entry_id in log:
            raise FileExistsError(
                f"restore_entry: live build_log.json already has {entry_id!r} "
                "— refusing to overwrite"
            )
        log[entry_id] = record
        _write_build_log(log)
        record_restored = True

    os.rename(stage, stage.with_name(stage.name + RESTORED_MARKER))  # marker, not removal
    return {"entry": entry_id, "timestamp": timestamp, "restored": restored,
            "build_log_record_restored": record_restored}


# =============================================================================
# Self-test — plain asserts; creates ONLY a scratch entry and removes it fully
# =============================================================================

def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _self_test():
    # --- roster: exactly the 12 manifest ids, runtime-read ------------------
    roster = benchmark_roster()
    assert len(roster) == 12, f"roster should have 12 ids, got {len(roster)}"
    assert roster[0] == "model1_shallow" and "fig4g_hemisphere_blobs" in roster

    # --- readers on shipped specs -------------------------------------------
    for eid in roster:
        assert get_category(eid) == "B", f"{eid}: roster entry must be category B (O-C2)"
        assert get_tag(eid) == "B", f"{eid}: roster entry must carry tag 'B' (O-C2)"
        assert not is_deletable(eid), f"{eid}: roster entry must not be deletable"

    # --- O-I1: delete_entry REFUSES every benchmark id, artifacts intact ----
    for eid in roster:
        before = entry_artifacts(eid)
        assert before, f"{eid}: benchmark artifact set unexpectedly empty"
        try:
            delete_entry(eid)
            raise SystemExit(f"O-C5 guard FAILED to fire for benchmark {eid!r}")
        except PermissionError:
            pass
        assert entry_artifacts(eid) == before, f"{eid}: artifacts changed by a refused delete"

    # category-B refusal fires even for a NON-roster spec tagged "B"
    scratch_b = "zz_scratch_b1_catb"
    sp_b = spec_path(scratch_b)
    assert not sp_b.exists(), f"scratch collision: {sp_b}"
    sp_b.write_text(json.dumps({"name": scratch_b, "tag": "B", "category": "B"}))
    try:
        assert not is_deletable(scratch_b)
        try:
            delete_entry(scratch_b)
            raise SystemExit("O-C5 category-'B' guard FAILED to fire off-roster")
        except PermissionError:
            pass
    finally:
        os.unlink(sp_b)                      # scratch file, not a library artifact

    # --- filter helper -------------------------------------------------------
    all_ids = filter_entries("all")
    bench = filter_entries("benchmark")
    custom = filter_entries("custom")
    assert set(bench) == set(roster), f"benchmark filter != roster: {bench}"
    assert set(all_ids) == set(bench) | set(custom)
    assert "hemisphere_deep_sphere" in custom and "hemisphere_mickey_mouse_inclusion" in custom
    for eid in ("hemisphere_deep_sphere", "hemisphere_mickey_mouse_inclusion"):
        assert get_category(eid) == "C" and get_tag(eid), f"{eid}: O-C3 migration missing"
        assert is_deletable(eid), f"{eid}: custom must be deletable"
    try:
        filter_entries("bogus")
        raise SystemExit("filter_entries must reject unknown filters")
    except ValueError:
        pass

    # --- O-I2: scratch custom entry delete -> restore round-trip ------------
    eid = "zz_scratch_b1_roundtrip"
    files = {
        spec_path(eid): json.dumps({"name": eid, "tag": "scratch", "category": "C"},
                                   indent=2).encode(),
        CACHE_DIR / f"{eid}_mesh.npz": b"\x93NUMPY-scratch-npz-payload",
        CACHE_DIR / f"{eid}_v1.000e-09.stl": b"solid scratch\nendsolid scratch\n",
        SCREENSHOTS_DIR / f"{eid}_axial.png": b"\x89PNG-scratch",
        SCREENSHOTS_DIR / f"{eid}_sagittal.png": b"\x89PNG-scratch-2",
        SCREENSHOTS_DIR / f"{eid}_coronal.png": b"\x89PNG-scratch-3",
    }
    for p in files:
        assert not p.exists(), f"scratch collision: {p}"
    assert eid not in _read_build_log(), "scratch collision in build_log.json"
    scratch_record = {"entry": eid, "built": False, "scratch": True}
    created = []
    try:
        for p, payload in files.items():
            p.write_bytes(payload)
            created.append(p)
        log = _read_build_log()
        log[eid] = scratch_record
        _write_build_log(log)

        hashes = {p: _sha256(p) for p in files}
        assert len(entry_artifacts(eid)) == len(files)

        # delete: gone from live dirs + live log, staged under trash
        manifest = delete_entry(eid)
        assert not any(p.exists() for p in files), "delete left live artifacts behind"
        assert eid not in _read_build_log(), "delete left the build_log key behind"
        assert manifest["build_log_record_staged"] is True
        assert len(manifest["staged"]) == len(files)
        ts = manifest["timestamp"]
        stage = TRASH_DIR / eid / ts
        assert stage.is_dir() and (stage / BUILD_LOG_STAGE_NAME).exists()
        for p in files:
            staged_p = stage / p.relative_to(SAMPLES_DIR)
            assert staged_p.exists() and _sha256(staged_p) == hashes[p], \
                f"staged copy not bit-identical: {staged_p}"
        assert list_stagings(eid) == [ts]

        # restore: bit-identical, build_log record included, staging marked
        result = restore_entry(eid)
        assert result["timestamp"] == ts and result["build_log_record_restored"] is True
        for p in files:
            assert p.exists() and _sha256(p) == hashes[p], \
                f"restore not bit-identical: {p}"
        assert _read_build_log()[eid] == scratch_record
        assert list_stagings(eid) == [], "consumed staging must be marked .restored"
        assert (TRASH_DIR / eid / (ts + RESTORED_MARKER)).is_dir()
    finally:
        # full scratch cleanup — scratch files only, never library artifacts
        for p in created:
            if p.exists():
                os.unlink(p)
        log = _read_build_log()
        if eid in log:
            del log[eid]
            _write_build_log(log)
        base = TRASH_DIR / eid
        if base.is_dir():
            for d in sorted(base.rglob("*"), reverse=True):
                os.unlink(d) if d.is_file() else d.rmdir()
            base.rmdir()

    assert eid not in list_entries() and eid not in _read_build_log()
    print("[SELF-TEST] library_meta: ALL PASS "
          "(roster x12 refusal, readers, filters, scratch delete->restore round-trip)")


if __name__ == "__main__":
    _self_test()
