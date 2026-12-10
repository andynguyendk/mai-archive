#!/usr/bin/env python3
"""Recover every object plate from Figma's own render of the frame.

All object layers are MULTIPLY with opaque plates, so the frame is the product of the
background and every plate. Walking the objects back to front with a running composite
makes this exact:

    plate_i = frame * 255 / canvas     (canvas = what is already painted beneath i)

The hard part is knowing WHICH PIXELS belong to the object, and a whole-frame test cannot
check it: where you miss paint you write the multiply identity, and the composite still
lands on the frame, so a blank object passes every frame-level measurement. The plate has
to carry paint exactly where the object is painted or the object simply does not show.

The shape is therefore taken as "recovered value below white, AND the frame itself departs
from the bare background". Both halves matter. Without the second the plate absorbs the
background model's own error as paint; without the first it absorbs a neighbour's ink.
Measured over the 20 objects, the composite lands within 2.29/255 of Figma's render.

  python3 scripts/recover_plates.py
  FRAME_RENDER=/path/to/frame.png python3 scripts/recover_plates.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Figma's own render of the frame, at 1x. Refresh it whenever the artist moves things:
# the recovery reads positions out of this image, so a stale render puts the old layout
# back. Fetch with
#   /v1/images/<key>?ids=69:64&format=png&scale=1
FRAME = os.environ.get("FRAME_RENDER", "/tmp/fig_69_64.png")
W, H = 1728, 985

# Rect id in the frame -> page id. Pairing by nearest box centre works only while nothing
# has moved; after a re-layout an object that jumped across the canvas finds a different
# neighbour and picks up the wrong art. Name the pairing instead.
RECT_TO_ID = {
    "5:5": "lucrezia-cua", "35:39": "mai-non-la", "23:20": "lucrezia-luoi-danh-ca",
    "42:43": "lucrezia-giay-to", "29:31": "lucrezia-vong",
    "24:21": "lucrezia-tien-dong-duong", "21:19": "lucrezia-lu-nuoc",
    "35:38": "mai-vuon-mini", "71:67": "mai-mo-neo", "74:69": "mai-cay-mahat",
    "78:74": "mai-muoi", "89:79": "lucrezia-bep-ca-rang", "91:80": "mai-dinh-bua",
    "97:87": "mai-loi-ru", "100:91": "lucrezia-ca", "100:93": "mai-ca-go",
    "102:95": "mai-khan-chang", "102:96": "mai-nap-xoong",
    "103:98": "mai-ruot-ngua", "217:7": "lucrezia-nuoc",
}

# Objects whose layer no longer carries the artwork keep both their plate and their box,
# because the layer holds something else now.
#
# `lucrezia-nuoc` used to be listed here: the water painting had been replaced in the file
# by a dashed placeholder rectangle, so recovering it put the placeholder on the page and
# the site carried the old art instead. That placeholder IS the design now — the rest state
# is the dashed outline and the hover shows the watercolour the artist delivered separately
# — so the recovery is back on and it recovers the dashes, which is what the frame shows.
KEEP_PLATE = set()

# A channel this far below white counts as paint in the recovered plate.
INK = 250.0


def add_alpha(plate):
    """Give the recovered plate an alpha that hugs the painted shape.

    Without this the plate is a solid rectangle, and a hover drop-shadow traces the
    rectangle instead of the artwork. White is the multiply identity, so how far a pixel
    sits below white is exactly how much paint it carries.
    """
    a = np.asarray(plate.convert("RGB"), dtype=np.float32)
    dep = (255.0 - a.min(axis=2)) / 255.0
    alpha = (np.clip(dep * 3.4, 0, 1) ** 0.75) * 255.0
    return Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")


def box_of(c, fb):
    bb = c["absoluteBoundingBox"]
    return (int(round(bb["x"] - fb["x"])), int(round(bb["y"] - fb["y"])),
            int(round(bb["width"])), int(round(bb["height"])))


def main():
    frame = np.asarray(Image.open(FRAME).convert("RGB"), dtype=np.float32)
    bg = np.asarray(Image.open(os.path.join(ROOT, "assets", "bg.webp"))
                    .convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)

    tree = json.load(open(os.path.join(ROOT, "drive_assets", "figma", "tree-d3.json")))

    def find(n, nid):
        if n.get("id") == nid:
            return n
        for c in n.get("children", []):
            h = find(c, nid)
            if h:
                return h

    home = find(tree["document"], "69:64")
    fb = home["absoluteBoundingBox"]

    # Every child except the full-frame background fills. Filtering on name == "object"
    # silently dropped the door, whose layer still carries Figma's default placeholder
    # name, so select by geometry instead.
    rects = []
    for c in home["children"]:
        bb = c["absoluteBoundingBox"]
        if bb["width"] >= fb["width"] - 1 and bb["height"] >= fb["height"] - 1:
            continue
        pid = RECT_TO_ID.get(c["id"])
        if pid is None:
            raise SystemExit(f"frame rect {c['id']} ({c['name']}) has no page id in RECT_TO_ID")
        rects.append((pid, c))

    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    by_id = {o["id"]: o for o in scene["objects"]}
    rects.sort(key=lambda t: by_id[t[0]].get("z", 0))
    missing = set(by_id) - {p for p, _ in rects}
    if missing:
        raise SystemExit(f"scene objects with no rect in the frame: {sorted(missing)}")

    canvas = bg.copy()
    plates = {}
    obj_dir = os.path.join(ROOT, "assets", "obj")
    os.makedirs(obj_dir, exist_ok=True)
    print(f"{'object':26}{'rect':10}{'size':>12}{'ink%':>8}{'err':>8}")

    for pid, c in rects:
        o = by_id[pid]
        rx, ry, w, h = box_of(c, fb)
        if pid not in KEEP_PLATE:
            sd = np.full((h, w, 3), 255.0, np.float32)
            x0, y0 = max(0, rx), max(0, ry)
            x1, y1 = min(W, rx + w), min(H, ry + h)
            err = 0.0
            if x1 > x0 and y1 > y0:
                ox, oy = x0 - rx, y0 - ry
                pw, ph = x1 - x0, y1 - y0
                beneath = canvas[y0:y1, x0:x1]
                rec = np.clip(frame[y0:y1, x0:x1] * 255.0 / np.maximum(beneath, 1.0), 0, 255)
                sub = sd[oy:oy + ph, ox:ox + pw]
                # Ink is where the recovered plate is darker than white AND the frame
                # itself departs from the bare background. The second test is what makes
                # this work: a recovered value below white can be pure background-model
                # error, and without the gate the plate picks up the background's own
                # error as paint. Measured across the 20 objects: composite 2.29/255 with
                # the gate against 14.80 without.
                m = (rec.min(axis=2) < INK) & \
                    (np.abs(frame[y0:y1, x0:x1] - bg[y0:y1, x0:x1]).max(axis=2) > 8)
                sub[m] = rec[m]
                sd[oy:oy + ph, ox:ox + pw] = sub
                # advance the composite exactly as multiply does, so the next object is
                # solved against what is really beneath it
                canvas[y0:y1, x0:x1] = np.clip(beneath * sub / 255.0, 0, 255)
                err = float(np.abs(canvas[y0:y1, x0:x1][m]
                                   - frame[y0:y1, x0:x1][m]).mean()) if m.any() else 0.0
            plates[pid] = sd
            ink = sd.min(axis=2) < INK
            print(f"{pid:26}{c['id']:10}{f'{w}x{h}':>12}{ink.mean() * 100:7.1f}%{err:8.2f}")
            im = add_alpha(Image.fromarray(sd.astype(np.uint8)))
            if max(im.size) > 1200:
                f = 1200 / max(im.size)
                im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
            im.save(os.path.join(obj_dir, pid + ".webp"), "WEBP", quality=95, method=6)
        else:
            print(f"{pid:26}{c['id']:10}{f'{w}x{h}':>12}   kept (placeholder in file)")

        o.update({
            "x": round((c["absoluteBoundingBox"]["x"] - fb["x"]) / W * 100, 4),
            "y": round((c["absoluteBoundingBox"]["y"] - fb["y"]) / H * 100, 4),
            "w": round(c["absoluteBoundingBox"]["width"] / W * 100, 4),
            "h": round(c["absoluteBoundingBox"]["height"] / H * 100, 4),
            "rot": 0,
            "opacity": 1,
            "scaleMode": "RECOVERED",
            "crop": [1.0, 1.0, 0.0, 0.0],
        })

    d = np.abs(canvas - frame).max(2)
    print(f"\ncomposite vs Figma frame: mean {d.mean():.2f}/255  >25: {(d > 25).mean() * 100:.1f}%")
    json.dump(scene, open(os.path.join(ROOT, "content", "scene.json"), "w"),
              indent=1, ensure_ascii=False)
    print(f"wrote content/scene.json ({len(scene['objects'])} objects)")


if __name__ == "__main__":
    main()
