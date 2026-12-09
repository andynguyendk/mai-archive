#!/usr/bin/env python3
"""Fill in plates the z-order recovery left blank.

The recovery in recover_plates.py only paints an object where it is the topmost layer.
An object that sits entirely beneath something it overlaps can therefore come out as a
fully transparent plate: the frame still looks right, because whatever is in front
supplies those pixels, but hovering the item reveals nothing.

This repairs those plates in place and touches nothing else. For each blank plate it
walks the same running composite as recover_plates.py, and where no later object paints
it writes the art implied by the frame:

    plate = frame * 255 / beneath

Everywhere a later object does paint it leaves the multiply identity (255), so the
objects in front still recover exactly. The composite is therefore unchanged; only the
plate itself gains its artwork.

  python3 scripts/fill_blank_plates.py
  python3 scripts/verify_scene.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "assets", "obj")
FRAME = "/tmp/fig_69_64.png"
W, H = 1728, 985


def add_alpha(plate):
    """Alpha that hugs the painted shape, so a hover shadow traces the art, not the box."""
    a = np.asarray(plate.convert("RGB"), dtype=np.float32)
    dep = (255.0 - a.min(axis=2)) / 255.0
    alpha = (np.clip(dep * 3.4, 0, 1) ** 0.75) * 255.0
    return Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")


def rect(o):
    x = round(o["x"] / 100 * W)
    y = round(o["y"] / 100 * H)
    return x, y, round(o["w"] / 100 * W), round(o["h"] / 100 * H)


def main():
    frame = np.asarray(Image.open(FRAME).convert("RGB"), dtype=np.float32)
    bg = np.asarray(Image.open(os.path.join(ROOT, "assets", "bg.webp"))
                    .convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)

    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    objs = sorted(scene["objects"], key=lambda o: o["z"])

    def plate_rgb(pid, w, h):
        a = np.asarray(Image.open(os.path.join(OBJ, pid + ".webp"))
                       .convert("RGBA").resize((w, h), Image.LANCZOS), dtype=np.float32)
        al = a[..., 3:4] / 255.0
        return a[..., :3] * al + 255.0 * (1.0 - al)

    # which plates are blank
    blank = []
    for o in objs:
        a = np.asarray(Image.open(os.path.join(OBJ, o["id"] + ".webp")).convert("RGBA"))
        if (a[..., 3] > 10).mean() < 0.05:
            blank.append(o["id"])
    if not blank:
        print("no blank plates")
        return
    print("blank plates:", blank)

    canvas = bg.copy()
    for i, o in enumerate(objs):
        pid = o["id"]
        x, y, w, h = rect(o)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            continue

        beneath = canvas[y0:y1, x0:x1].copy()

        if pid in blank:
            # where a later object paints, stay inert so that object still recovers
            covered = np.zeros((y1 - y0, x1 - x0), dtype=bool)
            for q in objs[i + 1:]:
                qx, qy, qw, qh = rect(q)
                ix0, iy0 = max(x0, qx), max(y0, qy)
                ix1, iy1 = min(x1, qx + qw), min(y1, qy + qh)
                if ix1 <= ix0 or iy1 <= iy0:
                    continue
                qa = np.asarray(Image.open(os.path.join(OBJ, q["id"] + ".webp"))
                                .convert("RGBA").resize((qw, qh), Image.LANCZOS))
                qpaint = qa[..., 3] > 10
                covered[iy0 - y0:iy1 - y0, ix0 - x0:ix1 - x0] |= \
                    qpaint[iy0 - qy:iy1 - qy, ix0 - qx:ix1 - qx]

            plate = np.full((y1 - y0, x1 - x0, 3), 255.0, dtype=np.float32)
            open_ = ~covered
            rec = np.clip(frame[y0:y1, x0:x1] * 255.0 / np.maximum(beneath, 1.0), 0, 255)
            plate[open_] = rec[open_]
            # advance the composite with the plate we just built
            canvas[y0:y1, x0:x1] = np.clip(beneath * plate / 255.0, 0, 255)

            full = np.full((h, w, 3), 255.0, dtype=np.float32)
            full[y0 - y:y1 - y, x0 - x:x1 - x] = plate
            im = add_alpha(Image.fromarray(full.astype(np.uint8)))
            im.save(os.path.join(OBJ, pid + ".webp"), "WEBP", quality=95, method=6)
            ink = (np.asarray(im)[..., 3] > 10).mean() * 100
            print(f"  {pid:26} rebuilt, ink {ink:.1f}%, open {open_.mean()*100:.1f}%")
        else:
            canvas[y0:y1, x0:x1] = np.clip(beneath * plate_rgb(pid, x1 - x0, y1 - y0) / 255.0, 0, 255)

    d = np.abs(canvas - frame).max(2)
    print(f"composite vs Figma frame: mean {d.mean():.2f}/255  >25: {(d > 25).mean()*100:.1f}%")


if __name__ == "__main__":
    main()
