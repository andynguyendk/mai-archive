"""Which compositing model reproduces the Figma frame, per object?

Weekly test: rebuild the whole frame from bg + every plate in z order under model X,
then compare against /tmp/fig_69_64.png. Doing it whole-frame avoids rect maths and
lets neighbours' occlusion work out naturally.
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
W, H = 1728, 985
sc = json.load(open(f"{ROOT}/content/scene.json"))
fig = np.asarray(Image.open("/tmp/fig_69_64.png").convert("RGB")).astype(np.float32)
bg = np.asarray(Image.open(f"{ROOT}/assets/bg.webp").convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32)


def build(model):
    frame = bg.copy()
    for o in sorted(sc["objects"], key=lambda x: x["z"]):
        pid = o["id"]
        x0 = int(round(o["x"] / 100 * W))
        y0 = int(round(o["y"] / 100 * H))
        w = max(1, int(round(o["w"] / 100 * W)))
        h = max(1, int(round(o["h"] / 100 * H)))
        p = np.asarray(Image.open(f"{ROOT}/assets/obj/{pid}.webp").convert("RGBA").resize((w, h), Image.LANCZOS)).astype(np.float32)
        rgb, a = p[:, :, :3], p[:, :, 3:4] / 255.0
        # clip to canvas
        sx0, sy0 = max(0, x0), max(0, y0)
        sx1, sy1 = min(W, x0 + w), min(H, y0 + h)
        if sx1 <= sx0 or sy1 <= sy0:
            continue
        px0, py0 = sx0 - x0, sy0 - y0
        sl = rgb[py0:py0 + (sy1 - sy0), px0:px0 + (sx1 - sx0)]
        sa = a[py0:py0 + (sy1 - sy0), px0:px0 + (sx1 - sx0)]
        dst = frame[sy0:sy1, sx0:sx1]
        if model == "multiply":
            src = sl * dst / 255.0
        else:
            src = sl
        frame[sy0:sy1, sx0:sx1] = sa * src + (1 - sa) * dst
    return frame


for model in ("multiply", "normal"):
    f = build(model)
    d = np.abs(f - fig)
    print(f"{model:9} whole frame mean {d.mean():6.2f}/255   >25 {(d.max(axis=2) > 25).mean() * 100:5.2f}%   brightness {f.mean():6.1f} (figma {fig.mean():6.1f})")
    Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"/tmp/rebuild_{model}.png")
