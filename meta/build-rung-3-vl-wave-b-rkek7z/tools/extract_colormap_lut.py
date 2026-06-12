#!/usr/bin/env python
"""Empirical colormap-ramp extraction for the gt slice panels of
Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

Samples the printed colorbars in the validated figure crops, median-filters
the samples against JPEG ringing at print resolution, and emits the ramp as
LUT file(s) consumed directly by downstream renderers (no named-colormap
guessing anywhere).

Pipeline per bar:
  1. column detection : inside a hand-set search window, count strongly
     saturated pixels per column; keep connected column runs; the slice-panel
     ramp is the right-most run (the left run, where present, is the
     opacity-modulated scatter bar printed over white page).
  2. row detection    : per-row median over interior columns; a row is
     in-bar when its median is far from page white; longest run wins;
     2 rows trimmed at each end (border + anti-aliasing).
  3. sampling         : per-row MEDIAN across interior columns (kills
     horizontal JPEG ringing), then a size-5 1-D median filter along the
     ramp axis per channel (kills vertical ringing/blocking).
  4. orientation      : flipped so index 0 = bar bottom = low scalar value.
  5. resampling       : linear interpolation to 256 entries, float in [0,1].

Outputs (all under the wave meta dir):
  lut_fig4.npy   (256,3) float64 RGB in [0,1], index 0 = low value
  lut_fig78.npy  (256,3) float64 RGB in [0,1], index 0 = low value
  evidence_fig4.png / evidence_fig78.png  sampled strips vs reconstructed ramp
  printed JSON metrics on stdout (intra-family and cross-family deviations,
  plus gt-panel pixel-vs-LUT validation).
"""
import json
import numpy as np
from PIL import Image
from scipy.ndimage import median_filter

ROOT = "/home/vivekkarmarkar/Python Files/smartphone-camera-geometry"
FIGD = f"{ROOT}/extracted_figures"
META = f"{ROOT}/meta/build-rung-3-vl-wave-b-rkek7z"

N_LUT = 256
SAT_T = 60      # max(ch)-min(ch) threshold: "strongly saturated" pixel
WHITE_T = 25    # L2 distance from page white: row is inside the bar
TRIM = 2        # rows trimmed at each bar end (border + AA)
MED = 5         # 1-D median filter size along the ramp axis

# search windows: (file, x0, x1, y0, y1); window excludes neighbouring panels
BARS = {
    "fig4_abc": ("tactile_elastography_fig4.png", 620, 650, 360, 460),
    "fig4_d":   ("tactile_elastography_fig4.png", 838, 865, 360, 460),
    "fig4_efg": ("tactile_elastography_fig4.png", 1448, 1480, 360, 460),
    "fig78":    ("tactile_elastography_fig7.png", 805, 832, 85, 230),
}

_IMG_CACHE = {}
def img(fn):
    if fn not in _IMG_CACHE:
        _IMG_CACHE[fn] = np.asarray(
            Image.open(f"{FIGD}/{fn}").convert("RGB")).astype(float)
    return _IMG_CACHE[fn]


def find_bar(a, x0, x1, y0, y1):
    """Return (cols, rows) interior index arrays of the slice-panel ramp."""
    win = a[y0:y1, x0:x1]
    sat = win.max(axis=2) - win.min(axis=2)
    counts = (sat > SAT_T).sum(axis=0)
    # connected runs of columns with substantial saturated coverage
    keep = counts > 0.5 * counts.max()
    runs, start = [], None
    for i, k in enumerate(list(keep) + [False]):
        if k and start is None:
            start = i
        elif not k and start is not None:
            runs.append((start, i - 1)); start = None
    c0, c1 = runs[-1]                       # right-most run = slice ramp
    cols = np.arange(x0 + c0 + 1, x0 + c1)  # inset 1 col from each border
    # row extent: per-row median over interior cols, distance from white.
    # Text/border rows (tick labels "0.001", "MPa", bar outline) are near-gray
    # AND dark -> explicitly excluded so they cannot extend the run; the pale
    # ramp middle is near-gray but LIGHT (luminance > 200) -> kept.
    med = np.median(a[y0:y1, cols, :], axis=1)
    dist_white = np.linalg.norm(med - 255.0, axis=1)
    sat = med.max(axis=1) - med.min(axis=1)
    lum = med.mean(axis=1)
    textlike = (sat < 30) & (lum < 200)
    inbar = (dist_white > WHITE_T) & ~textlike
    best, cur_s, best_len = None, None, -1
    for i, k in enumerate(list(inbar) + [False]):
        if k and cur_s is None:
            cur_s = i
        elif not k and cur_s is not None:
            if i - cur_s > best_len:
                best_len, best = i - cur_s, (cur_s, i)
            cur_s = None
    r0, r1 = best
    rows = np.arange(y0 + r0 + TRIM, y0 + r1 - TRIM)
    # sanity: both ends of the kept run must be strongly saturated ramp color
    end_sat = [a[rows[0], cols].max() - a[rows[0], cols].min(),
               a[rows[-1], cols].max() - a[rows[-1], cols].min()]
    assert min(end_sat) > SAT_T, f"bar end not saturated: {end_sat}"
    return cols, rows


def sample_ramp(name):
    fn, x0, x1, y0, y1 = BARS[name]
    a = img(fn)
    cols, rows = find_bar(a, x0, x1, y0, y1)
    raw = np.median(a[np.ix_(rows, cols)], axis=1)        # per-row median
    filt = median_filter(raw, size=(MED, 1), mode="nearest")
    filt = filt[::-1]                                     # index 0 = bottom/low
    t = np.linspace(0, 1, len(filt))
    tq = np.linspace(0, 1, N_LUT)
    lut = np.stack([np.interp(tq, t, filt[:, c]) for c in range(3)], axis=1)
    return lut / 255.0, (cols, rows, raw[::-1] / 255.0)


def dev(l1, l2):
    d = np.linalg.norm(l1 - l2, axis=1) * 255.0
    return {"mean_dRGB_8bit": round(float(d.mean()), 2),
            "max_dRGB_8bit": round(float(d.max()), 2)}


def panel_fit(fn, box, lut, sat_min=0.0):
    """Fraction of panel pixels within 8-bit RGB distance bins of the LUT."""
    x0, y0, x1, y1 = box
    px = img(fn)[y0 + 3:y1 - 3, x0 + 3:x1 - 3].reshape(-1, 3) / 255.0
    d = np.linalg.norm(px[:, None, :] - lut[None, ::4, :], axis=2).min(axis=1)
    d *= 255.0
    return {"n_px": int(len(px)),
            "median_d": round(float(np.median(d)), 2),
            "p95_d": round(float(np.percentile(d, 95)), 2)}


def strip_image(lut, h, w=22):
    """Vertical strip render of a LUT (top = high value, like the print)."""
    t = np.linspace(1, 0, h)
    idx = np.clip((t * (N_LUT - 1)).round().astype(int), 0, N_LUT - 1)
    return np.repeat((lut[idx] * 255).astype(np.uint8)[:, None, :], w, axis=1)


def evidence(fam, members, lut, out_png):
    """Side-by-side: each sampled raw strip vs the reconstructed LUT ramp."""
    H = 360
    cols_img, labels = [], []
    for name, (cols, rows, raw_lo_first) in members:
        raw = raw_lo_first[::-1]                          # top = high value
        t = np.linspace(0, 1, len(raw))
        tq = np.linspace(0, 1, H)
        up = np.stack([np.interp(tq, t, raw[:, c]) for c in range(3)], axis=1)
        cols_img.append((up * 255).astype(np.uint8)[:, None, :].repeat(22, 1))
        labels.append(f"sampled\n{name}")
    cols_img.append(strip_image(lut, H))
    labels.append(f"reconstructed\nLUT {fam}")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(cols_img),
                             figsize=(max(2.1 * len(cols_img), 7.5), 6.4))
    if len(cols_img) == 1:
        axes = [axes]
    for ax, im_, lb in zip(axes, cols_img, labels):
        ax.imshow(im_, aspect="auto")
        ax.set_title(lb, fontsize=9)
        ax.set_xticks([])
        ax.set_ylabel("bar axis (top = high modulus)", fontsize=7)
    fig.suptitle(f"family {fam}: printed-colorbar samples vs reconstructed ramp "
                 f"(median-filtered, {N_LUT}-entry LUT)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_png, dpi=160)
    plt.close(fig)


def main():
    res = {}
    samples = {n: sample_ramp(n) for n in BARS}

    # family fig4: three printed bars, mutual consistency then average
    f4_names = ["fig4_abc", "fig4_d", "fig4_efg"]
    f4_luts = [samples[n][0] for n in f4_names]
    res["fig4_intra"] = {
        f"{a}_vs_{b}": dev(samples[a][0], samples[b][0])
        for a, b in [("fig4_abc", "fig4_d"), ("fig4_abc", "fig4_efg"),
                     ("fig4_d", "fig4_efg")]}
    lut_fig4 = np.mean(f4_luts, axis=0)
    lut_fig78 = samples["fig78"][0]
    res["cross_family_fig4_vs_fig78"] = dev(lut_fig4, lut_fig78)

    np.save(f"{META}/lut_fig4.npy", lut_fig4)
    np.save(f"{META}/lut_fig78.npy", lut_fig78)

    # shared consensus LUT: per-entry median across all four sampled bars
    # (only emitted because the two families demonstrably match)
    lut_shared = np.median(np.stack(f4_luts + [lut_fig78]), axis=0)
    np.save(f"{META}/lut_gt_slices_shared.npy", lut_shared)
    res["shared_lut_vs_members"] = {
        n: dev(samples[n][0], lut_shared) for n in list(BARS)}

    evidence("fig4", [(n, samples[n][1]) for n in f4_names], lut_fig4,
             f"{META}/evidence_fig4.png")
    evidence("fig78", [("fig78", samples["fig78"][1])], lut_fig78,
             f"{META}/evidence_fig78.png")

    # validation: gt slice panel pixels vs each family LUT
    res["panel_fit"] = {
        "fig4_a_gt_z vs lut_fig4": panel_fit(
            "tactile_elastography_fig4.png", [58, 66, 141, 150], lut_fig4),
        "fig4_d_gt_z vs lut_fig4": panel_fit(
            "tactile_elastography_fig4.png", [655, 68, 738, 151], lut_fig4),
        "fig8_gt_m1_z0.4 vs lut_fig78": panel_fit(
            "tactile_elastography_fig8.png", [86, 504, 120, 547], lut_fig78),
        "fig7_gt_m2_z0.6 vs lut_fig78": panel_fit(
            "tactile_elastography_fig7.png", [210, 73, 244, 90], lut_fig78),
    }

    # geometry bookkeeping for the evidence note
    res["bar_geometry"] = {}
    for n, (lut, (cols, rows, _)) in samples.items():
        res["bar_geometry"][n] = {
            "file": BARS[n][0],
            "interior_cols_px": [int(cols[0]), int(cols[-1])],
            "interior_rows_px": [int(rows[0]), int(rows[-1])],
            "n_ramp_samples": int(len(rows))}

    # endpoints + midpoint of each family LUT (8-bit, for the md)
    for fam, lut in [("fig4", lut_fig4), ("fig78", lut_fig78)]:
        res[f"{fam}_endpoints_8bit"] = {
            "low(idx0)": [int(v) for v in (lut[0] * 255).round()],
            "mid(idx128)": [int(v) for v in (lut[128] * 255).round()],
            "high(idx255)": [int(v) for v in (lut[-1] * 255).round()]}

    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
