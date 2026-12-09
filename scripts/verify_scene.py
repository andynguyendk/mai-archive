#!/usr/bin/env python3
"""Composite content/scene.json the way the page does and diff against Figma.

The browser applies, for each object: the plate stretched into its percentage rect,
rotated about the centre, multiplied into what is underneath, weighted by the plate's
alpha and the node opacity. This mirrors that rule for rule, so an error in a
coordinate, a crop or an opacity shows up as a number instead of an opinion.

  python3 scripts/verify_scene.py
  python3 scripts/verify_scene.py --png out.png
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = "/tmp/fig_69_64.png"          # Figma's own render of the frame, 1728x985
W, H = 1728, 985


def main():
    if not os.path.exists(REF):
        raise SystemExit(f"missing {REF}: fetch it with scripts/from_figma.py")
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    ref = Image.open(REF).convert("RGB").resize((W, H), Image.LANCZOS)
    bg = Image.open(os.path.join(ROOT, "assets", "bg.webp")).convert("RGB").resize((W, H), Image.LANCZOS)
    canvas = bg.copy()

    for o in sorted(scene["objects"], key=lambda o: o["z"]):
        p = os.path.join(ROOT, "assets", "obj", o["id"] + ".webp")
        if not os.path.exists(p):
            print(f"  ! {o['id']}: missing plate")
            continue
        x0 = round(o["x"] / 100 * W)
        y0 = round(o["y"] / 100 * H)
        w = max(1, round(o["w"] / 100 * W))
        h = max(1, round(o["h"] / 100 * H))
        plate = Image.open(p).convert("RGBA").resize((w, h), Image.LANCZOS)
        if o.get("rot"):
            # CSS rotates clockwise; PIL rotates counter-clockwise for positive angles.
            plate = plate.rotate(-o["rot"], resample=Image.BICUBIC, expand=False)
        a = np.asarray(plate.split()[3], dtype=np.float32) / 255.0 * o.get("opacity", 1.0)
        base = np.asarray(canvas.crop((x0, y0, x0 + w, y0 + h)), dtype=np.float32)
        plate_rgb = np.asarray(plate.convert("RGB"), dtype=np.float32)
        # The plates now carry their paper tint baked in and are transparent where there is
        # no paint, so the browser draws them with plain alpha compositing. Modelling
        # multiply here would be scoring a composition the page no longer performs.
        comp = base * (1 - a[..., None]) + plate_rgb * a[..., None]
        canvas.paste(Image.fromarray(comp.round().clip(0, 255).astype(np.uint8)), (x0, y0))

    if "--png" in sys.argv:
        dst = sys.argv[sys.argv.index("--png") + 1]
        canvas.save(dst)
        print(f"wrote {dst}")

    d = np.abs(np.asarray(canvas, dtype=np.float32) - np.asarray(ref, dtype=np.float32)).max(2)
    print(f"whole frame: mean {d.mean():.2f}/255   >25: {(d > 25).mean() * 100:.1f}%")

    print(f"\n{'object':24}{'mean':>7}{'>25':>8}")
    rows = []
    for o in scene["objects"]:
        x0 = round(o["x"] / 100 * W); y0 = round(o["y"] / 100 * H)
        w = max(2, round(o["w"] / 100 * W)); h = max(2, round(o["h"] / 100 * H))
        box = d[max(0, y0):min(H, y0 + h), max(0, x0):min(W, x0 + w)]
        if box.size == 0:
            continue
        rows.append(((box > 25).mean() * 100, box.mean(), o["id"]))
    for bad, mean, pid in sorted(rows, reverse=True):
        flag = "  <-- off" if bad > 20 else ""
        print(f"{pid:24}{mean:7.1f}{bad:7.1f}%{flag}")


if __name__ == "__main__":
    main()
