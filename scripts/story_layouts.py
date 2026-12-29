#!/usr/bin/env python3
"""Build content/story-layouts.json from the three special STORY frames.

Khăn chàng, Đinh búa and Lời ru have their own Figma frames, not the standard
template. Their geometry (placements, image crops, text blocks) is frozen here
from drive_assets/figma/nodes-20261220.json so the page can lay them out exactly.

Run:  python3 scripts/story_layouts.py
"""
import copy, json, math, os
from itertools import groupby

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODES = os.path.join(ROOT, "drive_assets", "figma", "nodes-20261220.json")
OUT = os.path.join(ROOT, "content", "story-layouts.json")

d = json.load(open(NODES))

def frame(nid):
    doc = d["nodes"][nid]["document"]
    return doc, doc["absoluteBoundingBox"]

def find(doc, nid):
    if doc["id"] == nid: return doc
    for c in doc.get("children", []):
        r = find(c, nid)
        if r: return r
    return None

def hexcol(c):
    return "#%02x%02x%02x" % (round(c["r"] * 255), round(c["g"] * 255), round(c["b"] * 255))

def text(node, blocks):
    st = node.get("style", {})
    fills = node.get("fills", [])
    ov = node.get("characterStyleOverrides") or []
    tbl = {int(k): v for k, v in node.get("styleOverrideTable", {}).items()}
    # the first override style that covers everything wins (used by the source note)
    full = None
    if ov and all(x == ov[0] for x in ov) and ov[0]:
        full = tbl.get(ov[0], {})
    fs = (full or {}).get("fontSize", st.get("fontSize"))
    f = (full or {}).get("fills", fills)
    col = hexcol(f[0]["color"]) if f and f[0].get("type") == "SOLID" else None
    fam = st.get("fontFamily")
    weight = st.get("fontWeight")
    italic = bool(st.get("fontStyle", "").lower().find("italic") >= 0) or bool((full or {}).get("italic"))
    return {
        "node": node["id"],
        "blocks": blocks,
        "font": fam,
        "weight": weight,
        "italic": italic,
        "fs": fs,
        "lh": round(st.get("lineHeightPx", 0), 3),
        "color": col,
        "x": round(node["absoluteBoundingBox"]["x"] - frame_bb["x"], 1),
        "y": round(node["absoluteBoundingBox"]["y"] - frame_bb["y"], 1),
        "w": round(node["absoluteBoundingBox"]["width"], 1),
    }

def image(node, plate=None, fit=None):
    f = node["fills"][0]
    bb = node["absoluteBoundingBox"]
    tr = f.get("imageTransform")
    # A turned Figma node (the big Khăn plate, 216:5, sits at -90°) reports the axis-
    # aligned box of the turned shape, while its imageTransform lives in the node's own
    # space. Turn the box back for the holder and keep the same centre, so the CSS
    # rotation lands the artwork exactly on the Figma footprint.
    rot = node.get("rotation") or 0.0
    fig_deg = round(math.degrees(rot)) if abs(rot) > 0.005 else 0
    # Figma counts counterclockwise positive; CSS turns clockwise, so the sign flips.
    css_deg = -fig_deg
    x, y, w, h = bb["x"] - frame_bb["x"], bb["y"] - frame_bb["y"], bb["width"], bb["height"]
    if abs(fig_deg) == 90:
        w, h = h, w
        x += (bb["width"] - w) / 2
        y += (bb["height"] - h) / 2
    out = {
        "node": node["id"],
        "src": plate if plate is not None else ("decor" if node["name"] == "decor" else None),
        "x": round(x, 1),
        "y": round(y, 1),
        "w": round(w, 1),
        "h": round(h, 1),
        # Figma blends the watercolour scans with the paper (MULTIPLY); one
        # Khăn image carries its own alpha instead (PASS_THROUGH).
        "blend": node.get("blendMode", "PASS_THROUGH"),
    }
    if css_deg:
        out["rotate"] = css_deg
    if fit:
        out["fit"] = fit
    # A "natural" fit keeps the crop's source proportions inside the Figma box.
    if tr and (not fit or fit == "natural"):
        out["crop"] = [round(tr[0][0], 4), round(tr[0][2], 4), round(tr[1][0] * 0 + tr[1][1], 4), round(tr[1][2], 4)] if False else [
            round(tr[0][0], 4), round(tr[0][2], 4), round(tr[1][1], 4), round(tr[1][2], 4)]
    return out

out = {}

# ---------------- STORY_Đinh búa (224:8) ----------------
doc, frame_bb = frame("224:8")
img_map = [("224:17", "1", None), ("224:20", "2", "cover"), ("224:21", "3", "cover"), ("225:24", "4", "cover")]
texts = [
    text(find(doc, "224:18"), {"vi": [0], "en": [0, 1]}),
    text(find(doc, "224:22"), {"vi": [1], "en": [2]}),
]
out["mai-dinh-bua"] = {
    "frameW": 1280, "frameH": 2482,
    "images": [image(find(doc, n), p, fit) for n, p, fit in img_map],
    "texts": texts,
}
# Client round 2: the closing text + image 4 block sat too low. Raise that block by
# three paper-grid cells (105 frame px) and keep the frame's own bottom margin.
out["mai-dinh-bua"]["images"][3]["y"] -= 105.0
out["mai-dinh-bua"]["texts"][1]["y"] -= 105.0

# ---------------- STORIES-Khăn (117:171) ----------------
doc, frame_bb = frame("117:171")
img_map = [
    ("124:195", "1"), ("120:182", "2"), ("120:181", "3"), ("216:5", "4"),
    ("120:185", "5"), ("122:190", "6"), ("122:188", "7"), ("122:192", "8"),
    ("122:191", "9"), ("122:189", "10"), ("287:103", "decor"),
]
texts = [
    text(find(doc, "116:141"), {"vi": [0], "en": [0]}),
    text(find(doc, "120:183"), {"vi": [1, 2], "en": [1, 2]}),
    text(find(doc, "125:197"), {"vi": [3, 4], "en": [3]}),
    text(find(doc, "287:105"), {"vi": [5], "en": [4]}),
]
out["mai-khan-chang"] = {
    "frameW": 1280, "frameH": 8180,
    "images": [image(find(doc, t[0]), t[1], t[2] if len(t) > 2 else None) for t in img_map],
    "texts": texts,
}
# The turn of the big plate (image 4) comes from the node's own Figma rotation above.
# Client round 2 follow-up: the big plate (image 4, node 216:5) is an upright portrait
# in the delivery and only reads right with no turn; the frame's quarter turn lays it
# on its side. Drop the rotation and fit the portrait artwork inside the landscape
# footprint the frame gave the turned plate, so the spacing above and below is kept.
im4 = out["mai-khan-chang"]["images"][3]
cx, cy = im4["x"] + im4["w"] / 2, im4["y"] + im4["h"] / 2
nh = im4["w"]  # height of the quarter-turned footprint
nw = nh * (im4["w"] / im4["h"])
im4.pop("rotate", None)
im4.update(x=round(cx - nw / 2, 1), y=round(cy - nh / 2, 1),
           w=round(nw, 1), h=round(nh, 1))
# Client follow-up: turn this plate a quarter counter-clockwise from upright.
im4["rotate"] = -90
# English runs longer than Vietnamese: its first paragraph ends at frame y 1805.6, over
# the plate's top at 1660.4. Give English its own geometry: push the plate down to
# 1829.6 (24 clear of the paragraph, 33 above the next at 2515), all else unchanged.
en = copy.deepcopy(out["mai-khan-chang"])
en["images"][3]["y"] = round(en["images"][3]["y"] + 169.2, 1)
out["mai-khan-chang"]["variants"] = {"en": en}

# ---------------- STORY-lời ru (280:21) ----------------
doc, frame_bb = frame("280:21")
img_map = [("280:40", "1"), ("282:61", "2")]  # closing plate 3 is placed by the flow below
decor_y = [2015, 2192, 2369, 2544, 2755, 2991]
decor_x = [428, 428, 428, 428, 428, 434]
decor = find(doc, "284:63")
images = [image(find(doc, n), p) for n, p in img_map]
for x, y in zip(decor_x, decor_y):
    dnode = json.loads(json.dumps(decor))
    dnode["name"] = "decor"
    dnode["absoluteBoundingBox"]["x"] = frame_bb["x"] + x
    dnode["absoluteBoundingBox"]["y"] = frame_bb["y"] + y
    images.append(image(dnode, "decor"))

texts = [
    text(find(doc, "280:38"), [0]),
    text(find(doc, "280:43"), [1]),
    text(find(doc, "280:45"), [2]),
    text(find(doc, "281:49"), [3]),
    text(find(doc, "281:51"), [4]),
    text(find(doc, "281:59"), [5]),
    text(find(doc, "281:57"), [6]),
    text(find(doc, "284:73"), [7]),
]
for t in texts:
    if isinstance(t["blocks"], list):
        t["blocks"] = {"vi": t["blocks"], "en": t["blocks"]}

close_fill = find(doc, "282:62")["fills"][0]
ctr = close_fill["imageTransform"]
out["mai-loi-ru"] = {
    "frameW": 1280, "frameH": 5450,
    "images": images,
    "texts": texts,
    # The frame lays out only the first seven verses; the rest of the poem, the
    # closing image and the note continue below in the same text column.
    "flow": {
        "x": 540, "y": 3200, "w": 552,
        "fs": 29, "lh": 37.12, "font": "Lora", "color": "#1b487b",
        "blocks": {"vi": list(range(8, 36)), "en": list(range(8, 36))},
        "thenImage": "3",
        "thenBlend": find(doc, "282:62").get("blendMode", "PASS_THROUGH"),
        "thenImageCrop": [round(ctr[0][0], 4), round(ctr[0][2], 4), round(ctr[1][1], 4), round(ctr[1][2], 4)],
        "thenW": 1275,
        "thenH": 497,
        "thenBlocks": {"vi": [36], "en": [36]},
    },
}

# Every story now opens with the author credit line (a <p> before the first
# paragraph), so each story has one extra leading block, every frozen Figma block
# index moves up by one. Block 0 (the credit) is drawn above the first text box by app.js.
def _shift(blocks, n=1):
    if isinstance(blocks, dict):
        return {k: _shift(v, n) for k, v in blocks.items()}
    return [i + n for i in blocks]

def _shift_geom(g):
    for t in g.get("texts", []):
        t["blocks"] = _shift(t["blocks"])
    if "flow" in g:
        g["flow"]["blocks"] = _shift(g["flow"]["blocks"])
        g["flow"]["thenBlocks"] = _shift(g["flow"]["thenBlocks"])

for g in out.values():
    _shift_geom(g)
    for v in (g.get("variants") or {}).values():
        _shift_geom(v)

json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
print("wrote", OUT, "stories:", list(out))
