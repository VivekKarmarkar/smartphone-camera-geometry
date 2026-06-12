# HUMAN CHECKPOINT — Rung 3-vL Wave B.1 GUI Walkthrough

Written: 2026-06-10, by the build-rung-3-vl-wave-b-1ny9q0v workflow (final phase).

## 1. STATUS: scriptable stopping criterion is GREEN

The full scriptable Wave B.1 stopping criterion passed. This command exits 0:

```
cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && sha256sum --check --quiet "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/meta/build-rung-3-vl-wave-b-1ny9q0v/SHIPPED_VERIFIER_SHAS.txt" && cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_wave_b1.py
```

In plain English: the shipped verifiers are byte-identical to their recorded
SHAs and both run green, and `verify_wave_b1.py` asserts everything new from
disk — tags, the benchmark-undeletable guard, the sphere build, adaptive
sizing, kPa display, and the default-view GUI smoke. This was verify-loop
attempt 1 of 6.

Final re-run of the criterion at the time this note was written printed,
verbatim:

```
EXIT:0
```

## 2. THE GUI WALKTHROUGH IS PENDING VIVEK AT THE KEYBOARD

The interactive GUI walkthrough is the rung's true finish line. Scriptable
verification is necessary but not sufficient, and the walkthrough was
deliberately never simulated — no part of this audit trail claims it ran.
It needs Vivek, at the keyboard, driving the GUI.

Exact steps. Open a terminal and run:

```
python3 "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/gui_sample_library.py"
```

Then confirm each punch-list item. Each one is a simple YES/NO check —
nothing to configure:

- (i) Click a library item. The Default composite view (axial + sagittal +
  coronal side by side) appears INSTANTLY. The view buttons read
  [Default | Axial | Sagittal | Coronal]. There is no Build button on
  library items.
- (ii) The chatbot-style prompt box has the mic emoji inside the entry —
  press, hold, release records and transcribes. Generate Spec, the short
  validator panel, and Build (fresh specs only) sit below it.
- (iii) Tags show in the list. The All/Benchmark/Custom filter works.
  Benchmarks have no delete button. Deleting a custom asks are-you-sure.
- (iv) The knife legend reads E (kPa) and sits clear of the mesh.
- (v) Ask for a sphere with a Mickey-Mouse inclusion. You get a REAL sphere
  outer with three distinct blobs (ears tangent-or-separated), and any
  reinterpretation appears in the loud colored banner.
- (vi) Confirm or change the 2 migrated custom tags: `hemisphere_deep_sphere`
  and `hemisphere_mickey_mouse_inclusion` (defaults = entry names; see
  `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/meta/build-rung-3-vl-wave-b-1ny9q0v/MIGRATION_NOTES.md`).

## 3. Pointers

- GUI notes + smoke commands:
  `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/meta/build-rung-3-vl-wave-b-1ny9q0v/GUI_NOTES_B1.md`
- Contract:
  `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/meta/build-rung-3-vl-wave-b-1ny9q0v/WAVE_B1_CONTRACT.md`
- Rebuild audit:
  `/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/meta/build-rung-3-vl-wave-b-1ny9q0v/REBUILD_AUDIT.md`
- Re-verify anytime:

```
cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && sha256sum --check --quiet "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/meta/build-rung-3-vl-wave-b-1ny9q0v/SHIPPED_VERIFIER_SHAS.txt" && cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && .venv/bin/python samples/verify_all.py && .venv/bin/python samples/verify_wave_b.py && .venv/bin/python samples/verify_wave_b1.py
```

## Sign-off (human only — leave blank until done)

- [ ] Walkthrough performed by Vivek
- Date:
- Notes:
