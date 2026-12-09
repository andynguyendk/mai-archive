#!/usr/bin/env python3
"""Make hover plates for objects the frame recovery left blank.

An object that sits entirely beneath another can recover to a fully transparent plate.
The page still looks right, because the object in front supplies those pixels, but the
item has nothing of its own to show.

For those objects the only honest source of their own artwork is Figma's node export,
which renders the layer on its own. It arrives opaque on white paper, so alpha is taken
from how far each pixel departs from white: white is the multiply identity, so the paper
falls away and only the painted shape carries.

  python3 scripts/node_plates.py [ids...]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "assets", "obj")
RENDERS = "/tmp/noderenders"

# Folder number of each object in the artist's delivery, for the painted-shape mask.
SOURCE = {
    "lucrezia-cua": 1, "lucrezia-giay-to": 2, "mai-ca-go": 3, "mai-khan-chang": 4,
    "mai-nap-xoong": 5, "lucrezia-bep-ca-rang": 6, "lucrezia-ca": 7,
    "lucrezia-lu-nuoc": 8, "lucrezia-luoi-danh-ca": 9, "lucrezia-tien-dong-duong": 10,
    "lucrezia-vong": 11, "mai-cay-mahat": 12, "mai-dinh-bua": 13, "mai-muoi": 14,
    "mai-ruot-ngua": 15, "mai-mo-neo": 16, "mai-vuon-mini": 17, "mai-non-la": 18,
    "lucrezia-nuoc": 19, "mai-loi-ru": 20,
}


def build(pid, w, h):
    node = Image.open(os.path.join(RENDERS, pid + ".png")).convert("RGB").resize((w, h), Image.LANCZOS)
    a = np.asarray(node, dtype=np.float32)

    # The painted shape, from the artist's own plate: the ground is measured from the
    # corners because it is not always white (the door arrives on black).
    delivery = Image.open(os.path.join(ROOT, "drive_assets", "home",
                                      f"{SOURCE[pid]:02d}.png")).convert("RGB").resize((w, h), Image.LANCZOS)
    d = np.asarray(delivery, dtype=np.float32)
    k = max(2, min(w, h) // 20)
    corners = np.concatenate([
        d[:k, :k].reshape(-1, 3), d[:k, -k:].reshape(-1, 3),
        d[-k:, :k].reshape(-1, 3), d[-k:, -k:].reshape(-1, 3),
    ])
    ground = np.median(corners, axis=0)
    shape = (np.abs(d - ground).max(axis=2) / 255.0) > 0.10

    # Pixels where the node render itself is blank are paper, not paint, even if the
    # delivery has ink there (the delivery is a loose plate, the node is the placed art).
    paint = ((255.0 - a.min(axis=2)) / 255.0) > 0.06
    keep = shape & paint

    # Binary alpha, then coerce the plate to white wherever it is not kept. A cascaded
    # alpha (the soft ramp used for the delivered plates) blends part of the paper back
    # in, so the multiply no longer reproduces the frame and the region drifts. With 255
    # or 0 the plate is either exactly the recovered art or exactly the identity.
    alpha = np.where(keep, 255.0, 0.0)
    rgb = np.where(keep[..., None], a, 255.0)
    out = np.dstack([rgb, alpha]).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), keep.mean() * 100


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    ids = sys.argv[1:]
    if not ids:
        ids = [o["id"] for o in scene["objects"]
               if (np.asarray(Image.open(os.path.join(OBJ, o["id"] + ".webp"))
                              .convert("RGBA"))[..., 3] > 10).mean() < 0.05]
    for pid in ids:
        o = [q for q in scene["objects"] if q["id"] == pid][0]
        w = round(o["w"] / 100 * 1728)
        h = round(o["h"] / 100 * 985)
        im, ink = build(pid, w, h)
        im.save(os.path.join(OBJ, pid + ".webp"), "WEBP", quality=95, method=6, exact=True)
        print(f"  {pid:26} {w}x{h}  ink {ink:.1f}%")


if __name__ == "__main__":
    main()
