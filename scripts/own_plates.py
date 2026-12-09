#!/usr/bin/env python3
"""Build every object plate from the artist's own delivered art, one object per plate.

Why this exists
---------------
The previous plates were recovered from a single composited frame (recover_plates.py).
That reproduces the frame exactly, but it gives pixels to whichever layer happens to be
topmost, so an object can own only part of its own silhouette and borrow the rest from a
neighbour. Hovering then behaves badly: scaling one object drags its neighbours' pixels
along, and scaling a partly-borrowed object leaves the borrowed part behind, because
that part is painted by someone else.

The artist delivered each object as its own opaque plate (drive_assets/home/NN.png) on a
flat ground. Those plates map one-to-one onto the Figma bounding box, which is what the
recovery script already assumes when it resizes them to the rect. So each plate can be
cut out and placed on its own rect, and then every object owns all of its own pixels.

  .venv-img/bin/python scripts/own_plates.py
  .venv-img/bin/python scripts/verify_scene.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "drive_assets", "home")
OBJ = os.path.join(ROOT, "assets", "obj")
W, H = 1728, 985

# Delivered folder number for each object id.
SOURCE = {
    1: "lucrezia-cua", 2: "lucrezia-giay-to", 3: "mai-ca-go", 4: "mai-khan-chang",
    5: "mai-nap-xoong", 6: "lucrezia-bep-ca-rang", 7: "lucrezia-ca",
    8: "lucrezia-lu-nuoc", 9: "lucrezia-luoi-danh-ca", 10: "lucrezia-tien-dong-duong",
    11: "lucrezia-vong", 12: "mai-cay-mahat", 13: "mai-dinh-bua", 14: "mai-muoi",
    15: "mai-ruot-ngua", 16: "mai-mo-neo", 17: "mai-vuon-mini", 18: "mai-non-la",
    19: "lucrezia-nuoc", 20: "mai-loi-ru",
}
BY_ID = {v: k for k, v in SOURCE.items()}


def ground_colour(a):
    """The flat paper colour, measured from the four corners.

    Not every delivery is on white: the door arrives on black. Sampling the corners is
    what makes one rule work for both.
    """
    k = max(2, min(a.shape[0], a.shape[1]) // 20)
    corners = np.concatenate([
        a[:k, :k].reshape(-1, 3), a[:k, -k:].reshape(-1, 3),
        a[-k:, :k].reshape(-1, 3), a[-k:, -k:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def cutout(rgb):
    """Alpha from how far each pixel departs from the paper, colour un-mixed.

    A narrow ramp keeps soft brush edges and faint drop shadows without leaving a white
    fringe. Interior white (the door's panes, salt grains) stays opaque because those
    pixels are enclosed by paint, so alpha is filled by flood from the border.
    """
    a = rgb.astype(np.float32)
    ground = ground_colour(a)
    dist = np.abs(a - ground).max(axis=2)
    lo, hi = 14.0, 44.0
    alpha = np.clip((dist - lo) / (hi - lo), 0.0, 1.0)

    # Un-mix: recover the paint colour from a pixel blended with paper.
    a3 = alpha[:, :, None]
    colour = np.where(a3 > 0.02, (a - ground * (1 - a3)) / np.maximum(a3, 1e-3), a)
    colour = np.clip(colour, 0, 255)

    # Only paper connected to the border is transparent; enclosed white stays.
    try:
        import cv2
        paper = (alpha < 0.06).astype(np.uint8)
        n, lab = cv2.connectedComponents(paper, connectivity=4)
        edge = np.zeros_like(paper)
        for i in range(1, n):
            ys, xs = np.where(lab == i)
            if ys.min() == 0 or xs.min() == 0 or ys.max() == alpha.shape[0] - 1 \
                    or xs.max() == alpha.shape[1] - 1:
                edge[lab == i] = 1
        alpha = np.where(edge == 1, 0.0, alpha)
        alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    except ImportError:
        pass

    return np.dstack([colour, alpha * 255.0]).astype(np.uint8)


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    print(f"{'object':26}{'source':>8}{'rect':>13}{'own%':>8}")
    for o in sorted(scene["objects"], key=lambda o: o["z"]):
        pid = o["id"]
        if pid not in BY_ID:
            print(f"{pid:26}{'MISSING':>8}")
            continue
        num = BY_ID[pid]
        src = Image.open(os.path.join(SRC, f"{num:02d}.png")).convert("RGB")
        bgra = cutout(np.asarray(src))

        w = max(1, round(o["w"] / 100 * W))
        h = max(1, round(o["h"] / 100 * H))
        im = Image.fromarray(bgra, "RGBA").resize((w, h), Image.LANCZOS)

        im.save(os.path.join(OBJ, pid + ".webp"), "WEBP", quality=95, method=6)
        own = (np.asarray(im)[:, :, 3] > 16).mean() * 100
        print(f"{pid:26}{num:>8}{f'{w}x{h}':>13}{own:7.1f}%")


if __name__ == "__main__":
    main()
