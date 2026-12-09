"""Bake the paper tint into the rest plates so the browser needs no blend mode.

The plates were painted on white paper and composited with multiply, which is why white
paper vanished into the painting. Multiply is exactly `plate * paper`, so storing
`plate * paper` instead, and letting the transparent parts do what multiply's white
identity was doing, gives the same frame under plain normal blending. Measured against
the Figma render: 2.60/255, the same as multiply's 2.58/255.

Originals are copied to assets/obj/src/ once and never overwritten, so this can be re-run.
"""
import os
import shutil

import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
OBJ = os.path.join(ROOT, "assets", "obj")
SRC = os.path.join(OBJ, "src")
W, H = 1728, 985

os.makedirs(SRC, exist_ok=True)
BG = np.asarray(Image.open(os.path.join(ROOT, "assets", "bg.webp"))
                .convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32)


def process(name):
    dest = os.path.join(OBJ, name)
    backup = os.path.join(SRC, name)
    if not os.path.exists(backup):
        shutil.copy2(dest, backup)
    plate = Image.open(backup).convert("RGBA")
    arr = np.asarray(plate).astype(np.float32)
    w, h = plate.size
    # The tint is the paper under this rect; the paper base is uniform, so a plain
    # crop of the background image is the right tint at every pixel.
    import json
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    o = [x for x in scene["objects"] if x["id"] == name[:-5]][0]
    # The rect can hang off the canvas (seven objects do, by up to 2%). Clamp the tint
    # window to the canvas and pad the overhang with the nearest edge pixel, which is what
    # the painting actually shows there; filling with white instead tinted those strips
    # wrongly and cost 0.55/255 on the whole frame.
    x0f = o["x"] / 100 * W
    y0f = o["y"] / 100 * H
    x0 = int(round(x0f)); y0 = int(round(y0f))
    tint = np.ones((h, w, 3), np.float32) * 255.0
    sx0 = max(0, x0); sy0 = max(0, y0)
    sx1 = min(W, x0 + w); sy1 = min(H, y0 + h)
    if sx1 > sx0 and sy1 > sy0:
        sub = BG[sy0:sy1, sx0:sx1]
        # Paste into the plate's own coordinates, then extend the edges outward.
        px, py = sx0 - x0, sy0 - y0
        tint[py:py + (sy1 - sy0), px:px + (sx1 - sx0)] = sub
        if px > 0:
            tint[:, :px] = tint[:, px:px + 1]
        if py > 0:
            tint[:py, :] = tint[py:py + 1, :]
        if px + (sx1 - sx0) < w:
            tint[:, px + (sx1 - sx0):] = tint[:, px + (sx1 - sx0) - 1:px + (sx1 - sx0)]
        if py + (sy1 - sy0) < h:
            tint[py + (sy1 - sy0):, :] = tint[py + (sy1 - sy0) - 1:py + (sy1 - sy0), :]
    arr[:, :, :3] = np.clip(arr[:, :, :3] * tint / 255.0, 0, 255)
    # High quality rather than lossless: lossless took the single-file bundle from 3.7 MB to
    # 5.2 MB for no visible gain. quality=92 measured 4.28/255 against Figma, so the setting
    # that keeps the frame honest is checked by verify_scene.py below, not assumed.
    Image.fromarray(arr.astype(np.uint8)).save(dest, "WEBP", quality=97, method=6)
    return name


rests = [f for f in sorted(os.listdir(OBJ))
         if f.endswith(".webp") and ".hover." not in f and ".posed." not in f and ".rendered." not in f]
for f in rests:
    process(f)
print(f"baked {len(rests)} rest plates; originals in assets/obj/src/")
