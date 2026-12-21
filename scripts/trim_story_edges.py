#!/usr/bin/env python3
"""Client round 2: remove the thin black scanner/paper edge lines from story plates.

Run from repo root:  .venv-img/bin/python scripts/trim_story_edges.py
Each recipe is idempotent enough to re-run on the current assets? No: crops shift the
image, so keep this one-shot record and restore from git before re-running.
"""
from pathlib import Path
import numpy as np
from PIL import Image
import cv2

ROOT = Path(__file__).resolve().parent.parent
STORY = ROOT / "assets" / "story"

def load(rel):
    im = Image.open(STORY / rel).convert("RGB")
    return np.asarray(im).copy()

def save(rel, arr):
    Image.fromarray(arr).save(STORY / rel, "WEBP", quality=95, method=6)

def crop(rel, left=0, top=0, right=0, bottom=0):
    a = load(rel)
    h, w = a.shape[:2]
    save(rel, a[top:h-bottom or None, left:w-right or None])

def inpaint(rel, box, threshold=220, radius=3):
    """Erase thin dark edge pixels inside box=(x0,y0,x1,y1), keeping the wash."""
    a = load(rel)
    x0, y0, x1, y1 = box
    lum = 0.299*a[..., 0] + 0.587*a[..., 1] + 0.114*a[..., 2]
    mask = np.zeros(a.shape[:2], np.uint8)
    region = lum[y0:y1, x0:x1] < threshold
    mask[y0:y1, x0:x1] = region.astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    out = cv2.inpaint(a, mask, radius, cv2.INPAINT_TELEA)
    save(rel, out)

def main():
    # 6. Vườn mini: last image right edge line at x1597
    crop("mai-vuon-mini/3.webp", right=3)
    # 7. Cây Ma Hát: image 2 top edge line (rows 0-1)
    crop("mai-cay-mahat/2.webp", top=2)
    # 8. Muối: image 1 slanted paper-edge line near x1223..1229, y290..855
    inpaint("mai-muoi/1.webp", (1220, 280, 1232, 870), threshold=225, radius=3)
    # 9. Lưới đánh cá: image 2 left edge line (cols 0-2)
    crop("lucrezia-luoi-danh-ca/2.webp", left=3)
    # 11. Cá: image 1 top border row 0-1, inner right border curve x1390..1395
    crop("lucrezia-ca/1.webp", top=2)
    inpaint("lucrezia-ca/1.webp", (1389, 205, 1397, 1030), threshold=215, radius=3)
    crop("lucrezia-ca/2.webp", left=4)
    crop("lucrezia-ca/3.webp", left=3)
    # 12. Nước: image 1 top inner line y154..159 and right edge line cols 996..999;
    # image 2 top edge line rows 0-1.
    crop("lucrezia-nuoc/1.webp", right=4)
    inpaint("lucrezia-nuoc/1.webp", (0, 150, 996, 162), threshold=225, radius=3)
    crop("lucrezia-nuoc/2.webp", top=2)
    print("trimmed story edge lines")

if __name__ == "__main__":
    main()
