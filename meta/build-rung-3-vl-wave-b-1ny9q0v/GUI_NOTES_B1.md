# GUI NOTES — Wave B.1 (gui_sample_library.py evolution, 2026-06-10)

The shipped GTK3 GUI `samples/gui_sample_library.py` was EVOLVED in place — same
file, same toolkit (GTK3 / PyGObject on SYSTEM python3), same thin-dispatcher
discipline. The GUI never imports the engine; every action is a subprocess of an
already-verified CLI on the pinned `.venv` interpreter. ALL library policy
(tag / category / roster / delete / filter) is delegated to
`samples/library_meta.py` (stdlib-only, importable on system python3 — Contract
O-C8); the GUI only displays its answers.

## Evolved-UI map

```
+----------------------------------+--------------------------------------------------+
| PROMPT PANE (chatbot-style)      | LIBRARY PANE                                     |
|                                  |                                                  |
| "Describe a phantom" label       | Filter: [All | Benchmark | Custom]  (combo;      |
| [ Gtk.Entry .............. (mic)]|   library_meta.filter_entries)  [Delete] [Knife] |
|   mic emoji = SECONDARY icon     |                                                  |
|   icon-press  -> arecord start   | TreeView (ListStore): | Entry        | Tag |     |
|   icon-release-> stop+transcribe |   selection-changed -> INSTANT Default view      |
| [Generate spec]                  |                                                  |
|                                  | Views: [DEFAULT | AXIAL | SAGITTAL | CORONAL]    |
| == LOUD Gtk.InfoBar banner ==    |                                                  |
|   (interpretation notes + every  | == library Gtk.InfoBar: build_log               |
|    validator clamp; hidden when  |    adaptive_sizing cap-bound warning mirror      |
|    nothing to disclose)          |    (Contract L.3; fig4a/fig4c/fig4d today) ==    |
|                                  |                                                  |
| Validator surface (SHORT: ~5     | Gtk.Stack image area:                            |
|   lines + scroll, kPa display)   |   "composite" = 3 framed GtkImages side by side  |
|                                  |     (axial+sagittal+coronal PREBUILT preset PNGs |
| [Build (fresh spec)] [Save to    |      — pure GdkPixbuf file loads, NO subprocess) |
|        library]                  |   "single"    = one preset GtkImage              |
|                                  |                                                  |
|                                  | Log (TextView) + status                          |
+----------------------------------+--------------------------------------------------+
```

Punch-list coverage:

1. **Library UX** — dropdown replaced by a `Gtk.TreeView` (`ListStore(str, str)`)
   with **Entry + Tag** columns; `selection-changed` instantly auto-loads the new
   **Default** composite view: three `Gtk.Image`s fed from the PREBUILT
   `<entry>_axial/_sagittal/_coronal.png` (pure file loading — instant). View
   buttons are `[Default | Axial | Sagittal | Coronal]`. The library **Build
   button is REMOVED** (library items are prebuilt); per-entry actions are only
   **Interactive knife** (`.venv/bin/python samples/knife.py <entry>
   --interactive`, detached) and **Delete** where allowed. A missing/stale PNG
   set (e.g. a just-built custom) falls back to ONE async `knife.py <entry>` run.
2. **Tags + filter + delete** — filter combo All/Benchmark/Custom via
   `library_meta.filter_entries`; benchmark entries show NO delete button
   (`library_meta.is_deletable`; the HARD `PermissionError` guard lives in
   `library_meta.delete_entry`, below the GUI — O-C5); custom deletes go through
   a `Gtk.MessageDialog` are-you-sure confirmation, then
   `library_meta.delete_entry` (trash-staged to `samples/trash/`, restorable).
   **Save to library PROMPTS for a non-empty custom tag** (modal dialog, Save
   insensitive until non-empty); `category: "C"` is FORCED on every GUI save;
   `spec["name"]` is kept equal to the (collision-suffixed) file stem.
3. **Prompt area, chatbot-style** — push-to-talk is now a **mic-emoji button
   INSIDE the text entry** (see decision below) with press-hold-release KEPT
   verbatim: icon-press starts `arecord -q -f S16_LE -r 16000 -c 1 <wav>`,
   icon-release SIGINTs it and pipes the wav through
   `python3 "/home/vivekkarmarkar/Python Files/garmin-to-code/transcribe.py" <wav>`;
   the transcript lands in the same entry as typed text. Below the entry:
   **Generate spec** (`.venv/bin/python samples/prompt_to_spec.py "<text>"`).
   The validator-surface panel is MUCH SHORTER (min 90 / max 150 px + scroll).
   Below the panel: **Build (fresh spec)** — sensitive ONLY when a freshly
   generated `prompt_to_spec` result exists this session (never for library
   selections); unsaved fresh specs run the tag-prompted save first, then
   `.venv/bin/python samples/builder.py <spec>` ASYNC via
   `Gio.Subprocess`/GLib callbacks — the window never freezes. All E values in
   GUI panels are formatted **kPa, display-only** (`kpa()` divides at format
   time; Contract N — no stored artifact touched).
4. **Loud interpretation banner** — a colored `Gtk.InfoBar`
   (`Gtk.MessageType.WARNING` when the validator clamped anything, INFO
   otherwise) ABOVE the validator panel showing (a) every validator clamp as
   "field: X kPa -> Y kPa [CODE]" — exactly what was changed — and (b) the
   generated spec's mandatory interpretation `notes` — why. Hidden iff there is
   nothing to disclose. NEVER silently reinterpret. A SECOND InfoBar in the
   library pane mirrors the `build_log.json` `adaptive_sizing.warning`
   (ADAPTIVE_SIZING_CAP_BOUND) whenever a cap-bound entry is selected
   (Contract L.3 mirror; pure display of the log object).

## Mic-widget decision

**P3 winner adopted: `Gtk.Entry` secondary icon** (PROBE_NOTES_B1.md P3,
probe-verified head-to-head on this exact GTK 3.24.33 / Pop-dark box):
`icon-press`/`icon-release` deliver exactly one press and one release per
gesture, slide-off release is safe (the icon's GdkWindow holds the X implicit
grab — no stuck-recording failure mode), and 60 ms taps resolve cleanly. The mic
emoji is rendered via the probe's PangoCairo→pixbuf recipe
(`mic_emoji_pixbuf()`; `icon_kind: emoji-pixbuf`). The probe-validated
`Gtk.Overlay` + `pressed`/`released` fallback is documented in PROBE_NOTES_B1
and remains available if a future theme/GTK bump regresses icon delivery — not
needed today.

## Commands

```bash
# normal launch (system python3 — GTK3; NOT the venv)
python3 "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/gui_sample_library.py"

# OLD smoke (contract unchanged — verify_wave_b checks gui_smoke.png > 10 KB):
DISPLAY=:1 python3 "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/gui_sample_library.py" --smoke-test
#   -> [SMOKE] PASS view=axial   mechanism=gtk-gdk-pixbuf_get_from_window
#      samples/screenshots/gui_smoke.png          322,168 bytes, exit 0

# NEW default-view smoke (selects prebuilt model1_shallow, Default composite pane):
DISPLAY=:1 python3 "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/gui_sample_library.py" --smoke-default
#   -> [SMOKE] PASS view=default mechanism=gtk-gdk-pixbuf_get_from_window
#      samples/screenshots/gui_smoke_default.png  193,366 bytes, exit 0
```

Display gate: a real X server answers on `DISPLAY=:1` (`xdpyinfo` → "name of
display: :1") — both smokes ran against it; **no Xvfb fallback was needed**
(the xwd|ffmpeg capture fallback also remains in `capture_window`, unused).
`arecord` is present at `/usr/bin/arecord` — the live-mic walkthrough remains a
designated HUMAN CHECKPOINT (not simulated here).

## Verification at this stage

- `--smoke-test` PASS (`gui_smoke.png` 322,168 B > 10 KB) and `--smoke-default`
  PASS (`gui_smoke_default.png` 193,366 B > 10 KB), both on `DISPLAY=:1`.
- Headless functional probe (throwaway, GLib-driven): benchmark selection hides
  Delete; fig4a selection raises the cap-bound library banner; Custom filter
  lists exactly {hemisphere_deep_sphere, hemisphere_mickey_mouse_inclusion,
  sphere_demo} with Delete visible and tags in the Tag column; Benchmark filter
  lists exactly the 12-entry roster; interpretation banner shows/hides on
  disclosure with kPa-formatted clamp lines; Build/Save gated off without a
  fresh result and on with one.
- Regression gate after the evolution:
  `cd "…/smartphone-camera-geometry" && .venv/bin/python samples/verify_all.py
  && .venv/bin/python samples/verify_wave_b.py; echo EXIT:$?` → **EXIT:0**
  (verify_all 146/146, verify_wave_b 144/144); both shipped verifiers
  sha256-OK against `SHIPPED_VERIFIER_SHAS.txt` (byte-identical).
