"""snip_crops_b3 — Wave B.3 Phase-1 gt crop re-snip.

Re-snips EVERY gt atom crop from the (revised) box_px values in
perceptual_loss/manifest.json into perceptual_loss/crops_b3/, using the
exact crops_b2 filename scheme fig<N>_<id>_crop.png. crops_b2/ is never
touched (B.2 artifacts are frozen evidence); all B.3 scoring consumes
crops_b3/ exclusively. Crops are written for all 67 gt atoms — the 15
mapping-null (withheld) atoms' crops are reference-only, never scoring
targets (critical target rule unchanged).

Run: .venv/bin/python meta/build-rung-3-vl-wave-b-rkek7z/tools/snip_crops_b3.py
Source figures: Xiang et al., IEEE T-RO 2025, DOI 10.1109/tro.2025.3577024.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path("/home/vivekkarmarkar/Python Files/smartphone-camera-geometry")
MANIFEST = ROOT / "perceptual_loss" / "manifest.json"
FIG_DIR = ROOT / "extracted_figures"
OUT = ROOT / "perceptual_loss" / "crops_b3"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text())
    n_total = n_promoted = 0
    for fig in manifest["figures"]:
        gts = [sp for sp in fig["subplots"] if sp["class"] == "gt"]
        if not gts:
            continue
        img = Image.open(FIG_DIR / fig["file"]).convert("RGB")
        for sp in gts:
            x0, y0, x1, y1 = (int(round(v)) for v in sp["box_px"])
            assert 0 <= x0 < x1 <= img.width and 0 <= y0 < y1 <= img.height, \
                (fig["figure"], sp["id"], sp["box_px"])
            crop = img.crop((x0, y0, x1, y1))
            name = f"fig{fig['figure']}_{sp['id']}_crop.png"
            crop.save(OUT / name)
            n_total += 1
            if sp.get("mapping", {}).get("entry"):
                n_promoted += 1
    print(f"{n_total} gt crops written to {OUT} "
          f"({n_promoted} promoted scoring targets, "
          f"{n_total - n_promoted} mapping-null reference crops)")


if __name__ == "__main__":
    main()
