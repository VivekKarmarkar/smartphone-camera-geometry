# Colormap Evidence — Empirical LUT Determination for gt Slice Panels (Wave B.3 Phase 2)

Source figures: validated crops of Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024
(`extracted_figures/tactile_elastography_fig4.png`, `..._fig7.png`, `..._fig8.png`).
Tool: `meta/build-rung-3-vl-wave-b-rkek7z/tools/extract_colormap_lut.py` (venv python).
Raw metrics: `meta/build-rung-3-vl-wave-b-rkek7z/colormap_work/extraction_metrics.json`.

## Question

Which scalar-to-RGB ramp do the prescribed-modulus (gt) slice panels use, per family
(fig4 family vs fig7/fig8 family)? Determined **empirically from printed pixels** — no
named-colormap guess anywhere; the sampled ramp itself is the deliverable, consumed as
LUT file(s).

## Where the ramp was sampled

All sampling is from the printed **colorbars** (the only regions that expose the full
ramp); gt slice panels are then used as independent validation.

**fig4 family.** Each of the three printed colorbar regions in fig4 (groups a–c, d, e–g;
manifest ids `colorbar_abc`, `colorbar_d`, `colorbar_efg`) contains **two adjacent
sub-bars**:

- the **left** sub-bar is the opacity-modulated legend for the translucent 3-D scatter
  views (ramp color compositied over white page — white→red for the stiff-inclusion
  groups, blue→white for the compliant-inclusion group d);
- the **right** sub-bar is the **opaque slice-panel ramp**: saturated blue (low) →
  light gray (mid) → dark red (high).

Only the right sub-bar is the gt-slice ramp; it is selected automatically as the
right-most connected run of strongly saturated columns inside a hand-set search window
(the windows exclude neighboring slice panels). Manifest colorbar boxes were strip-level;
the detected bar interiors (file pixel coords, after a 1-px column inset and 2-px row
trim) are:

| bar | file | interior cols | interior rows | ramp samples |
|---|---|---|---|---|
| fig4_abc | fig4 crop | x 637–639 | y 371–445 | 75 |
| fig4_d | fig4 crop | x 852–854 | y 374–448 | 75 |
| fig4_efg | fig4 crop | x 1465–1467 | y 370–445 | 76 |
| fig78 | fig7 crop | x 813–820 | y 98–218 | 121 |

**fig7/fig8 family.** The fig7 crop carries a single printed colorbar (manifest id
`colorbar`, strip-level box; detected interior above). The fig8 crop has **no colorbar of
its own** — per the manifest notes, the fig7 and fig8 crops tile the same printed
design-factor grid, so the fig7 bar governs the gt panels in both crops.

## How the samples were filtered (JPEG ringing at print resolution)

1. **Per-row median across interior columns** — suppresses horizontal ringing/blocking
   adjacent to the bar outline.
2. **Size-5 one-dimensional median filter along the ramp axis** (per channel) —
   suppresses vertical ringing.
3. **2-row trim at each bar end** — removes outline and anti-aliasing rows; a row
   classifier additionally rejects text-like rows (near-gray AND dark) so tick labels
   ("0.001", "MPa") can never contaminate the run (this failure mode was observed and
   fixed: untrimmed runs picked up label glyphs and produced gray endpoints).
4. **Orientation + resampling** — flipped so index 0 = bar bottom = low scalar value;
   linearly resampled to 256 entries.

## Family comparison verdict: ONE ramp — the families demonstrably match

Per-entry RGB distances (8-bit units) between 256-entry LUTs:

| comparison | mean ΔRGB | max ΔRGB |
|---|---|---|
| fig4_abc vs fig4_d | 7.90 | 46.4 |
| fig4_abc vs fig4_efg | 4.85 | 13.6 |
| fig4_d vs fig4_efg | 5.19 | 50.0 |
| **fig4 (mean of 3) vs fig78** | **4.74** | **24.5** |

The cross-family deviation (mean 4.7) is **at or below the intra-family print-noise
level** (means 4.9–7.9). All worst-case deviations localize at the extreme endpoint
indices (0–3 and 251–255), where the ramp is steepest and a ±1-row border-trim
alignment difference dominates — not a ramp-shape difference. Interior agreement is at
JPEG-noise level throughout.

Consensus LUT (per-entry median of all four sampled bars) vs each member:
fig4_abc mean 4.50 / max 12.3; fig4_d mean 4.42 / max 46.0 (idx 0–3 only);
fig4_efg mean 1.85 / max 5.2; fig78 mean 3.63 / max 19.3 (idx 251–255 only).

**Ramp character (8-bit endpoints of the shared determination):** saturated blue
≈ (56–73, 74–92, 192–193) at the low end → light gray ≈ (220, 220, 220) at the
midpoint → dark red ≈ (183–192, 12–31, 37–39) at the high end. A smooth diverging
ramp with a light-gray (not white) midpoint. Consumed as sampled — no named map is
asserted or used downstream.

## Independent validation against gt slice panels

Distance from each gt-panel pixel to the nearest LUT color (8-bit units):

| panel | LUT | median d | p95 d |
|---|---|---|---|
| fig4 a_gt_z_slice | lut_fig4 | 11.5 | 12.2 |
| fig4 d_gt_z_slice | lut_fig4 | 3.9 | 19.0 |
| fig8 gt_m1_z0.4cm | lut_fig78 | 1.7 | 60.7 |
| fig7 gt_m2_z0.6cm | lut_fig78 | 1.7 | 39.7 |

Panel pixels sit on the sampled ramp; elevated p95 values come from panel-border and
inclusion-edge anti-aliasing pixels (mixtures of two ramp colors, off the ramp polyline
by construction), plus a small uniform chroma offset on the fig4(a) matrix blue
consistent with per-panel JPEG chroma drift.

## Deliverables

- `lut_fig4.npy` — fig4-family LUT (mean of the three fig4 bars)
- `lut_fig78.npy` — fig7/fig8-family LUT (fig7 bar, highest sample count)
- `lut_gt_slices_shared.npy` — **canonical shared LUT** (per-entry median of all four
  bars; emitted because the families demonstrably match — downstream renderers should
  consume this one)
- `evidence_fig4.png`, `evidence_fig78.png` — sampled strips vs reconstructed ramp,
  side by side, per family

**LUT format (all three files):** `np.load` → array of shape (256, 3), float64 RGB in
[0, 1]; index 0 = bottom of the printed bar = low modulus, index 255 = top = high
modulus. The LUT lives in normalized bar-position space; mapping physical modulus to
bar position (including the per-figure value ranges printed on the bars, 0.001–4 /
0.001–0.15 / 0.001–2 / 0.001–1 MPa, and any nonlinearity of that axis) is a separate
normalization decision outside this determination.
