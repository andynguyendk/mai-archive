#!/usr/bin/env python3
"""Turn the numbered PNGs in each object's Drive folder into the story-page plates.

The delivery folders (see drive_assets/manifest.json for the folder ids) hold, beside the
HOME-<object>.png object painting, a set of numbered PNGs: 1.png, 2.png, ... or Khăn1.png,
Khăn3.png... Khăn11.png. They are the illustrations Figma places on the STORY frames — the
first is the object plate that tops the page, the rest are the story illustrations in order.

This reads them from drive_assets/story_raw/<manifest key>/ (downloaded by fetch_story_raw),
writes webp copies to assets/story/<object id>/<number>.webp, and the grid-paper tile the
story frames use as their background to assets/story/bg.webp.

  python3 scripts/story_assets.py
"""
import json
import os
import re
import sys

from PIL import Image, ImageStat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "drive_assets", "story_raw")
MANIFEST = os.path.join(ROOT, "drive_assets", "manifest.json")
OUT = os.path.join(ROOT, "assets", "story")
TILE = os.path.join(ROOT, "drive_assets", "story_bg", "tile.png")

# Manifest key -> object id in content/scene.json. Keys are the numbers the delivery
# folders are named with; the labels drift between rounds, the numbers do not.
KEY = {
    "1": "lucrezia-cua",
    "2": "lucrezia-giay-to",
    "3": "mai-ca-go",
    "4": "mai-khan-chang",
    "5": "mai-nap-xoong",
    "6": "lucrezia-bep-ca-rang",
    "7": "lucrezia-ca",
    "8": "lucrezia-lu-nuoc",
    "9": "lucrezia-luoi-danh-ca",
    "10": "lucrezia-tien-dong-duong",
    "11": "lucrezia-vong",
    "12": "mai-cay-mahat",
    "13": "mai-dinh-bua",
    "14": "mai-muoi",
    "15": "mai-ruot-ngua",
    "16": "mai-mo-neo",
    "17": "mai-vuon-mini",
    "18": "mai-non-la",
    "19": "lucrezia-nuoc",
    "20": "mai-loi-ru",
}

MAX_EDGE = 1600


def number(name):
    """Khăn10.png -> 10; 3.png -> 3. The digits are the ordering, not the sort."""
    m = re.search(r"(\d+)\.png$", name, re.I)
    return int(m.group(1)) if m else 0


def main():
    missing = []
    for k, oid in KEY.items():
        src_dir = os.path.join(RAW, k)
        if not os.path.isdir(src_dir):
            missing.append(f"{k} {oid}: no folder")
            continue
        files = sorted((f for f in os.listdir(src_dir) if f.lower().endswith(".png")), key=number)
        if not files:
            missing.append(f"{k} {oid}: no images")
            continue
        dst_dir = os.path.join(OUT, oid)
        os.makedirs(dst_dir, exist_ok=True)
        for f in list(os.listdir(dst_dir)):
            if f.endswith(".webp") and number(f) not in [number(x) for x in files]:
                os.remove(os.path.join(dst_dir, f))
        for f in files:
            im = Image.open(os.path.join(src_dir, f))
            im.load()
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.mode or im.mode == "P" else "RGB")
            scale = min(1, MAX_EDGE / max(im.size))
            if scale < 1:
                im = im.resize((round(im.width * scale), round(im.height * scale)), Image.Resampling.LANCZOS)
            dst = os.path.join(dst_dir, f"{number(f)}.webp")
            im.save(dst, "WEBP", quality=82, method=6)
            print(f"  {oid}/{number(f)}.webp  {im.size}  {round(os.path.getsize(dst) / 1024)} KB")

    # The grid tile: the STORY frames use one 1440x1024 paper image on every 1280x910 band at
    # 85% opacity over white. Composite that here so the CSS only needs the finished tile.
    if os.path.exists(TILE):
        im = Image.open(TILE).convert("RGBA")
        # The Figma tile carries three blank white rows at its foot, which show as a pale seam
        # every time the tile repeats. Trim them so the paper runs continuously.
        w, h = im.size
        while h > 8 and min(ImageStat.Stat(im.crop((0, h - 1, w, h)).convert("RGB")).mean) > 254.6:
            h -= 1
        if h != im.height:
            print(f"  tile: trimmed {im.height - h} blank rows at the foot")
            im = im.crop((0, 0, w, h))
        white = Image.new("RGBA", im.size, (255, 255, 255, 255))
        over = Image.alpha_composite(white, im).convert("RGB")
        bg = Image.blend(Image.new("RGB", im.size, (255, 255, 255)), over, 0.85)
        dst = os.path.join(OUT, "bg.webp")
        bg.save(dst, "WEBP", quality=86, method=6)
        print(f"  bg.webp  {bg.size}  {round(os.path.getsize(dst) / 1024)} KB")
        # The About page (ABOUT-TRANG3) and the biography sheet (ABOUT-Lu) use the paper tile
        # at full strength, not the 85% story blend.
        about = os.path.join(ROOT, "assets", "about-bg.webp")
        over.save(about, "WEBP", quality=86, method=6)
        print(f"  about-bg.webp  {over.size}  {round(os.path.getsize(about) / 1024)} KB")
    else:
        missing.append("bg tile: drive_assets/story_bg/tile.png not found")

    if missing:
        print("incomplete:\n  " + "\n  ".join(missing), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
