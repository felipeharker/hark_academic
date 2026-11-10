# -*- coding: utf-8 -*-
"""
Collingsworth Marketplace: read the neighbourhood plan off the board-set PDF
(board 1, a vector drawing) into model coordinates, for build_cmp.py.

    python tools/rhino/extract_cmp.py

Reads  source/collingsworth-marketplace/collingsworth-marketplace-boards.pdf
Writes source/collingsworth-marketplace/build/cmp-data.json
       source/collingsworth-marketplace/build/cmp-underlay.png

Model coordinates: inches, north up, origin at the centre of the site on the
Collingsworth St promenade. Scale from the plan's scale bar: 288 pt = 256 ft.
"""
import json
import math
import os
import sys

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "source", "collingsworth-marketplace")
OUT = os.path.join(SRC, "build")
PDF = os.path.join(SRC, "collingsworth-marketplace-boards.pdf")

CLIP = (40, 1180, 1560, 1900)   # the plan on board 1, in PDF points
FT = 256 / 288.0                # feet per point (scale bar: 0-256 ft = 288 pt)
OX, OY = 652.0, 1544.0          # the origin, in PDF points


def M(x, y):
    return [round((x - OX) * FT * 12, 2), round(-(y - OY) * FT * 12, 2)]


def bez(p0, p1, p2, p3, n=8):
    r = []
    for i in range(n + 1):
        u = i / n
        a, b, c, e = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        r.append((a * p0.x + b * p1.x + c * p2.x + e * p3.x, a * p0.y + b * p1.y + c * p2.y + e * p3.y))
    return r


def subpaths(g):
    subs, cur = [], []
    for it in g["items"]:
        t = it[0]
        if t == "l":
            ps = [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        elif t == "c":
            ps = bez(*it[1:5])
        elif t == "re":
            R = it[1]
            ps = [(R.x0, R.y0), (R.x1, R.y0), (R.x1, R.y1), (R.x0, R.y1), (R.x0, R.y0)]
        elif t == "qu":
            Q = it[1]
            ps = [(Q.ul.x, Q.ul.y), (Q.ur.x, Q.ur.y), (Q.lr.x, Q.lr.y), (Q.ll.x, Q.ll.y), (Q.ul.x, Q.ul.y)]
        else:
            continue
        if cur and math.hypot(cur[-1][0] - ps[0][0], cur[-1][1] - ps[0][1]) > 0.01:
            subs.append(cur)
            cur = []
        if not cur:
            cur = [ps[0]]
        cur += ps[1:]
    if cur:
        subs.append(cur)
    return subs


def rgb(c):
    return tuple(round(v * 255) for v in c) if c else None


def bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def area(pts):
    a = 0.0
    for i in range(len(pts) - 1):
        a += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    return abs(a) / 2


def main():
    os.makedirs(OUT, exist_ok=True)
    doc = pymupdf.open(PDF)
    page = doc[0]
    clip = pymupdf.Rect(*CLIP)
    ctx, trees, lamps, poles, lawns, water, blocks = [], [], [], [], [], [], []
    for g in page.get_drawings():
        if not g["rect"].intersects(clip) or g["rect"].y1 > 1900:
            continue
        f, s, w = rgb(g.get("fill")), rgb(g.get("color")), round(g.get("width") or 0, 2)
        filled = g["type"] in ("f", "fs")
        for sp in subpaths(g):
            if len(sp) < 2:
                continue
            x0, y0, x1, y1 = bbox(sp)
            W, H = x1 - x0, y1 - y0
            c = ((x0 + x1) / 2, (y0 + y1) / 2)
            if filled and f == (225, 226, 225):                      # existing buildings
                ctx.append([M(*p) for p in sp])
            elif filled and f == (133, 182, 215):                    # water
                water.append([M(*p) for p in sp])
            elif filled and f == (132, 182, 106) and len(sp) <= 30 and W * H > 8:   # lawns, strips
                lawns.append([M(*p) for p in sp])
            elif (g["type"] == "s" and s == (132, 182, 106)) or (filled and f in [(154, 196, 60), (153, 153, 102), (132, 182, 106)] and len(sp) > 30):
                d = max(W, H)                                        # tree canopies
                if d < 4:
                    continue
                for t in trees:
                    if math.hypot(t[0] - c[0], t[1] - c[1]) < max(t[2], d) * 0.35:
                        t[2] = max(t[2], d)
                        break
                else:
                    trees.append([c[0], c[1], d])
            elif filled and f == (100, 101, 101) and ((4.5 < W < 6.5 and 1.2 < H < 2.2) or (4.5 < H < 6.5 and 1.2 < W < 2.2)):
                if all(math.hypot(c[0] - q[0], c[1] - q[1]) > 3 for q in lamps):   # lights, two-headed
                    lamps.append((c[0], c[1], 0 if W > H else 90))
            elif filled and f == (100, 101, 101) and 2.0 < W < 3.1 and 2.0 < H < 3.1:
                if all(math.hypot(c[0] - q[0], c[1] - q[1]) > 3 for q in poles):   # light poles
                    poles.append(c)
            elif g["type"] == "s" and s == (1, 1, 1) and w < 0.3 and area(sp + [sp[0]]) > 2500:
                blocks.append([M(*p) for p in sp])                   # curbs, parcels
    data = dict(
        source="board 1, neighbourhood plan (vector), %s" % os.path.basename(PDF),
        scale="288 pt = 256 ft; origin at PDF (%.0f, %.0f)" % (OX, OY),
        units="inches",
        context_buildings=ctx,
        trees=[[*M(t[0], t[1]), round(t[2] * FT * 12, 1)] for t in trees],
        lamps=[[*M(x, y), r] for x, y, r in lamps],
        poles=[M(x, y) for x, y in poles],
        lawns=lawns,
        water=water,
        blocks=blocks,
    )
    with open(os.path.join(OUT, "cmp-data.json"), "w") as fh:
        json.dump(data, fh)
    # the plan as an underlay: 3 px per point
    pix = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=clip)
    pix.save(os.path.join(OUT, "cmp-underlay.png"))
    corners = [M(CLIP[0], CLIP[3]), M(CLIP[2], CLIP[1])]
    with open(os.path.join(OUT, "cmp-underlay.json"), "w") as fh:
        json.dump(dict(min=corners[0], max=corners[1], px=[pix.width, pix.height]), fh)
    print("buildings", len(ctx), "trees", len(trees), "lamps", len(lamps), "poles", len(poles),
          "lawns", len(lawns), "water", len(water), "blocks", len(blocks), "underlay", pix.width, pix.height)


if __name__ == "__main__":
    sys.exit(main())
