#!/usr/bin/env python3
"""Lay the 20 cutouts on the painting.

The master painting carries no objects, so positions come from the Figma file, which
is not reachable from the build host. These coordinates are a provisional composition:
objects sit on the paper margins around the painted house, in reading order, roughly
grouped by the story they belong to. They are meant to be replaced by the real Figma
values; `content/scene.json` is the only file that has to change.

x, y are the centre of the object as a percentage of the canvas; w is its width in
percent of canvas width. Rotation is degrees, applied around the centre.
"""
import json
import os
from PIL import Image

# id, x%, y%, w%, rot, z
LAYOUT = [
    # top band, left to right: water and travel
    ("lucrezia-nuoc",        9.0, 15.0, 8.0, -4, 1),
    ("lucrezia-ca",         19.0, 9.5, 8.0,  3, 2),
    ("mai-ca-go",           32.5, 15.5, 7.5, -6, 3),
    ("mai-non-la",          47.0,  9.0, 7.0,  5, 4),
    ("lucrezia-luoi-danh-ca",59.0, 12.0, 8.0, -3, 5),
    ("lucrezia-tien-dong-duong",73.0, 10.0, 9.0, 2, 6),
    ("lucrezia-giay-to",    86.0, 14.0, 8.0, -5, 7),

    # left margin
    ("mai-khan-chang",       5.5, 31.0, 7.0,  6, 8),
    ("mai-dinh-bua",         9.0, 48.0, 6.0, -7, 9),
    ("mai-vuon-mini",        6.5, 62.0, 8.0,  4, 10),
    ("mai-muoi",            11.0, 76.0, 7.5, -3, 11),

    # right margin
    ("lucrezia-cua",        92.0, 31.0, 7.5,  5, 12),
    ("lucrezia-lu-nuoc",    93.0, 46.0, 7.0, -4, 13),
    ("lucrezia-vong",       90.5, 60.0, 9.0,  6, 14),
    ("lucrezia-bep-ca-rang",93.5, 74.0, 8.0, -5, 15),

    # bottom band, left to right
    ("mai-cay-mahat",       15.0, 90.0, 7.0,  4, 16),
    ("mai-nap-xoong",       27.5, 89.5, 6.5, -6, 17),
    ("mai-mo-neo",          41.0, 88.0, 6.5,  3, 18),
    ("mai-ruot-ngua",       55.0, 92.0, 7.0, -4, 19),
    ("mai-loi-ru",          70.0, 89.0, 10.0, 2, 20),
]

# Titles in both languages, used for the object's accessible name and for the dialog
# of any object whose text has not been delivered yet.
TITLES = {
    "lucrezia-cua": ("Cửa", "Door"),
    "lucrezia-giay-to": ("Túi nhựa đựng giấy tờ", "Plastic folder holding identity documents"),
    "lucrezia-ca": ("Cá", "Fish"),
    "lucrezia-lu-nuoc": ("Lu nước", "Big jar"),
    "lucrezia-luoi-danh-ca": ("Lưới đánh cá", "Fishing net"),
    "lucrezia-tien-dong-duong": ("Tiền Đông Dương", "Currency from French Indochina"),
    "lucrezia-vong": ("Võng", "Hammock"),
    "lucrezia-bep-ca-rang": ("Nồi đất", "Clay cooking pot"),
    "lucrezia-nuoc": ("Nước", "Water"),
    "mai-ca-go": ("Cá gỗ", "Wooden fish lure"),
    "mai-khan-chang": ("Khăn chàng", "The khăn chàng scarf"),
    "mai-dinh-bua": ("Đinh búa", "Nails and hammer"),
    "mai-nap-xoong": ("Nắp xoong", "Pot lid"),
    "mai-cay-mahat": ("Cây Ma Hát", "The Ma Hát tree"),
    "mai-vuon-mini": ("Vườn mini", "Mini garden"),
    "mai-muoi": ("Muối", "Salt"),
    "mai-mo-neo": ("Mỏ neo", "The anchor"),
    "mai-ruot-ngua": ("Ruột ngựa", "The horse-gut sash"),
    "mai-non-la": ("Nón lá", "Conical hat"),
    "mai-loi-ru": ("Lời ru", "Lullaby"),
}

ASPECT = [16, 10]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    objs = []
    for sid, x, y, w, rot, z in LAYOUT:
        p = os.path.join(ROOT, "assets/obj", sid + ".webp")
        if not os.path.exists(p):
            raise SystemExit(f"missing cutout: {sid}")
        iw, ih = Image.open(p).size
        # keep visual sizes honest: a tall object at width w would look enormous,
        # so normalise by the longest edge rather than raw width
        longest = max(iw, ih)
        w_eff = w if iw >= ih else w * (iw / longest) * 1.35
        objs.append({"id": sid, "x": round(x, 2), "y": round(y, 2),
                     "w": round(max(w_eff, 3.0), 2), "rot": rot, "z": z,
                     "title": {"vi": TITLES[sid][0], "en": TITLES[sid][1]},
                     "src": f"/assets/obj/{sid}.webp"})

    scene = {
        "title": {"vi": "GIỮA DÒNG", "en": "AFLOAT"},
        "subtitle": {
            "vi": "Kho lưu trữ sống của người Việt tại Campuchia",
            "en": "A living archive of Vietnamese communities in Cambodia",
        },
        "aspect": ASPECT,
        "background": "/assets/bg.webp",
        "objects": objs,
    }
    out = os.path.join(ROOT, "content/scene.json")
    with open(out, "w") as f:
        json.dump(scene, f, ensure_ascii=False, indent=1)
    print(f"wrote {len(objs)} objects -> content/scene.json")


if __name__ == "__main__":
    main()
