#!/usr/bin/env python3
"""Fit flat delivery art -> the pose the painting actually shows.

Geometry source: the recovered plate (assets/obj/<id>.webp). That file is the object cut
out of the composited frame, so its silhouette is exactly the shape the painting shows,
rotation and stretch included, and it carries no graph paper.

The delivery (drive_assets/home/NN.png) is the same art axis-aligned on blank paper.

So: estimate the affine that takes the delivery's silhouette onto the recovered plate's
silhouette, then apply that affine to the clean delivery art. The result is the artist's
own art, in the pose the painting uses, with no grid and no borrowed neighbour pixels.

Three objects recover to a blank plate because they sit entirely beneath a neighbour.
For those the silhouette comes from Figma's node render instead.
"""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "drive_assets", "home")
OBJ = os.path.join(ROOT, "assets", "obj")
RENDERS = "/tmp/noderenders"

SOURCE = {
    "lucrezia-cua": 1, "lucrezia-giay-to": 2, "mai-ca-go": 3, "mai-khan-chang": 4,
    "mai-nap-xoong": 5, "lucrezia-bep-ca-rang": 6, "lucrezia-ca": 7,
    "lucrezia-lu-nuoc": 8, "lucrezia-luoi-danh-ca": 9, "lucrezia-tien-dong-duong": 10,
    "lucrezia-vong": 11, "mai-cay-mahat": 12, "mai-dinh-bua": 13, "mai-muoi": 14,
    "mai-ruot-ngua": 15, "mai-mo-neo": 16, "mai-vuon-mini": 17, "mai-non-la": 18,
    "lucrezia-nuoc": 19, "mai-loi-ru": 20,
}


def ink_mask(rgb, thr=236, blur=5):
    g = cv2.cvtColor(np.asarray(rgb.convert("RGB")), cv2.COLOR_RGB2GRAY)
    g = cv2.GaussianBlur(g, (blur, blur), 0)
    m = (g < thr).astype(np.uint8)
    # keep the largest blob: the object itself, not stray specks
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return m
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return (lab == i).astype(np.uint8)


def tight(rgb):
    """Mask of the object, cropped to its bounding box, with its offset."""
    m = ink_mask(rgb)
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None, None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return m[y0:y1, x0:x1], (x0, y0, x1 - x0, y1 - y0)


def moments(m):
    mu = cv2.moments(m, binaryImage=True)
    if mu["m00"] < 30:
        return None
    c = np.array([mu["m10"] / mu["m00"], mu["m01"] / mu["m00"]])
    C = np.array([[mu["mu20"], mu["mu11"]], [mu["mu11"], mu["mu02"]]]) / mu["m00"]
    return c, C


def sqrtm(C):
    w, V = np.linalg.eigh(C)
    return V @ np.diag(np.sqrt(np.maximum(w, 1e-9))) @ V.T


def fit(src_mask, dst_mask):
    """Affine taking src_mask onto dst_mask, both already cropped."""
    S, T = moments(src_mask), moments(dst_mask)
    if S is None or T is None:
        return None, 0.0
    (cs, Cs), (ct, Ct) = S, T
    St, Ss = sqrtm(Ct), sqrtm(Cs)
    best, score = None, -1.0
    for ang in (0, 90, 180, 270):
        R = np.array([[np.cos(np.radians(ang)), -np.sin(np.radians(ang))],
                      [np.sin(np.radians(ang)), np.cos(np.radians(ang))]])
        for flip in (False, True):
            Q = R @ (np.diag([1.0, -1.0]) if flip else np.eye(2))
            A = St @ Q @ np.linalg.inv(Ss)
            t = ct - A @ cs
            M = np.column_stack([A, t]).astype(np.float32)
            if np.linalg.det(A) <= 0.02:
                continue
            w = cv2.warpAffine(src_mask * 255, M, (dst_mask.shape[1], dst_mask.shape[0]),
                               flags=cv2.INTER_NEAREST) > 127
            d = dst_mask.astype(bool)
            iou = np.logical_or(w, d).sum()
            iou = np.logical_and(w, d).sum() / max(1, iou)
            if iou > score:
                best, score = M, float(iou)
    if best is None:
        return None, 0.0
    # Polish against the masks themselves; ECC likes soft edges.
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-7)
    try:
        cc, refined = cv2.findTransformECC(
            cv2.GaussianBlur(dst_mask.astype(np.float32), (5, 5), 0),
            cv2.GaussianBlur(src_mask.astype(np.float32), (5, 5), 0),
            best, cv2.MOTION_AFFINE, crit, None, 5)
        if cc > 0.6:
            best = refined.astype(np.float32)
            score = cc
    except cv2.error:
        pass
    return best, score


def build(pid, w, h):
    delivery = Image.open(os.path.join(SRC, "%02d.png" % SOURCE[pid])).convert("RGBA")
    src_mask, src_box = tight(delivery)
    if src_mask is None:
        raise SystemExit(pid + ": empty delivery")

    plate_path = os.path.join(OBJ, pid + ".webp")
    plate = Image.open(plate_path).convert("RGBA")
    dst_mask, dst_box = tight(plate)

    geom_from = "plate"
    if dst_mask is None or dst_mask.sum() < 200:
        node = Image.open(os.path.join(RENDERS, pid + ".png")).convert("RGB").resize(
            plate.size, Image.LANCZOS)
        dst_mask, dst_box = tight(node)
        geom_from = "node"

    # Work in delivery coordinates: the delivery's own pixel grid, transformed straight
    # to where it has to land in the object's rect.
    M, score = fit(src_mask, dst_mask)
    if M is None:
        raise SystemExit(pid + ": fit failed")

    # M maps cropped-src -> cropped-dst. Undo the crops so it applies to the full image.
    ox, oy = src_box[0], src_box[1]
    dx, dy = dst_box[0], dst_box[1]
    A = M[:, :2]
    t = M[:, 2] + np.array([dx, dy]) - A @ np.array([ox, oy])

    # Image.open can apply an affine in one go, but only for the axis-aligned case.
    # Do it explicitly so arbitrary A works.
    out = cv2.warpAffine(np.asarray(delivery), np.column_stack([A, t]).astype(np.float32),
                         (plate.size[0], plate.size[1]),
                         flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255, 0))
    out = Image.fromarray(out, "RGBA")
    if out.size != (w, h):
        out = out.resize((w, h), Image.LANCZOS)
    return out, score, geom_from


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    W, H = 1728, 985
    print("%-24s%12s%8s%9s%9s" % ("object", "rect", "fit", "opaque", "geom"))
    for o in sorted(scene["objects"], key=lambda x: x["z"]):
        w = max(1, round(o["w"] / 100 * W))
        h = max(1, round(o["h"] / 100 * H))
        img, score, geom = build(o["id"], w, h)
        img.save(os.path.join(OBJ, o["id"] + ".posed.webp"), "WEBP", quality=92, method=6)
        a = np.asarray(img)
        print("%-24s%12s%8.3f%8.1f%%%9s" % (o["id"], "%dx%d" % (w, h), score,
                                            (a[:, :, 3] > 16).mean() * 100, geom))


if __name__ == "__main__":
    main()
