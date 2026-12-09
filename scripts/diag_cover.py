"""Why is 'shape' not winning? Print per-candidate coverage and score for a few objects."""
import importlib.util
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.argv = ["x"]
spec = importlib.util.spec_from_file_location("ph", "/home/nd/mai-archive/scripts/posed_hover.py")
ph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ph)

ROOT = ph.ROOT
OBJ = ph.OBJ
W, H = ph.W, ph.H
scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))

TARGETS = ["lucrezia-giay-to", "lucrezia-vong", "mai-cay-mahat", "lucrezia-cua", "lucrezia-ca", "mai-ca-go"]

for o in scene["objects"]:
    pid = o["id"]
    if pid not in TARGETS:
        continue
    w = max(1, round(o["w"] / 100 * W))
    h = max(1, round(o["h"] / 100 * H))
    size = (w, h)
    im = Image.open(os.path.join(ph.SRC, "%02d.png" % ph.NUM[pid])).convert("RGBA")
    arr = np.asarray(im)
    delivery = arr[:, :, :3].copy()
    have_alpha = arr[:, :, 3].copy() if arr[:, :, 3].min() < 250 else None
    rest = Image.open(os.path.join(OBJ, pid + ".webp")).convert("RGBA")
    rest_alpha_full = np.asarray(rest)[:, :, 3] > 128
    target = rest.convert("RGB")

    cands = {"none": np.eye(2, 3, dtype=np.float32)}
    sift_M, inl = ph.sift_fit(delivery, target, have_alpha)
    if sift_M is not None:
        cands["sift"] = sift_M
        ref = ph.ecc_refine(delivery, target, size, sift_M)
        if ref is not None:
            cands["ecc"] = ref
    shp = ph.shape_fit(delivery, have_alpha, size)
    if shp is not None:
        cands["shape"] = shp

    ra = rest_alpha_full
    if ra.shape != (h, w):
        ra = np.asarray(Image.fromarray(ra.astype(np.uint8) * 255).resize((w, h), Image.NEAREST)) > 128
    print(f"\n{pid}  rect {w}x{h}  plate_alpha_px {ra.sum()}")
    for k, M in cands.items():
        c = ph.overlap(M, delivery, have_alpha, ra, size)
        s = ph.score(M, delivery, target, size)
        print(f"   {k:6} cover {c:6.3f}   score {s:6.3f}")
