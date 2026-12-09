#!/usr/bin/env python3
"""Build content/scene.json and assets/bg.webp from the AFLOAT Figma file.

The artists' composition lives in Figma frame HOME-TRANG1 (1728x985). This reads it
through the Figma REST API and writes exactly what the page needs, so the site never
hand-maintains coordinates again.

  python3 scripts/from_figma.py            # fetch, compose, write
  python3 scripts/from_figma.py --dry-run  # report only

Coordinates become percentages of the frame. Rotation comes from each node's
relativeTransform matrix, not the `rotation` field, because the matrix is what the
renderer actually uses. Fills are STRETCH in the file, so both width and height are
carried through; the renderer must not use height:auto.
"""
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request

TOKEN_PATHS = ["/home/nd/.hermes/.env", "/home/nd/.hermes/.figma-token"]
KEY = "9EoRi21SUqrCLZGhBVny7s"
FRAME = "69:64"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# folder number in the Drive delivery -> page id
PLATE_IDS = {
    1: "lucrezia-cua", 2: "lucrezia-giay-to", 3: "mai-ca-go", 4: "mai-khan-chang",
    5: "mai-nap-xoong", 6: "lucrezia-bep-ca-rang", 7: "lucrezia-ca", 8: "lucrezia-lu-nuoc",
    9: "lucrezia-luoi-danh-ca", 10: "lucrezia-tien-dong-duong", 11: "lucrezia-vong",
    12: "mai-cay-mahat", 13: "mai-dinh-bua", 14: "mai-muoi", 15: "mai-ruot-ngua",
    16: "mai-mo-neo", 17: "mai-vuon-mini", 18: "mai-non-la", 19: "lucrezia-nuoc",
    20: "mai-loi-ru",
}

# Bilingual titles, used for the accessible name and for any item whose story has not
# been written yet. Kept next to the plate map so a new object needs one edit.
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


def token():
    """Read the PAT from ~/.hermes/.env, where it is stored as FIGMA=figd_..."""
    env = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env):
        for line in open(env):
            line = line.strip().strip('"').strip("'")
            if "=" in line:
                key, _, val = line.partition("=")
                if key.strip().upper() == "FIGMA":
                    return val.strip().strip('"').strip("'")
            if line.startswith("figd_"):
                return line
    for p in TOKEN_PATHS[1:]:
        if os.path.exists(p):
            return open(p).read().strip()
    raise SystemExit("no Figma token found in ~/.hermes/.env (FIGMA=...) or ~/.hermes/.figma-token")


TOK = token()


def api(path, timeout=240, retries=3):
    req = urllib.request.Request(f"https://api.figma.com/v1/{path}",
                                 headers={"X-Figma-Token": TOK})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                wait = 30 * (attempt + 1)
                print(f"  rate limited, waiting {wait}s ...")
                time.sleep(wait)
                continue
            raise


def file_tree(depth=3):
    """Fetch the file once and keep it. The document payload is big and Figma
    throttles repeat reads hard, so a cached copy makes rebuilds instant."""
    cache = os.path.join(ROOT, "drive_assets", "figma", f"tree-d{depth}.json")
    # The cache is trusted while it exists: the document only needs refetching when the
    # client has actually changed the file, and refetching into a 429 is worse than
    # being a version behind. Use --fresh after an edit.
    if os.path.exists(cache) and "--fresh" not in sys.argv:
        print(f"using cached {os.path.relpath(cache, ROOT)}")
        return json.load(open(cache))
    print(f"reading file {KEY} from the API ...")
    doc = api(f"files/{KEY}?depth={depth}")
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(doc, open(cache, "w"))
    return doc


def fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    urllib.request.urlretrieve(url, path)
    return path


def find(node, nid):
    if node.get("id") == nid:
        return node
    for c in node.get("children", []):
        hit = find(c, nid)
        if hit:
            return hit
    return None


def main():
    dry = "--dry-run" in sys.argv
    doc = file_tree(3)
    frame = find(doc["document"], FRAME)
    if not frame:
        raise SystemExit(f"frame {FRAME} not in file")

    fb = frame["absoluteBoundingBox"]
    fx, fy, fw, fh = fb["x"], fb["y"], fb["width"], fb["height"]
    print(f"frame {frame['name']} {fw:.0f}x{fh:.0f} at ({fx:.0f},{fy:.0f})")

    kids = frame.get("children", [])
    backgrounds, objects = [], []
    for idx, c in enumerate(kids):
        fill = (c.get("fills") or [{}])[0]
        bb = c.get("absoluteBoundingBox")
        if not bb or not fill.get("imageRef"):
            continue
        if bb["width"] >= fw - 1 and bb["height"] >= fh - 1:
            backgrounds.append((c, fill))
        else:
            objects.append((idx, c, fill))

    # Identify which delivered plate each object holds, by the aHash of its fill.
    # The image map is cached alongside the tree: Figma throttles the images endpoint
    # as hard as the document one, and it changes only when a fill is repointed.
    img_cache = os.path.join(ROOT, "drive_assets", "figma", "images.json")
    if os.path.exists(img_cache) and "--fresh" not in sys.argv:
        imgs = json.load(open(img_cache))
    else:
        imgs = api(f"files/{KEY}/images")
        imgs = imgs.get("meta", {}).get("images", imgs.get("images", {}))
        json.dump(imgs, open(img_cache, "w"))
    cache = os.path.join(ROOT, "drive_assets", "figma")
    from PIL import Image
    import numpy as np

    def ahash(path, n=16):
        a = np.array(Image.open(path).convert("L").resize((n, n), Image.LANCZOS), dtype=float)
        return (a > a.mean()).flatten()

    plates = {}
    plate_dir = os.path.join(ROOT, "drive_assets", "home")
    for f in sorted(os.listdir(plate_dir)):
        if f.lower().endswith(".png"):
            plates[int(os.path.splitext(f)[0])] = ahash(os.path.join(plate_dir, f))
    def local_plate(ref):
        """Every imageRef is already saved as <ref>.png in the cache. The images
        endpoint is rate limited harder than anything else in the API, so once the
        files exist there is no reason to ask Figma for URLs again."""
        path = os.path.join(cache, ref + ".png")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            return path
        return fetch(imgs[ref], path)

    rows = []
    for idx, c, fill in objects:
        ref = fill["imageRef"]
        bb = c["absoluteBoundingBox"]
        p = local_plate(ref)
        h = ahash(p)
        num, dist = min(((n, int((h != ph).sum())) for n, ph in plates.items()),
                        key=lambda t: t[1])
        if dist > 12:
            print(f"  ! {c['id']}: weakest plate match #{num} dist={dist}/256")
        # Prefer the matrix when present; the depth=3 payload omits it and gives
        # `rotation` in degrees instead (clockwise positive, as Figma renders it).
        tr = c.get("relativeTransform")
        if tr:
            deg = math.degrees(math.atan2(tr[1][0], tr[0][0]))
        else:
            deg = float(c.get("rotation", 0.0))

        # absoluteBoundingBox is the box around the *rotated* shape, not its true
        # size. Invert it: for w x h at angle t the AABB is
        #   W = w|cos t| + h|sin t|,  H = w|sin t| + h|cos t|
        # Un-rotating this keeps the object from drifting as it turns.
        W_, H_ = bb["width"], bb["height"]
        co, si = abs(math.cos(math.radians(deg))), abs(math.sin(math.radians(deg)))
        det = co * co - si * si
        if abs(det) < 1e-6:
            tw, th = W_, H_
        else:
            tw = (W_ * co - H_ * si) / det
            th = (H_ * co - W_ * si) / det
        if tw <= 0 or th <= 0:                       # degenerate at 45 deg; use AABB
            tw, th = W_, H_

        # The AABB centre equals the shape's centre, so centre-based placement keeps
        # the rotation pivot correct.
        cx = (bb["x"] - fx) + W_ / 2
        cy = (bb["y"] - fy) + H_ / 2
        rows.append({
            "id": PLATE_IDS[num], "rect": c["id"], "plate": num, "dist": dist,
            "x": (cx - tw / 2) / fw * 100,
            "y": (cy - th / 2) / fh * 100,
            "w": tw / fw * 100,
            "h": th / fh * 100,
            "rot": round(deg, 3),
            "opacity": round(c.get("opacity", 1), 3),
            "z": len(rows) + 1,
            # Each fill crops and scales its plate inside the rectangle. Without this
            # the plate is stretched edge to edge and every object comes out at the
            # wrong size. Stored as [scaleX, scaleY, offsetX, offsetY].
            "crop": (lambda t: [round(t[0][0], 5), round(t[1][1], 5),
                                round(t[0][2], 5), round(t[1][2], 5)]
                     if t else [1.0, 1.0, 0.0, 0.0])(fill.get("imageTransform")),
            "scaleMode": fill.get("scaleMode") or "STRETCH",
        })

    if len(rows) != 20:
        raise SystemExit(f"expected 20 objects, found {len(rows)}")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != 20:
        dupes = {i for i in ids if ids.count(i) > 1}
        raise SystemExit(f"duplicate plate ids: {sorted(dupes)}")

    print(f"\n{'page id':24}{'rect':9}{'x%':>7}{'y%':>7}{'w%':>7}{'h%':>7}{'rot':>8}{'op':>6}")
    for r in sorted(rows, key=lambda r: r["z"]):
        print(f"{r['id']:24}{r['rect']:9}{r['x']:7.2f}{r['y']:7.2f}"
              f"{r['w']:7.2f}{r['h']:7.2f}{r['rot']:8.2f}{r['opacity']:6}")

    # Background: the file stacks a paper base under the painting, and the painting
    # layer is at 50% opacity with a MULTIPLY blend. Composite them the way Figma
    # does, or every pixel of the page comes out a shade too dark.
    if backgrounds:
        base = backgrounds[0]
        top = backgrounds[1] if len(backgrounds) > 1 else backgrounds[0]
        tmp = []
        for node, fill in (base, top):
            ref = fill["imageRef"]
            path = os.path.join(cache, ref + ".png")
            if not (os.path.exists(path) and os.path.getsize(path) > 1000):
                fetch(imgs[ref], path)
            tmp.append(path)
        bottom_img = Image.open(tmp[0]).convert("RGB")
        top_img = Image.open(tmp[1]).convert("RGB").resize(bottom_img.size, Image.LANCZOS)
        alpha = top[0].get("opacity")
        if alpha is None:
            alpha = 1.0
        from PIL import ImageChops
        # multiply, then mix toward the paper by the layer's opacity
        mult = ImageChops.multiply(bottom_img, top_img)
        merged = Image.blend(bottom_img, mult, alpha)
        print(f"background: paper + painting at alpha {alpha} (multiply)")
        out_bg = os.path.join(ROOT, "assets", "bg.webp")
        if not dry:
            w = 2800
            merged.resize((w, round(w * merged.height / merged.width)), Image.LANCZOS) \
                  .save(out_bg, "WEBP", quality=92, method=6)
        print(f"  -> {out_bg} "
              f"({os.path.getsize(out_bg)//1024 if os.path.exists(out_bg) else 0} KB)")

    scene = {
        "aspect": [round(fw, 4), round(fh, 4)],
        "background": "/assets/bg.webp",
        "source": {"figmaFrame": FRAME, "fileKey": KEY, "frameName": frame["name"],
                   "version": doc.get("version")},
        "objects": [
            {**{k: (round(v, 3) if isinstance(v, float) else v)
                for k, v in r.items() if k in ("id", "x", "y", "w", "h", "rot", "opacity",
                                               "z", "crop", "scaleMode")},
             "title": {"vi": TITLES[r["id"]][0], "en": TITLES[r["id"]][1]}}
            for r in rows],
    }
    # Objects: Figma stretches each delivered plate (opaque, white paper and all)
    # into its rectangle and blends it MULTIPLY, which is exactly what makes the paper
    # vanish into the painting. So export the plate as-is at plate size, keep the
    # rectangle's own aspect, and let the browser multiply. No alpha, no trimming,
    # no halo to chase.
    obj_dir = os.path.join(ROOT, "assets", "obj")
    if not dry:
        os.makedirs(obj_dir, exist_ok=True)
        for r in rows:
            src = os.path.join(plate_dir, f"{r['plate']:02d}.png")
            # Keep the plate's own alpha. Transparent pixels are stored as black in
            # the delivered PNGs, so dropping alpha would paint a black box behind
            # every object. The plate is opaque only where the object is painted.
            im = Image.open(src).convert("RGBA")
            # imageTransform selects the region of the SOURCE plate that the fill
            # shows; that region is then stretched across the whole rectangle. It is
            # not a placement inside the rect: measurement of the frame shows painted
            # ink covering 90-100% of every rect whatever the transform says.
            t = r.get("crop") or [1.0, 1.0, 0.0, 0.0]
            sx, sy, ox, oy = t
            if (sx, sy, ox, oy) != (1.0, 1.0, 0.0, 0.0):
                cw, ch = im.width, im.height
                box = (ox * cw, oy * ch, (ox + sx) * cw, (oy + sy) * ch)
                im = im.crop(tuple(round(v) for v in box))
            elif r.get("scaleMode") == "FILL":
                # FILL scales the plate to cover the rectangle and crops the overflow,
                # so the plate keeps its aspect instead of being squashed to the box.
                # The aspect has to be computed in pixels: w and h are percentages of
                # different axes, so w/h in percent space is not the rectangle's shape.
                target = (r["w"] * fw) / (r["h"] * fh)
                have = im.width / im.height
                if have > target:                            # too wide: trim sides
                    nw = round(im.height * target)
                    off = (im.width - nw) // 2
                    im = im.crop((off, 0, off + nw, im.height))
                elif have < target:                          # too tall: trim top/bottom
                    nh = round(im.width / target)
                    off = (im.height - nh) // 2
                    im = im.crop((0, off, im.width, off + nh))
            long_edge = 900
            f = long_edge / max(im.size)
            if f < 1:
                im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
            dst = os.path.join(obj_dir, r["id"] + ".webp")
            im.save(dst, "WEBP", quality=90, method=6, exact=True)
        print(f"exported {len(rows)} plates -> {os.path.relpath(obj_dir, ROOT)}")

    if dry:
        print("\n(dry run, nothing written)")
        return
    out = os.path.join(ROOT, "content", "scene.json")
    json.dump(scene, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {out}: {len(scene['objects'])} objects, aspect {scene['aspect']}")


if __name__ == "__main__":
    main()
