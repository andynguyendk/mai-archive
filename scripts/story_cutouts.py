#!/usr/bin/env python3
"""Turn the Trang 2 story plates into transparent cut-outs.

The story illustrations were painted on an opaque white square and made to sit on the
graph paper with `mix-blend-mode: multiply`. Safari (iOS in particular) drops the blend
inside the story dialog, so the white square shows as a white card on the grid paper.
The plates are converted here instead: white paper becomes alpha 0, and each pixel's
colour is un-multiplied against the paper so that compositing under normal blending
lands on the same pixel that multiply used to give.

Derivation: multiply wants P * I. Compositing gives P*(1-a) + C*a. With a = 1 - min(I)
and C = P * (I - min(I)) / (1 - min(I)) the two agree exactly for every colour (per
channel, with the paper a constant P). The real grid paper varies a few levels around P,
which is imperceptible, and its texture now shows through the washes instead of being
flattened by the multiply.

Originals are kept in .bak_story_src/ so this can be re-run. Two plates
(mai-ca-go/4 and mai-khan-chang/4) were delivered as cut-outs already and are skipped.
"""
import glob
import os
import shutil

import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
STORY = os.path.join(ROOT, "assets", "story")
BAK = os.path.join(ROOT, ".bak_story_src")
PAPER = np.array([252.5, 245.7, 225.4], np.float32)   # mean of assets/story/bg.webp

# Lossy WebP with a lossy alpha plane: the alpha here is a smooth map of ink density, and
# keeping it lossless tripled every file for no visible gain (p99 diff < 3/255).
SAVE = dict(lossless=False, quality=85, alpha_quality=70, method=6)

# Delivered as cut-outs already (alpha in the source file); converting them again would
# strip their existing transparency.
SKIP = {"mai-ca-go/4.webp", "mai-khan-chang/4.webp"}


def convert(path):
    rel = os.path.relpath(path, ROOT)
    backup = os.path.join(BAK, rel)
    if not os.path.exists(backup):
        os.makedirs(os.path.dirname(backup), exist_ok=True)
        shutil.copy2(path, backup)
    im = Image.open(backup)
    if os.path.basename(os.path.dirname(path)) + "/" + os.path.basename(path) in SKIP:
        return "skip (delivered as a cut-out)"
    rgb = np.asarray(im.convert("RGB")).astype(np.float32)
    m = rgb.min(axis=2) / 255.0              # 1.0 on white paper
    a = np.clip(1.0 - m, 0.0, 1.0)
    denom = np.where(a > 1e-4, a, 1.0)[..., None]
    col = PAPER * (rgb / 255.0 - m[..., None]) / denom
    out = np.zeros(rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(col + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path, "WEBP", **SAVE)
    return f"{os.path.getsize(backup)//1024}K -> {os.path.getsize(path)//1024}K"


def main():
    n = 0
    for path in sorted(glob.glob(os.path.join(STORY, "*", "*.webp"))):
        if path.endswith(os.path.join(STORY, "bg.webp")):
            continue
        r = convert(path)
        n += "skip" not in r
        print(os.path.relpath(path, ROOT), r)
    print("converted", n)


if __name__ == "__main__":
    main()
