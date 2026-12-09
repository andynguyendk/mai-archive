"""Solve delivery -> plate as a similarity transform by search, for objects where SIFT fails.

SIFT handed back a collapsed affine (rotation 156 degrees, determinant 0.05) for the door,
and RANSAC accepted it because that many points can agree on garbage. Its silhouette is a
near-rectangle, so rotation is genuinely ambiguous; the only thing that breaks the symmetry
is where the paint actually is. So this correlates the delivery's own edge and silhouette
maps against the plate's over a grid of angles and scales, and lets matchTemplate solve the
translation, which is the part a moment fit cannot get right anyway.
"""
import sys

import cv2
import numpy as np
from PIL import Image

pid = sys.argv[1]
delivery_no = int(sys.argv[2])
plate_path = f"/home/nd/mai-archive/assets/obj/{pid}.webp"

d = np.asarray(Image.open(f"/home/nd/mai-archive/drive_assets/home/{delivery_no:02d}.png").convert("RGBA"))
ink = d[:, :, 3] > 128
ys, xs = np.nonzero(ink)
d = d[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
dh, dw = d.shape[:2]
dgray = cv2.cvtColor(d[:, :, :3], cv2.COLOR_RGB2GRAY)
dalpha = d[:, :, 3].astype(np.float32) / 255.0

p = np.asarray(Image.open(plate_path).convert("RGBA"))
PH, PW = p.shape[:2]
pgray = cv2.cvtColor(p[:, :, :3], cv2.COLOR_RGB2GRAY)
palpha = (p[:, :, 3] > 128).astype(np.float32)


def edgemap(gray):
    gx = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    return np.hypot(gx, gy)


p_edge = edgemap(pgray) * palpha
p_edge = cv2.GaussianBlur(p_edge, (3, 3), 0)

# Scale the delivery so its ink area matches the plate's ink area. Area is scale squared,
# so the linear factor is the square root of the ratio; the search then only has to correct
# the small error in that estimate.
area_ratio = np.sqrt(max(1.0, palpha.sum()) / max(1.0, ink.sum()))
print(f"delivery ink {ink.sum()}  plate ink {int(palpha.sum())}  area scale {area_ratio:.3f}")

best = (-9.0, 0.0, 0.0, (0, 0))
for ang in np.arange(-60, 60.01, 1.0):
    for k in np.arange(0.85, 1.16, 0.05):
        s = area_ratio * k
        M = cv2.getRotationMatrix2D((dw / 2, dh / 2), ang, s)
        nw, nh = int(dw * s * 1.6) + 4, int(dh * s * 1.6) + 4
        M[0, 2] += nw / 2 - dw / 2
        M[1, 2] += nh / 2 - dh / 2
        tg = cv2.warpAffine(dgray, M, (nw, nh), flags=cv2.INTER_AREA, borderValue=0)
        ta = cv2.warpAffine(dalpha, M, (nw, nh), flags=cv2.INTER_AREA, borderValue=0)
        if ta.sum() < 200:
            continue
        te = edgemap(tg) * ta
        # keep the template smaller than the plate or matchTemplate cannot place it
        if nh > PH or nw > PW:
            f = min(PH / nh, PW / nw) * 0.98
            nw, nh = max(2, int(nw * f)), max(2, int(nh * f))
            te = cv2.resize(te, (nw, nh), interpolation=cv2.INTER_AREA)
            ta = cv2.resize(ta, (nw, nh), interpolation=cv2.INTER_AREA)
        try:
            res = cv2.matchTemplate(p_edge.astype(np.float32), te.astype(np.float32),
                                    cv2.TM_CCORR_NORMED, mask=ta)
        except cv2.error:
            continue
        res = np.nan_to_num(res, nan=-1, posinf=-1, neginf=-1)
        _, mx, _, mloc = cv2.minMaxLoc(res)
        if mx > best[0]:
            best = (float(mx), float(ang), float(s), mloc)

score, ang, s, loc = best
print(f"best edge correlation {score:.4f} at rotation {ang:.1f} deg, scale {s:.3f}, at {loc}")

M = cv2.getRotationMatrix2D((dw / 2, dh / 2), ang, s)
nw, nh = int(dw * s * 1.6) + 4, int(dh * s * 1.6) + 4
M[0, 2] += nw / 2 - dw / 2
M[1, 2] += nh / 2 - dh / 2
tg = cv2.warpAffine(dgray, M, (nw, nh), flags=cv2.INTER_AREA, borderValue=0)
ta = cv2.warpAffine(dalpha, M, (nw, nh), flags=cv2.INTER_AREA, borderValue=0)
if nh > PH or nw > PW:
    f = min(PH / nh, PW / nw) * 0.98
    M = np.vstack([M, [0, 0, 1]])
    S = np.array([[f, 0, 0], [0, f, 0], [0, 0, 1]], np.float64)
    M = (S @ M)[:2]
    nw, nh = max(2, int(nw * f)), max(2, int(nh * f))
# move template's top-left corner to where matchTemplate placed it
M[0, 2] += loc[0]
M[1, 2] += loc[1]
print("final M\n", np.round(M, 3))

out_rgb = cv2.warpAffine(d[:, :, :3], M, (PW, PH), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))
out_a = cv2.warpAffine(dalpha, M, (PW, PH), flags=cv2.INTER_AREA, borderValue=0)
res = np.dstack([out_rgb, (out_a * 255).astype(np.uint8)])
Image.fromarray(res, "RGBA").save(f"/tmp/door_try_{pid}.png")

# side by side for review
bg = Image.new("RGB", (PW * 2 + 10, PH), (255, 255, 255))
bg.paste(Image.fromarray(p[:, :, :3]), (0, 0))
bg.paste(Image.fromarray(res[:, :, :3]), (PW + 10, 0))
bg.save(f"/tmp/door_cmp_{pid}.jpg", "JPEG", quality=90)
print("wrote comparison")
