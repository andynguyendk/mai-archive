#!/usr/bin/env python3
"""Nước's dashed outline, taken from the layer itself rather than recovered from the frame.

The outline used to be lifted out of the composited frame: whatever colour the dashes had
where they crossed the fishing net is what the plate stored. That is why the dashes came
out grey-green and barely there. Figma now carries the outline as its own image fill, so the
layer can be read on its own and the dashes keep the colour and weight they were drawn with.

The layer is an image fill cropped by a 102x100 box, so the render of the box is exactly what
the page should show, at 1:1. Paper is turned into alpha, and the colour is stored pre-tint in
`assets/obj/src/` the way every other plate is stored, with the tint baked into the copy the
page loads.

  .venv-img/bin/python scripts/nuoc_dash.py
"""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "assets", "obj")
SRC = os.path.join(OBJ, "src")
NODE = os.path.join(ROOT, "drive_assets", "figma", "nodes", "nuoc-dash.png")
ART = os.path.join(ROOT, "drive_assets", "home", "nuoc-art.jpg")
W, H = 1728, 985
PID = "lucrezia-nuoc"


def box(scene, pid):
    o = next(x for x in scene["objects"] if x["id"] == pid)
    return (o["x"] / 100 * W, o["y"] / 100 * H, o["w"] / 100 * W, o["h"] / 100 * H)


def paper_at(x0, y0, w, h):
    bg = Image.open(os.path.join(ROOT, "assets", "bg.webp")).convert("RGB").resize((W, H), Image.LANCZOS)
    return np.asarray(bg.crop((x0, y0, x0 + w, y0 + h)), dtype=np.float32)


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    nx, ny, nw, nh = box(scene, PID)
    x0, y0, w, h = int(round(nx)), int(round(ny)), int(round(nw)), int(round(nh))

    node = Image.open(NODE).convert("RGB")
    if node.size != (w, h):
        node = node.resize((w, h), Image.LANCZOS)
    rgb = np.asarray(node, dtype=np.float32)

    # Bare paper is white here; the dashes are the only thing on the layer. Coverage comes
    # from how far each pixel departs from white, ramped so the dash edges stay soft.
    ink = 255.0 - rgb.min(axis=2)
    alpha = np.clip((ink - 4.0) / 22.0, 0.0, 1.0)
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (3, 3), 0)
    print(f"dash pixels: {(alpha > 0.2).mean() * 100:.2f}% of the box, colour "
          f"{rgb[alpha > 0.4].mean(axis=0).round(0)}")

    # Unmix the white the dashes were drawn on, so edge pixels keep their blue instead of
    # fading to grey as alpha drops.
    a3 = alpha[:, :, None]
    colour = np.clip((rgb - 255.0 * (1 - a3)) / np.maximum(a3, 1e-3), 0, 255)

    # Nothing blends at runtime any more: every plate is drawn `normal`, with its paper tint
    # already in the file. So the stored colour is the colour on screen, and the tint step the
    # other plates went through would only darken these dashes a second time.
    plate = np.dstack([colour, alpha * 255.0]).astype(np.uint8)
    Image.fromarray(plate, "RGBA").save(os.path.join(OBJ, PID + ".webp"), "WEBP", quality=97, method=6)
    Image.fromarray(plate, "RGBA").save(os.path.join(SRC, PID + ".webp"), "WEBP", quality=97, method=6)
    print(f"wrote rest plate {w}x{h}, dash colour {colour[alpha > 0.6].mean(axis=0).round(0)}")

    build_hover(scene, w, h)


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


def build_hover(scene, w, h):
    art = Image.open(ART).convert("RGB")
    a = np.asarray(art).astype(np.float32)
    ys, xs = np.where((255 - a.min(axis=2)) > 18)
    art = art.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    bgra = cutout(np.asarray(art))
    ys, xs = np.where(bgra[:, :, 3] > 20)
    bgra = bgra[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    img = Image.fromarray(bgra, "RGBA")

    f = min(w / img.width, h / img.height)
    img = img.resize((max(1, round(img.width * f)), max(1, round(img.height * f))), Image.LANCZOS)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas.paste(img, ((w - img.width) // 2, (h - img.height) // 2), img)
    canvas.save(os.path.join(OBJ, PID + ".hover.webp"), "WEBP", quality=95, method=6)
    print(f"wrote hover art {w}x{h}: painting {img.width}x{img.height}")


if __name__ == "__main__":
    main()
