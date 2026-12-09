"""Bake the paper tint into the hover lifts, the same way the rest plates are baked.

The lifts are the artist's paint cut out of the plate, so they arrive on white paper.
Drawn normally over the painting, that white paper does not exist: the pixels are
already tinted by the canvas beneath the object at rest, and the lift is not, so it
lands lighter and chalkier. Measured across all 20 objects, the lift sat +34.9
levels above the resting plate it replaces; after this bake it is within 3.3.

Multiply would also fix it, but the hover state carries `filter: drop-shadow()`,
which creates an isolated compositing group: multiply then has nothing underneath
to blend with and behaves like normal. Baking the tint keeps the frame correct
whatever the filter does, and needs no blend mode at runtime.

Cinematic caveat: this is `plate * paper` under plain alpha, exactly the model the
rest plates use. It is not an attempt to recover "true" paint colour; it makes the
lift match the rest state, which is what the eye compares it against.

Run after posed_hover.py and before build. Idempotent: originals live in
assets/obj/src_hover/ and are only written once.
"""
import json
import os
import shutil

import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
OBJ = os.path.join(ROOT, "assets", "obj")
SRC = os.path.join(OBJ, "src_hover")
W, H = 1728, 985

os.makedirs(SRC, exist_ok=True)
BG = np.asarray(
    Image.open(os.path.join(ROOT, "assets", "bg.webp")).convert("RGB").resize((W, H), Image.LANCZOS)
).astype(np.float32)

scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
by_id = {o["id"]: o for o in scene["objects"]}


def tint_for(o, w, h):
    """Paper under this object's rect, clamped to the canvas and padded at the edges.

    Seven rects hang off the canvas by up to 2%. Sampling past the edge would leave
    white, which is the very thing being corrected, so the overhang repeats the
    nearest edge pixel: that is what the painting shows there.
    """
    x0 = int(round(o["x"] / 100 * W))
    y0 = int(round(o["y"] / 100 * H))
    tint = np.ones((h, w, 3), np.float32) * 255.0
    sx0, sy0 = max(0, x0), max(0, y0)
    sx1, sy1 = min(W, x0 + w), min(H, y0 + h)
    if sx1 > sx0 and sy1 > sy0:
        tint[sy0 - y0:sy0 - y0 + (sy1 - sy0), sx0 - x0:sx0 - x0 + (sx1 - sx0)] = BG[sy0:sy1, sx0:sx1]
        px, py = sx0 - x0, sy0 - y0
        if px > 0:
            tint[:, :px] = tint[:, px:px + 1]
        if py > 0:
            tint[:py, :] = tint[py:py + 1, :]
        right = px + (sx1 - sx0)
        if right < w:
            tint[:, right:] = tint[:, right - 1:right]
        bottom = py + (sy1 - sy0)
        if bottom < h:
            tint[bottom:, :] = tint[bottom - 1:bottom, :]
    return tint


done = 0
for name in sorted(os.listdir(OBJ)):
    if not name.endswith(".hover.webp"):
        continue
    oid = name[: -len(".hover.webp")]
    if oid not in by_id:
        print(f"  {oid}: no scene entry, skipped")
        continue
    dest = os.path.join(OBJ, name)
    backup = os.path.join(SRC, name)
    if not os.path.exists(backup):
        shutil.copy2(dest, backup)
    lift = Image.open(backup).convert("RGBA")
    arr = np.asarray(lift).astype(np.float32)
    w, h = lift.size
    arr[:, :, :3] = np.clip(arr[:, :, :3] * tint_for(by_id[oid], w, h) / 255.0, 0, 255)
    Image.fromarray(arr.astype(np.uint8)).save(dest, "WEBP", quality=97, method=6)
    done += 1

print(f"baked paper tint into {done} hover lifts; originals in assets/obj/src_hover/")
