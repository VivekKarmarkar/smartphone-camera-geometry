"""slice_prep_v2 — registration-aware slice metric prep (Wave B.3, prep v2).

Transcription of the FROZEN addendum
meta/build-rung-3-vl-wave-b-rkek7z/METRIC_SPEC_B3.md, which EXTENDS the frozen
baseline meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md. Read those
first; this module intentionally contains no decisions of its own.

What v2 changes vs the B.2 prep, for flat in-plane cross-section (slice)
atoms ONLY: the content bbox of each image is treated as the image of the
known physical cross-section Omega = [0,W]x[0,H] cm (edge-correspondence
registration, spec C1), so both images are resampled straight onto a common
physically indexed grid — no pad bands, no half-pad translation, no box-snap
aspect noise in the loss. The SSIM core (win=31 uniform, gray, data_range=1,
T_bg=0.97, long side 128) is bit-for-bit the B.2 freeze, IMPORTED from
samples/perceptual_score.py (spec V8: single source of truth; that module
stays byte-identical).

Model-violation inputs (half-tile misregistration, empty content, tiny bbox)
raise SlicePrepError instead of producing a plausible number (spec V7).

Source paper: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

CLI:
  .venv/bin/python samples/slice_prep_v2.py score A.png B.png [--aspect 1.0]
  .venv/bin/python samples/slice_prep_v2.py plane "z-depth 0.4 cm"
  .venv/bin/python samples/slice_prep_v2.py self-test
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.color import rgb2gray
from skimage.metrics import structural_similarity

_SAMPLES_DIR = Path(__file__).resolve().parent
if str(_SAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(_SAMPLES_DIR))
import perceptual_score as _ps  # frozen B.2 core — imported, NEVER modified

# ---- inherited frozen core (spec V8: imported, never re-declared) -----------
T_BG = _ps.T_BG                          # F1
GRID = _ps.GRID                          # F2: long-side grid length
WIN_SIZE = _ps.WIN_SIZE                  # F3
GAUSSIAN_WEIGHTS = _ps.GAUSSIAN_WEIGHTS  # F5
DATA_RANGE = _ps.DATA_RANGE              # HARD-frozen

# ---- NEW prep-model constants (METRIC_SPEC_B3.md, Step 1) --------------------
# Guards, not SSIM free parameters: they gate inputs, they never tune scores.
RHO_MAX = 1.25        # C3: bound on max(rho, 1/rho); noise ~1.03, half-tile 2.0
MIN_CONTENT_PX = 8    # C10: minimum content-bbox side, native px

# ---- the v2 metric one-liner (printed verbatim in every v2 atom header) -----
METRIC_LINE_V2 = (
    "loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, data_range=1) "
    "after content-bbox registration to the common physical grid, "
    "long side 128 (slice prep v2)")

# ---- render-side color contract (spec, LUT reference section) ---------------
LUT_PATH = (_SAMPLES_DIR.parent / "meta" / "build-rung-3-vl-wave-b-rkek7z"
            / "lut_gt_slices_shared.npy")

_PLANE_DEPTH_RE = re.compile(r"z-depth\s+([0-9]+(?:\.[0-9]+)?)\s*cm\Z")


class SlicePrepError(ValueError):
    """Input violates the slice registration model (spec C3/C10) — not scored."""


def load_gt_lut(path=LUT_PATH):
    """Shared empirical gt-slice ramp: (256, 3) float64 RGB in [0, 1].

    Index 0 = low modulus (printed bar bottom), 255 = high modulus. Render
    drivers consume this for slice renders (METRIC_SPEC_B3.md, LUT section;
    determination in COLORMAP_EVIDENCE.md).
    """
    lut = np.load(path)
    if lut.shape != (256, 3):
        raise SlicePrepError(f"LUT at {path} has shape {lut.shape}, "
                             "expected (256, 3)")
    return lut


def parse_plane_depth(plane):
    """Manifest camera_intent.plane -> depth d in cm, depth-stack form only.

    'z-depth 0.4 cm' -> 0.4; any other plane style (coordinate strings,
    fraction levels, central sections) -> None. Never guesses (spec,
    per-atom-depth rule).
    """
    m = _PLANE_DEPTH_RE.match(plane.strip())
    return float(m.group(1)) if m else None


def slice_z_from_depth(depth_cm, lz_cm=1.0):
    """Per-atom-depth rule: spec-frame plane height z = L_z - d (cm).

    d is depth below the indented (top) surface; spec frame has z up with the
    base at z = 0 (samples/specs/model{1,2}_*.json). Convention fixed by
    consistency with the printed depth stacks (METRIC_SPEC_B3.md).
    """
    if not 0.0 <= depth_cm <= lz_cm:
        raise SlicePrepError(
            f"depth {depth_cm} cm outside the domain z-extent [0, {lz_cm}] cm")
    return lz_cm - depth_cm


def grid_shape(phys_aspect=1.0):
    """Common physical grid (S_y, S_x): GRID on the long physical side.

    Physical aspect preserved on the grid (spec Step 4); SSIM window legality
    (C4) requires min side >= WIN_SIZE, i.e. aspect <= GRID/WIN_SIZE ~ 4.13.
    """
    if not np.isfinite(phys_aspect) or phys_aspect <= 0:
        raise SlicePrepError(f"physical aspect {phys_aspect} is not positive")
    if phys_aspect >= 1.0:
        shape = (max(1, round(GRID / phys_aspect)), GRID)
    else:
        shape = (GRID, max(1, round(GRID * phys_aspect)))
    if min(shape) < WIN_SIZE:
        raise SlicePrepError(
            f"physical aspect {phys_aspect} gives grid {shape}; SSIM window "
            f"{WIN_SIZE} is illegal (spec C4: aspect <= {GRID / WIN_SIZE:.2f})")
    return shape


def content_bbox(rgb):
    """Tight content bbox (r0, r1, c0, c1), inclusive — B.2's F1 detector.

    Content iff min(R,G,B) < T_BG. Raises SlicePrepError on an empty mask
    (spec C10: in the slice model the empirical ramp never reaches the
    background threshold, so no content means a broken input).
    """
    content = rgb.min(axis=2) < T_BG
    if not content.any():
        raise SlicePrepError("empty content mask (all pixels >= T_bg): "
                             "broken slice input, not scoreable (spec C10)")
    rows = np.flatnonzero(content.any(axis=1))
    cols = np.flatnonzero(content.any(axis=0))
    return rows[0], rows[-1], cols[0], cols[-1]


def prep_slice(rgb, phys_aspect=1.0):
    """Frozen P2 = resize_to_grid o normalize o gray o guarded-trim.

    Input: float64 RGB array in [0, 1]. Output: (S_y, S_x) float64 in [0, 1],
    physically registered (spec V6): the content bbox is mapped edge-to-edge
    onto the common grid of Omega (spec C1), so pixel (i, j) of any two
    prepped slices refers to the same material point up to the C3-bounded
    edge noise. Pure and deterministic; identical path for both domains.
    """
    r0, r1, c0, c1 = content_bbox(rgb)                      # C1/C10
    h, w = r1 - r0 + 1, c1 - c0 + 1
    if min(h, w) < MIN_CONTENT_PX:
        raise SlicePrepError(
            f"content bbox {h}x{w} px below MIN_CONTENT_PX={MIN_CONTENT_PX} "
            "(spec C10)")
    rho = (w / h) / phys_aspect
    if max(rho, 1.0 / rho) > RHO_MAX:
        raise SlicePrepError(
            f"content bbox {h}x{w} px vs physical aspect {phys_aspect}: "
            f"consistency ratio {max(rho, 1.0 / rho):.3f} > RHO_MAX={RHO_MAX} "
            "(spec C3 — half-tile misregistration?)")
    gray = rgb2gray(rgb)[r0:r1 + 1, c0:c1 + 1].copy()       # F4
    gray[gray >= T_BG] = 1.0                                 # F1 normalization
    s_y, s_x = grid_shape(phys_aspect)                       # C4
    resized = Image.fromarray((gray * 255.0).astype(np.uint8)).resize(
        (s_x, s_y), Image.LANCZOS)                           # C1/C2/C5
    return np.asarray(resized, dtype=np.float64) / 255.0


def score_arrays(rgb_a, rgb_b, phys_aspect=1.0):
    """loss = 1 - SSIM of two registered slice arrays (frozen B.2 SSIM core)."""
    a = prep_slice(rgb_a, phys_aspect)                       # C6: identical path
    b = prep_slice(rgb_b, phys_aspect)
    assert WIN_SIZE % 2 == 1 and WIN_SIZE <= min(a.shape), "spec C4 violated"
    ssim = structural_similarity(
        a, b, win_size=WIN_SIZE, gaussian_weights=GAUSSIAN_WEIGHTS,
        data_range=DATA_RANGE)
    loss = 1.0 - float(ssim)
    assert np.isfinite(loss) and 0.0 <= loss <= 2.0, "spec V3 violated"
    return loss


def score_slice(path_a, path_b, phys_aspect=1.0):
    """loss = 1 - SSIM over registered content of two slice PNGs.

    Loading reuses the frozen B.2 loader (alpha composited over white) so the
    two preps differ ONLY in the registration step. Deterministic, in [0, 2].
    """
    return score_arrays(_ps._load_rgb(path_a), _ps._load_rgb(path_b),
                        phys_aspect)


# ---- CLI self-test (invariant checks on synthetic + on-disk inputs) ---------

def _synthetic_pair():
    """Render-like / tile-like pair depicting the SAME physical square slice.

    Render-like A: 340 px content square on a white 420x420 canvas at an
    arbitrary offset, matrix + disk inclusion colored from the shared LUT
    (fallback colors if the LUT file is absent). Tile-like B: the same content
    square downscaled to 34 px, JPEG-degraded (quality 40), shaved to 34x33
    to exercise the box-snap path, embedded off-center in white. Mismatched
    B2: same construction, inclusion in the opposite corner.
    """
    if LUT_PATH.exists():
        lut = load_gt_lut()
        c_matrix = tuple(int(round(v * 255)) for v in lut[40])
        c_incl = tuple(int(round(v * 255)) for v in lut[230])
    else:  # degenerate dev box without the meta dir: ramp-like fallbacks
        c_matrix, c_incl = (70, 85, 190), (185, 25, 38)

    def square(incl_center):
        side = 340
        content = Image.new("RGB", (side, side), c_matrix)
        yy, xx = np.mgrid[0:side, 0:side]
        mask = (yy - incl_center[0]) ** 2 + (xx - incl_center[1]) ** 2 \
            <= (side * 0.18) ** 2
        arr = np.array(content)
        arr[mask] = c_incl
        return Image.fromarray(arr)

    def render_like(sq):
        canvas = Image.new("RGB", (420, 420), "white")
        canvas.paste(sq, (40, 37))
        return np.asarray(canvas, dtype=np.float64) / 255.0

    def tile_like(sq):
        tile = sq.resize((34, 34), Image.LANCZOS)
        buf = io.BytesIO()
        tile.save(buf, format="JPEG", quality=40)
        tile = Image.open(buf).convert("RGB")
        tile = tile.crop((0, 0, 33, 34))           # 34h x 33w: box-snap noise
        canvas = Image.new("RGB", (40, 40), "white")
        canvas.paste(tile, (3, 2))
        return np.asarray(canvas, dtype=np.float64) / 255.0

    sq_matched = square((120, 120))
    sq_mismatched = square((240, 240))
    return (render_like(sq_matched), tile_like(sq_matched),
            tile_like(sq_mismatched))


def self_test():
    """Invariant checks of the spec (V1-V7, C3/C4/C10); prints PASS lines."""
    failures = []

    def check(name, fn):
        try:
            fn()
            print(f"  PASS  {name}")
        except AssertionError as exc:
            failures.append(name)
            print(f"  FAIL  {name}: {exc}")

    rgb_a, rgb_b, rgb_b_mis = _synthetic_pair()

    def t_shapes():
        a = prep_slice(rgb_a)
        b = prep_slice(rgb_b)
        assert a.shape == (GRID, GRID) and b.shape == (GRID, GRID), \
            f"got {a.shape}, {b.shape}"
        assert a.dtype == np.float64 and 0.0 <= a.min() and a.max() <= 1.0
    check("registered grids are (128, 128) float64 in [0,1] (C1/C4)", t_shapes)

    def t_identity():
        assert score_arrays(rgb_a, rgb_a) == 0.0, "score(A, A) != 0"
    check("score(A, A) == 0.0 exactly (V2/V3)", t_identity)

    def t_determinism_and_rank():
        l1 = score_arrays(rgb_a, rgb_b)
        l2 = score_arrays(rgb_a, rgb_b)
        lm = score_arrays(rgb_a, rgb_b_mis)
        assert l1 == l2, "non-deterministic loss"
        assert np.isfinite(l1) and 0.0 <= l1 <= 2.0
        assert l1 < lm, f"matched {l1:.4f} !< mismatched {lm:.4f}"
        print(f"        matched={l1:.6f}  mismatched={lm:.6f} (computed here)")
    check("deterministic and rank-ordered on synthetic pair (V2/V5)",
          t_determinism_and_rank)

    def t_half_tile_guard():
        half = rgb_b[:21, :, :]  # top half of the tile canvas: ~2:1 content
        try:
            prep_slice(half)
        except SlicePrepError:
            return
        raise AssertionError("half-tile content not rejected")
    check("half-tile misregistration raises SlicePrepError (C3/V7)",
          t_half_tile_guard)

    def t_empty_guard():
        white = np.ones((40, 40, 3), dtype=np.float64)
        try:
            prep_slice(white)
        except SlicePrepError:
            return
        raise AssertionError("empty content not rejected")
    check("empty content raises SlicePrepError (C10/V7)", t_empty_guard)

    def t_tiny_guard():
        tiny = np.ones((40, 40, 3), dtype=np.float64)
        tiny[10:15, 10:15, :] = 0.2  # 5x5 < MIN_CONTENT_PX
        try:
            prep_slice(tiny)
        except SlicePrepError:
            return
        raise AssertionError("tiny bbox not rejected")
    check("tiny content bbox raises SlicePrepError (C10/V7)", t_tiny_guard)

    def t_depth_rule():
        assert parse_plane_depth("z-depth 0.4 cm") == 0.4
        assert parse_plane_depth("z-depth 0 cm") == 0.0
        assert parse_plane_depth("z = 0.8 cm") is None
        assert parse_plane_depth("z-slice level 3/8") is None
        assert slice_z_from_depth(0.4) == 0.6
        assert slice_z_from_depth(0.0) == 1.0
    check("per-atom-depth rule: parse + z = L_z - d", t_depth_rule)

    def t_grid_aspect():
        assert grid_shape(1.0) == (GRID, GRID)
        assert grid_shape(2.0) == (GRID // 2, GRID)
        assert grid_shape(0.5) == (GRID, GRID // 2)
        try:
            grid_shape(5.0)
        except SlicePrepError:
            return
        raise AssertionError("illegal aspect (win violation) not rejected")
    check("grid preserves physical aspect; C4 window-legality guard",
          t_grid_aspect)

    def t_frozen_core():
        assert WIN_SIZE % 2 == 1 and WIN_SIZE <= GRID
        assert T_BG == _ps.T_BG and GRID == _ps.GRID  # imported, not copied
        assert "win=31" in _ps.METRIC_LINE  # the B.2 freeze we inherit
    check("frozen core imported from perceptual_score (V8)", t_frozen_core)

    crop = (_SAMPLES_DIR.parent / "perceptual_loss" / "crops_b3"
            / "fig8_gt_m1_z0.2cm_crop.png")
    if crop.exists():
        def t_real_crop():
            arr = prep_slice(_ps._load_rgb(crop))
            assert arr.shape == (GRID, GRID)
            assert score_slice(crop, crop) == 0.0
        check("repaired depth-stack crop preps and self-scores 0.0 (read-only)",
              t_real_crop)

    if failures:
        print(f"[SELF-TEST] {len(failures)} FAILURE(S): {failures}")
        return 1
    print("[SELF-TEST] all checks passed")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_score = sub.add_parser(
        "score", help="print registered-slice loss = 1 - SSIM for two PNGs")
    p_score.add_argument("image_a")
    p_score.add_argument("image_b")
    p_score.add_argument("--aspect", type=float, default=1.0,
                         help="physical aspect W/H of the cross-section "
                              "(default 1.0: square)")
    p_plane = sub.add_parser(
        "plane", help="parse a manifest plane string (depth-stack rule)")
    p_plane.add_argument("plane_str")
    p_plane.add_argument("--lz", type=float, default=1.0,
                         help="domain z-extent in cm (default 1.0)")
    sub.add_parser("self-test", help="run the spec invariant checks")
    args = parser.parse_args(argv)

    if args.cmd == "score":
        print(f"{score_slice(args.image_a, args.image_b, args.aspect):.6f}")
        return 0
    if args.cmd == "plane":
        d = parse_plane_depth(args.plane_str)
        if d is None:
            print("not a depth-stack plane string (rule applies to "
                  "'z-depth d cm' only)")
            return 1
        print(f"depth d = {d} cm -> spec-frame z = "
              f"{slice_z_from_depth(d, args.lz)} cm (z = L_z - d)")
        return 0
    return self_test()


if __name__ == "__main__":
    sys.exit(main())
