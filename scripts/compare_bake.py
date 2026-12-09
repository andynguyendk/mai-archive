"""Can we drop mix-blend-mode entirely by baking the paper tint into each plate?

If a plate stores `plate * paper` instead of `plate`, drawing it with plain normal
blending over the paper base reproduces exactly what multiply produces, while the
transparent parts let the painting through on their own. Weekly test against Figma.
"""
import json

import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
W, H = 1728, 985
sc = json.load(open(f"{ROOT}/content/scene.json"))
fig = np.asarray(Image.open("/tmp/fig_69_64.png").convert("RGB")).astype(np.float32)
bg = np.asarray(Image.open(f"{ROOT}/assets/bg.webp").convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32)


def build(bake):
    frame = bg.copy()
    for o in sorted(sc["objects"], key=lambda x: x["z"]):
        pid = o["id"]
        x0 = int(round(o["x"] / 100 * W))
        y0 = int(round(o["y"] / 100 * H))
        w = max(1, int(round(o["w"] / 100 * W)))
        h = max(1, int(round(o["h"] / 100 * H)))
        p = np.asarray(Image.open(f"{ROOT}/assets/obj/{pid}.webp").convert("RGBA").resize((w, h), Image.LANCZOS)).astype(np.float32)
        rgb, a = p[:, :, :3], p[:, :, 3:4] / 255.0
        sx0, sy0 = max(0, x0), max(0, y0)
        sx1, sy1 = min(W, x0 + w), min(H, y0 + h)
        if sx1 <= sx0 or sy1 <= sy0:
            continue
        px0, py0 = sx0 - x0, sy0 - y0
        sl = rgb[py0:py0 + (sy1 - sy0), px0:px0 + (sx1 - sx0)]
        sa = a[py0:py0 + (sy1 - sy0), px0:px0 + (sx1 - sx0)]
        dst = frame[sy0:sy1, sx0:sx1]
        if bake:
            # tint the plate by the paper it sits on, then draw it normally
            src = sl * bg[sy0:sy1, sx0:sx1] / 255.0
            frame[sy0:sy1, sx0:sx1] = sa * src + (1 - sa) * dst
        else:
            frame[sy0:sy1, sx0:sx1] = sa * (sl * dst / 255.0) + (1 - sa) * dst
    return frame


for name, bake in (("multiply (current)", False), ("baked tint, normal blend", True)):
    f = build(bake)
    d = np.abs(f - fig)
    print(f"{name:28} mean {d.mean():6.2f}/255  >25 {(d.max(axis=2) > 25).mean() * 100:5.2f}%  bright {f.mean():6.1f} (figma {fig.mean():6.1f})")
    Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save("/tmp/baked_%s.png" % ("normal" if bake else "mult"))
