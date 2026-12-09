#!/usr/bin/env python3
"""Turn the delivered HOME-*.png object plates into transparent cutouts.

The illustrator delivered them as 1000x1000 (or 800x800) canvases on opaque white,
which cannot sit on the painting. This removes the paper, keeps interior white
(the door's window panes, the salt grains), trims to content and exports lossless
WebP at display resolution.

Run: .venv-img/bin/python scripts/cutouts.py
"""
import glob
import os

import cv2
import numpy as np

SRC = "drive_assets/home"
OUT = "assets/obj"
MAX_EDGE = 900

# Item folder number -> scene id. Folder numbering is Mai's, see the handoff note.
IDS = {
    1: "lucrezia-cua",
    2: "lucrezia-giay-to",
    3: "mai-ca-go",
    4: "mai-khan-chang",
    5: "mai-nap-xoong",
    6: "lucrezia-bep-ca-rang",
    7: "lucrezia-ca",
    8: "lucrezia-lu-nuoc",
    9: "lucrezia-luoi-danh-ca",
    10: "lucrezia-tien-dong-duong",
    11: "lucrezia-vong",
    12: "mai-cay-mahat",
    13: "mai-dinh-bua",
    14: "mai-muoi",
    15: "mai-ruot-ngua",
    16: "mai-mo-neo",
    17: "mai-vuon-mini",
    18: "mai-non-la",
    19: "lucrezia-nuoc",
    20: "mai-loi-ru",
}


def paper_to_alpha(img):
    """Alpha from how far each pixel is from the paper colour.

    Paper is nearly white but not exactly 255, and the plates have soft brush
    edges and faint drop shadows. A hard threshold leaves a white fringe, and a
    wide ramp keeps the shadow as a grey halo. So: ramp alpha over a narrow band,
    then erode one pixel off the alpha edge, which removes the rim of paper-tinted
    pixels that the eye reads as a halo.
    """
    rgb = img[:, :, :3].astype(np.float32)
    dist = (255.0 - rgb).max(axis=2)
    lo, hi = 16.0, 46.0                     # paper and its shadow .. solid ink
    alpha = np.clip((dist - lo) / (hi - lo), 0.0, 1.0)
    # un-mix: pull edge pixels back toward their own colour so no white halo
    a3 = alpha[:, :, None]
    colour = np.where(a3 > 0.02, (rgb - 255.0 * (1 - a3)) / np.maximum(a3, 1e-3), rgb)
    colour = np.clip(colour, 0, 255)
    a8 = (alpha * 255.0).astype(np.uint8)
    # erode the alpha matte by one pixel, then a 1px feather so edges stay soft
    a8 = cv2.erode(a8, np.ones((3, 3), np.uint8), iterations=1)
    a8 = cv2.GaussianBlur(a8, (3, 3), 0)
    return np.dstack([colour, a8]).astype(np.uint8)


def flood_alpha(bgra):
    """Alpha only for regions connected to the border.

    Keeps enclosed white (door panes, gaps between salt grains) opaque, which the
    distance ramp alone would punch through.
    """
    h, w = bgra.shape[:2]
    paper = (bgra[:, :, 3] < 40).astype(np.uint8)
    n, lab = cv2.connectedComponents(paper, connectivity=4)
    keep = np.zeros((h, w), np.uint8)
    for i in range(1, n):
        ys, xs = np.where(lab == i)
        if ys.min() == 0 or xs.min() == 0 or ys.max() == h - 1 or xs.max() == w - 1:
            keep[lab == i] = 1
    # only the paper touching the border is transparent; interior white stays
    bgra[:, :, 3] = np.where(keep == 1, 0, bgra[:, :, 3])
    return bgra


def trim(bgra, pad=6):
    a = bgra[:, :, 3]
    ys, xs = np.where(a > 8)
    if not len(xs):
        return bgra
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, bgra.shape[1])
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, bgra.shape[0])
    return bgra[y0:y1, x0:x1]


def main():
    os.makedirs(OUT, exist_ok=True)
    for path in sorted(glob.glob(f"{SRC}/*.png")):
        num = int(os.path.basename(path)[:2])
        sid = IDS[num]
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None:
            print(f"{num:2d} {sid:24s} unreadable, skipped")
            continue
        if img.shape[2] == 4:
            # already cut by the illustrator: trust it, just trim and scale
            bgra = img
        else:
            bgra = flood_alpha(paper_to_alpha(img))
        bgra = trim(bgra)

        h, w = bgra.shape[:2]
        if max(h, w) > MAX_EDGE:
            s = MAX_EDGE / max(h, w)
            bgra = cv2.resize(bgra, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)

        dest = f"{OUT}/{sid}.webp"
        cv2.imwrite(dest, bgra, [cv2.IMWRITE_WEBP_QUALITY, 92])
        cover = (bgra[:, :, 3] > 8).mean() * 100
        print(f"{num:2d} {sid:24s} {bgra.shape[1]:4d}x{bgra.shape[0]:<4d} {cover:5.1f}% ink  "
              f"{os.path.getsize(dest)//1024:4d} KB")


if __name__ == "__main__":
    main()
