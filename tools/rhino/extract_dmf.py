# -*- coding: utf-8 -*-
"""
Dead Mall Fall: read the Northgreens master plan off the board-set PDF into
model coordinates, for build_dmf.py.

    python tools/rhino/extract_dmf.py

The master plan exists on the boards as pictures, with some linework:
  - board 5's plan image (the "banner", 2413 x 1537 px): buildings, water,
    the context. Every coordinate here starts as a banner pixel.
  - board 6's landscape image (3359 x 2253 px, placed rotated 15.9 degrees
    at 1 pt per px) and the vector linework drawn over it: curbs, park
    paths, lakes, promenades. Registered to the banner by phase correlation
    of their tree canopies: banner = (landscape + (275, 270)) / 1.642.
Scale: 2.85 ft per banner px, from the site's area (208.8 acres of parcels,
board 1) and the regulation pitches in the sports park; within 5 percent.
Origin: the crossing of the two promenades in Green Central Haven, banner
(1010, 715). North is up, as on the boards.

Writes source/dead-mall-fall/build/dmf-data.json, dmf-underlay.png and
dmf-underlay.json.
"""
import json
import math
import os
import sys

import numpy as np
import pymupdf
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raster_polygons import polygons, dilate, close, open_, area  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "source", "dead-mall-fall")
OUT = os.path.join(SRC, "build")
PDF = os.path.join(SRC, "dead-mall-fall-boards.pdf")

FT_PX = 2.85                       # feet per banner pixel
U0, V0 = 1010.0, 715.0             # origin, banner pixels
REG_S, REG_X, REG_Y = 1.642, 275.0, 270.0
P6_E = (32.5128, 1088.8562)        # board 6 landscape image placement
P6_C, P6_S = 3230.4763 / 3359, 920.1509 / 3359


def M(u, v):
    """Banner pixel to model inches."""
    return [round((u - U0) * FT_PX * 12, 1), round(-(v - V0) * FT_PX * 12, 1)]


def land_to_banner(ax, ay):
    return ((ax + REG_X) / REG_S, (ay + REG_Y) / REG_S)


def page6_to_banner(X, Y):
    ax = P6_C * (X - P6_E[0]) + P6_S * (Y - P6_E[1])
    ay = -P6_S * (X - P6_E[0]) + P6_C * (Y - P6_E[1])
    return land_to_banner(ax, ay)


# --- the buildings ---------------------------------------------------------
# Envelopes kept from the automatic extraction (component ids of the run
# that produced dmf_env.json) and envelopes read by hand, in banner px.
# type: ring, ring2 (two courts), U (open to north), H, bars (two parallel),
# solid, bar, shed (energy centre).
MANUAL = {
    "N2": ("ring2", [(658, 370), (756, 352), (774, 464), (678, 480)]),
    "N3": ("H", [(764, 324), (852, 288), (878, 416), (790, 436)]),
    "B6": ("ring", [(566, 546), (670, 524), (694, 624), (590, 648)]),
    "B7": ("ring", [(700, 512), (786, 494), (806, 596), (718, 614)]),
    "B8": ("ring", [(822, 478), (918, 458), (942, 560), (842, 580)]),
    "B11": ("bar", [(734, 640), (826, 624), (834, 680), (742, 694)]),
    "B5": ("ring", [(746, 712), (830, 700), (840, 790), (754, 800)]),
    "Ra": ("ring", [(792, 812), (890, 800), (902, 872), (800, 882)]),
    "Rb": ("ring", [(814, 892), (906, 882), (914, 972), (822, 980)]),
    "B52": ("ring", [(678, 918), (790, 904), (800, 1004), (686, 1016)]),
    "S1": ("ring", [(744, 1054), (830, 1044), (842, 1122), (754, 1132)]),
    "S4": ("ring", [(880, 1116), (982, 1102), (990, 1188), (888, 1196)]),
    "S5": ("ring", [(994, 1104), (1118, 1096), (1122, 1192), (1000, 1198)]),
    "E2": ("ring", [(1234, 954), (1322, 950), (1326, 1056), (1250, 1060)]),
    "E3": ("ring2", [(1362, 852), (1506, 824), (1522, 932), (1378, 966)]),
    "SE1": ("solid", [(1246, 1092), (1326, 1092), (1326, 1200), (1250, 1200)]),
    "SE2": ("ring", [(1370, 1092), (1458, 1092), (1458, 1188), (1370, 1188)]),
    "SE3": ("ring", [(1474, 1092), (1570, 1092), (1572, 1184), (1476, 1184)]),
    "SE4": ("ring", [(1590, 1092), (1674, 1084), (1678, 1180), (1596, 1184)]),
    "SE5": ("ring", [(1684, 1084), (1782, 1084), (1802, 1180), (1690, 1180)]),
    "U31": ("U", [(1262, 342), (1340, 325), (1356, 420), (1278, 436)]),
}
AUTO = {
    6: "ring", 9: "ring", 10: "bar", 12: "ring", 13: "bars", 15: "ring", 17: "ring", 18: "ring",
    19: "ring", 20: "ring", 21: "bar", 22: "ring", 23: "ring", 24: "ring", 25: "ring", 26: "bar",
    28: "ring", 32: "ring", 35: "bar", 36: "bar", 38: "ring", 44: "bar", 46: "bar", 51: "solid",
    58: "bar", 62: "bar", 65: "solid",
    59: "shed", 39: "shed", 40: "shed", 53: "shed", 45: "shed", 41: "shed", 43: "shed", 47: "shed",
}

# --- ground, parks, promenades, context: read by hand, banner px -------------
SITE = [(440, 385), (620, 300), (750, 205), (1000, 182), (1352, 192), (1462, 480), (1500, 760),
        (1530, 985), (1720, 958), (2032, 948), (2032, 1398), (1300, 1335), (1000, 1335),
        (800, 1325), (650, 1275), (530, 1155), (480, 950), (450, 700)]
MARSH = [(440, 385), (500, 392), (520, 520), (535, 700), (560, 950), (640, 1135), (780, 1235), (1000, 1265),
         (1250, 1272), (1300, 1335), (1000, 1335), (800, 1325), (650, 1275), (530, 1155), (480, 950), (450, 700)]
PARKS = {
    "Gardens Park": [(626, 772), (746, 764), (758, 888), (640, 900)],
    "Greens Playground": [(1385, 565), (1570, 535), (1620, 620), (1440, 650)],
    "Oasis Park": [(1362, 964), (1522, 932), (1554, 1068), (1362, 1068)],
    "Sports Park": [(1722, 1000), (1800, 962), (2030, 952), (2030, 1395), (1820, 1400), (1740, 1300)],
}
PROMENADES = {   # centrelines and widths (px)
    "Park Avenue": ([(556, 834), (1010, 715), (1398, 628)], 17),
    "Central Axis": ([(984, 372), (1010, 715)], 14),
}
HIGHWAYS = {
    "I-45": [(262, 0), (418, 0), (468, 760), (560, 1335), (408, 1335), (360, 760)],
    "Beltway 8": [(0, 1338), (2413, 1338), (2413, 1462), (0, 1462)],
}
NETWORK = {
    "Boulevard": [(440, 372), (620, 288), (750, 196), (1000, 172), (1352, 184)],
    "Commercial": [(556, 834), (1010, 715), (1398, 628)],
    "Commercial-2": [(984, 372), (1010, 715), (1050, 905)],
    "Walk-Bike": [(452, 395), (470, 700), (500, 950), (560, 1170), (680, 1265), (860, 1300), (1000, 1312), (1300, 1312)],
}
SECTIONS = {   # section lines (banner px): the boards' street sections
    "Boulevard (board 2)": [(860, 150), (850, 260)],
    "Commercial avenue (board 3)": [(700, 742), (720, 830)],
    "Residential street (board 4)": [(1130, 560), (1215, 520)],
    "Trails and footpaths (board 5)": [(420, 640), (560, 620)],
}


def hull(pts):
    pts = sorted(set(map(tuple, pts)))
    if len(pts) < 3:
        return pts

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def minrect(pts):
    """The minimum-area rotated rectangle around pts: four corners."""
    h = hull(pts)
    best = None
    for i in range(len(h)):
        a, b = h[i], h[(i + 1) % len(h)]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        c, s = math.cos(ang), math.sin(ang)
        xs = [c * p[0] + s * p[1] for p in h]
        ys = [-s * p[0] + c * p[1] for p in h]
        A = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if best is None or A < best[0]:
            best = (A, ang, min(xs), max(xs), min(ys), max(ys))
    A, ang, x0, x1, y0, y1 = best
    c, s = math.cos(ang), math.sin(ang)
    return [(c * u - s * v, s * u + c * v) for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def bez(p0, p1, p2, p3, n=10):
    r = []
    for i in range(n + 1):
        u = i / n
        a, b, c, e = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        r.append((a * p0.x + b * p1.x + c * p2.x + e * p3.x, a * p0.y + b * p1.y + c * p2.y + e * p3.y))
    return r


def page6_lines():
    """Board 6's linework, by stroke: curbs (0.31), paths (0.47), promenade
    edges (0.77), lakes (0.88), park outlines (0.52), as banner-px polylines."""
    d = pymupdf.open(PDF)
    p = d[5]
    out = {}
    for g in p.get_drawings():
        if g["type"] != "s" or not g.get("color") or g["rect"].y1 < 1500:
            continue
        col = tuple(round(v * 255) for v in g["color"])
        w = round(g.get("width") or 0, 2)
        if col not in ((35, 35, 35), (0, 0, 0)):
            continue
        cur = []
        for it in g["items"]:
            if it[0] == "l":
                ps = [(it[1].x, it[1].y), (it[2].x, it[2].y)]
            elif it[0] == "c":
                ps = bez(*it[1:5])
            elif it[0] == "re":
                R = it[1]
                ps = [(R.x0, R.y0), (R.x1, R.y0), (R.x1, R.y1), (R.x0, R.y1), (R.x0, R.y0)]
            else:
                continue
            if cur and math.hypot(cur[-1][0] - ps[0][0], cur[-1][1] - ps[0][1]) > 0.05:
                out.setdefault(w, []).append(cur)
                cur = []
            if not cur:
                cur = [ps[0]]
            cur += ps[1:]
        if cur:
            out.setdefault(w, []).append(cur)
    return {w: [[M(*page6_to_banner(*q)) for q in pl] for pl in pls] for w, pls in out.items()}


def main():
    os.makedirs(OUT, exist_ok=True)
    d = pymupdf.open(PDF)
    banner_png = os.path.join(OUT, "dmf-underlay.png")
    pix = pymupdf.Pixmap(d, 1843)
    pix.save(banner_png)
    land = pymupdf.Pixmap(d, 5327)
    B = np.asarray(Image.open(banner_png).convert("RGB")).astype(int)
    A = np.asarray(Image.frombytes("RGB", (land.width, land.height), land.samples)).astype(int) if land.n == 3 \
        else np.asarray(Image.open(_save_tmp(land)).convert("RGB")).astype(int)

    # buildings: white roofs, healed where trees cover them, as components;
    # each component's minimum rotated rectangle is its envelope
    r, g, b = B[..., 0], B[..., 1], B[..., 2]
    white = B.min(axis=2) >= 250
    tree = ((g - r) > 6) & (g < 185) & ((g - b) > 2)
    m = open_(close(white | (tree & dilate(white, 4)), 2), 3)
    win = np.zeros_like(m)
    win[150:1360, 430:1860] = True
    env = []
    for i, p in enumerate(polygons(m & win, min_px=180, eps=1.3)):
        holes = [h for h in p["holes"] if abs(area(h)) > 250]
        env.append(dict(id=i, rect=minrect(p["outer"]), holes=[minrect(h) for h in holes]))
    blds = []
    for e in env:
        if e["id"] in AUTO:
            court = e["holes"][0] if e["holes"] else None
            blds.append(dict(id="A%d" % e["id"], type=AUTO[e["id"]], env=[M(*q) for q in e["rect"]],
                             court=[M(*q) for q in court] if court else None))
    for k, (t, pts) in MANUAL.items():
        blds.append(dict(id=k, type=t, env=[M(*q) for q in pts], court=None))

    # water: blue in the banner
    r, g, b = B[..., 0], B[..., 1], B[..., 2]
    blue = (b > r + 14) & (b > g + 4) & (B.max(axis=2) < 240)
    blue = open_(close(blue, 2), 1)
    water = [dict(outer=[M(*q) for q in p["outer"]], holes=[[M(*q) for q in h] for h in p["holes"]])
             for p in polygons(blue, min_px=400, eps=2.6, min_hole_px=60)]

    # context buildings: the flat 247 grey, outside the site
    flat = (B.min(axis=2) >= 245) & (B.max(axis=2) <= 249) & ((B.max(axis=2) - B.min(axis=2)) <= 1)
    site_mask = np.zeros(flat.shape, bool)
    from PIL import ImageDraw
    sm = Image.new("L", (flat.shape[1], flat.shape[0]), 0)
    ImageDraw.Draw(sm).polygon(SITE, fill=255)
    site_mask = dilate(np.asarray(sm) > 0, 25)
    flat &= ~site_mask
    flat = open_(flat, 1)
    ctx = []
    for p in polygons(flat, min_px=120, eps=1.2):
        rect = minrect(p["outer"])
        ra = abs(area(rect))
        if p["px"] < 60000 and ra > 0 and p["px"] / ra > 0.6:     # building-shaped, not road
            ctx.append([M(*q) for q in rect])

    # trees: canopy cells in the landscape image, 16 px cells
    ar, ag, ab = A[..., 0], A[..., 1], A[..., 2]
    canopy = ((ag - ar) > 10) & ((ag - ab) > 6) & (ag < 170)
    trees = []
    cs = 14
    Hh, Ww = canopy.shape
    for y in range(0, Hh - cs, cs):
        for x in range(0, Ww - cs, cs):
            cell = canopy[y:y + cs, x:x + cs]
            f = cell.mean()
            if f > 0.35:
                ys, xs = np.nonzero(cell)
                u, v = land_to_banner(x + xs.mean(), y + ys.mean())
                trees.append(M(u, v) + [round(min(1.35, 0.85 + f * 0.5), 2)])

    lines = page6_lines()
    data = dict(
        source="board 5 plan image and board 6 landscape image and linework, %s" % os.path.basename(PDF),
        scale="%.2f ft per banner px; origin banner (%d, %d)" % (FT_PX, U0, V0),
        units="inches",
        buildings=blds,
        water=water,
        context_buildings=ctx,
        trees=trees,
        curbs=lines.get(0.31, []),
        paths=lines.get(0.47, []) + lines.get(0.26, []),
        promenade_edges=lines.get(0.77, []),
        lakes=lines.get(0.88, []),
        park_lines=lines.get(0.52, []),
        site=[M(*q) for q in SITE],
        marsh=[M(*q) for q in MARSH],
        parks={k: [M(*q) for q in v] for k, v in PARKS.items()},
        promenades={k: ([M(*q) for q in v[0]], v[1] * FT_PX * 12) for k, v in PROMENADES.items()},
        highways={k: [M(*q) for q in v] for k, v in HIGHWAYS.items()},
        network={k: [M(*q) for q in v] for k, v in NETWORK.items()},
        sections={k: [M(*q) for q in v] for k, v in SECTIONS.items()},
    )
    with open(os.path.join(OUT, "dmf-data.json"), "w") as fh:
        json.dump(data, fh)
    with open(os.path.join(OUT, "dmf-underlay.json"), "w") as fh:
        json.dump(dict(min=M(0, B.shape[0]), max=M(B.shape[1], 0), px=[B.shape[1], B.shape[0]]), fh)
    print("buildings", len(blds), "water", len(water), "context", len(ctx), "trees", len(trees),
          "curbs", len(data["curbs"]), "paths", len(data["paths"]), "lakes", len(data["lakes"]))


def _save_tmp(pix):
    p = os.path.join(OUT, "_land.png")
    if pix.n - pix.alpha > 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    pix.save(p)
    return p


if __name__ == "__main__":
    sys.exit(main())
