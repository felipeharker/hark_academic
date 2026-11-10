# -*- coding: utf-8 -*-
"""
Dead Mall Fall (Northgreens): build the model. Run inside Rhino 8 after the
standard, with `doc` the document:

    exec(open(r"...\\tools\\rhino\\hark_model_standard.py").read())
    exec(open(r"...\\tools\\rhino\\build_dmf.py").read())
    build(doc)

Plan data from extract_dmf.py. At this scale the buildings are massing:
each block's envelope, read off the master plan, made into its type
(courtyard ring, double ring, U, H, bars, solid, shed) with an active,
recessed ground floor and a stepped top storey, as the board's own
renders show them.
"""
import json
import math
import os
import random

SRC_DMF = os.path.join(academic_root(), "source", "dead-mall-fall")

PROJECT_DMF = dict(
    name="Dead Mall Fall",
    slug="dead-mall-fall",
    abbr="dmf",
    location="Greenspoint, Houston, TX",
    lat=29.9425, lon=-95.4135, tz=-6,     # Greenspoint Mall, approximately
    sources="dead-mall-fall-boards.pdf (10 boards, a studio team's set): board 5 master plan and "
            "district massing; board 6 large-scale plan (vector linework) and districts; boards 7-9 "
            "street sections and wayfinding; board 8 phasing; site page images (dmf-01..05, banner)",
    version="1.0",
)

NOTES_DMF = [
    "WHAT THE MODEL SHOWS",
    "Northgreens: the neighbourhood the studio proposed in place of Greenspoint Mall, at I-45 and",
    "Beltway 8. A grid of perimeter blocks (courtyard housing over active ground floors), Green",
    "Central Haven at its centre with its lakes and paths, Park Avenue and the central axis as",
    "pedestrian promenades, Gardens Park, Greens Playground, Oasis Park, the sports park, the",
    "Marshlands along the bayou, and the Energy Centre's sheds with PV on their roofs.",
    "",
    "HOW IT WAS READ",
    "The master plan exists on the boards as a picture. Board 6 adds vector linework over a",
    "rotated copy of the plan: curbs, park paths, lakes (kept on 00_REFERENCE::Trace).",
    "Scale 2.85 ft per plan pixel, from the site's 208.8 acres (board 1) and the regulation",
    "pitches in the sports park; the two agree within 5 percent. Origin: the crossing of the two",
    "promenades in Green Central Haven. North up, as on the boards.",
    "Buildings: 35 envelopes from the plan's white roofs, 21 read by hand where trees cover them.",
    "Heights are the board's 'low-rise, mid-rise, towers': rings 5-7 storeys, bars 4-5,",
    "6 towers of 16 storeys (positions from board 6's district axons, approximately),",
    "the Energy Centre 2 storeys. Ground floor 18 ft, upper floors 11 ft.",
    "Trees: sampled from the plan's landscape layer. Context: the plan's own context buildings.",
    "",
    "LAYER STATES: MODEL, MODEL-LABELLED, UNDERLAY, DIAGRAM-DISTRICTS, DIAGRAM-NETWORK.",
    "SECTION PLANES at the boards' four street sections (60_ANNOTATION::Section, off until enabled).",
]

F = 12.0
STOREY, GROUND = 11.0, 18.0


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def quad_pt(q, s, t):
    """Bilinear point in quad q (p0 p1 p2 p3), s along p0-p1, t along p0-p3."""
    a = lerp(q[0], q[1], s)
    b = lerp(q[3], q[2], s)
    return lerp(a, b, t)


def ccw(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return poly if a > 0 else poly[::-1]


def inset(poly, d):
    """Offset a convex polygon inward by d (negative: outward)."""
    p = ccw(poly)
    n = len(p)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L               # inward for a CCW polygon
        lines.append(((x0 + nx * d, y0 + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:
            out.append(p2)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out


def side_len(q, i):
    a, b = q[i], q[(i + 1) % 4]
    return math.hypot(b[0] - a[0], b[1] - a[1])


def shapes(t, q, court, d):
    """The plan of a building of type t in envelope q: [(outer, [holes])],
    in inches. d: wing depth (inches)."""
    q = ccw([tuple(p) for p in q])
    L0, L1 = side_len(q, 0), side_len(q, 1)
    if L1 > L0:                                # make p0-p1 the long side
        q = q[1:] + q[:1]
        L0, L1 = L1, L0
    if t in ("solid", "bar", "shed"):
        return [(q, [])]
    if t in ("ring", "U"):
        c = [tuple(p) for p in court] if court else inset(q, d)
        if min(side_len(c, 0), side_len(c, 1)) < 30 * F if len(c) == 4 else False:
            return [(q, [])]
        if t == "ring":
            return [(q, [ccw(c)])]
        # U: open to the north: the court runs out through the north side
        ci = inset(q, d)
        k = max(range(4), key=lambda i: (q[i][1] + q[(i + 1) % 4][1]))
        a, b = q[k], q[(k + 1) % 4]
        nrm = (-(b[1] - a[1]), b[0] - a[0])
        Ln = math.hypot(*nrm)
        nrm = (nrm[0] / Ln, nrm[1] / Ln)
        # wings: the ring minus the court pushed out through side k
        out = []
        for j in range(4):
            if j == k:
                continue
            p0, p1 = q[j], q[(j + 1) % 4]
            c0, c1 = ci[j], ci[(j + 1) % 4]
            out.append(([p0, p1, c1, c0], []))
        return out
    if t == "ring2":
        c = inset(q, d)
        Lc = side_len(c, 0)
        s0 = 0.5 - (d * 0.5) / max(Lc, 1)
        s1 = 0.5 + (d * 0.5) / max(Lc, 1)
        h1 = [quad_pt(c, 0, 0), quad_pt(c, s0, 0), quad_pt(c, s0, 1), quad_pt(c, 0, 1)]
        h2 = [quad_pt(c, s1, 0), quad_pt(c, 1, 0), quad_pt(c, 1, 1), quad_pt(c, s1, 1)]
        return [(q, [ccw(h1), ccw(h2)])]
    if t in ("bars", "H"):
        tw = min(0.45, d / max(L1, 1))
        w1 = [quad_pt(q, 0, 0), quad_pt(q, 1, 0), quad_pt(q, 1, tw), quad_pt(q, 0, tw)]
        w2 = [quad_pt(q, 0, 1 - tw), quad_pt(q, 1, 1 - tw), quad_pt(q, 1, 1), quad_pt(q, 0, 1)]
        res = [(ccw(w1), []), (ccw(w2), [])]
        if t == "H":
            sw = min(0.4, d / max(L0, 1)) / 2
            res.append((ccw([quad_pt(q, 0.5 - sw, tw), quad_pt(q, 0.5 + sw, tw),
                             quad_pt(q, 0.5 + sw, 1 - tw), quad_pt(q, 0.5 - sw, 1 - tw)]), []))
        return res
    return [(q, [])]


def solid(outer, holes, z0, z1):
    """An extruded solid: an Extrusion when it has no holes (light), else a
    Brep."""
    if not holes:
        return prism(outer, z0, z1)
    crvs = [pline(outer, z0)] + [pline(h, z0) for h in holes]
    pb = G.Brep.CreatePlanarBreps(crvs, 0.01)
    if not pb:
        return None
    face = pb[0].Faces[0]
    path = G.LineCurve(G.Point3d(0, 0, z0), G.Point3d(0, 0, z1))
    b = face.CreateExtrusion(path, True)
    if b is not None and b.SolidOrientation == G.BrepSolidOrientation.Inward:
        b.Flip()
    return b


def flat(outer, holes, z):
    crvs = [pline(outer, z)] + [pline(h, z) for h in holes]
    pb = G.Brep.CreatePlanarBreps(crvs, 0.01)
    return pb[0] if pb else None


def ribbon(pts, width):
    """A flat strip of `width` (inches) along a polyline (inches): a Brep."""
    pl = G.Polyline([G.Point3d(x, y, 0) for x, y in pts])
    pl.ReduceSegments(1.0 * F)
    if pl.Count < 2 or pl.Length < 10 * F:
        return None
    crv = pl.ToPolylineCurve()
    a = crv.Offset(G.Plane.WorldXY, width / 2, 0.01, G.CurveOffsetCornerStyle.Sharp)
    b = crv.Offset(G.Plane.WorldXY, -width / 2, 0.01, G.CurveOffsetCornerStyle.Sharp)
    if not a or not b:
        return None
    a, b = a[0], b[0]
    b.Reverse()
    j = G.Curve.JoinCurves([a, G.LineCurve(a.PointAtEnd, b.PointAtStart), b,
                            G.LineCurve(b.PointAtEnd, a.PointAtStart)], 0.5)
    if not j:
        return None
    pb = G.Brep.CreatePlanarBreps(j[0], 0.01)
    return pb[0] if pb else None


def inside(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def dist_to_pline(p, pl):
    best = 1e18
    for a, b in zip(pl[:-1], pl[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy or 1
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def build(doc):
    random.seed(11)
    D = json.load(open(os.path.join(SRC_DMF, "build", "dmf-data.json")))
    fresh(doc)
    setup(doc, PROJECT_DMF)
    set_notes(doc, PROJECT_DMF, NOTES_DMF)
    A = "20_ARCHITECTURE::"
    Lx = "30_LANDSCAPE::"
    site = [tuple(p) for p in D["site"]]

    # ---- reference ----------------------------------------------------
    U = json.load(open(os.path.join(SRC_DMF, "build", "dmf-underlay.json")))
    underlay(doc, os.path.join(SRC_DMF, "build", "dmf-underlay.png"), U["min"][0], U["min"][1], U["max"][0], U["max"][1],
             name="Board 5 - Northgreens master plan")
    for key in ("curbs", "paths", "lakes", "promenade_edges", "park_lines"):
        for pl in D[key]:
            pts = []
            for x, y in pl:
                if not pts or math.hypot(x - pts[-1].X, y - pts[-1].Y) > 0.5:
                    pts.append(G.Point3d(x, y, 1))
            if len(pts) >= 2:
                c = G.Polyline(pts).ToPolylineCurve()
                if c.IsValid and c.GetLength() > 6:
                    add(doc, c, "00_REFERENCE::Trace", "Board 6 linework - " + key)

    # ---- context ------------------------------------------------------
    add(doc, planar([(U["min"][0], U["min"][1]), (U["max"][0], U["min"][1]), (U["max"][0], U["max"][1]),
                     (U["min"][0], U["max"][1])], -1.0 * F), "10_CONTEXT::Ground", "Ground")
    for nm, poly in D["highways"].items():
        add(doc, slab([tuple(p) for p in poly], -1.0 * F, -0.6 * F), "10_CONTEXT::Highway", nm)
    for i, fp in enumerate(D["context_buildings"]):
        a = abs(sum(fp[k][0] * fp[(k + 1) % len(fp)][1] - fp[(k + 1) % len(fp)][0] * fp[k][1] for k in range(len(fp)))) / 2 / 144
        if a < 600:
            continue
        h = 24 if a < 8000 else 32 if a < 40000 else 40
        e = prism([tuple(p) for p in fp], -0.6 * F, h * F)
        if e:
            add(doc, e, "10_CONTEXT::Building", "Existing building", height_ft=h)

    # ---- the site ground ---------------------------------------------------
    add(doc, slab(site, -0.6 * F, 0), Lx + "Street", "Northgreens - streets")
    add(doc, slab([tuple(p) for p in D["marsh"]], 0, 0.3 * F), Lx + "Planting", "The Marshlands")
    for w in D["water"]:
        o = [tuple(p) for p in w["outer"]]
        holes = [[tuple(p) for p in h] for h in w["holes"]]
        c = centroid(o)
        in_site = inside(c, site)
        lay = Lx + "Water" if in_site else "10_CONTEXT::Water"
        b = solid(o, holes, -2.0 * F, (0.4 if in_site else -0.8) * F)
        if b:
            add(doc, b, lay, "The Marshlands - water" if in_site else "Channel")
    parks = dict(D["parks"])
    parks["Green Central Haven"] = [((u - 1010) * 2.85 * F, -(v - 715) * 2.85 * F) for u, v in
                                    [(1003, 440), (1150, 430), (1215, 560), (1262, 700), (1290, 830), (1300, 915), (1020, 915)]]
    for nm, poly in parks.items():
        add(doc, slab([tuple(p) for p in poly], 0, 0.4 * F), Lx + "Lawn", nm)
    # lakes: the closed loops of board 6 inside the parks
    for pl in D["lakes"]:
        if len(pl) > 6 and math.hypot(pl[0][0] - pl[-1][0], pl[0][1] - pl[-1][1]) < 3 * F:
            c = centroid(pl)
            if any(inside(c, poly) for poly in parks.values()):
                b = solid([tuple(p) for p in pl[:-1]], [], -2.0 * F, 0.5 * F)
                if b:
                    add(doc, b, Lx + "Water", "Lake")
    # park paths: board 6's path lines inside the parks, 8 ft wide
    for pl in D["paths"]:
        if len(pl) < 2:
            continue
        if all(any(inside(p, poly) for poly in parks.values()) for p in pl[::max(1, len(pl) // 4)]):
            r = ribbon([tuple(p) for p in pl], 8 * F)
            if r:
                r.Translate(0, 0, 0.45 * F)
                add(doc, r, Lx + "Hardscape", "Park path")
    for nm, (pl, w) in D["promenades"].items():
        r = ribbon([tuple(p) for p in pl], w)
        if r:
            r.Translate(0, 0, 0.55 * F)
            add(doc, r, Lx + "Hardscape-Accent", nm)

    # ---- buildings -----------------------------------------------------------
    pa = D["promenades"]["Park Avenue"][0]
    towers = {"A6", "A12", "A19", "A24", "A18", "E3"}
    tops = []
    for b in D["buildings"]:
        t = b["type"]
        q = [tuple(p) for p in b["env"]]
        c = centroid(q)
        rnd = random.Random(b["id"])
        if t == "shed":
            n = 2
        elif t in ("bar", "solid"):
            n = rnd.choice([4, 4, 5])
        elif t in ("bars", "H", "U"):
            n = 5
        else:
            n = rnd.choice([5, 6, 6, 7])
        H = GROUND + STOREY * (n - 1) if t != "shed" else 32.0
        district = "Energy Centre" if t == "shed" else \
            ("Greens Commerce" if dist_to_pline(c, pa) < 230 * F else "Residential")
        user = dict(district=district, type=t, storeys=n, height_ft=H, plan_id=b["id"])
        name = "%s %s" % (district, b["id"])
        d = 62 * F if t != "bars" else 58 * F
        # block plate: the envelope and its sidewalk
        add(doc, slab(inset(q, -14 * F), 0, 0.5 * F), Lx + "Hardscape", "Block - " + b["id"])
        for outer, holes in shapes(t, q, b.get("court"), d):
            if t == "shed":
                s = solid(outer, [], 0.5 * F, H * F)
                if s:
                    add(doc, s, A + "Massing", name, **user)
                tops.append((outer, [], H, district, b["id"]))
                continue
            # ground floor: glazed, recessed 4 ft
            gi = inset(outer, 4 * F)
            gh = [inset(h, -4 * F) for h in holes]
            s = solid(gi, gh, 0.5 * F, GROUND * F)
            if s:
                add(doc, s, A + "Glazing", name + " - ground floor", **user)
            top_set = n >= 5 and t in ("ring", "ring2", "U")
            z_top = (H - STOREY) if top_set else H
            s = solid(outer, holes, GROUND * F, z_top * F)
            if s:
                add(doc, s, A + "Massing", name, **user)
            if top_set:
                s = solid(inset(outer, 8 * F), holes, z_top * F, H * F)
                if s:
                    add(doc, s, A + "Massing", name + " - top floor", **user)
            for h in holes:                                   # courtyard garden
                g = flat(inset(h, -1 * F), [], 0.6 * F)
                if g:
                    add(doc, g, Lx + "Lawn", "Courtyard - " + b["id"])
            tops.append((outer, holes, H, district, b["id"]))
        if b["id"] in towers:
            # a tower at the envelope's corner nearest the park
            k = min(range(4), key=lambda i: math.hypot(q[i][0], q[i][1]))
            qq = ccw(q)
            k = min(range(4), key=lambda i: math.hypot(qq[i][0], qq[i][1]))
            p0, p1, p3 = qq[k], qq[(k + 1) % 4], qq[(k - 1) % 4]
            s1 = min(0.5, 66 * F / side_len(qq, k))
            s3 = min(0.5, 66 * F / math.hypot(p3[0] - p0[0], p3[1] - p0[1]))
            tq = [p0, lerp(p0, p1, s1), (lerp(p0, p1, s1)[0] + lerp(p0, p3, s3)[0] - p0[0],
                                         lerp(p0, p1, s1)[1] + lerp(p0, p3, s3)[1] - p0[1]), lerp(p0, p3, s3)]
            TH = GROUND + STOREY * 15
            s = solid(ccw(tq), [], H * F, TH * F)
            if s:
                tu = dict(user, district="Tower", storeys=16, height_ft=TH)
                add(doc, s, A + "Massing", "Tower " + b["id"], **tu)
                tops.append((ccw(tq), [], TH, "Tower", b["id"]))
        if t == "shed":
            # PV racks along the shed's long axis
            qq = ccw(q)
            if side_len(qq, 1) > side_len(qq, 0):
                qq = qq[1:] + qq[:1]
            for r in range(1, 9):
                tt = r / 9.0
                a0, a1 = quad_pt(qq, 0.04, tt), quad_pt(qq, 0.96, tt)
                dx, dy = a1[0] - a0[0], a1[1] - a0[1]
                L = math.hypot(dx, dy)
                ux, uy = dx / L, dy / L
                nx, ny = -uy, ux
                tilt = math.radians(25)
                pl = G.Plane(G.Point3d(a0[0], a0[1], (H + 1.2) * F), G.Vector3d(ux, uy, 0),
                             G.Vector3d(nx * math.cos(tilt), ny * math.cos(tilt), math.sin(tilt)))
                add(doc, G.Box(pl, G.Interval(0, L), G.Interval(-2.5 * F, 2.5 * F), G.Interval(0, 0.25 * F)),
                    A + "Solar-PV", "Energy Centre - PV " + b["id"])

    # ---- trees, furniture -------------------------------------------------
    # street trees: every block's sidewalk, 34 ft apart, as the plan draws them
    blocks = [inset([tuple(p) for p in b["env"]], -16 * F) for b in D["buildings"]]
    placed = []
    for bq in blocks:
        bq = ccw(bq)
        for i in range(len(bq)):
            a, c_ = bq[i], bq[(i + 1) % len(bq)]
            L = math.hypot(c_[0] - a[0], c_[1] - a[1])
            n = int(L // (34 * F))
            for k in range(1, n):
                p = lerp(a, c_, k / float(n))
                if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 20 * F for q in placed[-60:]):
                    continue
                placed.append(p)
    n_t = 0
    for x, y in placed:
        insert(doc, "BLK-TREE-CANOPY", x, y, Lx + "Tree", z=0.5 * F, rot=random.random() * 360,
               scale=random.uniform(0.8, 1.0), name="Street tree")
        n_t += 1
    # park and marsh trees: the plan's landscape layer, away from blocks and streets
    footprints = [inset([tuple(p) for p in b["env"]], -18 * F) for b in D["buildings"]]
    green = list(parks.values()) + [[tuple(p) for p in D["marsh"]]]
    for x, y, s in D["trees"]:
        if any(inside((x, y), bq) for bq in footprints) or not any(inside((x, y), g) for g in green):
            continue
        insert(doc, "BLK-TREE-CANOPY", x, y, Lx + "Tree", z=0.4 * F, rot=random.random() * 360,
               scale=s * random.uniform(0.9, 1.1), name="Park tree")
        n_t += 1
    for dx, dy in ((-40, 40), (40, 40), (-40, -40), (40, -40)):
        insert(doc, "BLK-SIGN-TOTEM", dx * F, dy * F, Lx + "Site-Furniture", z=0.55 * F, rot=45, name="Wayfinding totem")

    # ---- diagrams ------------------------------------------------------------
    dcol = {"Residential": "MAT-DGM-6", "Greens Commerce": "MAT-DGM-3", "Energy Centre": "MAT-DGM-5", "Tower": "MAT-DGM-1"}
    for outer, holes, H, district, bid in tops:
        path = "50_DIAGRAM::District::" + district.replace(" ", "-")
        key = dcol[district]
        layer(doc, path, display=DIAGRAM_COLORS[key], mat=key, width=0.25, print_rgb=DIAGRAM_COLORS[key],
              purpose="Board 5 and 6 districts: %s, on the roofs." % district)
        f_ = flat(outer, holes, (H + 0.4) * F)
        if f_:
            add(doc, f_, path, "%s %s" % (district, bid))
    ncol = {"Boulevard": "MAT-DGM-3", "Commercial": "MAT-DGM-2", "Commercial-2": "MAT-DGM-2", "Walk-Bike": "MAT-DGM-4"}
    for nm, pl in D["network"].items():
        kind = nm.split("-2")[0]
        path = "50_DIAGRAM::Network::" + kind
        layer(doc, path, display=DIAGRAM_COLORS[ncol[nm]], mat=ncol[nm], width=0.35, print_rgb=DIAGRAM_COLORS[ncol[nm]],
              purpose="Board 5's street network: %s." % kind)
        crv = G.Curve.CreateInterpolatedCurve([G.Point3d(x, y, 6 * F) for x, y in pl], 3)
        pp = G.Brep.CreatePipe(crv, 5 * F, False, G.PipeCapMode.Round, True, 0.1, 0.1)
        for b_ in pp or []:
            add(doc, b_, path, kind)

    # ---- annotation ---------------------------------------------------------
    north_arrow(doc, 2900 * F, -1500 * F, size=160 * F)
    def bl(u, v):
        return ((u - 1010) * 2.85 * F, -(v - 715) * 2.85 * F)
    for t, (u, v), z in (("Green Central Haven", (1150, 700), 40), ("Gardens Park", (690, 830), 40),
                         ("Greens Playground", (1500, 590), 40), ("Oasis Park", (1450, 1010), 40),
                         ("Sports Park", (1880, 1150), 40), ("The Marshlands", (560, 1190), 40),
                         ("Energy Centre", (1590, 1255), 60), ("Park Avenue", (780, 778), 30),
                         ("I-45", (420, 500), 30), ("Beltway 8", (1000, 1400), 30)):
        x, y = bl(u, v)
        label(doc, t, x, y, z * F)
    for nm, pl in D["sections"].items():
        (x0, y0), (x1, y1) = pl
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        section_plane(doc, "SECTION - " + nm, (mx, my, 0), (dy / L, -dx / L, 0), L * 1.4, 220 * F)

    # ---- views and layer states -----------------------------------------------
    frame = G.BoundingBox(G.Point3d(-1700 * F, -2000 * F, 0), G.Point3d(3100 * F, 1600 * F, 120 * F))
    pe = bl(860, 754)
    add_standard_views(doc, frame,
                       eye=((pe[0], pe[1], 5.5 * F), (0, 0, 10 * F)),
                       aerial=((-2300 * F, -3100 * F, 1700 * F), (350 * F, -150 * F, 0)))
    pk = bl(1240, 860)
    add_view(doc, "PERSP-PARK (Green Central Haven)", (pk[0], pk[1], 6 * F), (bl(1060, 600)[0], bl(1060, 600)[1], 20 * F), False, 22.0)
    em = bl(1600, 1180)
    add_view(doc, "AXO-ENERGY-CENTRE", (em[0] + 900 * F, em[1] - 900 * F, 900 * F), (em[0], em[1], 0), True,
             frame=G.BoundingBox(G.Point3d(em[0] - 500 * F, em[1] - 260 * F, 0), G.Point3d(em[0] + 500 * F, em[1] + 260 * F, 60 * F)))
    purge(doc)
    layer_state(doc, "MODEL")
    layer_state(doc, "MODEL-LABELLED", on=["60_ANNOTATION::Label"])
    layer_state(doc, "UNDERLAY", on=["00_REFERENCE::Underlay"], off=GROUND_LAYERS)
    layer_state(doc, "DIAGRAM-DISTRICTS", on=["50_DIAGRAM::District", "60_ANNOTATION::Label"], off=["40_ENTOURAGE", "30_LANDSCAPE::Tree"])
    layer_state(doc, "DIAGRAM-NETWORK", on=["50_DIAGRAM::Network", "60_ANNOTATION::Label"], off=["40_ENTOURAGE"])
    default_visibility(doc)
    print("trees placed", n_t)
    return audit(doc)
