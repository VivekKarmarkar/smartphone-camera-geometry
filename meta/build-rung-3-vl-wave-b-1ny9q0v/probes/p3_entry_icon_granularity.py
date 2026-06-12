#!/usr/bin/env python3
"""P3 — GTK ENTRY MIC-ICON GRANULARITY probe (Wave B.1).

Question: does THIS GTK3 build+theme (3.24.33, system python3, real X on :1)
deliver BOTH 'icon-press' AND 'icon-release' on a Gtk.Entry secondary icon
with usable granularity for press-hold-release (push-to-talk) semantics?

Candidates:
  A) entry-icon      — Gtk.Entry secondary icon (mic emoji pixbuf),
                       'icon-press' / 'icon-release'
  B) overlay-button  — Gtk.Overlay placing a small mic Gtk.Button inside the
                       entry's right edge, 'pressed' / 'released'
                       (verbatim signal path of the shipped GUI's talk_btn).

Per candidate, three gestures are driven via xdotool (REAL X events through
the live server — no Gdk event fabrication):
  1. hold   : press on mic, hold ~500 ms, release on mic
  2. slide  : press on mic, drag pointer ~120 px off the mic (still inside
              our window), release there  -> does release still fire?
  3. tap    : press+release ~60 ms apart  -> short-gesture granularity

Standalone micro-probe. Touches nothing in samples/. Writes results JSON next
to itself and prints a verdict. Self-terminates (30 s failsafe).
"""

import json
import os
import subprocess
import sys
import threading
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo  # noqa: E402

try:
    import cairo
except ImportError:  # pragma: no cover
    cairo = None

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_PATH = os.path.join(HERE, "p3_results.json")

RESULTS = {
    "display": os.environ.get("DISPLAY", ""),
    "gtk": "%d.%d.%d" % (Gtk.get_major_version(), Gtk.get_minor_version(),
                         Gtk.get_micro_version()),
    "theme": Gtk.Settings.get_default().get_property("gtk-theme-name"),
    "entry_icon": {"events": [], "icon_kind": None},
    "overlay_button": {"events": []},
    "notes": [],
}


def log_event(bucket, gesture, signal, xtime):
    RESULTS[bucket]["events"].append({
        "gesture": gesture,
        "signal": signal,
        "x_time_ms": xtime,            # X server timestamp (ms) — true granularity
        "mono": round(time.monotonic(), 4),
    })
    print(f"  [{bucket}] {gesture}: {signal} x_time={xtime}", flush=True)


def mic_emoji_pixbuf(size=18):
    """Render the mic emoji to a pixbuf for set_icon_from_pixbuf."""
    if cairo is None:
        return None
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    layout = PangoCairo.create_layout(cr)
    layout.set_text("\U0001F3A4", -1)  # 🎤
    layout.set_font_description(Pango.FontDescription("Sans %d" % int(size * 0.66)))
    w, h = layout.get_pixel_size()
    cr.move_to((size - w) / 2.0, (size - h) / 2.0)
    PangoCairo.show_layout(cr, layout)
    surf.flush()
    pb = Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)
    if pb is None:
        return None
    # sanity: reject an all-transparent render
    if not any(pb.get_pixels()[3::4]):
        return None
    return pb


def xdo(*args):
    subprocess.run(["xdotool", *args], check=True,
                   env={**os.environ, "DISPLAY": RESULTS["display"] or ":1"})


def _translate(widget, toplevel, x, y):
    """translate_coordinates with PyGObject return-shape tolerance."""
    res = widget.translate_coordinates(toplevel, x, y)
    if res is None:
        return x, y
    if len(res) == 3:          # (ok, dest_x, dest_y)
        return res[1], res[2]
    return res[0], res[1]      # (dest_x, dest_y)


def widget_root_center(widget, toplevel, rect=None):
    """Root coords of the center of `rect` (allocation-relative) or of widget."""
    if rect is None:
        alloc = widget.get_allocation()
        cx, cy = alloc.width // 2, alloc.height // 2
    else:
        cx, cy = rect.x + rect.width // 2, rect.y + rect.height // 2
        # get_icon_area returns entry-allocation-relative coords
    tx, ty = _translate(widget, toplevel, cx, cy)
    _, ox, oy = toplevel.get_window().get_origin()
    return ox + tx, oy + ty


GESTURES_DONE = threading.Event()


def drive(targets, bucket, off_dx=-120):
    """xdotool gesture script: hold, slide-off, tap — on target root coords."""
    x, y = targets
    time.sleep(0.8)                       # settle after map
    # gesture 1: hold
    CURRENT["gesture"] = "hold"
    xdo("mousemove", str(x), str(y)); time.sleep(0.15)
    xdo("mousedown", "1"); time.sleep(0.5)
    xdo("mouseup", "1"); time.sleep(0.4)
    # gesture 2: slide-off release
    CURRENT["gesture"] = "slide"
    xdo("mousemove", str(x), str(y)); time.sleep(0.15)
    xdo("mousedown", "1"); time.sleep(0.25)
    xdo("mousemove", str(x + off_dx), str(y)); time.sleep(0.25)
    xdo("mouseup", "1"); time.sleep(0.4)
    # gesture 3: quick tap
    CURRENT["gesture"] = "tap"
    xdo("mousemove", str(x), str(y)); time.sleep(0.15)
    xdo("mousedown", "1"); time.sleep(0.06)
    xdo("mouseup", "1"); time.sleep(0.4)
    CURRENT["gesture"] = "idle"
    GLib.idle_add(NEXT_PHASE.pop(0))


CURRENT = {"gesture": "init"}
NEXT_PHASE = []


# ---------------------------------------------------------------- phase A
def phase_entry_icon():
    print("PHASE A: Gtk.Entry secondary icon (icon-press / icon-release)",
          flush=True)
    win = Gtk.Window(title="P3 entry-icon probe")
    win.set_keep_above(True)
    entry = Gtk.Entry()
    entry.set_size_request(360, -1)
    pb = mic_emoji_pixbuf()
    if pb is not None:
        entry.set_icon_from_pixbuf(Gtk.EntryIconPosition.SECONDARY, pb)
        RESULTS["entry_icon"]["icon_kind"] = "emoji-pixbuf"
    else:
        entry.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY,
                                      "audio-input-microphone")
        RESULTS["entry_icon"]["icon_kind"] = "icon-name-fallback"
    entry.set_icon_tooltip_text(Gtk.EntryIconPosition.SECONDARY, "Hold to talk")

    def on_icon(_e, pos, event, signal):
        if pos == Gtk.EntryIconPosition.SECONDARY:
            log_event("entry_icon", CURRENT["gesture"], signal, event.time)

    entry.connect("icon-press", on_icon, "icon-press")
    entry.connect("icon-release", on_icon, "icon-release")
    box = Gtk.Box(margin=12)
    box.pack_start(entry, True, True, 0)
    win.add(box)
    win.show_all()
    win.move(80, 80)

    def kick():
        rect = entry.get_icon_area(Gtk.EntryIconPosition.SECONDARY)
        target = widget_root_center(entry, win, rect)
        RESULTS["notes"].append(f"entry icon target root coords: {target}, "
                                f"icon_area={(rect.x, rect.y, rect.width, rect.height)}")
        NEXT_PHASE.append(lambda: (win.destroy(), phase_overlay_button())[-1] or False)
        threading.Thread(target=drive, args=(target, "entry_icon"),
                         daemon=True).start()
        return False

    GLib.timeout_add(400, kick)


# ---------------------------------------------------------------- phase B
def phase_overlay_button():
    print("PHASE B: Gtk.Overlay mic Gtk.Button (pressed / released — "
          "verbatim shipped signal path)", flush=True)
    win = Gtk.Window(title="P3 overlay-button probe")
    win.set_keep_above(True)
    entry = Gtk.Entry()
    entry.set_size_request(360, -1)
    overlay = Gtk.Overlay()
    overlay.add(entry)
    mic_btn = Gtk.Button(label="\U0001F3A4")
    mic_btn.set_relief(Gtk.ReliefStyle.NONE)
    mic_btn.set_halign(Gtk.Align.END)
    mic_btn.set_valign(Gtk.Align.CENTER)
    mic_btn.set_margin_end(4)
    mic_btn.set_focus_on_click(False)
    overlay.add_overlay(mic_btn)

    def on_btn(_b, signal):
        ev = Gtk.get_current_event()
        xtime = ev.get_time() if ev is not None else -1
        log_event("overlay_button", CURRENT["gesture"], signal, xtime)

    # identical signal pair to gui_sample_library.py talk_btn (lines 236-237)
    mic_btn.connect("pressed", on_btn, "pressed")
    mic_btn.connect("released", on_btn, "released")
    box = Gtk.Box(margin=12)
    box.pack_start(overlay, True, True, 0)
    win.add(box)
    win.show_all()
    win.move(80, 80)

    def kick():
        target = widget_root_center(mic_btn, win)
        RESULTS["notes"].append(f"overlay button target root coords: {target}")
        NEXT_PHASE.append(lambda: (win.destroy(), finish())[-1] or False)
        threading.Thread(target=drive, args=(target, "overlay_button"),
                         daemon=True).start()
        return False

    GLib.timeout_add(400, kick)


# ---------------------------------------------------------------- verdict
def granularity(events, press_name, release_name):
    """Per gesture: did press AND release arrive, and with what dt (ms)?"""
    out = {}
    for g in ("hold", "slide", "tap"):
        ev = [e for e in events if e["gesture"] == g]
        press = [e for e in ev if e["signal"] == press_name]
        release = [e for e in ev if e["signal"] == release_name]
        dt = (release[0]["x_time_ms"] - press[0]["x_time_ms"]) \
            if press and release else None
        out[g] = {"press": len(press), "release": len(release), "dt_ms": dt}
    return out


def finish():
    ei = granularity(RESULTS["entry_icon"]["events"], "icon-press", "icon-release")
    ob = granularity(RESULTS["overlay_button"]["events"], "pressed", "released")
    RESULTS["entry_icon"]["granularity"] = ei
    RESULTS["overlay_button"]["granularity"] = ob

    def viable(g):
        return all(g[x]["press"] == 1 and g[x]["release"] == 1
                   for x in ("hold", "slide", "tap"))

    ei_ok, ob_ok = viable(ei), viable(ob)
    RESULTS["entry_icon"]["viable_for_push_to_talk"] = ei_ok
    RESULTS["overlay_button"]["viable_for_push_to_talk"] = ob_ok
    if ei_ok:
        winner = "entry-icon"
    elif ob_ok:
        winner = "overlay-button"
    else:
        winner = "NEITHER — escalate"
    RESULTS["winner"] = winner
    with open(RESULTS_PATH, "w") as fh:
        json.dump(RESULTS, fh, indent=2)
    print(json.dumps({"winner": winner, "entry_icon": ei,
                      "overlay_button": ob}, indent=2), flush=True)
    Gtk.main_quit()
    return False


def main():
    # restore the user's pointer afterwards — this is a live display
    loc = subprocess.run(["xdotool", "getmouselocation", "--shell"],
                         capture_output=True, text=True).stdout
    saved = dict(line.split("=") for line in loc.strip().splitlines() if "=" in line)
    GLib.timeout_add_seconds(30, lambda: (print("FAILSAFE timeout"),
                                          Gtk.main_quit()) and False)
    phase_entry_icon()
    Gtk.main()
    if "X" in saved and "Y" in saved:
        subprocess.run(["xdotool", "mousemove", saved["X"], saved["Y"]])


if __name__ == "__main__":
    main()
