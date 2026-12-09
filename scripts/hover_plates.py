#!/usr/bin/env python3
"""Hover art for every object: the artist's own plate, cut out and trimmed.

The resting plates are recovered from the composited frame, which reproduces Figma
pixel for pixel but hands each object pixels that belong to its neighbours wherever it
is not topmost. That is fine at rest, because the stack adds up to the frame; it is
wrong under hover, where a single object is scaled and carries those borrowed pixels
with it.

So each object also gets a second picture: its own delivered art, paper removed and
trimmed to its painted content, stretched to the object's rect. At rest it is hidden
and the canvas is untouched. On hover the recovered plate fades out and this one fades
in, so the lift shows the object alone.

  .venv-img/bin/python scripts/hover_plates.py
"""
import json
import os

import numpy as np
from PIL import Image
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "drive_assets", "home")
OBJ = os.path.join(ROOT, "assets", "obj")
W, H = 1728, 985

SOURCE = {
    1: "lucrezia-cua", 2: "lucrezia-giay-to", 3: "mai-ca-go", 4: "mai-khan-chang",
    5: "mai-nap-xoong", 6: "lucrezia-bep-ca-rang", 7: "lucrezia-ca",
    8: "lucrezia-lu-nuoc", 9: "lucrezia-luoi-danh-ca", 10: "lucrezia-tien-dong-duong",
    11: "lucrezia-vong", 12: "mai-cay-mahat", 13: "mai-dinh-bua", 14: "mai-muoi",
    15: "mai-ruot-ngua", 16: "mai-mo-neo", 17: "mai-vuon-mini", 18: "mai-non-la",
    19: "lucrezia-nuoc", 20: "mai-loi-ru",
}
BY_ID = {v: k for k, v in SOURCE.items()}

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


def plate_crop(pid):
    """Region of the delivered sheet that the fill shows (ox, oy, sx, sy), 0..1.

    The delivered sheets are 1000x1000 with the art drawn small in the middle, so
    reading the whole sheet shrinks the lift to a fraction of its box. Each fill's
    `imageTransform` names the sub-rectangle that is stretched into the object's rect.
    """
    tree = json.load(open(os.path.join(ROOT, "drive_assets", "figma", "tree-d3.json")))

    def find(n, nid):
        if n.get("id") == nid:
            return n
        for c in n.get("children", []):
            h = find(c, nid)
            if h:
                return h

    for c in find(tree["document"], "69:64")["children"]:
        if RECT_TO_ID.get(c["id"]) != pid:
            continue
        t = ((c.get("fills") or [{}])[0]).get("imageTransform")
        if t:
            return (t[0][2], t[1][2], t[0][0], t[1][1])
        break
    return (0.0, 0.0, 1.0, 1.0)


def ground_of(a):
    k = max(2, min(a.shape[0], a.shape[1]) // 20)
    corners = np.concatenate([
        a[:k, :k].reshape(-1, 3), a[:k, -k:].reshape(-1, 3),
        a[-k:, :k].reshape(-1, 3), a[-k:, -k:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def cutout(rgb):
    """Paper to alpha, colour un-mixed, only border-connected paper removed."""
    a = rgb.astype(np.float32)
    g = ground_of(a)
    dist = np.abs(a - g).max(axis=2)
    alpha = np.clip((dist - 12.0) / (40.0 - 12.0), 0.0, 1.0)
    a3 = alpha[:, :, None]
    colour = np.where(a3 > 0.02, (a - g * (1 - a3)) / np.maximum(a3, 1e-3), a)
    colour = np.clip(colour, 0, 255)

    paper = (alpha < 0.05).astype(np.uint8)
    n, lab = cv2.connectedComponents(paper, connectivity=4)
    edge = np.zeros_like(paper)
    for i in range(1, n):
        ys, xs = np.where(lab == i)
        if ys.min() == 0 or xs.min() == 0 or ys.max() == a.shape[0] - 1 \
                or xs.max() == a.shape[1] - 1:
            edge[lab == i] = 1
    alpha = np.where(edge == 1, 0.0, alpha)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    return np.dstack([colour, alpha * 255.0]).astype(np.uint8)


def trim(bgra, pad=2):
    ys, xs = np.where(bgra[:, :, 3] > 20)
    if not len(xs):
        return bgra
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, bgra.shape[1])
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, bgra.shape[0])
    return bgra[y0:y1, x0:x1]


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    print(f"{'object':26}{'rect':>12}{'own%':>8}")
    for o in sorted(scene["objects"], key=lambda o: o["z"]):
        pid = o["id"]
        if pid not in BY_ID:
            continue
        num = BY_ID[pid]
        src = Image.open(os.path.join(SRC, f"{num:02d}.png")).convert("RGB")
        # Only the sub-rectangle the fill shows, then resize into the box. Reading the
        # whole 1000px sheet shrank tight-cropped art to a smudge in the middle.
        ox, oy, sx, sy = plate_crop(pid)
        if (ox, oy, sx, sy) != (0.0, 0.0, 1.0, 1.0):
            cw, ch = src.size
            src = src.crop((round(ox * cw), round(oy * ch),
                            round((ox + sx) * cw), round((oy + sy) * ch)))
        bgra = trim(cutout(np.asarray(src)))

        w = max(1, round(o["w"] / 100 * W))
        h = max(1, round(o["h"] / 100 * H))
        im = Image.fromarray(bgra, "RGBA").resize((w, h), Image.LANCZOS)
        im.save(os.path.join(OBJ, pid + ".hover.webp"), "WEBP", quality=92, method=6)
        print(f"{pid:26}{f'{w}x{h}':>12}{(np.asarray(im)[:, :, 3] > 16).mean() * 100:7.1f}%")


if __name__ == "__main__":
    main()
