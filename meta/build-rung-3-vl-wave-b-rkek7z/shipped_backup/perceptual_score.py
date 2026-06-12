"""perceptual_score — frozen perceptual metric + atom composer (Wave B.2).

Transcription of the FROZEN spec
meta/build-rung-3-vl-wave-b-e6e8l8/METRIC_SPEC_B2.md — read that first; this
module intentionally contains no decisions of its own. One job each:

  preprocess(img)            -> (S, S) float64 array in [0, 1]   (SCORING ONLY)
  score(pathA, pathB)        -> loss = 1 - SSIM                  (skimage 0.25.2)
  compose_atom(render_png, crop_png, loss, metric_text, out_png) -> Path

Field-native justification: Xiang et al., IEEE T-RO 2025,
DOI 10.1109/tro.2025.3577024 themselves assess with SSIM-class metrics
(evidence journal entry 6, PDF p. 6, printed 3727).

Display convention: compose_atom shows the ORIGINAL pixels of both panels;
grayscale/trim/resize exist only inside the scorer (spec C4). LEFT = our
render, RIGHT = paper crop (spec L1).

CLI:
  .venv/bin/python samples/perceptual_score.py score A.png B.png
  .venv/bin/python samples/perceptual_score.py atom A.png B.png \
      --loss 0.1234 --id fig4_a_gt_3d -o atom.png
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.color import rgb2gray
from skimage.metrics import structural_similarity

# ---- FROZEN free parameters (METRIC_SPEC_B2.md, table "FREE parameters") ----
# Freeze iteration 3 (pilot-driven; full iteration log in METRIC_SPEC_B2.md):
# it1 S=256/win=7 uniform/T_bg=.94 -> no separation; it2 S=128/win=11
# gaussian -> sep +0.047; it3 win=31 uniform (blob-scale structure) +
# T_bg=.97 (keep the crops' faint blob signal).
T_BG = 0.97               # F1: background iff min(R,G,B) >= T_BG
GRID = 128                # F2: common scoring grid S x S
WIN_SIZE = 31             # F3: SSIM window (odd, <= GRID)
CHANNEL_MODE = "gray"     # F4: scoring-only channel reduction
GAUSSIAN_WEIGHTS = False  # F5: uniform SSIM window
TRIM = True               # F6: content-bbox trim before resize
DATA_RANGE = 1.0          # HARD-frozen (skimage float contract)

# ---- the frozen metric one-liner (printed verbatim in every atom header) ----
METRIC_LINE = ("loss = 1 - SSIM (skimage 0.25.2, win=31 uniform, gray, "
               "data_range=1) after content-trim, white-pad to square, resize 128x128")

# ---- HARD-frozen atom layout constants (spec Sub-problem 2) -----------------
H_HEADER = 96
H_PANEL = 360
H_CAPTION = 26
MARGIN = 12
GAP = 16
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
FONT_BOOK = FONT_DIR / "DejaVuSans.ttf"
CAPTION_LEFT = "ours (library render)"
CAPTION_RIGHT = "Xiang et al. crop"


def _load_rgb(path):
    """PNG -> float64 RGB in [0,1]; alpha composited over white."""
    img = Image.open(path)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, img)
    arr = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0
    return arr


def preprocess(rgb):
    """Frozen P = pad ∘ resize ∘ normalize ∘ gray ∘ trim (SCORING ONLY).

    Input: float64 RGB array in [0,1]. Output: (GRID, GRID) float64 in [0,1].
    Pure and deterministic (spec I1/I2); identical path for both domains.
    """
    # 1-2. grayscale + content mask against near-white background
    gray = rgb2gray(rgb)
    content = rgb.min(axis=2) < T_BG
    # 3. content-bbox trim (fall back to full frame if degenerate)
    if TRIM and content.any():
        rows = np.flatnonzero(content.any(axis=1))
        cols = np.flatnonzero(content.any(axis=0))
        gray = gray[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    # 4. background normalization
    gray = gray.copy()
    gray[gray >= T_BG] = 1.0
    # 5. aspect-preserving resize: one scalar scale (spec C2)
    h, w = gray.shape
    s = GRID / max(h, w)
    nh, nw = max(1, round(h * s)), max(1, round(w * s))
    resized = Image.fromarray((gray * 255.0).astype(np.uint8)).resize(
        (nw, nh), Image.LANCZOS)
    gray = np.asarray(resized, dtype=np.float64) / 255.0
    # 6. symmetric pad with background 1.0 to exactly GRID x GRID
    out = np.ones((GRID, GRID), dtype=np.float64)
    top, left = (GRID - nh) // 2, (GRID - nw) // 2
    out[top:top + nh, left:left + nw] = gray
    return out


def score(path_a, path_b):
    """loss = 1 - SSIM on the frozen common grid. Deterministic, in [0, 2]."""
    assert WIN_SIZE % 2 == 1 and WIN_SIZE <= GRID, "spec C1 violated"
    a = preprocess(_load_rgb(path_a))
    b = preprocess(_load_rgb(path_b))
    ssim = structural_similarity(
        a, b, win_size=WIN_SIZE, gaussian_weights=GAUSSIAN_WEIGHTS,
        data_range=DATA_RANGE)
    loss = 1.0 - float(ssim)
    assert np.isfinite(loss) and 0.0 <= loss <= 2.0, "spec I3 violated"
    return loss


def _fit_panel(path):
    """Original pixels scaled to the common panel height (uniform, LANCZOS)."""
    img = Image.open(path).convert("RGB")
    w = max(1, round(H_PANEL * img.width / img.height))
    return img.resize((w, H_PANEL), Image.LANCZOS)


def compose_atom(render_png, crop_png, loss, metric_text, out_png,
                 atom_id=""):
    """LEFT our render | RIGHT paper crop | fixed header (id + loss, metric).

    Displays ORIGINAL pixels only (spec C4/L1); header height is constant and
    the canvas widens if text demands it (spec C2). Returns the output Path.
    """
    left, right = _fit_panel(render_png), _fit_panel(crop_png)
    f_id = ImageFont.truetype(str(FONT_BOLD), 28)
    f_metric = ImageFont.truetype(str(FONT_BOOK), 18)
    f_caption = ImageFont.truetype(str(FONT_BOOK), 16)

    line1 = f"{atom_id}   loss = {loss:.4f}" if atom_id else f"loss = {loss:.4f}"
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    w_line1 = probe.textlength(line1, font=f_id)
    w_line2 = probe.textlength(metric_text, font=f_metric)

    w_panels = 2 * MARGIN + left.width + GAP + right.width
    width = int(max(w_panels, w_line1 + 2 * MARGIN, w_line2 + 2 * MARGIN))
    height = H_HEADER + H_PANEL + H_CAPTION + 2 * MARGIN

    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((MARGIN, 14), line1, fill="black", font=f_id)
    draw.text((MARGIN, 58), metric_text, fill=(70, 70, 70), font=f_metric)

    x_left = MARGIN
    x_right = MARGIN + left.width + GAP
    canvas.paste(left, (x_left, H_HEADER))
    canvas.paste(right, (x_right, H_HEADER))
    y_cap = H_HEADER + H_PANEL + 6
    draw.text((x_left, y_cap), CAPTION_LEFT, fill=(110, 110, 110), font=f_caption)
    draw.text((x_right, y_cap), CAPTION_RIGHT, fill=(110, 110, 110), font=f_caption)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_score = sub.add_parser("score", help="print loss = 1 - SSIM for two PNGs")
    p_score.add_argument("image_a")
    p_score.add_argument("image_b")
    p_atom = sub.add_parser("atom", help="compose a scored atom PNG")
    p_atom.add_argument("render_png")
    p_atom.add_argument("crop_png")
    p_atom.add_argument("--loss", type=float, default=None,
                        help="precomputed loss; omitted -> computed here")
    p_atom.add_argument("--id", default="", help="atom id for the header")
    p_atom.add_argument("-o", "--out", required=True)
    args = parser.parse_args(argv)

    if args.cmd == "score":
        print(f"{score(args.image_a, args.image_b):.6f}")
    else:
        loss = args.loss if args.loss is not None else score(
            args.render_png, args.crop_png)
        out = compose_atom(args.render_png, args.crop_png, loss, METRIC_LINE,
                           args.out, atom_id=args.id)
        print(f"[ATOM] {out} loss={loss:.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
