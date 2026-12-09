#!/usr/bin/env python3
"""Does the delivered master painting already contain the objects?

If the illustrator composited the objects onto the painting, template matching the
transparent cutouts against the master recovers their real placement, and no Figma
hand-off is needed for coordinates.

Run: .venv-img/bin/python scripts/find-placements.py
"""
import glob
import os

import cv2
import numpy as np

MASTER = "drive_assets/bg/nhaf2_toancanh.png"
OUT = "drive_assets/placements.json"


def main():
    master = cv2.imread(MASTER)
    mh, mw = master.shape[:2]
    found = {}
    for path in sorted(glob.glob("assets/obj/*.webp")):
        sid = os.path.basename(path)[:-5]
        obj = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        alpha = obj[:, :, 3]
        ys, xs = np.where(alpha > 20)
        if not len(xs):
            continue
        crop = obj[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        mask = (crop[:, :, 3] > 20).astype(np.uint8) * 255
        rgb = crop[:, :, :3]
        best = (-1.0, None)
        for s in np.arange(0.12, 1.40, 0.05):
            h, w = int(rgb.shape[0] * s), int(rgb.shape[1] * s)
            if h < 24 or w < 24 or h > mh // 2 or w > mw // 2:
                continue
            t = cv2.resize(rgb, (w, h))
            m2 = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
            try:
                r = cv2.matchTemplate(master, t, cv2.TM_CCORR_NORMED, mask=m2)
            except cv2.error:
                continue
            r = np.nan_to_num(r, nan=-1.0, posinf=-1.0, neginf=-1.0)
            mv, _, ml, _ = cv2.minMaxLoc(r)
            if mv > best[0]:
                best = (mv, (float(s), int(ml[0]), int(ml[1]), w, h))
        found[sid] = {"score": round(best[0], 4), "hit": best[1]}
        print(f"{sid:26s} score={best[0]:.3f} {best[1]}")

    import json
    with open(OUT, "w") as f:
        json.dump(found, f, indent=1)
    strong = [k for k, v in found.items() if v["score"] > 0.90]
    print(f"\n{len(strong)} of {len(found)} above 0.90: {strong}")


if __name__ == "__main__":
    main()
