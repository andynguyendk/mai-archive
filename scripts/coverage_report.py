"""How much of each rest plate does its hover art actually cover?

A toggle (hide the plate, show the lift) is only safe where the lift covers the plate.
Where it does not, the uncovered strip would blink out on hover, so those objects are the
ones to either fix or exempt.
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = "/home/nd/mai-archive"
OBJ = os.path.join(ROOT, "assets", "obj")
sc = json.load(open(os.path.join(ROOT, "content", "scene.json")))

rows = []
for o in sorted(sc["objects"], key=lambda x: x["z"]):
    pid = o["id"]
    rest = Image.open(os.path.join(OBJ, pid + ".webp")).convert("RGBA")
    hov = Image.open(os.path.join(OBJ, pid + ".hover.webp")).convert("RGBA")
    # compare in the rest plate's own pixel grid: the lift is drawn into the same box
    if hov.size != rest.size:
        hov = hov.resize(rest.size, Image.LANCZOS)
    ra = np.asarray(rest)[:, :, 3] > 200
    ha = np.asarray(hov)[:, :, 3] > 200
    if ra.sum() == 0:
        continue
    covered = (ra & ha).sum() / ra.sum()
    spill = (ha & ~ra).sum() / max(1, ra.sum())
    rows.append((pid, covered, spill, ra.sum(), ha.sum()))

rows.sort(key=lambda r: r[1])
print(f"{'object':26}{'plate covered':>14}{'lift beyond plate':>19}{'plate px':>10}")
for pid, c, s, rp, hp in rows:
    flag = "  <-- gap" if c < 0.90 else ""
    print(f"{pid:26}{c * 100:13.1f}%{s * 100:18.1f}%{rp:10d}{flag}")

gaps = [r for r in rows if r[1] < 0.90]
print(f"\n{len(gaps)} of {len(rows)} objects would lose area in a hard toggle.")
