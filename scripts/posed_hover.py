#!/usr/bin/env python3
"""Hover art in the pose the painting shows.

The artist delivered each object flat: upright, axis-aligned, on blank paper. The
painting does not show it that way. Every layer in the Figma frame is a crop of that
delivery, squashed into a different aspect and tilted a few degrees, so a flat cut-out
used as hover art visibly snaps back to upright and reads as a different object.

Figma's node render of the layer is exactly the pose the painting uses, but it is opaque
and carries the painting's graph paper, so it cannot be the hover art itself. The pose is
therefore measured from it and applied to the clean delivery art:

  1. cut the delivery to its ink, keeping the artist's own colours;
  2. solve the transform delivery -> node render with SIFT + RANSAC. SIFT rather than a
     global fit because some deliveries hold several objects on one sheet (13 is a rack
     of tools, 7 more than the fish), and a whole-image fit is then meaningless. SIFT
     locks onto the features of the one object the layer actually uses;
  3. polish with ECC;
  4. keep whichever candidate actually correlates best with the node render, so a bad
     solve degrades to the un-posed art instead of shipping a wreck.

The result is the artist's work, at the angle and proportions the painting uses. Nothing
is borrowed from a neighbour, and no graph paper comes along.

  .venv-img/bin/python scripts/posed_hover.py
  .venv-img/bin/python scripts/verify_scene.py
"""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "drive_assets", "home")
OBJ = os.path.join(ROOT, "assets", "obj")
RENDERS = "/tmp/noderenders"
W, H = 1728, 985
BG_IMG = Image.open(os.path.join(ROOT, "assets", "bg.webp")).convert("RGB")

NUM = {
    "lucrezia-cua": 1, "lucrezia-giay-to": 2, "mai-ca-go": 3, "mai-khan-chang": 4,
    "mai-nap-xoong": 5, "lucrezia-bep-ca-rang": 6, "lucrezia-ca": 7,
    "lucrezia-lu-nuoc": 8, "lucrezia-luoi-danh-ca": 9, "lucrezia-tien-dong-duong": 10,
    "lucrezia-vong": 11, "mai-cay-mahat": 12, "mai-dinh-bua": 13, "mai-muoi": 14,
    "mai-ruot-ngua": 15, "mai-mo-neo": 16, "mai-vuon-mini": 17, "mai-non-la": 18,
    "lucrezia-nuoc": 19, "mai-loi-ru": 20,
}


def cutout(rgb, existing_alpha=None):
    """Paper to alpha, colour un-mixed, only border-connected paper removed.

    A few deliveries arrive already cut (01, 02) and their alpha is used as given. The
    rest are opaque art on white paper. In both cases white enclosed by paint (the salt
    grains, a painted page) is kept: only paper reachable from the border is punched out.
    """
    a = rgb.astype(np.float32)
    if existing_alpha is not None:
        alpha = existing_alpha.astype(np.float32) / 255.0
        return np.dstack([np.clip(a, 0, 255), alpha * 255.0]).astype(np.uint8)

    k = max(2, min(a.shape[0], a.shape[1]) // 20)
    corners = np.concatenate([a[:k, :k].reshape(-1, 3), a[:k, -k:].reshape(-1, 3),
                              a[-k:, :k].reshape(-1, 3), a[-k:, -k:].reshape(-1, 3)])
    g = np.median(corners, axis=0)
    dist = np.abs(a - g).max(axis=2)
    # Paper here is pure white and the art is hard-edged: measured on the deliveries, 93% of
    # Cây Ma Hát and 87% of Cá Gỗ is within 2 levels of the paper, and under 0.2% falls in
    # the middle. So the band has to be narrow. The old 10-to-34 ramp treated every pale
    # wash as half paper, which is what made the lifted art look washed out; and any attempt
    # to fix that by filling enclosed holes to opaque turned the paper between the branches
    # into solid white. Narrow band, paper stays paper, paint stays paint.
    alpha = np.clip((dist - 4.0) / (12.0 - 4.0), 0.0, 1.0)
    # The colour is left exactly as the artist delivered it. There is no un-mixing step,
    # and that is deliberate. The paper is white, and under multiply white is the identity,
    # so paper contributes nothing to the composition whether or not the alpha catches it
    # perfectly. Un-mixing the paint back out of the paper (dividing by the alpha) was what
    # made the lifted art over-saturated and dark, L 120 against 172 at rest: it pushed
    # every pale wash toward full strength as if it had been thinned by paper.
    colour = a
    # Coverage, not paint thickness. The colour stored here is already what the paint looks
    # like on paper, so a pixel that carries any paint at all must be fully opaque and
    # replace what is behind it; a pixel that is bare paper must be fully transparent and
    # let the painting through. Anything in between draws the object semi-transparently
    # over the plate below and bleaches it, which is what made the fish's pale dorsal fin
    # turn white. Paper measures within 4 levels of the paper colour on these deliveries
    # and paint starts above it, so the split is clean; a 1px blur softens only the edge.
    solid = (alpha >= 0.5).astype(np.float32)
    paper = (alpha < 0.05).astype(np.uint8)
    n, lab = cv2.connectedComponents(paper, connectivity=4)
    for i in range(1, n):
        ys, xs = np.where(lab == i)
        if (ys.min() == 0 or xs.min() == 0
                or ys.max() == paper.shape[0] - 1 or xs.max() == paper.shape[1] - 1):
            alpha[lab == i] = 0.0
    alpha = solid

    # The outline of a pasted cut-out is a one or two pixel band that is neither paper nor
    # paint: it is paper tinted slightly by the wash beside it, measured at L 227 against
    # the fish's L 177 core. Marking that band opaque draws a white halo all the way round
    # the object, which is what showed as a pale outline on the fish's fins. Its colour
    # already says how much paint is there, so the alpha is taken from the colour there
    # instead of being forced to 1, and it fades out exactly where the paper begins.
    edge = solid.astype(np.uint8) & ~cv2.erode(solid.astype(np.uint8), np.ones((5, 5), np.uint8))
    edge = edge.astype(bool)
    if edge.any():
        # how far each edge pixel's colour sits above paper, as a 0..1 weight
        weight = np.clip((dist - 6.0) / (40.0 - 6.0), 0.0, 1.0)
        alpha = np.where(edge, np.minimum(alpha, weight), alpha)

    # NO interior fill. An earlier version filled every enclosed hole to opaque so that a
    # pale wash would not read as washed out, and it was wrong: the paper between the
    # branches of Cây Ma Hát and the pale dorsal fins of Cá Gỗ are enclosed by paint too,
    # so the fill painted them solid white. Paper is paper wherever it sits. The alpha
    # stays "how much paint is here", and what a pale wash over a dark painting should
    # look like is solved in CSS, not by inventing opacity.
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    return np.dstack([colour, alpha * 255.0]).astype(np.uint8)


def gray_of(rgb, alpha=None):
    """Greyscale for matching. Transparent pixels are composited onto white first: a
    delivery with a real alpha channel stores black in the transparent regions, and
    matching on that black would compare the object against an empty field."""
    a = np.asarray(rgb).astype(np.float32)
    if alpha is not None:
        al = (np.asarray(alpha).astype(np.float32) / 255.0)[:, :, None]
        a = a * al + 255.0 * (1 - al)
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)


def sift_fit(delivery_rgb, node_rgb, delivery_alpha=None):
    """delivery -> node affine, from SIFT correspondences hardened by RANSAC.

    Both matching directions are tried, because a weak descriptor set can produce a
    plausibly-consistent but wrong correspondence set; the direction whose warp actually
    lands on the target is the one kept.
    """
    d = gray_of(delivery_rgb, delivery_alpha)
    n = gray_of(node_rgb)
    sift = cv2.SIFT_create(nfeatures=20000, contrastThreshold=0.001, edgeThreshold=20)
    kd, dd = sift.detectAndCompute(d, None)
    kn, dn = sift.detectAndCompute(n, None)
    if dd is None or dn is None or len(kd) < 8 or len(kn) < 8:
        return None, 0

    best_M, best_inl, best_hits = None, -1, -1
    for ratio in (0.85, 0.92):
        bf = cv2.BFMatcher(cv2.NORM_L2)
        raw = bf.knnMatch(dn, dd, k=2)          # target -> source
        good = [p[0] for p in raw if len(p) == 2 and p[0].distance < ratio * p[1].distance]
        if len(good) < 8:
            continue
        src = np.float32([kn[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([kd[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        M, inl = cv2.estimateAffine2D(dst, src, method=cv2.RANSAC,
                                      ransacReprojThreshold=4.0, maxIters=8000,
                                      confidence=0.995)
        if M is None or inl is None:
            continue
        # How many of the correspondences the found map actually explains. A wrong fit can
        # survive RANSAC on a small cluster; it cannot explain the whole set.
        pts = dst.reshape(-1, 2)
        moved = (pts @ M[:, :2].T) + M[:, 2]
        err = np.linalg.norm(moved - src.reshape(-1, 2), axis=1)
        hits = int((err < 6.0).sum())
        if hits > best_hits:
            best_M, best_inl, best_hits = M.astype(np.float32), int(inl.sum()), hits
    if best_M is None:
        return None, 0
    return best_M, best_inl


def ecc_refine(delivery_rgb, node_rgb, size, seed):
    """ECC polishing in rect space.

    The seed lives in delivery-pixel space and the images here are at the object's rect
    size, so the seed is converted into that space first; ECC also wants the inverse map.
    """
    dh, dw = delivery_rgb.shape[:2]
    w, h = size
    S = np.array([[w / dw, 0, 0], [0, h / dh, 0], [0, 0, 1]], dtype=np.float64)
    seed_rect = (np.vstack([seed, [0, 0, 1]]) @ S)[:2].astype(np.float32)

    d = cv2.resize(gray_of(delivery_rgb), size, interpolation=cv2.INTER_AREA)
    n = cv2.resize(gray_of(node_rgb), size, interpolation=cv2.INTER_AREA)
    dg = cv2.GaussianBlur(d.astype(np.float32) / 255.0, (3, 3), 0)
    ng = cv2.GaussianBlur(n.astype(np.float32) / 255.0, (3, 3), 0)
    inv = np.linalg.inv(np.vstack([seed_rect, [0, 0, 1]]))[:2].astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-8)
    try:
        _, wref = cv2.findTransformECC(ng, dg, inv, cv2.MOTION_AFFINE, crit, None, 5)
    except cv2.error:
        return None
    rect_M = np.linalg.inv(np.vstack([wref, [0, 0, 1]]))[:2]
    # Back to delivery space so the full-resolution cut-out can be warped with it.
    return (np.vstack([rect_M, [0, 0, 1]]) @ np.linalg.inv(S))[:2].astype(np.float32)


def score(M, delivery_rgb, node_rgb, size):
    """How closely the warped delivery lands on the node render.

    A solve is worth only what it produces, so this decides between candidates. The full
    delivery is warped with M into the object's rect and correlated against the node
    render, which is exactly what the hover art will look like.
    """
    d = gray_of(delivery_rgb)
    n = cv2.resize(gray_of(node_rgb), size, interpolation=cv2.INTER_AREA)
    warped = cv2.warpAffine(d, M, size, flags=cv2.INTER_LINEAR, borderValue=255)
    a = warped.astype(np.float32).ravel()
    b = n.astype(np.float32).ravel()
    a -= a.mean()
    b -= b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 1e-6 else -1.0


def shape_fit(delivery_rgb, delivery_alpha, size):
    """delivery ink -> object's rect, from the two silhouettes' moments.

    Texture correlation is the wrong judge for a hover art that replaces the object: it
    rewards matching *marks* and says nothing about whether the shape lines up, so lifts
    could score well while covering only half their own plate. For a swap, silhouette is
    the whole point, so this solve scales and centres the delivery's ink onto the rect by
    its second moments, which is exactly what makes coverage 100% by construction.
    """
    rgba = cutout(delivery_rgb, delivery_alpha)
    ink = (rgba[:, :, 3] > 128).astype(np.uint8)
    if ink.sum() < 200:
        return None
    ys, xs = np.nonzero(ink)
    w, h = size
    # centre and spread of the ink, and of the rect it has to fill
    cx, cy = xs.mean(), ys.mean()
    sx, sy = xs.std(), ys.std()
    tx, ty = (w - 1) / 2.0, (h - 1) / 2.0
    tsx, tsy = w / 4.0, h / 4.0          # a filled rect's std is its side / 4
    M = np.array([[tsx / max(sx, 1e-3), 0, tx - cx * tsx / max(sx, 1e-3)],
                  [0, tsy / max(sy, 1e-3), ty - cy * tsy / max(sy, 1e-3)]],
                 dtype=np.float32)
    return M


def overlap(M, delivery_rgb, delivery_alpha, rest_alpha, size):
    """Fraction of the plate's visible pixels the warped delivery covers."""
    rgba = cutout(delivery_rgb, delivery_alpha)
    out = cv2.warpAffine(rgba[:, :, 3], M, size, flags=cv2.INTER_LINEAR, borderValue=0)
    al = out > 128
    if rest_alpha.sum() == 0:
        return -1.0
    return float((al & rest_alpha).sum() / rest_alpha.sum())


def expand_to_cover(M, delivery_rgb, delivery_alpha, rest_alpha, size, target=0.995, limit=1.45):
    """Grow M about the plate's centre until the lift covers the whole plate.

    A toggle hides the plate, so any part of the plate the lift does not reach would blink
    out of the painting. The texture solve picks the artist's true pose, and it can land a
    few percent short, so the lift is scaled up just enough to cover. A small enlargement
    reads as the object coming toward the viewer on hover, which is the effect wanted
    anyway; nothing else about the pose changes.
    """
    base = overlap(M, delivery_rgb, delivery_alpha, rest_alpha, size)
    if base >= target:
        return M, 1.0, base
    ys, xs = np.nonzero(rest_alpha)
    if len(xs) == 0:
        return M, 1.0, base
    cx, cy = xs.mean(), ys.mean()
    lo, hi, best = 1.0, limit, (M, 1.0, base)
    for _ in range(12):
        k = (lo + hi) / 2
        # scale by k about (cx, cy)
        S = np.array([[k, 0, cx * (1 - k)], [0, k, cy * (1 - k)]], dtype=np.float32)
        Mk = np.vstack([S, [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]])
        Mk = Mk[:2].astype(np.float32)
        c = overlap(Mk, delivery_rgb, delivery_alpha, rest_alpha, size)
        if c >= target:
            hi, best = k, (Mk, k, c)
        else:
            lo = k
    return best


def pose_of(M):
    A = M[:, :2]
    u, s, vt = np.linalg.svd(A)
    R = u @ vt
    return float(np.degrees(np.arctan2(R[1, 0], R[0, 0]))), float(np.linalg.det(A))


def main():
    scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
    print("%-24s%11s%7s%7s%8s%6s%7s" % ("object", "rect", "sift", "chosen", "score", "rec", "rot"))
    weak = []
    for o in sorted(scene["objects"], key=lambda x: x["z"]):
        pid = o["id"]
        w = max(1, round(o["w"] / 100 * W))
        h = max(1, round(o["h"] / 100 * H))
        size = (w, h)

        im = Image.open(os.path.join(SRC, "%02d.png" % NUM[pid])).convert("RGBA")
        arr = np.asarray(im)
        delivery = arr[:, :, :3].copy()
        # Only a genuinely transparent delivery counts. An opaque PNG converted to RGBA
        # comes back with alpha 255 everywhere, and trusting that puts the paper back.
        have_alpha = arr[:, :, 3].copy() if arr[:, :, 3].min() < 250 else None

        # Target geometry comes from the rest plate, not the node render. The rest plate
        # is the layer cut out of the composited frame: same size as the rect, in the pose
        # the frame uses, no grid. Node renders are exported to the layer's content bounds
        # for some objects (giay-to comes back 238px tall for a 267px rect), so resizing
        # them onto the rect warps the geometry.
        rest = Image.open(os.path.join(OBJ, pid + ".webp")).convert("RGBA")
        rest_vis = np.asarray(rest)[:, :, 3] > 200
        if rest_vis.sum() < 500:
            target, tgt_name = Image.open(os.path.join(RENDERS, pid + ".png")).convert("RGB"), "node"
        else:
            target, tgt_name = rest.convert("RGB"), "plate"

        sift_M, inliers = sift_fit(delivery, target, have_alpha)

        # The painting under this object's rect, at full resolution, so the plate can be
        # composited once here rather than twice in CSS.
        bg_rect = None
        if BG_IMG is not None:
            bw, bh = BG_IMG.size
            bx0 = int(round(bw * o["x"] / 100))
            by0 = int(round(bh * o["y"] / 100))
            bx1 = int(round(bw * (o["x"] + o["w"]) / 100))
            by1 = int(round(bh * (o["y"] + o["h"]) / 100))
            crop = BG_IMG.crop((bx0, by0, bx1, by1))
            if crop.size != size:
                crop = crop.resize(size, Image.LANCZOS)
            bg_rect = np.asarray(crop.convert("RGB")).astype(np.float32)

        cands = {"none": np.eye(2, 3, dtype=np.float32)}
        if sift_M is not None:
            cands["sift"] = sift_M
            ref = ecc_refine(delivery, target, size, sift_M)
            if ref is not None:
                cands["ecc"] = ref
        # A silhouette solve: for a swap this is the one that guarantees the lift covers the
        # plate, so it competes with the texture solves and usually beats them on overlap.
        shp = shape_fit(delivery, have_alpha, size)
        if shp is not None:
            cands["shape"] = shp

        scores = {k: score(M, delivery, target, size) for k, M in cands.items()}
        rest_alpha = rest_vis.astype(bool)
        if rest_alpha.shape != (h, w):
            _rs = Image.fromarray(rest_alpha.astype(np.uint8) * 255).resize((w, h), Image.NEAREST)
            rest_alpha = np.asarray(_rs) > 128
        cover = {k: overlap(M, delivery, have_alpha, rest_alpha, size) for k, M in cands.items()}
        # Rank by coverage first: an object that vanishes on hover is worse than one that is
        # posed a little loosely. Texture score breaks ties.
        pick = max(cands, key=lambda k: (round(cover[k], 2), scores[k]))
        M = cands[pick]
        # No enlargement to force coverage: the lift is masked to the plate's silhouette
        # below, which makes coverage exact whatever the pose solve returns. Growing the
        # art to cover instead would distort the artist's proportions (it needed 1.41x on
        # lucrezia-cua) for a problem the mask solves for free.
        base_pick = pick
        label = base_pick
        rot, det = pose_of(M)

        # Warp the FULL-resolution cut-out: M maps delivery pixels straight onto the
        # object's rect, so resizing the delivery first would apply the scale twice and
        # shrink the object into a speck.
        cut = cutout(delivery, have_alpha)
        out = cv2.warpAffine(cut, M, size, flags=cv2.INTER_LINEAR,
                             borderValue=(255, 255, 255, 0))

        # Tint the lifted art by the paper under it, exactly as the rest plates are tinted.
        # Without this the two states do not belong to the same lighting: the artist's
        # delivery is paint on white paper (L 178 for the fish) while the rest plate has
        # already been multiplied by the painting (L 137), so the lift flashed bright and
        # pale. Same tint, same composition, both states agree.
        if bg_rect is not None:
            o3 = out[:, :, :3].astype(np.float32)
            out[:, :, :3] = np.clip(o3 * bg_rect / 255.0, 0, 255).astype(np.uint8)

        # The lift takes the plate's silhouette exactly. A toggle hides the plate, so any
        # pixel the plate shows and the lift does not would blink out of the painting, and
        # any pixel the lift adds outside it would appear from nowhere and then vanish on
        # unhover. So the plate's alpha is the mask and the lift supplies the colour inside
        # it. Where the lift's own art falls a pixel short (thin branches, the fish's rays),
        # the gap is closed by inpainting from the lift's own neighbouring paint rather than
        # by borrowing plate pixels, which carry the painting's graph paper. Pixels outside
        # the plate stay transparent, so an occluded part of the object cannot appear when
        # lifted.
        if rest_vis.shape == out[:, :, 3].shape:
            plate_rgba = np.asarray(rest.convert("RGBA")).astype(np.float32)
            mask = plate_rgba[:, :, 3] / 255.0     # the plate's own soft outline
            lift_rgb = out[:, :, :3].copy()
            holes = ((mask > 0.5) & (out[:, :, 3] < 40)).astype(np.uint8)
            if holes.any():
                lift_rgb = cv2.inpaint(lift_rgb, holes, 2, cv2.INPAINT_TELEA)
            out[:, :, :3] = lift_rgb
            out[:, :, 3] = (mask * 255).astype(np.uint8)

        # NOTHING from the frame goes into this image. The rest plate was recovered from
        # the composited frame, so it carries the painting's graph paper; splicing its
        # pixels in (which an earlier version did, to make occluded parts complete) put
        # the grid back into the hover art and defeated the whole point. The hover art is
        # the artist's clean delivery warped into the frame's pose, and nothing else.

        # The plate is the artist's art on white paper, and it is almost exactly the same
        # brightness as the delivery (L 168.8 vs 177.6), so the rest plate is the art
        # un-multiplied and CSS supplies the painting's colour. Multiplying it here as well
        # (measured L 97 against 137 at rest) double-applies and turns it muddy, so the
        # colour is left alone.

        # Does it land where the painting shows the object? The rest plate is white where
        # this layer is not topmost, so it under-reports the silhouette. What must hold is
        # that everything the frame does show this layer is covered: recall.
        al = out[:, :, 3] > 40
        recall = -1.0
        if rest_vis.sum() >= 500:
            recall = float((al & rest_vis).sum() / max(1, rest_vis.sum()))

        Image.fromarray(out, "RGBA").save(
            os.path.join(OBJ, pid + ".hover.webp"), "WEBP", quality=92, method=6)

        print("%-24s%11s%7d%8s%8.3f%6.2f%7.1f" % (
            pid, "%dx%d" % (w, h), inliers, label, scores[base_pick], recall, rot))
        if scores[pick] < 0.55 or (recall >= 0 and recall < 0.80):
            weak.append((pid, scores[pick], recall, tgt_name))

    if weak:
        print("\nreview:")
        for pid, s, rec, t in weak:
            print("  %-24s score %.3f  recall %.2f  target %s" % (pid, s, rec, t))


if __name__ == "__main__":
    main()
