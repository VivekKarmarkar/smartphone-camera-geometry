# PROBE NOTES — Wave B.1

## P3 — GTK ENTRY MIC-ICON GRANULARITY (2026-06-10)

**Probe:** `probes/p3_entry_icon_granularity.py` (standalone, system python3, GTK 3.24.33, theme Pop-dark).
**Display gate:** real X server on `DISPLAY=:1` confirmed (`xdpyinfo` → "name of display: :1"); no Xvfb fallback was needed. Events were synthesized through the live X server with `xdotool` (`mousemove`/`mousedown`/`mouseup`) — real server-side events, not fabricated Gdk structs. Raw log: `probes/p3_results.json`.

### Candidates tested (both, head-to-head, same gestures)

| gesture | entry-icon (`icon-press`/`icon-release`) | overlay-button (`pressed`/`released`) |
|---|---|---|
| hold ~500 ms | press=1, release=1, dt=505 ms | press=1, release=1, dt=503 ms |
| **slide-off release** (press on mic, drag 120 px away, release) | press=1, release=1, dt=507 ms | press=1, release=1, dt=507 ms |
| quick tap ~60 ms | press=1, release=1, dt=63–64 ms | press=1, release=1, dt=63–64 ms |

dt is measured from X server timestamps (`event.time`), so it reflects true event granularity, not main-loop processing latency.

### VERDICT: **entry-icon WINS**

This GTK3 build+theme delivers BOTH `icon-press` AND `icon-release` on a `Gtk.Entry` secondary icon with full press-hold-release granularity:

- Exactly one press and one release per gesture — no dropped, doubled, or coalesced events.
- **Slide-off is safe:** the icon's GdkWindow holds the X implicit grab, so `icon-release` still fires when the user drifts off the mic while holding. No stuck-recording failure mode.
- 60 ms taps resolve cleanly — granularity is bounded by X timestamps, ample for push-to-talk.
- The mic **emoji renders fine as the icon** via a PangoCairo → pixbuf surface (`icon_kind: emoji-pixbuf`); no icon-name fallback needed.

The overlay-button fallback was prototyped anyway (same probe, phase B) using the **verbatim shipped signal pair** (`pressed`/`released`, exactly as `gui_sample_library.py` lines 236–237 wire `talk_btn`). It is equally reliable — a validated, zero-risk fallback if a future theme/GTK bump regresses entry-icon delivery.

**Escalation check:** behavior contradicted NEITHER expected path (primary worked; fallback worked) → `/niche-library-research` NOT invoked, per the conditional.

### Minimal working snippet (winner: entry-icon)

```python
# mic emoji as secondary icon on a Gtk.Entry, push-to-talk semantics
import cairo
from gi.repository import Gtk, Gdk, Pango, PangoCairo

def mic_emoji_pixbuf(size=18):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    layout = PangoCairo.create_layout(cr)
    layout.set_text("\U0001F3A4", -1)                       # mic emoji
    layout.set_font_description(Pango.FontDescription("Sans %d" % int(size * 0.66)))
    w, h = layout.get_pixel_size()
    cr.move_to((size - w) / 2.0, (size - h) / 2.0)
    PangoCairo.show_layout(cr, layout)
    surf.flush()
    return Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)

entry = Gtk.Entry()
entry.set_icon_from_pixbuf(Gtk.EntryIconPosition.SECONDARY, mic_emoji_pixbuf())
entry.set_icon_tooltip_text(Gtk.EntryIconPosition.SECONDARY, "Hold to talk")

def on_icon(entry, pos, event, start):
    if pos == Gtk.EntryIconPosition.SECONDARY:
        if start:
            ...  # press  = start arecord   (same role as on_talk_pressed)
        else:
            ...  # release = stop + transcribe (same role as on_talk_released)

entry.connect("icon-press",   on_icon, True)
entry.connect("icon-release", on_icon, False)
```

Fallback (validated, only if ever needed): `Gtk.Overlay` wrapping the entry, `Gtk.Button(label="\U0001F3A4")` with `halign=END, valign=CENTER, margin_end=4, relief=NONE, focus_on_click=False`, added via `add_overlay()`, wired with the identical `pressed`/`released` pair the shipped `talk_btn` already uses.

---

## P1 / P2 / P3b — GPU + PYVISTA PROBES (2026-06-10)

*All probes ran BEFORE any shipped file was touched; probe scripts are NEW files under
`meta/build-rung-3-vl-wave-b-1ny9q0v/probes/`, run with `.venv/bin/python`, STRICTLY
SEQUENTIALLY (one Genesis build / one render at a time on the single GPU).*
*GPU: RTX 2000 Ada (8188 MiB), idle (14 MiB) before and after.*
*Regression gate: `samples/verify_all.py && samples/verify_wave_b.py` → EXIT:0 both
BEFORE and AFTER all probe work; both shipped verifiers sha256-OK against
`SHIPPED_VERIFIER_SHAS.txt` (byte-identical).*

### Artifacts (all NEW; no shipped file modified)

| File | Role |
|---|---|
| `probes/probe_p1_sphere_settle.py` | P1 standalone Genesis sphere-on-plane probe |
| `probes/probe_sphere_v2.094e-09.stl` | P1 baked-frame icosphere STL (tangent at z=0) |
| `probes/probe_p2_cost_curve.py` | P2 one-build-per-process cost-curve point (`--target-tets N`) |
| `probes/probe_p3b_scalarbar.py` | P3b off-screen scalar-bar placement probe (imports `knife` read-only) |
| `probes/p3b_<entry>_<preset>_<candidate>.png` | P3b evidence renders (4 entries x 3 presets x 4 candidates + no-bar baselines) |

### P1 — SPHERE-ON-PLANE SETTLE: VERDICT PASS — pinned tangent patch IS the right reading

Recipe mirrored `samples/builder.py`'s Mesh-outer path exactly: trimesh icosphere
R=0.01 m (subdivisions=4, matching `hemisphere_outer`'s default), spec frame BAKED
into the STL vertices — center (0,0,R), tangent point at z=0 — watertight gate,
`gs.morphs.Mesh(pos=(0,0,0), nobisect=False)`, maxvolume from the F-C1 rule
(V_outer=(4/3)πR³=4.189e-6 m³ → maxvolume=2.094e-9 m³), implicit solver + vertex
constraints, Plane entity added exactly as builder.py does. **Genuine FEM–plane
contact was NOT introduced** (never used in Waves A/B).

| Quantity | Value |
|---|---|
| n_elements / n_vertices | **20,194 / 4,634** |
| FRAME WITNESS (D.4) | PASS (AABB(init_positions) == factory bounds, atol 1e-6) |
| Contract-G picker, sphere τ prior | start τ = **TAU_CAP = 5e-4 m** |
| N_pinned | **62** (≥ 8 with 7.75x margin) — **NO widening needed**; τ_used = 5e-4 m |
| 60-step implicit settle | **NaN-free** (1.8 s wall, cached kernels) |
| bbox-center xy displacement (roll/drift witness) | **1.450e-7 m** (tol 1e-4 m — 690x under) |
| bbox-center z sag | -9.84e-6 m (gravity compliance, expected) |
| max vertex displacement | 1.97e-5 m (~0.2% of R) |

Geometry cross-check: at τ=5e-4 the tangent-cap half-angle is arccos(1−τ/R)≈0.316 rad
→ cap fraction (1−cosθ)/2 = 2.5% of the surface; with ~2.5k surface vertices that
predicts ~60 pinned — measured 62. The sphere τ prior 5e-4 is geometrically
principled, not a lucky constant. The characteristic tet edge at this maxvolume is
(f·V_max)^(1/3) ≈ 0.97 mm > τ, so Contract-G's "never pins a second mesh layer"
property is preserved (the patch is a true tangent PATCH, ~3.2 mm chord radius —
not the bottom hemisphere).

**Decision input for the contract:** sphere outers settle on the plane with a pinned
bottom tangent patch (Contract-G picker + sphere τ prior 5e-4, widen-by-doubling only
if N_pinned<8 — none needed at R=1 cm / subdiv 4 / F-C1 maxvolume). No roll, no
drift, no NaN. Do NOT introduce FEM-plane contact.

### P2 — HIGH-TET-COUNT COST CURVE: VERDICT — gentle/linear; CHOSEN CAP = 3.5e5 tets

Existing Wave A box+sphere geometry (model1_shallow: 1 cm cube, r=2 mm sphere,
E 1e5/1e6 Pa, ν 0.45), Box morph + Route-1 internals write + Wave A bottom pin +
10-step implicit settle with NaN guard — a representative full build per point.
maxvolume driven from target N via the Wave A fill model: maxvolume = V_outer/(0.441·N).
One build per PROCESS, strictly sequential; kernels pre-cached (P1 ran first; the
~22 s first-compile allowance respected, nothing killed early). Peak GPU memory =
nvidia-smi `memory.used` polled at 0.25 s in-process (idle baseline 14 MiB).

| target | maxvolume (m³) | n_elements | n_vertices | t_build (s) | t_total (s) | peak GPU (MiB) | 10-step settle |
|---|---|---|---|---|---|---|---|
| 30k | 7.559e-11 | 27,252 | 5,452 | 4.8 | 9.9 | **306** | NaN-free |
| 60k | 3.779e-11 | 54,754 | 10,507 | 4.9 | 10.5 | **346** | NaN-free |
| 1e5 | 2.268e-11 | 88,278 | 16,498 | 8.1 | 14.6 | **356** | NaN-free |
| 2e5 | 1.134e-11 | 174,316 | 31,530 | 8.0 | 16.0 | **446** | NaN-free |
| 3.2e5 (Mickey worst-case check) | 7.086e-12 | 276,632 | 49,282 | 8.1 | 17.8 | **510** | NaN-free |

(Reference baseline: shipped model1_shallow = 4,698 tets at maxvolume 5e-10.)

- **No OOM, no nonlinearity, no NaN anywhere.** Memory is ~linear: ≈290 MiB fixed
  (taichi/runtime) + ~0.8 MiB per 1k tets. Build time grows mildly (4.8→8.1 s,
  tetgen-dominated); settle at 277k tets costs 0.51 s/10 steps → a full 60-step
  settle ≈ 3 s.
- The fifth point sits at the punch list's worst-case Mickey arithmetic (1.5 mm ears
  in an R~1 cm body need ~3.2e5 tets for 3-elements-across): **measured 276,632 tets,
  510 MiB (6.2% of 8 GiB), 17.8 s total, NaN-free** — the worst case is comfortably
  feasible, with margin.

**CHOSEN TET-COUNT CAP: `TET_CAP = 3.5e5` tets per entry on this 8 GB GPU.**
Supporting numbers: at the measured slope the cap lands at ≈570 MiB peak GPU (<7% of
8,188 MiB — leaves VRAM for desktop/X and the renderer) and ≈20 s per build — and it
ADMITS the 3.2e5 worst-case Mickey with ~9% headroom. Raw VRAM alone would permit
~10x more, so the cap is deliberately conservative: wall time, npz/PNG artifact sizes
and knife interactivity are the real budgets, not memory.

### P3b — PYVISTA 0.48.4 SCALAR-BAR PLACEMENT: VERDICT — kwargs accepted; winner found

Off-screen renders of EXISTING knife npz caches (load path read from
`samples/knife.py` — imported read-only, never edited: `samples/cache/<entry>_mesh.npz`,
`build_grid` incl. its A-I1/I2/I3 asserts, `inclusion_center`, iso camera, wireframe
context, title text, 1024x768 — EXACTLY the shipped preset framing). Objective
clearance check: render without bar (mesh footprint = non-background px) vs with bar
(bar px = diff px); clear ⇔ zero overlap px. Tested on 4 entries x 3 presets
(axial/sagittal/coronal) = 12 framings per candidate: `model1_shallow` (the offender),
`fig4e_cylinder_hole_inclusion` (widest body), `fig4g_hemisphere_blobs`,
`hemisphere_mickey_mouse_inclusion`.

| candidate (`scalar_bar_args` additions) | result |
|---|---|
| shipped default (title only, horizontal bottom) | **OVERLAPS mesh** on model1_shallow: 3,327 px axial, 486 px sagittal/coronal — confirms the punch-list complaint |
| `{"vertical": False, "position_x": 0.02, "position_y": 0.02, "width": 0.35, "height": 0.08}` | overlaps on model1_shallow (7–18 px) — rejected |
| **`{"vertical": True, "position_x": 0.88, "position_y": 0.25, "width": 0.06, "height": 0.50}`** | **CLEAR on 12/12 framings**; rendered bbox [902,181]–[1004,575] fully inside the window — **WINNER** |
| `{"vertical": True, "position_x": 0.92, "position_y": 0.30, "width": 0.05, "height": 0.45}` | clear on 12/12 but label bbox reaches the window edge (x=1023) — clipping risk, runner-up only |

**WORKING KWARG SET (for knife.py's two `scalar_bar_args` sites, later stage):**

```python
scalar_bar_args={"title": "E (kPa)",   # kPa is DISPLAY-ONLY (render-time); npz emap + cell_data['E'] stay Pa
                 "vertical": True,
                 "position_x": 0.88,
                 "position_y": 0.25,
                 "width": 0.06,
                 "height": 0.50}
```

pyvista 0.48.4 accepted `position_x`/`position_y`/`width`/`height`/`vertical` exactly
as documented — no kwarg rejection, no API surprise. Visual check of
`probes/p3b_model1_shallow_axial_vertical_right_edge.png`: bar at right edge, fully
clear of the mesh, labels legible.

### Escalation check (P1/P2/P3b)

**Not invoked.** All three probes MATCHED expectations: Genesis neither OOMed nor
behaved nonlinearly on the cost curve (it was far cheaper than feared), the sphere
tangent-patch BC worked at the τ prior with no widening, and pyvista 0.48.4 accepted
every documented placement kwarg. Per the conditional, `/niche-library-research` was
NOT used.
