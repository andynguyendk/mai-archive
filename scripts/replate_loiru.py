#!/usr/bin/env python3
"""Give Lời ru its own plate and keep the sleeper off Võng's plate.

The frame paints the hammock and the sleeping figures on one image layer, so the
recovery handed the whole hammock (sleeper included) to Võng, the lower object, and
Lời ru — the box inside the hammock that the layout names Lời ru — came out empty.
At rest that adds up fine. On hover it cannot: Lời ru's resting plate has nothing to
fade, so the lifted cut-out lands on top of the same paint that is still there and the
sleeper shows twice, the copy a little larger than the original.

This splits the ownership the way the boxes already do: the sleeper belongs to Lời ru,
the rest of the hammock to Võng. Lời ru gets the frame pixels inside the delivered
plate's silhouette; Võng's plate is divided by that silhouette (multiply, the way the
recovery composes) so the hammock stays the same colour with or without the sleeper
on top. Võng's hover keeps using the frame, which is the hammock as painted.

  .venv-img/bin/python scripts/replate_loiru.py
"""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "assets", "obj")
FRAME = os.path.join(ROOT, "drive_assets", "figma", "renders", "home-2026-12-08.png")
NODE = "/tmp/noderenders/mai-loi-ru.png"
W, H = 1728, 985


def box(o):
    return (round(o["x"] / 100 * W), round(o["y"] / 100 * H),
            round(o["w"] / 100 * W), round(o["h"] / 100 * H))


def add_alpha(rgb):
    a = rgb.astype(np.float32)
    dep = (255.0 - a.min(axis=2)) / 255.0
    alpha = (np.clip(dep * 3.4, 0, 1) ** 0.75) * 255.0
    return np.dstack([a, alpha]).astype(np.uint8)


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    by = {o["id"]: o for o in scene["objects"]}
    frame = np.asarray(Image.open(FRAME).convert("RGB"), dtype=np.float32)
    paper = np.asarray(Image.open(os.path.join(ROOT, "assets", "bg.webp"))
                       .convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)
    lx, ly, lw, lh = box(by["mai-loi-ru"])
    vx, vy, vw, vh = box(by["lucrezia-vong"])

    # The silhouette the artist delivered for Lời ru, put on the frame by matching its
    # ink to the painted figures (ECC, affine-ish via Euclidean: scale is already right).
    crop = frame[ly:ly + lh, lx:lx + lw]
    ink = np.clip((np.abs(crop - paper[ly:ly + lh, lx:lx + lw]).max(2) - 6) / 40, 0, 1)
    ink = cv2.GaussianBlur(ink, (5, 5), 0)
    node = np.asarray(Image.open(NODE).convert("RGB"), dtype=np.float32)
    node = cv2.resize(node, (lw, lh), interpolation=cv2.INTER_AREA)
    sil = np.clip((250 - node.min(2)) / 22, 0, 1)
    warp = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 120, 1e-6)
    cv2.findTransformECC(ink, sil, warp, cv2.MOTION_EUCLIDEAN, crit, None, 5)
    moved = cv2.warpAffine(sil, warp, (lw, lh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    node_w = cv2.warpAffine(node, warp, (lw, lh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    score = float(np.corrcoef(moved.ravel(), ink.ravel())[0, 1])
    aL = np.clip((moved - 0.15) / 0.55, 0, 1)
    if score < 0.4 or (aL > 0.2).mean() < 0.1:
        raise SystemExit(f"silhouette did not sit on the painting (score {score:+.2f})")

    # Lời ru: frame pixels under its own silhouette, alpha from the silhouette.
    L = np.dstack([np.where(aL[..., None] > 0.01, crop, 255.0), aL * 255]).astype(np.uint8)
    Image.fromarray(L, "RGBA").save(os.path.join(OBJ, "mai-loi-ru.webp"), "WEBP", quality=95, method=6)
    # Its hover is the same cut — the same shape the resting plate fades out from, so the
    # lift is a clean change of scale and shadow, not a second drawing.
    Image.fromarray(L, "RGBA").save(os.path.join(OBJ, "mai-loi-ru.hover.webp"), "WEBP", quality=95, method=6)

    # Võng: divide the sleeper back out under Võng's plate (multiply algebra).
    V = np.asarray(Image.open(os.path.join(OBJ, "lucrezia-vong.webp")).convert("RGBA"), dtype=np.float32)
    ox, oy = lx - vx, ly - vy
    sub = V[oy:oy + lh, ox:ox + lw, :3]
    fac = np.clip(node_w, 1, 255) / 255.0
    under = np.clip(sub / np.maximum(fac, 0.05), 0, 255)
    m = aL > 0.05
    V[oy:oy + lh, ox:ox + lw, :3] = np.where(m[..., None], under, sub)
    Vrgba = add_alpha(V[..., :3])
    # keep Võng's existing alpha (the recovery's), only the colour changed
    Vrgba[..., 3] = V[..., 3].astype(np.uint8)
    Image.fromarray(Vrgba, "RGBA").save(os.path.join(OBJ, "lucrezia-vong.webp"), "WEBP", quality=95, method=6)
    print(f"Lời ru plate {lw}x{lh} (silhouette {aL.mean() * 100:.1f}% of box), Võng uncovered where {m.mean() * 100:.1f}%")


if __name__ == "__main__":
    main()
