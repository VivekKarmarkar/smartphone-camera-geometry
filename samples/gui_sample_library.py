#!/usr/bin/env python3
"""gui_sample_library.py — GTK3 laptop GUI for the phantom sample library (Wave B.1).

LOCAL desktop app (NOT a website). GTK3 shell on SYSTEM python3; PURE THIN
DISPATCHER: it never imports the engine — every action is a subprocess of an
already-verified CLI running on the pinned venv interpreter, and ALL library
POLICY (tag/category/roster/delete) lives in library_meta.py (stdlib-only,
WAVE_B1_CONTRACT Contract O):

  - "Generate spec"     -> .venv/bin/python samples/prompt_to_spec.py "<text>"
  - push-to-talk        -> mic emoji INSIDE the prompt entry (Gtk.Entry
                           secondary icon, the PROBE_NOTES_B1 P3 winner:
                           icon-press = start arecord, icon-release = stop)
                           -> python3 garmin-to-code/transcribe.py <wav>
  - "Build"             -> .venv/bin/python samples/builder.py <spec.json>   (ASYNC,
                           Gio.Subprocess + GLib callbacks; window never freezes)
                           GATED to freshly generated specs only — library items
                           are prebuilt and have NO build button.
  - views               -> [Default | Axial | Sagittal | Coronal]; Default is a
                           composite pane of all three prebuilt preset PNGs
                           (pure file loading — instant, no subprocess); a
                           missing/stale PNG set falls back to one
                           .venv/bin/python samples/knife.py <entry> run
  - "Interactive knife" -> .venv/bin/python samples/knife.py <entry> --interactive
                           as a detached companion PyVista window
  - "Delete"            -> library_meta.delete_entry (trash-staged, restorable);
                           shown ONLY for deletable customs — the benchmark
                           hard guard lives in library_meta, below the GUI

kPa is DISPLAY-ONLY (Contract N): this GUI divides Pa by 1e3 at format time;
no stored artifact is ever touched. The LOUD interpretation banner (Gtk.InfoBar
above the validator panel) mirrors the spec's interpretation notes and every
validator clamp — NEVER silently reinterpret. A second InfoBar in the library
pane mirrors build_log adaptive_sizing cap-bound warnings (Contract L.3).

knife.py / builder.py / prompt_to_spec.py / ceiling_validator.py are
dispatched, never imported.

Launch:        python3 "samples/gui_sample_library.py"
Smoke test:    python3 "samples/gui_sample_library.py" --smoke-test
  (selects prebuilt model1_shallow, shows its axial knife PNG, captures the
   window to samples/screenshots/gui_smoke.png, exits 0 if > 10 KB)
Default-view smoke: python3 "samples/gui_sample_library.py" --smoke-default
  (selects prebuilt model1_shallow, shows the Default composite pane — all
   three cross-sections — captures samples/screenshots/gui_smoke_default.png,
   exits 0 if > 10 KB)
"""

from __future__ import annotations

import argparse
import json
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import library_meta  # noqa: E402 — stdlib-only POLICY module (O-C8), NOT the engine

# --- paths (absolute; the GUI may be launched from anywhere) -----------------
SAMPLES_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SAMPLES_DIR.parent
VENV_PY = str(PROJECT_DIR / ".venv" / "bin" / "python")
PROMPT_TO_SPEC = str(SAMPLES_DIR / "prompt_to_spec.py")
BUILDER = str(SAMPLES_DIR / "builder.py")
KNIFE = str(SAMPLES_DIR / "knife.py")
# Wave B.2 additive hook: Normal <-> Impressionist render-mode dispatch target
IMPRESSIONIST_DISPATCH = str(SAMPLES_DIR / "impressionist.py")
# --- Wave B.3 additive hook block: dispatch targets (new lines only) ----------
# Meshless = flat, normal-on in-plane modulus-map rasterizer (meshless.py,
# --display variant for the GUI: LUT legend + caption). AI suggestion =
# creative-brief entry generator (ai_suggest.py) that feeds the EXISTING
# generate/build paths — both dispatched on the pinned venv interpreter,
# never imported (same thin-dispatcher discipline as every shipped job).
MESHLESS_DISPATCH = str(SAMPLES_DIR / "meshless.py")
AI_SUGGEST_DISPATCH = str(SAMPLES_DIR / "ai_suggest.py")
MESHLESS_DEPTH_CM = 0.6        # default display slice: 0.6 cm below the top face
AI_AUTO_TAG = "ai_suggested"   # dialog-free AI saves (category 'C' stays forced)
# --- end Wave B.3 dispatch-target block ----------------------------------------
TRANSCRIBE = "/home/vivekkarmarkar/Python Files/garmin-to-code/transcribe.py"
SPECS_DIR = SAMPLES_DIR / "specs"
CACHE_DIR = SAMPLES_DIR / "cache"
SCREENSHOT_DIR = SAMPLES_DIR / "screenshots"
VOICE_DIR = SAMPLES_DIR / "voice_test"
BUILD_LOG = SAMPLES_DIR / "build_log.json"

PRESETS = ("axial", "sagittal", "coronal")
VIEWS = ("default",) + PRESETS
FILTERS = (("all", "All"), ("benchmark", "Benchmark"), ("custom", "Custom"))
SMOKE_PNG = SCREENSHOT_DIR / "gui_smoke.png"
SMOKE_DEFAULT_PNG = SCREENSHOT_DIR / "gui_smoke_default.png"
SMOKE_MIN_BYTES = 10 * 1024
IMG_MAX_W, IMG_MAX_H = 640, 480          # single-preset view
COMP_MAX_W, COMP_MAX_H = 275, 320        # each pane of the 3-up composite view


# --- subprocess helpers (the dispatcher core; no engine logic anywhere) ------

def spawn_logged(argv, on_line, on_done, merge_stderr=True):
    """Run argv asynchronously via Gio.Subprocess; stream lines to on_line and
    call on_done(exit_code, full_stdout) when it exits. Never blocks the UI."""
    flags = Gio.SubprocessFlags.STDOUT_PIPE
    flags |= Gio.SubprocessFlags.STDERR_MERGE if merge_stderr else Gio.SubprocessFlags.STDERR_PIPE
    proc = Gio.Subprocess.new(argv, flags)
    stream = Gio.DataInputStream.new(proc.get_stdout_pipe())
    collected: list[str] = []

    def _on_read(s, res):
        try:
            line, _n = s.read_line_finish_utf8(res)
        except GLib.Error:
            line = None
        if line is None:
            return  # EOF — wait_async delivers completion
        collected.append(line)
        if on_line:
            on_line(line)
        s.read_line_async(GLib.PRIORITY_DEFAULT, None, _on_read)

    def _on_exit(p, res):
        try:
            p.wait_finish(res)
        except GLib.Error:
            pass
        on_done(p.get_exit_status(), "\n".join(collected))

    stream.read_line_async(GLib.PRIORITY_DEFAULT, None, _on_read)
    proc.wait_async(None, _on_exit)
    return proc


def npz_path(entry):
    return CACHE_DIR / f"{entry}_mesh.npz"


def preset_png(entry, preset):
    return SCREENSHOT_DIR / f"{entry}_{preset}.png"


def pngs_fresh(entry):
    """True iff all three preset PNGs exist and are newer than the entry's npz."""
    npz = npz_path(entry)
    if not npz.exists():
        return False
    t = npz.stat().st_mtime
    return all(
        preset_png(entry, p).exists() and preset_png(entry, p).stat().st_mtime >= t
        for p in PRESETS
    )


def kpa(e_pa):
    """kPa is DISPLAY-ONLY (Contract N): divide at format time, nowhere else."""
    return f"{e_pa / 1e3:g} kPa"


def format_clamp_panel(result):
    """Render the prompt_to_spec result's clamp+warn surface (requested vs applied E, kPa)."""
    if not result.get("ok"):
        return f"FAILED ({result.get('error_kind', '?')}):\n{result.get('error', '')}"
    spec = result["spec"]
    lines = [f"spec name: {spec.get('name', '?')}   "
             f"outer: {spec.get('outer_geometry', '?')}   "
             f"attempts: {result.get('attempts', '?')}", ""]

    def e_line(label, e):
        req, app = e.get("requested"), e.get("applied")
        mark = "  <- CLAMPED" if req != app else ""
        return f"  {label:<28} requested {kpa(req):>12} -> applied {kpa(app):>12}{mark}"

    lines.append("E surface (requested vs applied):")
    lines.append(e_line("E_matrix", spec["E_matrix"]))
    for i, inc in enumerate(spec.get("inclusions", [])):
        role = inc.get("role", "inclusion")
        lines.append(e_line(f"inclusions[{i}] {inc.get('shape', '?')} ({role})", inc["E"]))
    warns = result.get("validator", {}).get("warnings", [])
    lines.append("")
    lines.append(f"validator warnings: {len(warns)} "
                 f"({result.get('validator', {}).get('n_clamps', 0)} clamp)")
    for w in warns:
        if "before" in w:
            lines.append(f"  [{w['code']}] {w['field']}: "
                         f"{kpa(w['before'])} -> {kpa(w['after'])} ({w.get('rule', '')})")
        else:
            lines.append(f"  [{w['code']}] {w.get('field', '*')}: {w.get('rule', '')}")
    return "\n".join(lines)


def interpretation_banner_text(result):
    """The LOUD disclosure surface: validator clamps (what changed) + the spec's
    mandatory interpretation notes (why). Empty string <=> nothing to disclose."""
    if not result or not result.get("ok"):
        return ""
    lines = []
    clamps = result.get("validator", {}).get("clamp_warnings", [])
    if clamps:
        lines.append("REINTERPRETED — the validator CHANGED these values:")
        for w in clamps:
            lines.append(f"  • {w['field']}: {kpa(w['before'])} -> {kpa(w['after'])} "
                         f"[{w['code']}]")
    notes = result["spec"].get("notes") or []
    if notes:
        lines.append("Interpretation notes (from the generated spec):")
        for n in notes:
            lines.append(f"  • {n}")
    return "\n".join(lines)


def entry_capbound_warning(entry):
    """The build_log adaptive_sizing warning object for an entry, or None.
    Pure DISPLAY of the log object (Contract L.3) — never a second source of truth."""
    try:
        log = json.loads(BUILD_LOG.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return (log.get(entry, {}).get("adaptive_sizing") or {}).get("warning")


def unique_spec_path(name):
    """Never clobber an existing library spec: suffix _1, _2, ... if taken."""
    path = SPECS_DIR / f"{name}.json"
    n = 0
    while path.exists():
        n += 1
        path = SPECS_DIR / f"{name}_{n}.json"
    return path


def mic_emoji_pixbuf(size=20):
    """Mic emoji rendered to a pixbuf for the entry's secondary icon (P3 winner)."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    layout = PangoCairo.create_layout(cr)
    layout.set_text("\U0001F3A4", -1)  # mic emoji
    layout.set_font_description(Pango.FontDescription("Sans %d" % int(size * 0.66)))
    w, h = layout.get_pixel_size()
    cr.move_to((size - w) / 2.0, (size - h) / 2.0)
    PangoCairo.show_layout(cr, layout)
    surf.flush()
    return Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)


# --- window capture (smoke tests) ---------------------------------------------

def capture_window(gtk_window, out_path):
    """Capture the GUI window to PNG. Primary: GTK/Gdk window snapshot
    (Gdk.pixbuf_get_from_window). Fallback: xwd -id <xid> | ffmpeg.
    Returns the mechanism string that produced a >10 KB PNG, else None."""
    gdk_win = gtk_window.get_window()
    w, h = gdk_win.get_width(), gdk_win.get_height()
    pb = Gdk.pixbuf_get_from_window(gdk_win, 0, 0, w, h)
    if pb is not None:
        pb.savev(str(out_path), "png", [], [])
        if out_path.exists() and out_path.stat().st_size > SMOKE_MIN_BYTES:
            return "gtk-gdk-pixbuf_get_from_window"
    # fallback: xwd + ffmpeg (both verified present on this box)
    try:
        gi.require_version("GdkX11", "3.0")
        from gi.repository import GdkX11  # noqa: F401 — registers get_xid()
        xid = gdk_win.get_xid()
        xwd_tmp = out_path.with_suffix(".xwd")
        subprocess.run(["xwd", "-silent", "-id", str(xid), "-out", str(xwd_tmp)],
                       check=True, timeout=30)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(xwd_tmp),
                        str(out_path)], check=True, timeout=30)
        xwd_tmp.unlink(missing_ok=True)
        if out_path.exists() and out_path.stat().st_size > SMOKE_MIN_BYTES:
            return "xwd|ffmpeg"
    except Exception as exc:  # noqa: BLE001 — smoke diagnostics only
        print(f"[SMOKE] fallback capture failed: {exc}", file=sys.stderr)
    return None


# --- main window --------------------------------------------------------------

class SampleLibraryWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Phantom Sample Library — Wave B.1")
        self.set_default_size(1340, 820)
        self.smoke_exit = 1
        self.busy_proc = None          # the one running dispatch job (build/knife/prompt)
        self.record_proc = None        # arecord Popen while the mic icon is held
        self.record_wav = None
        self.last_result = None        # last prompt_to_spec result dict (FRESH spec)
        self.fresh_spec_path = None    # where the fresh spec was saved (None = unsaved)
        self._loading_list = False     # reentrancy guard for list refresh
        self._build_ui()
        self.connect("destroy", Gtk.main_quit)

    # -- UI assembly ------------------------------------------------------------
    def _build_ui(self):
        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        root.set_border_width(8)
        self.add(root)
        root.pack_start(self._build_prompt_pane(), False, False, 0)
        root.pack_start(self._build_library_pane(), True, True, 0)

    def _build_prompt_pane(self):
        """Chatbot-style prompt column: entry with mic INSIDE it, Generate,
        LOUD interpretation banner, short validator panel, Build + Save."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_size_request(430, -1)

        box.pack_start(Gtk.Label(label="Describe a phantom (type, or hold the mic):",
                                 xalign=0.0), False, False, 0)
        # P3 WINNER: mic emoji as the entry's SECONDARY icon; icon-press/icon-release
        # deliver full press-hold-release granularity (slide-off safe — X implicit grab).
        self.prompt_entry = Gtk.Entry()
        self.prompt_entry.set_placeholder_text("e.g. a soft ball with a stiff 2 mm core…")
        self.prompt_entry.set_icon_from_pixbuf(Gtk.EntryIconPosition.SECONDARY,
                                               mic_emoji_pixbuf())
        self.prompt_entry.set_icon_tooltip_text(Gtk.EntryIconPosition.SECONDARY,
                                                "Hold to talk (push-to-talk)")
        self.prompt_entry.connect("icon-press", self.on_mic_icon, True)
        self.prompt_entry.connect("icon-release", self.on_mic_icon, False)
        self.prompt_entry.connect("activate", self.on_generate)
        box.pack_start(self.prompt_entry, False, False, 0)

        self.generate_btn = Gtk.Button(label="Generate spec")
        self.generate_btn.connect("clicked", self.on_generate)
        box.pack_start(self.generate_btn, False, False, 0)

        # --- Wave B.3 additive hook block: AI suggestion / AI batch row --------
        # Next to the prompt box. "AI suggestion": ai_suggest.py proposes ONE
        # novel phantom; the text lands VISIBLY in the prompt box via set_text
        # (same path as typing and the voice transcript), then the EXISTING
        # generate path runs, then a dialog-free auto-save (AI_AUTO_TAG) feeds
        # the EXISTING build path — every stage gated on the one busy_proc
        # slot, so Genesis builds stay strictly serial. "AI batch": N such
        # cycles back to back, narrated in the log pane.
        airow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.ai_suggest_btn = Gtk.Button(label="AI suggestion")
        self.ai_suggest_btn.set_tooltip_text(
            "One AI-proposed phantom: fills the prompt box, then generates, "
            "auto-saves (tag 'ai_suggested'), and builds — all serial")
        self.ai_suggest_btn.connect("clicked", self.on_ai_suggest)
        airow.pack_start(self.ai_suggest_btn, True, True, 0)
        self.ai_batch_btn = Gtk.Button(label="AI batch")
        self.ai_batch_btn.set_tooltip_text(
            "N serial AI suggest -> generate -> build cycles (one Genesis "
            "build at a time); progress narrated in the log pane")
        self.ai_batch_btn.connect("clicked", self.on_ai_batch)
        airow.pack_start(self.ai_batch_btn, True, True, 0)
        self.ai_batch_spin = Gtk.SpinButton.new_with_range(1, 20, 1)
        self.ai_batch_spin.set_value(5)
        self.ai_batch_spin.set_tooltip_text("AI batch size (1-20, default 5)")
        airow.pack_start(self.ai_batch_spin, False, False, 0)
        box.pack_start(airow, False, False, 0)
        # --- end Wave B.3 AI row block ------------------------------------------

        # LOUD interpretation banner — ABOVE the validator panel; hidden when
        # there is nothing to disclose. NEVER silently reinterpret.
        self.banner = Gtk.InfoBar()
        self.banner.set_message_type(Gtk.MessageType.WARNING)
        self.banner.set_no_show_all(True)
        self.banner_label = Gtk.Label(xalign=0.0)
        self.banner_label.set_line_wrap(True)
        self.banner_label.set_max_width_chars(54)
        bsw = Gtk.ScrolledWindow()
        bsw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        bsw.set_min_content_height(60)
        bsw.set_max_content_height(170)
        bsw.add(self.banner_label)
        self.banner.get_content_area().pack_start(bsw, True, True, 0)
        box.pack_start(self.banner, False, False, 0)

        box.pack_start(Gtk.Label(label="Validator surface (requested vs applied E, kPa):",
                                 xalign=0.0), False, False, 0)
        self.panel_view = Gtk.TextView(editable=False, monospace=True,
                                       wrap_mode=Gtk.WrapMode.WORD_CHAR)
        sw2 = Gtk.ScrolledWindow()             # MUCH SHORTER: a few lines + scroll
        sw2.set_min_content_height(90)
        sw2.set_max_content_height(150)
        sw2.set_propagate_natural_height(False)
        sw2.add(self.panel_view)
        box.pack_start(sw2, False, False, 0)

        # Build — BELOW the validator panel; gated to FRESHLY GENERATED specs only.
        # Library items are prebuilt and have no build path in this GUI.
        brow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.build_btn = Gtk.Button(label="Build (fresh spec)", sensitive=False)
        self.build_btn.set_tooltip_text("Builds ONLY a freshly generated spec — "
                                        "library entries are prebuilt")
        self.build_btn.connect("clicked", self.on_build_fresh)
        brow.pack_start(self.build_btn, True, True, 0)
        self.save_btn = Gtk.Button(label="Save to library", sensitive=False)
        self.save_btn.connect("clicked", self.on_save)
        brow.pack_start(self.save_btn, True, True, 0)
        box.pack_start(brow, False, False, 0)
        return box

    def _build_library_pane(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)

        # filter + per-entry actions (NO build button: library items are prebuilt)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.pack_start(Gtk.Label(label="Filter:"), False, False, 0)
        self.filter_combo = Gtk.ComboBoxText()
        for fid, flabel in FILTERS:
            self.filter_combo.append(fid, flabel)
        self.filter_combo.set_active_id("all")
        self.filter_combo.connect("changed", self.on_filter_changed)
        row.pack_start(self.filter_combo, False, False, 0)
        self.spinner = Gtk.Spinner()
        row.pack_start(self.spinner, False, False, 0)
        self.knife_btn = Gtk.Button(label="Interactive knife")
        self.knife_btn.connect("clicked", self.on_interactive_knife)
        row.pack_end(self.knife_btn, False, False, 0)
        self.delete_btn = Gtk.Button(label="Delete")
        self.delete_btn.set_no_show_all(True)   # hidden for benchmarks (guard is
        self.delete_btn.connect("clicked", self.on_delete)  # in library_meta, O-C5)
        row.pack_end(self.delete_btn, False, False, 0)
        box.pack_start(row, False, False, 0)

        # entry list: TreeView with name + TAG columns
        self.store = Gtk.ListStore(str, str)
        self.tree = Gtk.TreeView(model=self.store)
        self.tree.set_headers_visible(True)
        for i, title in enumerate(("Entry", "Tag")):
            col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=i)
            col.set_expand(i == 0)
            self.tree.append_column(col)
        self.tree.get_selection().connect("changed", self.on_selection_changed)
        tsw = Gtk.ScrolledWindow()
        tsw.set_min_content_height(170)
        tsw.add(self.tree)
        box.pack_start(tsw, False, False, 0)

        # view buttons: Default (3-up composite) | Axial | Sagittal | Coronal
        vrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for view in VIEWS:
            b = Gtk.Button(label=view.upper())
            b.connect("clicked", self.on_view_clicked, view)
            vrow.pack_start(b, True, True, 0)
        # Wave B.2 additive hook: Normal <-> Impressionist render-mode toggle
        # (unchecked = existing Normal faceted views, every existing path unchanged)
        self.impressionist_toggle = Gtk.CheckButton(label="Impressionist")
        self.impressionist_toggle.set_tooltip_text(
            "Translucent volumetric scatter (impressionist.py); "
            "uncheck for the Normal faceted cross-section views")
        self.impressionist_toggle.connect("toggled",
                                          lambda _b: self.show_view("default"))
        vrow.pack_start(self.impressionist_toggle, False, False, 0)
        # --- Wave B.3 additive hook block: Meshless render-mode checkbox -------
        # Meshless = flat in-plane modulus map (MESHLESS_DISPATCH), placed next
        # to Impressionist. The two modes are MUTUALLY EXCLUSIVE via the pair
        # of cross-untoggle handlers below, living ENTIRELY in this block —
        # the cheapest additive UX: a Gtk radio group would require touching
        # the shipped Impressionist construction lines, which is forbidden.
        # Termination of the cross-untoggle cascade (GTK 3 semantics):
        # Gtk.ToggleButton.set_active() emits "toggled" only on an ACTUAL
        # state change, and each handler only untoggles the OTHER box when
        # ITS OWN box just became active — the untoggled side then sees
        # get_active() == False and never calls back, so the cascade stops
        # after one hop. No recursion guard needed.
        self.meshless_toggle = Gtk.CheckButton(label="Meshless")
        self.meshless_toggle.set_tooltip_text(
            "Flat in-plane modulus map at a fixed slice depth (meshless.py "
            "display frame); mutually exclusive with Impressionist")
        self.meshless_toggle.connect("toggled", self.on_meshless_toggled)
        # additive SECOND handler on the shipped Impressionist checkbox: the
        # shipped view-refresh lambda stays untouched and still runs first.
        self.impressionist_toggle.connect(
            "toggled", self.on_impressionist_cross_untoggle)
        vrow.pack_start(self.meshless_toggle, False, False, 0)
        # --- end Wave B.3 Meshless checkbox block --------------------------------
        box.pack_start(vrow, False, False, 0)

        # library banner: mirrors build_log adaptive_sizing cap-bound warnings (L.3)
        self.lib_banner = Gtk.InfoBar()
        self.lib_banner.set_message_type(Gtk.MessageType.WARNING)
        self.lib_banner.set_no_show_all(True)
        self.lib_banner_label = Gtk.Label(xalign=0.0)
        self.lib_banner_label.set_line_wrap(True)
        self.lib_banner.get_content_area().pack_start(self.lib_banner_label, True, True, 0)
        box.pack_start(self.lib_banner, False, False, 0)

        # image area: a stack — "composite" (Default view) | "single" (one preset)
        self.img_stack = Gtk.Stack()
        comp = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4,
                       homogeneous=True)
        self.comp_images = {}
        for preset in PRESETS:
            frame = Gtk.Frame(label=preset)
            img = Gtk.Image()
            frame.add(img)
            self.comp_images[preset] = img
            comp.pack_start(frame, True, True, 0)
        self.img_stack.add_named(comp, "composite")
        self.image = Gtk.Image()
        single_frame = Gtk.Frame(label="knife cross-section")
        single_frame.add(self.image)
        self.img_stack.add_named(single_frame, "single")
        box.pack_start(self.img_stack, True, True, 0)

        box.pack_start(Gtk.Label(label="Log:", xalign=0.0), False, False, 0)
        self.log_view = Gtk.TextView(editable=False, monospace=True)
        sw = Gtk.ScrolledWindow()
        sw.set_min_content_height(110)
        sw.add(self.log_view)
        box.pack_start(sw, False, False, 0)

        self.status = Gtk.Label(label="ready", xalign=0.0)
        box.pack_start(self.status, False, False, 0)

        self.refresh_library()
        return box

    # -- small UI helpers ---------------------------------------------------------
    def log(self, line):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), line.rstrip("\n") + "\n")
        mark = buf.create_mark(None, buf.get_end_iter(), False)
        self.log_view.scroll_mark_onscreen(mark)
        buf.delete_mark(mark)

    def set_panel(self, text):
        self.panel_view.get_buffer().set_text(text)

    def set_banner(self, text, warning=True):
        """Show/hide the LOUD interpretation banner (hidden <=> nothing to disclose)."""
        if text:
            self.banner.set_message_type(
                Gtk.MessageType.WARNING if warning else Gtk.MessageType.INFO)
            self.banner_label.set_text(text)
            self.banner.show_all()
            self.banner.show()
        else:
            self.banner.hide()

    def set_lib_banner(self, entry):
        """Mirror the entry's build_log cap-bound warning (Contract L.3), if any."""
        w = entry_capbound_warning(entry) if entry else None
        if w:
            self.lib_banner_label.set_text(f"[{w.get('code', 'WARNING')}] "
                                           f"{w.get('message', '')}")
            self.lib_banner.show_all()
            self.lib_banner.show()
        else:
            self.lib_banner.hide()

    def set_busy(self, busy, what=""):
        self.generate_btn.set_sensitive(not busy)
        self.save_btn.set_sensitive(not busy and self.last_result is not None)
        self.build_btn.set_sensitive(not busy and self.last_result is not None)
        if busy:
            self.spinner.start()
            self.status.set_text(what)
        else:
            self.spinner.stop()
            self.status.set_text("ready")

    # -- library list (policy via library_meta — the GUI just displays) -----------
    def current_filter(self):
        return self.filter_combo.get_active_id() or "all"

    def refresh_library(self, select=None):
        """Repopulate the TreeView from library_meta.filter_entries (+ tags)."""
        self._loading_list = True
        try:
            previous = self.selected_entry()
            self.store.clear()
            entries = library_meta.filter_entries(self.current_filter())
            for eid in entries:
                try:
                    tag = library_meta.get_tag(eid) or ""
                except (OSError, json.JSONDecodeError):
                    tag = ""
                self.store.append([eid, tag])
        finally:
            self._loading_list = False
        target = select or previous
        if target and target in entries:
            self.select_entry(target)
        elif entries:
            self.tree.get_selection().select_path(Gtk.TreePath.new_first())

    def select_entry(self, name):
        for row in self.store:
            if row[0] == name:
                self.tree.get_selection().select_iter(row.iter)
                self.tree.scroll_to_cell(row.path, None, False, 0.0, 0.0)
                return True
        return False

    def selected_entry(self):
        model, it = self.tree.get_selection().get_selected()
        return model[it][0] if it is not None else None

    def on_filter_changed(self, _combo):
        if not self._loading_list:
            self.refresh_library()

    def on_selection_changed(self, _selection):
        if self._loading_list:
            return
        entry = self.selected_entry()
        if not entry:
            self.delete_btn.hide()
            self.set_lib_banner(None)
            return
        # Delete only where library_meta allows it (the HARD guard is in
        # library_meta.delete_entry — hiding the button is necessary, not sufficient)
        try:
            deletable = library_meta.is_deletable(entry)
        except (OSError, json.JSONDecodeError):
            deletable = False
        self.delete_btn.show() if deletable else self.delete_btn.hide()
        self.set_lib_banner(entry)
        # INSTANT default view: composite pane of the three PREBUILT preset PNGs
        self.show_view("default")

    # -- views: Default composite + single presets ---------------------------------
    def on_view_clicked(self, _btn, view):
        self.show_view(view)

    def show_view(self, view):
        entry = self.selected_entry()
        if not entry:
            return
        if not npz_path(entry).exists():
            self.log(f"{entry}: not built yet — generate + build it from the prompt pane")
            return
        # Wave B.2 additive hook: Impressionist mode shells to IMPRESSIONIST_DISPATCH
        # and reuses the existing single preview pane; unchecked falls through to
        # every existing Normal-mode path untouched.
        if getattr(self, "impressionist_toggle", None) is not None \
                and self.impressionist_toggle.get_active():
            self._show_impressionist(entry)
            return
        # Wave B.3 additive hook: Meshless mode shells to MESHLESS_DISPATCH and
        # reuses the existing single preview pane; unchecked falls through to
        # every existing path (Normal + Impressionist) untouched.
        if getattr(self, "meshless_toggle", None) is not None \
                and self.meshless_toggle.get_active():
            self._show_meshless(entry)
            return
        if pngs_fresh(entry):
            self._display_view(entry, view)
            return
        # fallback ONLY for missing/stale PNGs (fresh customs): one knife run
        if self.busy_proc:
            self.log(f"{entry}: PNGs missing/stale but a job is running — try again")
            return
        self.set_busy(True, f"knife rendering {entry}…")
        self.log(f"$ knife.py {entry}  (PNGs missing/stale)")

        def done(code, _stdout):
            self.busy_proc = None
            self.set_busy(False)
            if code == 0:
                self._display_view(entry, view)
            else:
                self.log(f"knife exited {code} — no image")

        self.busy_proc = spawn_logged([VENV_PY, KNIFE, entry], self.log, done)

    def _display_view(self, entry, view):
        """Pure file loading (no subprocess — instant)."""
        if view == "default":
            for preset in PRESETS:
                self._set_image(self.comp_images[preset], preset_png(entry, preset),
                                COMP_MAX_W, COMP_MAX_H)
            self.img_stack.set_visible_child_name("composite")
            self.log(f"showing {entry} default view (axial+sagittal+coronal)")
        else:
            self._set_image(self.image, preset_png(entry, view), IMG_MAX_W, IMG_MAX_H)
            self.img_stack.set_visible_child_name("single")
            self.log(f"showing {preset_png(entry, view).name}")

    def _show_impressionist(self, entry):
        """Wave B.2 additive hook: render/display the translucent volumetric
        scatter PNG for an entry, reusing the existing single preview pane.
        Fresh PNG (newer than the npz) = pure file load; otherwise one
        IMPRESSIONIST_DISPATCH subprocess on the pinned venv interpreter."""
        png = SCREENSHOT_DIR / f"{entry}_impressionist.png"
        npz = npz_path(entry)
        if png.exists() and npz.exists() and png.stat().st_mtime >= npz.stat().st_mtime:
            self._set_image(self.image, png, IMG_MAX_W, IMG_MAX_H)
            self.img_stack.set_visible_child_name("single")
            self.log(f"showing {png.name} (impressionist)")
            return
        if self.busy_proc:
            self.log(f"{entry}: impressionist PNG missing/stale but a job is "
                     "running — try again")
            return
        self.set_busy(True, f"impressionist rendering {entry}…")
        self.log(f"$ impressionist.py {entry}  (PNG missing/stale)")

        def done(code, _stdout):
            self.busy_proc = None
            self.set_busy(False)
            if code == 0 and png.exists():
                self._set_image(self.image, png, IMG_MAX_W, IMG_MAX_H)
                self.img_stack.set_visible_child_name("single")
                self.log(f"showing {png.name} (impressionist)")
            else:
                self.log(f"impressionist exited {code} — no image")

        self.busy_proc = spawn_logged([VENV_PY, IMPRESSIONIST_DISPATCH, entry],
                                      self.log, done)

    # --- Wave B.3 additive hook block: Meshless view + mutual exclusion --------
    def on_meshless_toggled(self, btn):
        """Meshless checkbox handler (cross-untoggle pair lives in this block).
        Only untoggles Impressionist when Meshless just became ACTIVE; the
        shipped Impressionist handler then refreshes the view exactly once
        (dispatching to Meshless), so the cascade ends there."""
        if btn.get_active():
            if self.impressionist_toggle.get_active():
                # real state change -> shipped Impressionist view-refresh
                # lambda fires once; nothing further to do here
                self.impressionist_toggle.set_active(False)
                return
            self.show_view("default")
            return
        # just deactivated: when this is the cross-untoggle coming FROM
        # Impressionist, its shipped handler already refreshes the view
        if not self.impressionist_toggle.get_active():
            self.show_view("default")

    def on_impressionist_cross_untoggle(self, btn):
        """Additive SECOND handler on the shipped Impressionist checkbox: only
        clears the Meshless box when Impressionist just became active. The
        shipped view-refresh lambda is untouched and runs before this one."""
        if btn.get_active() \
                and getattr(self, "meshless_toggle", None) is not None \
                and self.meshless_toggle.get_active():
            self.meshless_toggle.set_active(False)

    def _show_meshless(self, entry):
        """Wave B.3 additive hook: render/display the flat in-plane modulus
        map (display frame: LUT legend + caption) for an entry, reusing the
        existing single preview pane. Fresh PNG (newer than the npz) = pure
        file load; otherwise one MESHLESS_DISPATCH subprocess on the pinned
        venv interpreter (plane z, MESHLESS_DEPTH_CM below the top face)."""
        png = SCREENSHOT_DIR / f"{entry}_meshless.png"
        npz = npz_path(entry)
        if png.exists() and npz.exists() and png.stat().st_mtime >= npz.stat().st_mtime:
            self._set_image(self.image, png, IMG_MAX_W, IMG_MAX_H)
            self.img_stack.set_visible_child_name("single")
            self.log(f"showing {png.name} (meshless)")
            return
        if self.busy_proc:
            self.log(f"{entry}: meshless PNG missing/stale but a job is "
                     "running — try again")
            return
        self.set_busy(True, f"meshless rendering {entry}…")
        self.log(f"$ meshless.py --entry {entry} --plane z --depth "
                 f"{MESHLESS_DEPTH_CM} --display  (PNG missing/stale)")

        def done(code, _stdout):
            self.busy_proc = None
            self.set_busy(False)
            if code == 0 and png.exists():
                self._set_image(self.image, png, IMG_MAX_W, IMG_MAX_H)
                self.img_stack.set_visible_child_name("single")
                self.log(f"showing {png.name} (meshless)")
            else:
                self.log(f"meshless exited {code} — no image")

        self.busy_proc = spawn_logged(
            [VENV_PY, MESHLESS_DISPATCH, "--entry", entry, "--plane", "z",
             "--depth", str(MESHLESS_DEPTH_CM), "--out", str(png), "--display"],
            self.log, done)
    # --- end Wave B.3 Meshless view block ---------------------------------------

    @staticmethod
    def _set_image(image, path, max_w, max_h):
        pb = GdkPixbuf.Pixbuf.new_from_file(str(path))
        scale = min(max_w / pb.get_width(), max_h / pb.get_height(), 1.0)
        pb = pb.scale_simple(int(pb.get_width() * scale), int(pb.get_height() * scale),
                             GdkPixbuf.InterpType.BILINEAR)
        image.set_from_pixbuf(pb)

    # -- (a) text prompt -> spec ---------------------------------------------------
    def get_prompt_text(self):
        return self.prompt_entry.get_text().strip()

    def on_generate(self, _widget):
        text = self.get_prompt_text()
        if not text:
            self.set_panel("type (or talk) a phantom description first")
            return
        if self.busy_proc:
            return
        self.set_busy(True, "prompt_to_spec running…")
        self.log(f"$ prompt_to_spec \"{text[:60]}…\"" if len(text) > 60
                 else f"$ prompt_to_spec \"{text}\"")

        def done(code, stdout):
            self.busy_proc = None
            try:
                result = json.loads(stdout)
            except json.JSONDecodeError:
                result = {"ok": False, "error_kind": f"exit {code}",
                          "error": stdout[-2000:]}
            self.last_result = result if result.get("ok") else None
            self.fresh_spec_path = None  # a NEW generation is unsaved by definition
            self.set_busy(False)
            self.set_panel(format_clamp_panel(result))
            # LOUD banner: clamps (what changed) + interpretation notes (why)
            n_clamps = result.get("validator", {}).get("n_clamps", 0) if result.get("ok") else 0
            self.set_banner(interpretation_banner_text(result), warning=n_clamps > 0)
            self.log(f"prompt_to_spec exited {code}")

        self.busy_proc = spawn_logged([VENV_PY, PROMPT_TO_SPEC, text],
                                      None, done, merge_stderr=False)

    # -- save to library (tag PROMPT; category 'C' forced — Contract O-C3) ---------
    def prompt_for_tag(self, name):
        """Modal dialog: a non-empty custom tag is REQUIRED. Returns tag or None."""
        dialog = Gtk.Dialog(title="Save to library", transient_for=self, modal=True)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        ok_btn = dialog.add_button("Save", Gtk.ResponseType.OK)
        ok_btn.set_sensitive(False)
        area = dialog.get_content_area()
        area.set_spacing(6)
        area.set_border_width(10)
        area.pack_start(Gtk.Label(label=f"Custom tag for '{name}' (required; "
                                        "category 'C' is forced):", xalign=0.0),
                        False, False, 0)
        tag_entry = Gtk.Entry()
        tag_entry.set_activates_default(True)
        tag_entry.connect("changed",
                          lambda e: ok_btn.set_sensitive(bool(e.get_text().strip())))
        area.pack_start(tag_entry, False, False, 0)
        dialog.set_default_response(Gtk.ResponseType.OK)
        dialog.show_all()
        response = dialog.run()
        tag = tag_entry.get_text().strip()
        dialog.destroy()
        return tag if (response == Gtk.ResponseType.OK and tag) else None

    def save_fresh_spec(self):
        """Tag-prompted save of the fresh spec. Returns the spec path or None."""
        if not self.last_result:
            return None
        spec = dict(self.last_result["spec"])
        path = unique_spec_path(spec.get("name", "unnamed_spec"))
        tag = self.prompt_for_tag(path.stem)
        if not tag:
            self.log("save cancelled — a non-empty custom tag is required")
            return None
        spec["tag"] = tag           # user tag (non-empty, prompted)
        spec["category"] = "C"      # FORCED: GUI saves are always customs (O-C3)
        spec["name"] = path.stem    # keep spec name == file stem (artifact key)
        path.write_text(json.dumps(spec, indent=2) + "\n")
        self.fresh_spec_path = path
        self.log(f"saved spec -> {path}  (tag={tag!r}, category='C')")
        self.refresh_library(select=path.stem)
        return path

    def on_save(self, _btn):
        self.save_fresh_spec()

    # -- build: FRESHLY GENERATED specs only (library items are prebuilt) ----------
    def on_build_fresh(self, _btn):
        if self.busy_proc or not self.last_result:
            return
        spec_path = self.fresh_spec_path or self.save_fresh_spec()
        if not spec_path:
            return
        entry = spec_path.stem
        self.set_busy(True, f"building {entry} (takes ~20 s+ — window stays live)…")
        self.log(f"$ builder.py {spec_path.name}")

        def done(code, _stdout):
            self.busy_proc = None
            self.set_busy(False)
            self.log(f"builder exited {code} "
                     f"({'OK — select it in the library' if code == 0 else 'FAILED'})")
            if code == 0:
                self.refresh_library(select=entry)

        self.busy_proc = spawn_logged([VENV_PY, BUILDER, str(spec_path)],
                                      self.log, done)

    # --- Wave B.3 additive hook block: AI suggestion / AI batch chain -----------
    # Every stage gates on the EXISTING busy_proc serialization point (the
    # single dispatch slot every shipped job shares), so Genesis builds stay
    # STRICTLY SERIAL: suggest -> EXISTING generate -> dialog-free auto-save ->
    # EXISTING build, each stage starting only once the slot is free again.
    def _ai_when_slot_free(self, next_step):
        """Run next_step once busy_proc (the shipped one-job slot) is free."""
        def _poll():
            if self.busy_proc is not None:
                return True   # keep polling — a shipped job is still running
            next_step()
            return False
        GLib.timeout_add(600, _poll)

    def save_fresh_spec_ai(self, tag=AI_AUTO_TAG):
        """Dialog-free save of the fresh spec for the automated AI chain:
        mirrors the shipped save_fresh_spec but supplies the AI tag directly —
        the modal tag dialog is a human-input surface and would stall an
        unattended chain. Category 'C' stays FORCED (O-C3): AI saves are
        deletable customs, never benchmarks. Returns the spec path or None."""
        if not self.last_result:
            return None
        spec = dict(self.last_result["spec"])
        path = unique_spec_path(spec.get("name", "ai_suggestion"))
        spec["tag"] = tag           # AI auto-tag (non-empty, no dialog)
        spec["category"] = "C"      # FORCED: GUI saves are always customs (O-C3)
        spec["name"] = path.stem    # keep spec name == file stem (artifact key)
        path.write_text(json.dumps(spec, indent=2) + "\n")
        self.fresh_spec_path = path
        self.log(f"saved spec -> {path}  (tag={tag!r}, category='C', AI auto-save)")
        self.refresh_library(select=path.stem)
        return path

    def _ai_run_cycle(self, label, on_cycle_done):
        """ONE serial AI cycle; on_cycle_done(ok) fires when the busy_proc slot
        is free again after the build (or immediately on an abandoned stage)."""
        def after_generate():
            if not self.last_result:
                self.log(f"{label}: spec generation failed — cycle abandoned")
                on_cycle_done(False)
                return
            if not self.save_fresh_spec_ai():
                self.log(f"{label}: auto-save failed — cycle abandoned")
                on_cycle_done(False)
                return
            # EXISTING build path: fresh_spec_path is set by the auto-save, so
            # on_build_fresh never reaches the modal tag dialog
            self.on_build_fresh(None)
            self._ai_when_slot_free(lambda: on_cycle_done(True))

        def done(code, stdout):
            self.busy_proc = None
            self.set_busy(False)
            text = stdout.strip().splitlines()[-1].strip() if stdout.strip() else ""
            if code != 0 or not text:
                self.log(f"{label}: ai_suggest exited {code} — cycle abandoned")
                on_cycle_done(False)
                return
            self.prompt_entry.set_text(text)  # VISIBLE: same text path as typing
            self.log(f"{label}: suggestion -> {text}")
            self.on_generate(None)            # EXISTING generate path, untouched
            self._ai_when_slot_free(after_generate)

        if self.busy_proc:
            self.log(f"{label}: a job is already running — try again when idle")
            on_cycle_done(False)
            return
        self.set_busy(True, f"{label}: AI suggestion running…")
        self.log(f"$ ai_suggest.py  ({label})")
        self.busy_proc = spawn_logged([VENV_PY, AI_SUGGEST_DISPATCH], None, done,
                                      merge_stderr=False)

    def on_ai_suggest(self, _btn):
        self._ai_run_cycle(
            "AI suggestion",
            lambda ok: self.log(
                f"AI suggestion cycle {'complete' if ok else 'abandoned'}"))

    def on_ai_batch(self, _btn):
        total = self.ai_batch_spin.get_value_as_int()
        self.log(f"AI batch: {total} serial suggest -> generate -> build "
                 f"cycles (one Genesis build at a time)")

        def run(i):
            if i > total:
                self.log(f"AI batch: all {total} cycles finished")
                return
            self._ai_run_cycle(
                f"AI batch {i}/{total}",
                lambda ok: run(i + 1) if ok
                else self.log(f"AI batch: stopped at cycle {i}/{total}"))

        run(1)
    # --- end Wave B.3 AI chain block ---------------------------------------------

    # -- (b) push-to-talk: mic emoji INSIDE the entry (P3 winner) -------------------
    def on_mic_icon(self, _entry, icon_pos, _event, pressed):
        if icon_pos != Gtk.EntryIconPosition.SECONDARY:
            return
        if pressed:
            self.on_talk_pressed()
        else:
            self.on_talk_released()

    def on_talk_pressed(self):
        if self.record_proc:
            return
        VOICE_DIR.mkdir(parents=True, exist_ok=True)
        self.record_wav = VOICE_DIR / f"ptt_{time.strftime('%Y%m%d_%H%M%S')}.wav"
        recorder = shutil.which("arecord") or shutil.which("pw-record")
        if recorder is None:
            self.set_panel("no recorder found (arecord / pw-record)")
            return
        if recorder.endswith("arecord"):
            argv = [recorder, "-q", "-f", "S16_LE", "-r", "16000", "-c", "1",
                    str(self.record_wav)]
        else:
            argv = [recorder, "--rate", "16000", "--channels", "1", str(self.record_wav)]
        self.record_proc = subprocess.Popen(argv)
        self.status.set_text(f"RECORDING -> {self.record_wav.name} (release to stop)")

    def on_talk_released(self):
        if not self.record_proc:
            return
        proc, wav = self.record_proc, self.record_wav
        self.record_proc = None
        proc.send_signal(signal.SIGINT)  # arecord finalizes the WAV header on SIGINT
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        if not wav.exists() or wav.stat().st_size < 1024:
            self.status.set_text("recording too short / empty — nothing transcribed")
            return
        self.set_busy(True, "transcribing…")
        self.log(f"$ transcribe {wav.name}")

        def done(code, stdout):
            self.busy_proc = None
            self.set_busy(False)
            transcript = stdout.strip()
            if code == 0 and transcript:
                self.prompt_entry.set_text(transcript)  # same text path as typing
                self.set_panel(f"HEARD:\n{transcript}\n\n"
                               "(review, then click 'Generate spec')")
                self.log("transcript received")
            else:
                self.set_panel(f"transcription failed (exit {code}):\n{transcript[-1500:]}")

        self.busy_proc = spawn_logged(["python3", TRANSCRIBE, str(wav)],
                                      None, done, merge_stderr=False)

    # -- library actions: interactive knife / trash-staged delete -------------------
    def on_interactive_knife(self, _btn):
        entry = self.selected_entry()
        if not entry:
            return
        if not npz_path(entry).exists():
            self.log(f"{entry}: not built yet")
            return
        subprocess.Popen([VENV_PY, KNIFE, entry, "--interactive"],
                         start_new_session=True)  # detached companion PyVista window
        self.log(f"launched companion PyVista knife window for {entry}")

    def on_delete(self, _btn):
        entry = self.selected_entry()
        if not entry:
            return
        dialog = Gtk.MessageDialog(transient_for=self, modal=True,
                                   message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.YES_NO,
                                   text=f"Delete '{entry}' from the library?")
        dialog.format_secondary_text(
            "All artifacts are STAGED to samples/trash/ (restorable via "
            "library_meta.restore_entry) — nothing is unlinked.")
        response = dialog.run()
        dialog.destroy()
        if response != Gtk.ResponseType.YES:
            return
        try:
            manifest = library_meta.delete_entry(entry)  # HARD guard lives here (O-C5)
        except PermissionError as exc:
            self.log(f"DELETE REFUSED: {exc}")
            return
        except (OSError, FileNotFoundError) as exc:
            self.log(f"delete failed: {exc}")
            return
        self.log(f"deleted {entry} -> trash-staged {len(manifest['staged'])} artifacts "
                 f"at {manifest['timestamp']}")
        self.refresh_library()

    # -- smoke tests --------------------------------------------------------------
    def run_smoke(self):
        """--smoke-test (UNCHANGED contract): select prebuilt model1_shallow, show
        its axial knife PNG, capture the window to gui_smoke.png (> 10 KB)."""
        self._run_smoke_common(view="axial", out_png=SMOKE_PNG,
                               ready=lambda: (self.busy_proc is None
                                              and self.image.get_pixbuf() is not None))

    def run_smoke_default(self):
        """--smoke-default (NEW): select prebuilt model1_shallow, show the Default
        composite view (all three cross-sections side by side), capture the window
        to gui_smoke_default.png (> 10 KB)."""
        self._run_smoke_common(view="default", out_png=SMOKE_DEFAULT_PNG,
                               ready=lambda: (self.busy_proc is None and all(
                                   img.get_pixbuf() is not None
                                   for img in self.comp_images.values())))

    def _run_smoke_common(self, view, out_png, ready):
        deadline = time.monotonic() + 180

        def step_select():
            self.select_entry("model1_shallow")  # selection auto-loads Default view
            self.show_view(view)
            GLib.timeout_add(500, poll_image)
            return False

        def poll_image():
            if time.monotonic() > deadline:
                print(f"[SMOKE] TIMEOUT waiting for {view} view", file=sys.stderr)
                Gtk.main_quit()
                return False
            if ready():
                GLib.timeout_add(1000, do_capture)  # let GTK finish drawing the frame
                return False
            return True

        def do_capture():
            mech = capture_window(self, out_png)
            size = out_png.stat().st_size if out_png.exists() else 0
            if mech:
                self.smoke_exit = 0
                print(f"[SMOKE] PASS view={view} mechanism={mech} png={out_png} bytes={size}")
            else:
                print(f"[SMOKE] FAIL view={view} png={out_png} bytes={size}", file=sys.stderr)
            Gtk.main_quit()
            return False

        GLib.timeout_add(800, step_select)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Phantom sample-library GUI (GTK3 thin dispatcher)")
    ap.add_argument("--smoke-test", action="store_true",
                    help="headless check: show model1_shallow axial PNG, capture window, exit")
    ap.add_argument("--smoke-default", action="store_true",
                    help="headless check: show model1_shallow DEFAULT composite view "
                         "(3 cross-sections), capture window, exit")
    args = ap.parse_args(argv)

    win = SampleLibraryWindow()
    win.show_all()
    win.present()
    if args.smoke_test:
        win.run_smoke()
    elif args.smoke_default:
        win.run_smoke_default()
    Gtk.main()
    return win.smoke_exit if (args.smoke_test or args.smoke_default) else 0


if __name__ == "__main__":
    sys.exit(main())
