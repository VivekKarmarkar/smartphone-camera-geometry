"""overlay_boxes — throwaway B.3 audit tool.

Draws every gt atom's box_px from perceptual_loss/manifest.json onto its
source figure (extracted_figures/tactile_elastography_figN.png) and writes:

  audit_overlays/figN_gt_overlay.png        full-figure overlay (2x upscale)
  audit_overlays/zoom/figN_<id>_zoom.png    per-atom zoomed sub-overlay
                                            (box + margin, 6x nearest upscale)

Read-only on all inputs. Source figures come from Xiang et al.,
IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.

Run: .venv/bin/python overlay_boxes.py [--figs 7,8] [--zoom-scale 6]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path("/home/vivekkarmarkar/Python Files/smartphone-camera-geometry")
MANIFEST = ROOT / "perceptual_loss" / "manifest.json"
FIG_DIR = ROOT / "extracted_figures"
OUT_DIR = ROOT / "meta" / "build-rung-3-vl-wave-b-rkek7z" / "audit_overlays"

BOX_COLOR = (255, 0, 0)
LABEL_COLOR = (0, 0, 255)


def overlay_figure(fig: dict, full_scale: int, zoom_scale: int,
                   zoom_margin: int) -> int:
    """Render full-figure + per-atom zoom overlays; return n gt boxes."""
    src = FIG_DIR / fig["file"]
    img = Image.open(src).convert("RGB")
    n = fig["figure"]
    gts = [sp for sp in fig["subplots"] if sp["class"] == "gt"]
    if not gts:
        return 0

    # full-figure overlay, upscaled so 1-px panel borders stay readable
    big = img.resize((img.width * full_scale, img.height * full_scale),
                     Image.LANCZOS)
    draw = ImageDraw.Draw(big)
    for sp in gts:
        x0, y0, x1, y1 = [v * full_scale for v in sp["box_px"]]
        draw.rectangle([x0, y0, x1 - 1, y1 - 1], outline=BOX_COLOR, width=2)
        draw.text((x0 + 2, max(0, y0 - 14)), sp["id"], fill=LABEL_COLOR)
    big.save(OUT_DIR / f"fig{n}_gt_overlay.png")

    # per-atom zoom: box + margin context, nearest upscale, box drawn on top
    zoom_dir = OUT_DIR / "zoom"
    zoom_dir.mkdir(exist_ok=True)
    for sp in gts:
        x0, y0, x1, y1 = sp["box_px"]
        cx0 = max(0, x0 - zoom_margin)
        cy0 = max(0, y0 - zoom_margin)
        cx1 = min(img.width, x1 + zoom_margin)
        cy1 = min(img.height, y1 + zoom_margin)
        sub = img.crop((cx0, cy0, cx1, cy1))
        sub = sub.resize((sub.width * zoom_scale, sub.height * zoom_scale),
                         Image.NEAREST)
        d = ImageDraw.Draw(sub)
        bx0, by0 = (x0 - cx0) * zoom_scale, (y0 - cy0) * zoom_scale
        bx1, by1 = (x1 - cx0) * zoom_scale, (y1 - cy0) * zoom_scale
        d.rectangle([bx0, by0, bx1 - 1, by1 - 1], outline=BOX_COLOR, width=2)
        safe_id = sp["id"].replace("/", "_")
        sub.save(zoom_dir / f"fig{n}_{safe_id}_zoom.png")
    return len(gts)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--figs", default="",
                    help="comma-separated figure numbers (default: all w/ gt)")
    ap.add_argument("--full-scale", type=int, default=2)
    ap.add_argument("--zoom-scale", type=int, default=6)
    ap.add_argument("--zoom-margin", type=int, default=25)
    args = ap.parse_args()

    wanted = {int(t) for t in args.figs.split(",") if t.strip()} or None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text())
    total = 0
    for fig in manifest["figures"]:
        if wanted is not None and fig["figure"] not in wanted:
            continue
        k = overlay_figure(fig, args.full_scale, args.zoom_scale,
                           args.zoom_margin)
        if k:
            print(f"fig{fig['figure']}: {k} gt boxes overlaid")
            total += k
    print(f"total gt boxes overlaid: {total}")


if __name__ == "__main__":
    main()
