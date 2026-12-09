#!/usr/bin/env python3
"""Refit one object's plates into a differently shaped box without distorting them.

Needed when the design file changes an object's rectangle but no new artwork comes with
it — the normal path (recover_plates.py) would stretch or bake whatever the layer now
holds. Fit the art by width, centre it, and leave the rest transparent: transparent is
the multiply identity, so the empty part of the box contributes nothing to the painting.

  .venv-img/bin/python scripts/refit_plate.py lucrezia-nuoc
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1728, 985


def letterbox(src, w, h):
    im = Image.open(src).convert("RGBA")
    f = min(w / im.width, h / im.height)
    im = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    out.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def main():
    pid = sys.argv[1]
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    o = next(x for x in scene["objects"] if x["id"] == pid)
    w = max(1, round(o["w"] / 100 * W))
    h = max(1, round(o["h"] / 100 * H))
    obj = os.path.join(ROOT, "assets", "obj")
    for name in (f"{pid}.webp", f"{pid}.hover.webp"):
        p = os.path.join(obj, name)
        if not os.path.exists(p):
            print(f"  no {name}")
            continue
        letterbox(p, w, h).save(p, "WEBP", quality=95, method=6, exact=True)
        print(f"  {name} -> {w}x{h}")


if __name__ == "__main__":
    main()
