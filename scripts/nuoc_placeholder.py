#!/usr/bin/env python3
"""Give the `lucrezia-nuoc` placeholder rectangle its own plate, and give it hover art.

Two separate problems, both because that layer is a drawn placeholder rather than paint.

REST STATE. The layer is a blue dashed rectangle drawn on top of everything (z=20), but its
box sits inside the fishing-net's box (z=3, 385x584). Recovery walks back to front, so by
the time it reaches nuoc the net's plate has already claimed the dashes; the recovered plate
holds only the sliver of outline above the net's top edge. The composite still matches
Figma — the dashes are on screen, just owned by the wrong object — but they would then
travel with the net on hover and vanish with nuoc. So they are moved: written into nuoc's
plate, cleared out of the net's.

The dashes are lifted straight from the frame rather than solved out of the multiply stack,
because at those pixels the frame IS the dash; the rect is opaque and on top. Storing the
frame's own colour there also means the result does not depend on what happens to sit
underneath, which is the net's own art.

HOVER STATE. The watercolour painted for this rectangle is delivered separately, at a
different aspect from the placeholder box. It is cut out of its paper and fitted inside the
box without stretching — a landscape painting squeezed into a portrait rectangle reads as a
different picture.

  .venv-img/bin/python scripts/nuoc_placeholder.py
"""
import json
import os

import numpy as np
from PIL import Image
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "assets", "obj")
SRC = os.path.join(OBJ, "src")
ART = os.path.join(ROOT, "drive_assets", "home", "nuoc-art.jpg")
FRAME = os.path.join(ROOT, "drive_assets", "figma", "renders", "home-2026-12-08.png")
W, H = 1728, 985

PID = "lucrezia-nuoc"
HOST = "lucrezia-luoi-danh-ca"   # the plate that currently owns the dashes


def box(scene, pid):
    o = next(x for x in scene["objects"] if x["id"] == pid)
    return (o["x"] / 100 * W, o["y"] / 100 * H, o["w"] / 100 * W, o["h"] / 100 * H)


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    nx, ny, nw, nh = box(scene, PID)
    hx, hy = (round(v) for v in box(scene, HOST)[:2])
    x0, y0 = int(round(nx)), int(round(ny))
    w, h = int(round(nw)), int(round(nh))

    frame = np.asarray(Image.open(FRAME).convert("RGB"), dtype=np.float32)
    bg = np.asarray(Image.open(os.path.join(ROOT, "assets", "bg.webp"))
                    .convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)

    F = frame[y0:y0 + h, x0:x0 + w]
    B = bg[y0:y0 + h, x0:x0 + w]

    # The dashes are the blue marks: clearly bluer than the background under them, and
    # departing from it. Keying on the blue keeps the net's own grey-green art, which also
    # shows inside this box, out of the plate.
    blue = (F[..., 2] - F[..., 0]) - (B[..., 2] - B[..., 0])
    ink = (blue > 14) & (np.abs(F - B).max(axis=2) > 8)
    print(f"outline pixels: {ink.sum()} ({ink.mean() * 100:.2f}% of the box)")

    # Coverage from the strength of the blue, so the dash edges stay soft instead of
    # stair-stepping at 1x.
    strength = np.clip((blue - 14.0) / 26.0, 0.0, 1.0)
    alpha = np.where(ink, 0.35 + 0.65 * strength, 0.0)
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (3, 3), 0)

    # Stored pre-tint, the way every other plate in src/ is, so bake_rest_tint.py reproduces
    # the same pixels if it is ever re-run. At these pixels the frame already is the painted
    # result, so dividing the paper tint back out is what recovers the plate's own value.
    pre = np.clip(F * 255.0 / np.maximum(B, 1.0), 0, 255)

    plate = np.dstack([pre, alpha * 255.0]).astype(np.uint8)
    Image.fromarray(plate, "RGBA").save(os.path.join(SRC, PID + ".webp"),
                                        "WEBP", quality=97, method=6)

    baked = plate.astype(np.float32).copy()
    baked[:, :, :3] = np.clip(baked[:, :, :3] * B / 255.0, 0, 255)
    Image.fromarray(baked.astype(np.uint8), "RGBA").save(
        os.path.join(OBJ, PID + ".webp"), "WEBP", quality=97, method=6)
    print(f"wrote rest plate {w}x{h}, alpha>16 {(alpha > 16 / 255).mean() * 100:.2f}%")

    # Clear the same pixels out of the net's plate, or the outline is drawn twice and the
    # net carries half a rectangle around on hover. The plate raster is 1:1 with its box.
    grown = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    for name in (os.path.join(OBJ, HOST + ".webp"), os.path.join(SRC, HOST + ".webp")):
        im = np.asarray(Image.open(name).convert("RGBA")).copy()
        for yy, xx in zip(*np.where(grown)):
            gy, gx = y0 - hy + yy, x0 - hx + xx
            if 0 <= gy < im.shape[0] and 0 <= gx < im.shape[1]:
                im[gy, gx] = (255, 255, 255, 0)
        Image.fromarray(im, "RGBA").save(name, "WEBP", quality=97, method=6)
    print(f"cleared the outline from {HOST}")

    build_hover()


def cutout(rgb):
    """Paper to alpha, un-mixing the colour, only border-connected paper removed."""
    a = rgb.astype(np.float32)
    k = max(2, min(a.shape[0], a.shape[1]) // 20)
    corners = np.concatenate([a[:k, :k].reshape(-1, 3), a[:k, -k:].reshape(-1, 3),
                              a[-k:, :k].reshape(-1, 3), a[-k:, -k:].reshape(-1, 3)])
    g = np.median(corners, axis=0)
    dist = np.abs(a - g).max(axis=2)
    alpha = np.clip((dist - 12.0) / (40.0 - 12.0), 0.0, 1.0)
    a3 = alpha[:, :, None]
    colour = np.clip(np.where(a3 > 0.02, (a - g * (1 - a3)) / np.maximum(a3, 1e-3), a), 0, 255)
    paper = (alpha < 0.05).astype(np.uint8)
    n, lab = cv2.connectedComponents(paper, connectivity=4)
    edge = np.zeros_like(paper)
    for i in range(1, n):
        ys, xs = np.where(lab == i)
        if ys.min() == 0 or xs.min() == 0 or ys.max() == a.shape[0] - 1 or xs.max() == a.shape[1] - 1:
            edge[lab == i] = 1
    alpha = cv2.GaussianBlur(np.where(edge == 1, 0.0, alpha), (3, 3), 0)
    return np.dstack([colour, alpha * 255.0]).astype(np.uint8)


def build_hover():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    w, h = (int(round(v)) for v in box(scene, PID)[2:])

    art = Image.open(ART).convert("RGB")
    a = np.asarray(art).astype(np.float32)
    ys, xs = np.where((255 - a.min(axis=2)) > 18)          # trim the transport margins
    art = art.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    bgra = cutout(np.asarray(art))
    ys, xs = np.where(bgra[:, :, 3] > 20)
    bgra = bgra[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    img = Image.fromarray(bgra, "RGBA")

    # Fit inside the box, never stretch: the painting is landscape and the placeholder is
    # portrait, so the width binds and the spare height stays transparent.
    f = min(w / img.width, h / img.height)
    img = img.resize((max(1, round(img.width * f)), max(1, round(img.height * f))), Image.LANCZOS)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas.paste(img, ((w - img.width) // 2, (h - img.height) // 2), img)
    canvas.save(os.path.join(OBJ, PID + ".hover.webp"), "WEBP", quality=95, method=6)
    print(f"wrote hover art {w}x{h}: painting {img.width}x{img.height}, "
          f"alpha>16 {(np.asarray(canvas)[:, :, 3] > 16).mean() * 100:.1f}%")


if __name__ == "__main__":
    main()
