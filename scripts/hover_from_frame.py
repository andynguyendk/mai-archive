#!/usr/bin/env python3
"""Hover art taken from the painting itself.

The hover state used to swap in a second picture: the artist's plate, stretched into the
object's box. Two things went wrong with that. The plates were never cut out, so six of
them shipped as a rectangle of paper with the object printed on it, which reads as a patch
of missing graph paper. And the plate was drawn upright while the painting shows the
object tilted, so the lift snapped to a different pose than the thing it replaced.

This builds the lift from the frame instead: the object's own pixels, cut to its own
outline, in the pose the painting already has. Nothing is invented and no neighbour's
paint comes along.

  - ink of the frame: how far each pixel sits from the paper beneath it;
  - outline: the delivered plate's silhouette (.posed.webp where it exists), warped onto
    that ink with ECC so the cut follows the object as painted;
  - lift: frame pixels inside the outline, alpha from the outline.

  .venv-img/bin/python scripts/hover_from_frame.py
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "assets", "obj")
W, H = 1728, 985
FRAME = os.path.join(ROOT, "drive_assets", "figma", "renders", "home-2026-12-08.png")
NODERENDERS = "/tmp/noderenders"

scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
by_id = {o["id"]: o for o in scene["objects"]}

frame = np.asarray(Image.open(FRAME).convert("RGB"), dtype=np.float32)
paper = np.asarray(
    Image.open(os.path.join(ROOT, "assets", "bg.webp")).convert("RGB").resize((W, H), Image.LANCZOS),
    dtype=np.float32,
)

only = set(sys.argv[1:]) or None


def box_px(o):
    x = int(round(o["x"] / 100 * W))
    y = int(round(o["y"] / 100 * H))
    w = int(round(o["w"] / 100 * W))
    h = int(round(o["h"] / 100 * H))
    return max(0, x), max(0, y), max(1, w), max(1, h)


def silhouette(oid):
    """The sparsest outline available for this object.

    Candidates first, then whichever covers least of its box while still covering
    something: a plate that fills its canvas is a rectangle of paper, not a cut-out, and
    using it as the cut would put the patch straight back.
    """
    node = os.path.join(NODERENDERS, oid + ".png")
    if not os.path.exists(node):
        node = os.path.join(NODERENDERS, oid.replace("lucrezia-", "") + ".png")
    if os.path.exists(node):
        rgb = np.asarray(Image.open(node).convert("RGB"), dtype=np.float32)
        # The layer's own render: everything that is not bare paper is this object, and
        # no neighbour can be in it because the node holds one layer.
        a = np.clip((250.0 - rgb.min(2)) / 22.0, 0, 1)
        if (a > 0.2).mean() > 0.02:
            return a
    best = None
    for name in (f"{oid}.posed.webp", f"{oid}.hover.webp", f"{oid}.webp"):
        p = os.path.join(OBJ, name)
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGBA")
        a = np.asarray(im)[..., 3].astype(np.float32) / 255.0
        cover = float((a > 0.2).mean())
        if cover < 0.02:
            continue
        if best is None or cover < best[0]:
            best = (cover, a, name)
    return None if best is None else best[1]


for o in scene["objects"]:
    oid = o["id"]
    if only and oid not in only:
        continue
    x, y, w, h = box_px(o)
    crop = frame[y:y + h, x:x + w]
    base = paper[y:y + h, x:x + w]
    if crop.size == 0:
        print(f"{oid}: box off canvas, skipped")
        continue
    h, w = crop.shape[:2]          # the box can hang off the canvas; follow what was cut

    # What the painting paints here, measured against the bare paper.
    ink = np.abs(crop - base).max(2)
    ink = np.clip((ink - 6.0) / 40.0, 0, 1)
    ink = cv2.GaussianBlur(ink, (5, 5), 0)

    sil = silhouette(oid)
    if sil is None:
        print(f"{oid}: no silhouette available, skipped")
        continue
    sil = cv2.resize(sil, (w, h), interpolation=cv2.INTER_AREA)
    sil = cv2.GaussianBlur(sil, (3, 3), 0)

    # Put the delivered outline where the painting puts that object, using the ink of the
    # frame as the target. Affine, because the layers are scaled and tilted, not just moved.
    # Node renders are exported at the layer's content bounds, not its box, so the scale
    # gap can be large (Cá needed 0.69x). A Euclidean lock cannot recover that; try both
    # and keep the fit that actually explains the most ink, gated on a sane determinant.
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 120, 1e-6)
    best = None
    for motion in (cv2.MOTION_EUCLIDEAN, cv2.MOTION_AFFINE):
        warp = np.eye(2, 3, dtype=np.float32)
        try:
            cv2.findTransformECC(ink, sil, warp, motion, crit, None, 5)
            moved = cv2.warpAffine(sil, warp, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            score = float(np.corrcoef(moved.ravel(), ink.ravel())[0, 1])
            det = float(warp[0, 0] * warp[1, 1] - warp[0, 1] * warp[1, 0])
            if 0.35 < abs(det) < 2.5 and (best is None or score > best[0]):
                best = (score, moved)
        except cv2.error:
            pass
    if best is not None and best[0] >= 0.10:
        score, moved = best
    else:                                  # ECC drifted: keep the outline where it came from
        moved = sil
        score = float(np.corrcoef(sil.ravel(), ink.ravel())[0, 1])

    mask = np.clip((moved - 0.15) / 0.55, 0, 1)

    # Keep the object itself and drop anything the outline happened to clip on the way:
    # a detached squiggle of a neighbour's paint reads as dirt stuck to the lift.
    solid = (mask > 0.4).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    if n > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        big = areas.max()
        keep_ids = [i + 1 for i, a in enumerate(areas) if a >= max(40, big * 0.15)]
        keep = np.isin(lab, keep_ids)
        mask = mask * keep

    keep = (mask > 0.35).mean()
    if keep < 0.01:
        print(f"{oid}: outline landed on nothing (score {score:+.2f}), skipped")
        continue
    if score < 0.45:
        print(f"{oid}: outline only reached {score:+.2f} agreement with the painting, left alone")
        continue
    if keep > 0.60:
        # A cut that covers most of the box is not a cut, it is the box. Leave the
        # existing plate alone rather than replace it with a rectangle.
        print(f"{oid}: cut covers {keep * 100:.0f}% of the box, left alone")
        continue

    rgb = crop.copy()
    out = np.dstack([rgb, mask * 255.0]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    im = im.filter(ImageFilter.GaussianBlur(0.4))
    im.save(os.path.join(OBJ, oid + ".hover.webp"), "WEBP", quality=97, method=6)
    print(f"{oid:26} {w}x{h:<4} ecc {score:+.2f}  ink {keep * 100:4.1f}% of box")
