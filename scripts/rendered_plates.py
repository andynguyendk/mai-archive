#!/usr/bin/env python3
"""Render each object as the frame actually draws it: Figma's own imageTransform.

The artist's delivery (drive_assets/home/NN.png) is a 1000px canvas with the object
painted somewhere inside it. Figma does not show the whole canvas: each layer carries a
`fills[0].imageTransform`, a 2x3 matrix in normalised image space,

    x_img = a*u + b*v + c
    y_img = d*u + e*v + f

where (u, v) runs over the layer's bounding box. So the visible part of the delivery is
the sub-rectangle (c .. a+c, f .. e+f), stretched to fill the box, and the layer's
`rotation` is then applied about the box centre.

That is the difference between a flat cut-out and what the painting shows: the painting
sees a crop of the delivery, squashed into a different aspect and tilted. Reproducing
the two steps gives art that sits exactly as the frame draws it, while still being the
artist's own work with the graph paper removed.

Alpha comes from the delivery's own paper: near-white is the multiply identity, so it
carries no ink. Interior whites (the salt grains, a page) stay opaque because they are
enclosed by paint, not connected to the border.
"""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "drive_assets", "home")
OBJ = os.path.join(ROOT, "assets", "obj")
FIG = os.path.join(ROOT, "drive_assets", "figma", "tree-d3.json")
IDS = "/tmp/node_ids.json"
W, H = 1728, 985


def figma_nodes():
    fig = json.load(open(FIG))
    nodes = {}

    def walk(n):
        nodes[n["id"]] = n
        for c in n.get("children", []):
            walk(c)

    walk(fig["document"])
    return nodes


def paper_alpha(rgb):
    """Alpha that keeps only ink: border-connected paper is punched out."""
    a = rgb.astype(np.float32)
    g = np.median(np.concatenate([
        a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3),
        a[-8:, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3)]), axis=0)
    dep = np.abs(a - g).max(axis=2)
    alpha = (np.clip((dep - 6.0) / 26.0, 0.0, 1.0) * 255).astype(np.uint8)

    paper = (alpha < 12).astype(np.uint8)
    n, lab = cv2.connectedComponents(paper, connectivity=4)
    for i in range(1, n):
        ys, xs = np.where(lab == i)
        if (ys.min() == 0 or xs.min() == 0
                or ys.max() == paper.shape[0] - 1 or xs.max() == paper.shape[1] - 1):
            alpha[lab == i] = 0
    return alpha


def build(pid, node, w, h):
    num = SOURCE[pid]
    im = Image.open(os.path.join(SRC, "%02d.png" % num)).convert("RGB")
    rgb = np.asarray(im)
    ih, iw = rgb.shape[:2]

    f = node["fills"][0]
    it = f.get("imageTransform") or [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    (a, b, c), (d, e, g) = it

    # The visible sub-rectangle of the delivery, in delivery pixels.
    x0, x1 = c * iw, (a + c) * iw
    y0, y1 = g * ih, (e + g) * ih
    x0, x1 = np.clip([x0, x1], 0, iw)
    y0, y1 = np.clip([y0, y1], 0, ih)
    if x1 - x0 < 2 or y1 - y0 < 2:
        raise SystemExit("%s: empty crop %.2f %.2f %.2f %.2f" % (pid, x0, x1, y0, y1))

    crop = Image.fromarray(rgb).crop((int(round(x0)), int(round(y0)),
                                      int(round(x1)), int(round(y1))))
    alpha = Image.fromarray(paper_alpha(np.asarray(crop)))

    # Stretch the crop to the layer box, then rotate about its centre, which is what
    # Figma does with scaleMode STRETCH plus the layer's rotation field.
    crop = crop.resize((w, h), Image.LANCZOS)
    alpha = alpha.resize((w, h), Image.LANCZOS)
    rgba = Image.merge("RGBA", (*crop.split(), alpha))

    rot = node.get("rotation", 0.0) or 0.0
    if abs(rot) > 1e-6:
        # Pad so the rotated corners are not clipped.
        diag = int(np.ceil(np.hypot(w, h)))
        canvas = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
        canvas.paste(rgba, ((diag - w) // 2, (diag - h) // 2))
        canvas = canvas.rotate(-rot, resample=Image.BICUBIC, center=(diag / 2, diag / 2))
        rgba = canvas.crop(((diag - w) // 2, (diag - h) // 2,
                            (diag - w) // 2 + w, (diag - h) // 2 + h))
    return rgba


SOURCE = {
    "lucrezia-cua": 1, "lucrezia-giay-to": 2, "mai-ca-go": 3, "mai-khan-chang": 4,
    "mai-nap-xoong": 5, "lucrezia-bep-ca-rang": 6, "lucrezia-ca": 7,
    "lucrezia-lu-nuoc": 8, "lucrezia-luoi-danh-ca": 9, "lucrezia-tien-dong-duong": 10,
    "lucrezia-vong": 11, "mai-cay-mahat": 12, "mai-dinh-bua": 13, "mai-muoi": 14,
    "mai-ruot-ngua": 15, "mai-mo-neo": 16, "mai-vuon-mini": 17, "mai-non-la": 18,
    "lucrezia-nuoc": 19, "mai-loi-ru": 20,
}


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    nodes = figma_nodes()
    ids = json.load(open(IDS))
    print("%-24s%12s%8s%8s" % ("object", "rect", "rot", "opaque"))
    for o in sorted(scene["objects"], key=lambda x: x["z"]):
        pid = o["id"]
        nid = ids.get(pid)
        if not nid or nid not in nodes:
            print("%-24s  no figma node" % pid)
            continue
        w = max(1, round(o["w"] / 100 * W))
        h = max(1, round(o["h"] / 100 * H))
        img = build(pid, nodes[nid], w, h)
        img.save(os.path.join(OBJ, pid + ".rendered.webp"), "WEBP", quality=92, method=6)
        a = np.asarray(img)
        print("%-24s%12s%8.2f%7.1f%%" % (pid, "%dx%d" % (w, h),
                                         nodes[nid].get("rotation", 0) or 0,
                                         (a[:, :, 3] > 16).mean() * 100))


if __name__ == "__main__":
    main()
