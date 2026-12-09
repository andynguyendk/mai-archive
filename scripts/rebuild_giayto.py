"""Rebuild one hover plate whose pose fit collapsed.

lucrezia-giay-to's hover plate shipped as a 1%-painted sliver in the bottom-right
corner. The delivery (02.png) is intact, so the damage came from the pose solve
(posed_hover.py records a 0.062 correlation for this object, the worst in the set:
its affine collapsed onto a few pixels). posed_hover.py is supposed to fall back to
the un-posed art when a solve is bad, but it shipped the wreck instead.

This rebuilds that one plate the way hover_plates.py builds the others: the
delivery's own alpha, trimmed, stretched to the object's rect, then the paper tint
baked in with bake_hover_tint.py's own function so it matches the rest of the set.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bake_hover_tint as bake  # noqa: E402  (must run after sys.path)

OBJ = os.path.join(ROOT, "assets", "obj")
SRC = os.path.join(OBJ, "src_hover")
W, H = 1728, 985
OID = "lucrezia-giay-to"

scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
o = next(x for x in scene["objects"] if x["id"] == OID)

src = Image.open(os.path.join(ROOT, "drive_assets", "home", "02.png")).convert("RGBA")
arr = np.asarray(src)
alpha = arr[:, :, 3]
ys, xs = np.where(alpha > 20)
pad = 2
x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, arr.shape[1])
y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, arr.shape[0])
trimmed = Image.fromarray(arr[y0:y1, x0:x1], "RGBA")

w = max(1, round(o["w"] / 100 * W))
h = max(1, round(o["h"] / 100 * H))
lift = trimmed.resize((w, h), Image.LANCZOS)

# Bake the same paper tint the rest of the set carries, so the lift matches its
# neighbours instead of landing lighter and chalkier than the plate it replaces.
a = np.asarray(lift).astype(np.float32)
a[:, :, :3] = np.clip(a[:, :, :3] * bake.tint_for(o, w, h) / 255.0, 0, 255)
out = Image.fromarray(a.astype(np.uint8))

# Keep the UNTINTED lift as the backup, exactly as bake_hover_tint.py expects: it
# rewrites the delivered plate from that backup on every run, so a tinted backup would
# be tinted twice on the next build.
os.makedirs(SRC, exist_ok=True)
lift.save(os.path.join(SRC, OID + ".hover.webp"), "WEBP", quality=97, method=6)
out.save(os.path.join(OBJ, OID + ".hover.webp"), "WEBP", quality=97, method=6)

painted = (np.asarray(out)[:, :, 3] > 20).mean() * 100
print(f"rebuilt {OID}.hover.webp {w}x{h}  trimmed {trimmed.size}  painted {painted:.1f}%")
