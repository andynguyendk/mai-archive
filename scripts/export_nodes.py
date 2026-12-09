#!/usr/bin/env python3
"""Build scene.json and the object plates straight from Figma node exports.

Each object is fetched with the MCP `get_screenshot` tool, which returns the node
rendered on its own at its own bounds. That makes the pipeline simple: the node's
bounding box gives the position, and the render is the artwork, so nothing has to be
recovered algebraically from a flattened frame and no rotation has to be guessed.

Two things the exports need before they can go on the page:

  * they come back fully opaque, so white paper is baked into every pixel. Multiply
    blending makes white a no-op, but the hover drop-shadow would trace the rectangle.
    Alpha is therefore rebuilt from how far each pixel departs from white.
  * the render is already axis-aligned, so the scene must carry rotation 0 and size
    the plate to the node's bounding box.

Usage:
  export_nodes.py            # use the local cache, no API calls
  export_nodes.py --fetch    # re-download every node first
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

FILE_KEY = "9EoRi21SUqrCLZGhBVny7s"
FRAME = "69:64"
NODE_DIR = "/tmp/noderenders"
CACHE = "/tmp/node_ids.json"
MCP = ".venv-img/bin/python"
PY = "scripts/figma_mcp.py"


def load_ids():
    """rect id per scene object id, mapped by position."""
    return json.load(open(CACHE))


def fetch(pid, node_id):
    out = subprocess.run(
        [PY, PY, "figma_mcp.py", "call", "get_screenshot",
         json.dumps({"fileKey": FILE_KEY, "nodeId": node_id, "maxDimension": 1200})],
        capture_output=True, text=True,
    ).stdout
    m = re.search(r"https://www\.figma\.com/api/mcp/asset/[^\"\s]+\.png", out)
    if not m:
        raise SystemExit(f"{pid}: no asset URL in reply: {out[:300]}")
    path = f"{NODE_DIR}/{pid}.png"
    subprocess.run(["curl", "-f", "-L", "-s", "-o", path, m.group(0)], check=True)
    return path


def plate(path):
    """Opaque node render -> RGBA plate whose alpha hugs the painted shape."""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    # how far each pixel sits below white; white is the multiply identity
    dep = (255.0 - a.min(axis=2)) / 255.0
    alpha = np.clip(dep * 3.4, 0, 1) ** 0.75
    out = np.empty((a.shape[0], a.shape[1], 4), dtype=np.uint8)
    out[..., :3] = a.astype(np.uint8)
    out[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def main():
    fetch_all = "--fetch" in sys.argv
    ids = load_ids()
    tree = json.load(open("drive_assets/figma/tree-d3.json"))

    def find(node, nid):
        if node.get("id") == nid:
            return node
        for c in node.get("children", []):
            hit = find(c, nid)
            if hit:
                return hit

    frame = find(tree["document"], FRAME)
    fb = frame["absoluteBoundingBox"]
    fw, fh = fb["width"], fb["height"]

    scene = json.load(open("content/scene.json"))
    os.makedirs(NODE_DIR, exist_ok=True)

    for o in scene["objects"]:
        pid = o["id"]
        node = find(tree["document"], ids[pid])
        bb = node["absoluteBoundingBox"]
        p = f"{NODE_DIR}/{pid}.png"
        if fetch_all or not os.path.exists(p):
            p = fetch(pid, ids[pid])
        img = plate(p)
        # longest edge 900 keeps each plate well under the Pages per-file ceiling
        s = min(1.0, 900.0 / max(img.size))
        if s < 1.0:
            img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
        out = f"assets/obj/{pid}.webp"
        img.save(out, "WEBP", quality=95, method=4, exact=True)

        # node bounds are already the axis-aligned extent Figma draws, so no rotation
        o["x"] = round((bb["x"] - fb["x"]) / fw * 100, 4)
        o["y"] = round((bb["y"] - fb["y"]) / fh * 100, 4)
        o["w"] = round(bb["width"] / fw * 100, 4)
        o["h"] = round(bb["height"] / fh * 100, 4)
        o["rot"] = 0
        o["scaleMode"] = "node"
        print(f"  {pid:26} {img.size}  at {o['x']:.1f}%,{o['y']:.1f}%  {o['w']:.1f}x{o['h']:.1f}%")

    scene["aspect"] = [fw, fh]
    json.dump(scene, open("content/scene.json", "w"), indent=1, ensure_ascii=False)
    print(f"wrote content/scene.json: {len(scene['objects'])} objects")


if __name__ == "__main__":
    main()
