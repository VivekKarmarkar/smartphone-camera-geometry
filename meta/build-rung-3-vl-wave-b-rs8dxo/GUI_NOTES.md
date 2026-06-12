# GUI NOTES — Wave B laptop GUI (`samples/gui_sample_library.py`)

*Written 2026-06-10, Wave B rung 3-vL. The GUI is a LOCAL desktop app — explicitly NOT a website.*

## Toolkit decision (binding, recorded per task)

**GTK3 shell on SYSTEM python3 that launches knife.py's own PyVista window as a
companion** — chosen as the LOWEST-RISK option because:

(a) **PyGObject/GTK3 is already proven on this machine** and matches Vivek's
    existing dialog patterns (e.g. the `identify-and-verify-and-validate-papers`
    GTK dialog). `python3 -c "import gi; gi.require_version('Gtk','3.0'); ..."`
    verified before a line of GUI code was written.

(b) **It requires ZERO new packages in the pinned venv.** The PySide6 +
    pyvistaqt embedding alternative was REJECTED: it would add heavyweight
    packages to the pinned venv (torch 2.11.0+cu128 / genesis-world 1.1.1 /
    pyvista 0.48.4 must stay untouched), pyvistaqt-vs-pyvista-0.48.4
    compatibility is unverified, and in-process embedding would force
    re-implementing the unmodifiable `knife.py` rendering logic.

(c) **The task statement explicitly blesses the GTK-shell + companion-window
    architecture.** The "Interactive knife" button launches
    `.venv/bin/python samples/knife.py <entry> --interactive` as a detached
    companion PyVista window; the GTK shell never imports pyvista.

One system-package gotcha found and fixed: on this box `gi` resolves Gdk to
**4.0 by default**, which conflicts with Gtk 3.0 ("Requiring namespace 'Gdk'
version '3.0', but '4.0' is already loaded"). The GUI therefore pins
`gi.require_version("Gtk","3.0")`, `gi.require_version("Gdk","3.0")`, and
`gi.require_version("GdkPixbuf","2.0")` before any `gi.repository` import.

## Architecture: pure thin dispatcher

`samples/gui_sample_library.py` (system python3, GTK3) never imports the
engine. Every action is a subprocess of an already-verified CLI:

| UI action | Subprocess (all paths absolute) |
|---|---|
| Generate spec | `.venv/bin/python samples/prompt_to_spec.py "<text>"` → stdout JSON parsed; clamp+warn surface (requested vs applied E, validator warnings) rendered in the panel |
| Save to library | writes the validated spec to `samples/specs/<name>.json` (collision-safe `_1`, `_2`… suffixing — never clobbers a curated spec); dropdown refreshes |
| Push-to-talk (press) | `arecord -q -f S16_LE -r 16000 -c 1 samples/voice_test/ptt_<ts>.wav` (pw-record fallback wired) |
| Push-to-talk (release) | SIGINT to arecord (finalizes WAV header) → `python3 "/home/vivekkarmarkar/Python Files/garmin-to-code/transcribe.py" <wav>` → transcript shown in the panel ("HEARD: …") AND placed into the same prompt text path |
| Build | `.venv/bin/python samples/builder.py samples/specs/<entry>.json` — **ASYNC** via `Gio.Subprocess` + `read_line_async` + `wait_async` (GLib callbacks): the window never freezes during the minutes-long Genesis build; spinner spins, log tail streams live. Single-job guard: one running dispatch job at a time (also enforces the one-GPU / never-two-Genesis-builds rule) |
| AXIAL / SAGITTAL / CORONAL | displays `samples/screenshots/<entry>_<preset>.png` in a GtkImage (scaled ≤ 640×480); if any preset PNG is missing or older than `samples/cache/<entry>_mesh.npz`, re-runs `.venv/bin/python samples/knife.py <entry>` (async) first |
| Interactive knife | `.venv/bin/python samples/knife.py <entry> --interactive`, `start_new_session=True` — detached companion PyVista window |

`knife.py` and `ceiling_validator.py` are untouched (composition only).
`sample_schema.json` / `builder.py` / `verify_all.py` were NOT edited by this
task; the gate was re-run anyway after the GUI work: **exit 0, 25/25**.

## Headless smoke test (PROVEN)

Gate probe context: a real X server answers on **DISPLAY=:1** (`xdpyinfo`:
"name of display: :1"; Xorg is the only GPU process). **No Xvfb fallback was
needed** — the smoke test ran directly on :1. (A fresh Xvfb display remains
available as a fallback if :1 ever becomes unusable.)

Exact smoke command (PASSED, exit 0):

```
cd "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry" && \
  DISPLAY=:1 python3 samples/gui_sample_library.py --smoke-test
```

What `--smoke-test` does: programmatically selects the PREBUILT dropdown entry
`model1_shallow` (fast path — no Genesis rebuild), triggers the AXIAL preset
(the preset PNGs were stale vs the 01:11 npz, so the smoke run also exercised
the real knife-refresh dispatch path: `knife.py model1_shallow` re-rendered all
three presets headlessly), waits until the GtkImage holds a pixbuf, then
captures the WINDOW and exits 0/1.

### Capture mechanism — winner

Candidates considered: GTK window snapshot to PNG; `xwd -id <win> | convert`
(dead on arrival: ImageMagick `convert`/`import` are NOT installed on this
box); ImageMagick `import -window` (same).

**Winner (proven): `Gdk.pixbuf_get_from_window(window, 0, 0, w, h)` →
`pixbuf.savev(..., "png")`** — pure GTK, zero external tools, captures the
GUI's own mapped window on the live X server.

Proof artifact: `samples/screenshots/gui_smoke.png` — **231,466 bytes**
(threshold > 10,240), visually verified to show the full GUI with the
model1_shallow axial knife cross-section (clipped purple cube, yellow
inclusion, viridis scalar bar) in the GtkImage plus the live knife log tail.

Smoke output line:

```
[SMOKE] PASS mechanism=gtk-gdk-pixbuf_get_from_window png=.../samples/screenshots/gui_smoke.png bytes=231466
```

Fallback capture (implemented in `capture_window()`, NOT needed at runtime):
`xwd -silent -id <xid> -out tmp.xwd` + `ffmpeg -i tmp.xwd out.png` (both
`/usr/bin/xwd` and `/usr/bin/ffmpeg` verified present; ImageMagick is not).

## Normal launch (for Vivek)

```
python3 "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry/samples/gui_sample_library.py"
```

(Run from a desktop session; the app picks up the session's DISPLAY. On a bare
terminal targeting the live X server, prefix `DISPLAY=:1`.)

## Live-mic push-to-talk — HUMAN CHECKPOINT (not run here)

`arecord` is present at `/usr/bin/arecord`, so the live-mic path is
hardware-feasible. The push-to-talk handler exists and is fully wired
(press = start arecord → release = stop → transcribe.py → transcript into the
prompt box, shown in the panel so the user sees what was heard), but it was
**deliberately NOT exercised** in this task: it is the designated HUMAN
CHECKPOINT — only the human presses the button; it is never simulated and no
transcript was fabricated. WAVs land in `samples/voice_test/ptt_*.wav`.
