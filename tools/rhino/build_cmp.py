# -*- coding: utf-8 -*-
"""
Collingsworth Marketplace: build the model. Run inside Rhino 8 after the
standard, with `doc` the document:

    exec(open(r"...\\tools\\rhino\\hark_model_standard.py").read())
    exec(open(r"...\\tools\\rhino\\build_cmp.py").read())
    build(doc)

Plan positions come from the board-set PDF (extract_cmp.py). Heights and
facades come from the elevations and sections: see NOTES below, which go
into the model's Notes.
"""
import json
import math
import os
import random

SRC_CMP = os.path.join(academic_root(), "source", "collingsworth-marketplace")

PROJECT_CMP = dict(
    name="Collingsworth Marketplace",
    slug="collingsworth-marketplace",
    abbr="cmp",
    location="Near Northside, Houston, TX",
    lat=29.7890, lon=-95.3520, tz=-6,   # the neighbourhood, approximately
    sources="collingsworth-marketplace-boards.pdf: board 1 neighbourhood plan (vector, read exactly); "
            "board 2 axon and site plan; board 3 elevations; board 4 detail and environmental sections; "
            "board 5 progression sections",
    version="1.0",
)

NOTES_CMP = [
    "WHAT THE MODEL SHOWS",
    "Three blocks along the Collingsworth St promenade, west to east:",
    "  Work + Social: 01 Boomtown Coffee Co. (L-shaped, 2 storeys), 02 Pet Supply Plus,",
    "    03 WorkLodge (3 storeys), 04 Shared Outdoor Dining (open shed), 05 Moore St. Dog Park.",
    "  Dine + Rec: 01 Collingsworth Market (the existing two-block warehouse, reused),",
    "    02 Bosewell Greens + Stage, 03 Artisan Market (string lights on poles).",
    "  Shopping: 01 Northside Springs (detention pool), 02 Boomtown Coffee, 03 Luke's Locker,",
    "    04 Forth & Nomad, 05 Kaboom Books, 06 Central Market (mini), 07 Bike Barn.",
    "Around them: the neighbouring blocks, their houses as plain masses, street trees and the",
    "street and pedestrian lights the plan draws on every block (the 'eyes on the street' strategy).",
    "",
    "MEASURED (from the vector plan, exact to about a foot)",
    "  Every footprint, parcel, lawn, tree, light, pole and street edge.",
    "  Warehouse 254 x 71 ft; open shed 90 x 71 ft; stage canopy 70 x 58 ft.",
    "FROM THE ELEVATIONS AND SECTIONS (scaled, about +/- 1 ft)",
    "  Warehouse: eaves 22 ft, ridge 39 ft; 5 overhead doors 16 x 10.5 ft and 9 clerestories",
    "    24 x 3.2 ft on each long side; a 32 x 16 ft opening in each gable end; skylights on the",
    "    north slope, PV racks on the south slope (board 4).",
    "  Boomtown Coffee Co.: 27.5 ft (west part) and 20 ft (east part) (board 3, elevation 01).",
    "  Pet Supply Plus 24.6 ft; WorkLodge 58 ft in 3 storeys (board 5, section 01).",
    "  Stage canopy 22 to 33 ft, over a 4 ft platform (board 5, section 03).",
    "ESTIMATED (drawn, but not to a readable scale: from the axon's massing)",
    "  The Shopping block's heights (22-30 ft) and the WorkLodge annex (20-28 ft).",
    "  Existing houses 15-26 ft, by footprint. Lat/long: the neighbourhood, approximately.",
    "",
    "LAYER STATES: MODEL (default), UNDERLAY (the board plan under the model),",
    "  DIAGRAM-PROGRAM (the three blocks in the axon's colours).",
    "SECTION PLANES (60_ANNOTATION::Section, off until enabled in a view): the boards' cuts.",
]

F = 12.0  # inches per foot


def P(x, y):
    return (x * F, y * F)


def rect(x0, y0, x1, y1):
    return [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]


def member(p0, p1, size, path, doc):
    """A square structural member from p0 to p1 (feet), size in feet."""
    a = G.Point3d(p0[0] * F, p0[1] * F, p0[2] * F)
    b = G.Point3d(p1[0] * F, p1[1] * F, p1[2] * F)
    v = b - a
    L = v.Length
    v.Unitize()
    ref = G.Vector3d.ZAxis if abs(v.Z) < 0.95 else G.Vector3d.XAxis
    xa = G.Vector3d.CrossProduct(v, ref)
    xa.Unitize()
    ya = G.Vector3d.CrossProduct(v, xa)
    pl = G.Plane(a, xa, ya)
    s = size * F / 2
    bx = G.Box(pl, G.Interval(-s, s), G.Interval(-s, s), G.Interval(0, L))
    return add(doc, bx, path)


def fbox(fac, a, b, d0, d1, z0, z1):
    """A box in facade coordinates (feet): along the facade a..b, depth
    d0..d1 inward from the face (negative is outside), height z0..z1."""
    (sx, sy), (tx, ty), L = fac
    ux, uy = -ty, tx           # inward, to the left of the facade direction
    ox = sx + tx * a + ux * d0
    oy = sy + ty * a + uy * d0
    return obox((ox * F, oy * F, z0 * F), (tx, ty), (b - a) * F, (d1 - d0) * F, (z1 - z0) * F)


def facades(x0, y0, x1, y1):
    """Each facade as (start, direction, length): running so the building
    is on its left."""
    return {
        "S": ((x0, y0), (1, 0), x1 - x0),
        "E": ((x1, y0), (0, 1), y1 - y0),
        "N": ((x1, y1), (-1, 0), x1 - x0),
        "W": ((x0, y1), (0, -1), y1 - y0),
    }


def bdiff(brep, cutters):
    if not cutters:
        return [brep]
    cutters = [c.ToBrep() if isinstance(c, G.Box) else c for c in cutters]
    r = G.Brep.CreateBooleanDifference([brep], cutters, 0.01)
    if r and len(r) > 0:
        return list(r)
    # one at a time, keeping what works
    cur = brep
    for c in cutters:
        r = G.Brep.CreateBooleanDifference(cur, c, 0.01)
        if r and len(r) == 1:
            cur = r[0]
    return [cur]


def part(doc, name, user, x0, y0, x1, y1, H, base_h, base_layer, upper_layer,
         storefront="", sf_h=11.0, floors=(), cap=True):
    """A flat-roofed building part: a base storey and the storeys above in
    their own finishes, storefront glazing cut into the facades named in
    `storefront` ("NSEW"), windows on upper floors, a parapet and a cap.
    floors: (sill z, window height, facades, kind) with kind "ribbon" or
    "punched"."""
    fac = facades(x0, y0, x1, y1)
    W = "20_ARCHITECTURE::"
    glass, mull = [], []
    cut_base, cut_up = [], []
    for f in storefront:
        st, t, L = fac[f]
        n = max(1, int(round(L / 15.0)))
        bay = L / n
        z0, z1 = 1.0, min(sf_h, base_h - 2.0)
        for i in range(n):
            a, b = i * bay + 1.75, (i + 1) * bay - 1.75
            if b - a < 3:
                continue
            cut_base.append(fbox(fac[f], a, b, -1.0, 0.75, z0, z1))
            glass.append(fbox(fac[f], a, b, 0.55, 0.62, z0, z1))
            k = max(1, int(round((b - a) / 5.0)))
            for j in range(1, k):
                m = a + (b - a) * j / k
                mull.append(fbox(fac[f], m - 0.12, m + 0.12, 0.35, 0.55, z0, z1))
            mull.append(fbox(fac[f], a, b, 0.35, 0.55, z1 - 2.6, z1 - 2.4))   # transom
    for sill, h, fs, kind in floors:
        tgt = cut_up if (upper_layer and sill >= base_h) else cut_base
        for f in fs:
            st, t, L = fac[f]
            if kind == "ribbon":
                a, b = 3.0, L - 3.0
                tgt.append(fbox(fac[f], a, b, -1.0, 0.75, sill, sill + h))
                glass.append(fbox(fac[f], a, b, 0.55, 0.62, sill, sill + h))
                k = max(1, int(round((b - a) / 5.0)))
                for j in range(1, k):
                    m = a + (b - a) * j / k
                    mull.append(fbox(fac[f], m - 0.1, m + 0.1, 0.35, 0.55, sill, sill + h))
            else:
                n = max(1, int(L // 11.0))
                sp = L / n
                for i in range(n):
                    c = (i + 0.5) * sp
                    a, b = c - 2.75, c + 2.75
                    tgt.append(fbox(fac[f], a, b, -1.0, 0.6, sill, sill + h))
                    glass.append(fbox(fac[f], a, b, 0.45, 0.52, sill, sill + h))
                    mull.append(fbox(fac[f], c - 0.1, c + 0.1, 0.3, 0.45, sill, sill + h))
    top_is_upper = upper_layer is not None and H > base_h
    parapet = box((x0 + 1) * F, (y0 + 1) * F, (H - 2.5) * F, (x1 - 1) * F, (y1 - 1) * F, (H + 1) * F).ToBrep()
    base = box(x0 * F, y0 * F, 0, x1 * F, y1 * F, (base_h if top_is_upper else H) * F).ToBrep()
    if not top_is_upper:
        cut_base.append(parapet)
    ids = []
    for b in bdiff(base, cut_base):
        ids.append(add(doc, b, W + base_layer, name, **user))
    if top_is_upper:
        up = box(x0 * F, y0 * F, base_h * F, x1 * F, y1 * F, H * F).ToBrep()
        for b in bdiff(up, cut_up + [parapet]):
            ids.append(add(doc, b, W + upper_layer, name, **user))
    if cap:
        outer = box((x0 - 0.35) * F, (y0 - 0.35) * F, H * F, (x1 + 0.35) * F, (y1 + 0.35) * F, (H + 0.5) * F).ToBrep()
        inner = box((x0 + 1.1) * F, (y0 + 1.1) * F, (H - 1) * F, (x1 - 1.1) * F, (y1 - 1.1) * F, (H + 1) * F).ToBrep()
        for b in bdiff(outer, [inner]):
            add(doc, b, W + "Slab-Roof", name + " - coping", **user)
    add(doc, box(x0 * F, y0 * F, -0.5 * F, x1 * F, y1 * F, 0), W + "Slab-Floor", name + " - floor", **user)
    for g in glass:
        add(doc, g, W + "Glazing", name, **user)
    for m in mull:
        add(doc, m, W + "Glazing-Mullion", name, **user)
    return ids


def gable(doc, name, user, x0, x1, y0, y1, eave, ridge, walls, n_trusses, columns=None):
    """A gabled shed along X: the warehouse (walls=True) or the open shed
    (walls=False, columns at the given x positions). Feet."""
    A = "20_ARCHITECTURE::"
    yc = (y0 + y1) / 2.0
    half = (y1 - y0) / 2.0
    pitch = math.atan2(ridge - eave, half)
    over = 2.0                       # eave overhang
    rt = 0.9                         # roof thickness
    # roof: two slopes, from past the eave to the ridge
    for side in (-1, 1):
        ye = yc + side * (half + over)
        ze = eave - over * math.tan(pitch)
        slope_len = (half + over) / math.cos(pitch)
        d = G.Vector3d(0, -side * math.cos(pitch), math.sin(pitch))   # up the slope
        pl = G.Plane(G.Point3d((x0 - 1.0) * F, ye * F, ze * F), G.Vector3d.XAxis, d)
        thick = G.Interval(0, rt * F) if pl.ZAxis.Z > 0 else G.Interval(-rt * F, 0)
        bx = G.Box(pl, G.Interval(0, (x1 - x0 + 2.0) * F), G.Interval(0, slope_len * F), thick)
        add(doc, bx, A + "Roof", name + " - roof", **user)
    add(doc, box(x0 * F, y0 * F, -0.5 * F, x1 * F, y1 * F, 0), A + "Slab-Floor", name + " - floor", **user)
    # trusses: bottom chord at the eave, a king post and Fink webs
    xs = [x0 + (x1 - x0) * k / (n_trusses - 1) for k in range(n_trusses)] if columns is None else columns
    if walls:
        xs = xs[1:-1]
    for x in xs:
        ys, yn = y0 + 0.6, y1 - 0.6
        zt = lambda y: eave + (half - abs(y - yc)) * math.tan(pitch) - 0.6
        member((x, ys, eave), (x, yn, eave), 0.6, A + "Structure", doc)
        member((x, ys, eave), (x, yc, zt(yc)), 0.6, A + "Structure", doc)
        member((x, yn, eave), (x, yc, zt(yc)), 0.6, A + "Structure", doc)
        member((x, yc, eave), (x, yc, zt(yc)), 0.5, A + "Structure", doc)
        for s in (-1, 1):
            q1 = yc + s * half / 2.0
            q2 = yc + s * half / 4.0
            q3 = yc + s * half * 0.75
            member((x, q1, eave), (x, q2, zt(q2)), 0.45, A + "Structure", doc)
            member((x, q1, eave), (x, q3, zt(q3)), 0.45, A + "Structure", doc)
    if columns is not None:
        for x in columns:
            for y in (y0 + 0.6, y1 - 0.6):
                member((x, y, 0), (x, y, eave + 0.3), 0.85, A + "Structure", doc)
        # eave beams
        for y in (y0 + 0.6, y1 - 0.6):
            member((x0, y, eave + 0.3), (x1, y, eave + 0.3), 0.75, A + "Structure", doc)
    if walls:
        wall = "20_ARCHITECTURE::Wall-Metal"
        t = 1.0
        long_cut = {"S": [], "N": []}
        glass, mull, doors = [], [], []
        fac = facades(x0, y0, x1, y1)
        L = x1 - x0
        for f in ("S", "N"):
            for i in range(5):                                # overhead doors
                c = 13.8 + i * (L - 27.6) / 4.0
                long_cut[f].append(fbox(fac[f], c - 8.2, c + 8.2, -1, t + 1, 0, 10.5))
                doors.append(fbox(fac[f], c - 8.2, c + 8.2, 0.4, 0.6, 0, 10.5))
                for k in range(1, 7):
                    doors.append(fbox(fac[f], c - 8.2, c + 8.2, 0.25, 0.4, k * 1.5 - 0.06, k * 1.5 + 0.06))
            for i in range(9):                                # clerestories
                a = 5.7 + i * 27.1
                long_cut[f].append(fbox(fac[f], a, a + 24.3, -1, t + 1, 14.9, 18.1))
                glass.append(fbox(fac[f], a, a + 24.3, 0.45, 0.52, 14.9, 18.1))
                for k in range(1, 5):
                    m = a + 24.3 * k / 5
                    mull.append(fbox(fac[f], m - 0.1, m + 0.1, 0.3, 0.45, 14.9, 18.1))
        sw = box(x0 * F, y0 * F, 0, x1 * F, (y0 + t) * F, eave * F).ToBrep()
        nw = box(x0 * F, (y1 - t) * F, 0, x1 * F, y1 * F, eave * F).ToBrep()
        for b in bdiff(sw, long_cut["S"]):
            add(doc, b, wall, name + " - south wall", **user)
        for b in bdiff(nw, long_cut["N"]):
            add(doc, b, wall, name + " - north wall", **user)
        # gable ends: pentagons, with a 32 x 16 ft opening, glazed
        for xe in (x0, x1 - t):
            pts = [(y0, 0), (y1, 0), (y1, eave), (yc, ridge - 0.3), (y0, eave)]
            crv = G.Polyline([G.Point3d(xe * F, y * F, z * F) for y, z in pts] + [G.Point3d(xe * F, y0 * F, 0)]).ToPolylineCurve()
            br = G.Surface.CreateExtrusion(crv, G.Vector3d(t * F, 0, 0)).ToBrep().CapPlanarHoles(0.01)
            if br.SolidOrientation == G.BrepSolidOrientation.Inward:
                br.Flip()
            bbx = br.GetBoundingBox(True)
            op = box(bbx.Min.X - F, (yc - 16) * F, 0, bbx.Max.X + F, (yc + 16) * F, 16 * F).ToBrep()
            for b in bdiff(br, [op]):
                add(doc, b, wall, name + " - gable end", **user)
            gx = (bbx.Min.X + bbx.Max.X) / 2
            add(doc, box(gx - 0.05 * F, (yc - 16) * F, 0, gx + 0.05 * F, (yc + 16) * F, 16 * F), A + "Glazing", name, **user)
            for k in range(1, 8):
                ym = yc - 16 + 32 * k / 8
                add(doc, box(gx - 0.25 * F, (ym - 0.12) * F, 0, gx + 0.25 * F, (ym + 0.12) * F, 16 * F), A + "Glazing-Mullion", name, **user)
            add(doc, box(gx - 0.25 * F, (yc - 16) * F, 7.5 * F, gx + 0.25 * F, (yc + 16) * F, 7.8 * F), A + "Glazing-Mullion", name, **user)
        for g in glass:
            add(doc, g, A + "Glazing", name, **user)
        for m in mull:
            add(doc, m, A + "Glazing-Mullion", name, **user)
        for d in doors:
            add(doc, d, A + "Door", name + " - overhead door", **user)
    return pitch


def roof_point(x, y, yc, half, eave, pitch, lift):
    """The point on the roof's top surface above (x, y), lifted by `lift`."""
    z = eave + (half - abs(y - yc)) * math.tan(pitch) + 0.9 / math.cos(pitch) + lift
    return (x, y, z)


def pv_rows(doc, name, user, x0, x1, ya, yb, yc, half, eave, pitch, rows, side=-1):
    """Rows of PV racks on the south slope (side -1) of a gable roof: each
    module 4 ft deep, tilted 20 degrees steeper than the roof."""
    A = "20_ARCHITECTURE::Solar-PV"
    n_mod = max(1, int((x1 - x0) // 12))
    w = (x1 - x0) / n_mod
    for r in range(rows):
        y = ya + (yb - ya) * (r + 0.5) / rows
        for m in range(n_mod):
            xm = x0 + m * w
            base = roof_point(xm + 0.3, y, yc, half, eave, pitch, 1.0)
            tilt = pitch + math.radians(20)
            d = G.Vector3d(0, -side * math.cos(tilt), math.sin(tilt))
            pl = G.Plane(G.Point3d(base[0] * F, base[1] * F, base[2] * F), G.Vector3d.XAxis, d)
            bx = G.Box(pl, G.Interval(0, (w - 0.6) * F), G.Interval(-2.0 * F, 2.0 * F), G.Interval(0, 0.25 * F))
            add(doc, bx, A, name + " - PV", **user)


def catenary(p0, p1, sag, n=14):
    pts = []
    for i in range(n + 1):
        u = i / float(n)
        x = p0[0] + (p1[0] - p0[0]) * u
        y = p0[1] + (p1[1] - p0[1]) * u
        z = p0[2] + (p1[2] - p0[2]) * u - sag * 4 * u * (1 - u)
        pts.append(G.Point3d(x * F, y * F, z * F))
    return G.Curve.CreateInterpolatedCurve(pts, 3)


def build(doc):
    random.seed(7)
    D = json.load(open(os.path.join(SRC_CMP, "build", "cmp-data.json")))
    fresh(doc)
    setup(doc, PROJECT_CMP)
    set_notes(doc, PROJECT_CMP, NOTES_CMP)
    A = "20_ARCHITECTURE::"
    Lx = "30_LANDSCAPE::"

    # ---- reference ----------------------------------------------------
    U = json.load(open(os.path.join(SRC_CMP, "build", "cmp-underlay.json")))
    underlay(doc, os.path.join(SRC_CMP, "build", "cmp-underlay.png"), U["min"][0], U["min"][1], U["max"][0], U["max"][1],
             name="Board 1 - neighbourhood plan")

    # ---- context ------------------------------------------------------
    gx0, gy0, gx1, gy1 = -560, -300, 760, 312
    add(doc, planar(rect(gx0, gy0, gx1, gy1), -0.5 * F), "10_CONTEXT::Street", "Streets")
    ctx_blocks = [
        [(-408.2, 127.9), (-172.4, 127.9), (-172.4, 292.9), (-401.4, 292.9)],
        [(-124.4, 127.9), (115.6, 127.9), (115.6, 283.9), (-90.1, 292.9), (-124.4, 292.9)],
        [(163.6, 127.9), (411.6, 127.9), (411.6, 271.5), (163.6, 281.8)],
        [(459.6, 19.9), (743.6, 19.9), (743.6, 256.4), (459.6, 268.8)],
        [(-424.6, -270.1), (-172.4, -270.1), (-172.4, -136.1), (-419.1, -136.1)],
        [(-124.4, -270.1), (115.6, -270.1), (115.6, -136.1), (-124.4, -136.1)],
        [(163.6, -270.1), (411.6, -270.1), (411.6, -136.1), (163.6, -136.1)],
        [(459.6, -270.1), (743.6, -270.1), (743.6, -28.1), (459.6, -28.1)],
        [(-540, -300), (-522, -300), (-522, 312), (-540, 312)],                  # far side of the boulevard
    ]
    for i, b in enumerate(ctx_blocks):
        add(doc, slab([P(x, y) for x, y in b], -0.5 * F, 0), "10_CONTEXT::Block", "Block %d" % (i + 1))
    for i, fp in enumerate(D["context_buildings"]):
        a = 0.0
        for k in range(len(fp) - 1):
            a += fp[k][0] * fp[k + 1][1] - fp[k + 1][0] * fp[k][1]
        sf = abs(a) / 2 / 144.0
        h = 15 if sf < 1800 else 18 if sf < 4000 else 22 if sf < 12000 else 26
        e = prism([tuple(p) for p in fp], 0, h * F)
        if e:
            add(doc, e, "10_CONTEXT::Building", "Existing building", height_ft=h, footprint_sf=int(sf))

    # ---- the site: paving, brick, lawns, water -------------------------
    site = [P(-418.5, -121.1), P(411.6, -121.1), P(411.6, 112.9), P(-408.8, 112.9)]
    add(doc, slab(site, -0.5 * F, 0), Lx + "Hardscape", "Site paving")
    for nm, r in (("Promenade - Work + Social", (-414, -18.1, -156.4, 9.9)),
                  ("Promenade - Shopping", (147.6, -38.1, 411.6, 29.9)),
                  ("Artisan Market - reclaimed masonry band", (-140.4, -60.6, 11.6, -36.6)),
                  ("Promenade - Dine + Rec", (-140.4, -14.0, 23.6, 6.0))):
        add(doc, slab(rect(*r), 0, 0.05 * F), Lx + "Hardscape-Accent", nm)
    lawn_rects = [
        ("Moore St. Dog Park", (-418.5, -121.1, -374.4, -38.1)),
        ("Bosewell Greens", (25.0, -48.0, 131.0, 23.0)),
        ("Northside Springs lawn", (147.6, -26.1, 235.6, 17.9)),
        ("Planting strip", (-414.2, -32.1, -156.4, -18.1)),
        ("Planting strip", (-252.0, 9.9, -157.0, 23.0)),
        ("Planting strip", (-413.0, 9.9, -338.0, 23.0)),
        ("Planting strip", (243.6, -14.1, 411.6, 5.9)),
        ("Median", (-153.0, -270.1, -144.0, -136.1)), ("Median", (-153.0, 127.9, -144.0, 292.9)),
        ("Median", (135.0, -270.1, 144.0, -136.1)), ("Median", (135.0, 127.9, 144.0, 283.0)),
        ("Median", (431.6, -270.1, 439.6, 271.5)), ("Median", (459.6, -9.0, 743.6, 0.0)),
    ]
    for nm, r in lawn_rects:
        add(doc, slab(rect(*r), 0 if r[1] > -136 and r[3] < 113 else -0.5 * F, 0.35 * F), Lx + "Lawn", nm)
    # west boulevard median, north half: the plan's leaf-ended strip
    med = [P(-478.5, 292.0), P(-463.0, 292.0), P(-463.0, 30.0), P(-470.8, 2.0), P(-478.5, 30.0)]
    add(doc, slab(med, -0.5 * F, 0.35 * F), Lx + "Lawn", "Boulevard median")
    # Northside Springs: a sunken basin, partly water
    add(doc, slab(rect(152, 80, 217, 108), -2.0 * F, -1.5 * F), Lx + "Hardscape", "Northside Springs - basin floor")
    for r in ((151, 79, 218, 80), (151, 108, 218, 109), (151, 79, 152, 109), (217, 79, 218, 109)):
        add(doc, slab(rect(*r), -2.0 * F, 0.5 * F), Lx + "Hardscape", "Northside Springs - basin edge")
    wtr = max(D["water"], key=lambda w: len(w))
    add(doc, slab([tuple(p) for p in wtr], -2.0 * F, -0.6 * F), Lx + "Water", "Northside Springs - water")
    # dog park fence
    for (a, b) in (((-418.5, -121.1), (-374.4, -121.1)), ((-374.4, -121.1), (-374.4, -38.1)),
                   ((-374.4, -38.1), (-418.5, -38.1)), ((-418.5, -38.1), (-418.5, -121.1))):
        member((a[0], a[1], 3.6), (b[0], b[1], 3.6), 0.25, A + "Railing", doc)
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) // 8)
        for k in range(n + 1):
            u = k / float(max(n, 1))
            member((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 0), (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 3.8), 0.2, A + "Railing", doc)

    # ---- buildings ----------------------------------------------------
    WS = dict(block="Work + Social")
    SH = dict(block="Shopping")
    DR = dict(block="Dine + Rec")
    part(doc, "01 Boomtown Coffee Co.", dict(WS, part="commercial", height_ft=27.5),
         -396.4, 37.9, -336.4, 104.9, 27.5, 12.0, "Wall", "Wall-Metal", "SWN", sf_h=10.0)
    part(doc, "01 Boomtown Coffee Co.", dict(WS, part="dining", height_ft=20.3),
         -336.4, 53.9, -264.4, 96.9, 20.3, 15.0, "Wall-Brick", "Wall-Metal", "SNE", sf_h=9.0)
    part(doc, "02 Pet Supply Plus", dict(WS, height_ft=24.6),
         -365.4, -106.1, -301.4, -57.1, 24.6, 24.6, "Wall-Brick", None, "NS", sf_h=13.0)
    part(doc, "03 WorkLodge", dict(WS, height_ft=58),
         -301.4, -110.1, -231.4, -53.1, 58.0, 22.0, "Wall", "Wall", "NS", sf_h=16.0,
         floors=((26.5, 7.5, "NSW", "ribbon"), (44.5, 7.5, "NSWE", "ribbon")))
    part(doc, "03 WorkLodge - annex", dict(WS, height_ft=28),
         -231.4, -106.1, -197.0, -57.1, 28.0, 28.0, "Wall-Brick", None, "NS", sf_h=11.0,
         floors=((17.0, 6.0, "NS", "punched"),))
    part(doc, "03 WorkLodge - annex", dict(WS, height_ft=20),
         -197.0, -106.1, -167.4, -57.1, 20.0, 20.0, "Wall-Metal", None, "NSE", sf_h=11.0)
    part(doc, "02 Boomtown Coffee", dict(SH, height_ft=28),
         238.6, 40.9, 298.6, 101.9, 28.0, 28.0, "Wall-Brick", None, "SNW", sf_h=11.0,
         floors=((17.0, 6.5, "SNW", "punched"),))
    part(doc, "03 Luke's Locker", dict(SH, height_ft=22),
         298.6, 36.9, 350.6, 105.9, 22.0, 22.0, "Wall-Metal", None, "SN", sf_h=12.0)
    part(doc, "04 Forth & Nomad", dict(SH, height_ft=30),
         350.6, 40.9, 400.6, 101.9, 30.0, 14.0, "Wall", "Wall-Brick", "SNE", sf_h=11.0,
         floors=((18.0, 7.0, "SNE", "punched"),))
    part(doc, "05 Kaboom Books", dict(SH, height_ft=30),
         158.6, -114.1, 248.6, -45.1, 30.0, 30.0, "Wall-Brick", None, "NSW", sf_h=11.0,
         floors=((18.0, 7.0, "NSW", "punched"),))
    part(doc, "06 Central Market (mini)", dict(SH, height_ft=22),
         248.6, -110.1, 334.6, -49.1, 22.0, 22.0, "Wall", None, "NS", sf_h=13.0)
    part(doc, "07 Bike Barn", dict(SH, height_ft=25),
         334.6, -114.1, 400.6, -45.1, 25.0, 25.0, "Wall-Metal", None, "NSE", sf_h=19.0)

    # the warehouse: Collingsworth Market
    wh = dict(DR, height_ft=39, note="existing warehouse, reused")
    x0, x1, y0, y1, eave, ridge = -131.4, 122.6, 35.9, 106.9, 22.0, 39.0
    pitch = gable(doc, "01 Collingsworth Market", wh, x0, x1, y0, y1, eave, ridge, True, 13)
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    pv_rows(doc, "01 Collingsworth Market", wh, x0 + 6, x1 - 6, y0 + 3, yc - 3, yc, half, eave, pitch, 6)
    for sx0, sx1 in ((-128.4, -97.4), (-85.7, -54.1), (-41.8, -10.7), (1.6, 32.7), (44.9, 76.0), (88.2, 119.3)):
        pa = roof_point(sx0, 81.8, yc, half, eave, pitch, 0.35)
        d = G.Vector3d(0, math.cos(pitch), -math.sin(pitch))
        pl = G.Plane(G.Point3d(pa[0] * F, pa[1] * F, pa[2] * F), G.Vector3d.XAxis, d)
        ln = 15.1 / math.cos(pitch)
        add(doc, G.Box(pl, G.Interval(0, (sx1 - sx0) * F), G.Interval(0, ln * F), G.Interval(0, 0.2 * F)), A + "Skylight", "01 Collingsworth Market - skylight", **wh)
        for k in range(0, 6):
            xm = sx0 + (sx1 - sx0) * k / 5.0
            add(doc, G.Box(G.Plane(G.Point3d((xm - 0.15) * F, pa[1] * F, pa[2] * F), G.Vector3d.XAxis, d), G.Interval(0, 0.3 * F), G.Interval(0, ln * F), G.Interval(0, 0.45 * F)), A + "Glazing-Mullion", "01 Collingsworth Market - skylight frame", **wh)
    # market stalls inside: four rows
    stall_def(doc)
    for row, (yy, rot) in enumerate(((47.0, 90), (60.5, 270), (82.5, 90), (96.0, 270))):
        x = -116.0
        while x < 110:
            insert(doc, "BLK-MARKET-STALL", x * F, yy * F, A + "Fit-Out", rot=rot, name="Market stall", **DR)
            x += 15.5

    # the open shed: Shared Outdoor Dining
    sh = dict(WS, height_ft=39)
    cols = [-245.9, -223.6, -201.4, -179.1, -156.9]
    pitch_s = gable(doc, "04 Shared Outdoor Dining", sh, -246.4, -156.4, 35.9, 106.9, 22.0, 39.0, False, 5, columns=cols)
    pv_rows(doc, "04 Shared Outdoor Dining", sh, -244.0, -158.5, 38.9, 68.4, 71.4, 35.5, 22.0, pitch_s, 6)
    for i in range(3):
        for j in range(4):
            insert(doc, "BLK-TABLE-SET", (-236 + j * 23.5) * F, (50 + i * 21) * F, Lx + "Site-Furniture", rot=15 * j, name="Table set")

    # the stage: Bosewell Greens + Stage
    st = dict(DR, height_ft=33)
    add(doc, box(46 * F, -110 * F, 0, 109 * F, -72 * F, 4 * F), A + "Slab-Floor", "02 Stage - platform", **st)
    for k in range(3):
        add(doc, box((68 + k * 0) * F, (-72 + k * 1.5) * F, 0, 87 * F, (-70.5 + k * 1.5) * F, (3 - k) * 1.33 * F), A + "Slab-Floor", "02 Stage - steps", **st)
    z_hi, z_lo, yN, yS = 33.0, 22.0, -54.1, -112.1
    tilt = math.atan2(z_hi - z_lo, yN - yS)
    pl = G.Plane(G.Point3d(42.6 * F, yS * F, z_lo * F), G.Vector3d.XAxis, G.Vector3d(0, math.cos(tilt), math.sin(tilt)))
    ln = (yN - yS) / math.cos(tilt)
    add(doc, G.Box(pl, G.Interval(0, 70 * F), G.Interval(0, ln * F), G.Interval(0, 1.0 * F)), A + "Canopy", "02 Stage - canopy", **st)
    for x in (47.0, 77.6, 108.2):
        for y in (-57.5, -108.5):
            ztop = z_lo + (y - yS) * math.tan(tilt)
            member((x, y, 0), (x, y, ztop), 1.0, A + "Structure", doc)
    for r in range(6):
        y = yS + 3 + (ln * math.cos(tilt) - 6) * (r + 0.5) / 6
        for m in range(5):
            xm = 44.0 + m * 13.4
            z = z_lo + (y - yS) * math.tan(tilt) + 1.4
            t2 = tilt + math.radians(20)
            d = G.Vector3d(0, math.cos(t2), math.sin(t2))
            p2 = G.Plane(G.Point3d(xm * F, y * F, z * F), G.Vector3d.XAxis, d)
            add(doc, G.Box(p2, G.Interval(0, 12.8 * F), G.Interval(-2 * F, 2 * F), G.Interval(0, 0.25 * F)), A + "Solar-PV", "02 Stage - PV", **st)

    # ---- the artisan market: poles and string lights ---------------------
    top = [(-136.0, 16.3), (-112.1, -29.0), (-88.2, 16.3), (-64.4, -29.0), (-40.6, 16.3), (-16.7, -29.0), (7.1, 16.3)]
    bot = [(-136.0, -113.5), (-112.1, -68.2), (-88.2, -113.5), (-64.4, -68.2), (-40.6, -113.5), (-16.7, -68.2), (7.1, -113.5)]
    poles = top + bot
    for x, y in poles:
        member((x, y, 0), (x, y, 18.5), 0.5, Lx + "Lighting", doc)
    spans = list(zip(top[:-1], top[1:])) + list(zip(bot[:-1], bot[1:]))
    spans += [(top[0], top[2]), (top[2], top[4]), (top[4], top[6]), (bot[0], bot[2]), (bot[2], bot[4]), (bot[4], bot[6])]
    spans += [(top[1], bot[1]), (top[3], bot[3]), (top[5], bot[5])]
    for a, b in spans:
        crv = catenary((a[0], a[1], 17.5), (b[0], b[1], 17.5), 2.2)
        pipes = G.Brep.CreatePipe(crv, 0.06 * F, False, G.PipeCapMode.Flat, True, 0.01, 0.01)
        for pp in pipes or []:
            add(doc, pp, Lx + "Lighting", "String lights")
    for cx0, cx1, cy0, cy1 in ((-130, 2, -30, 12), (-130, 2, -110, -70)):
        y = cy0 + 6
        while y < cy1:
            x = cx0 + 8 + random.random() * 4
            while x < cx1:
                insert(doc, "BLK-UMBRELLA", x * F, y * F, Lx + "Site-Furniture", name="Market umbrella")
                x += 24 + random.random() * 6
            y += 22

    # ---- trees ----------------------------------------------------------
    for x, y, d in D["trees"]:
        xf, yf, dft = x / F, y / F, d / F
        in_site = -420 < xf < 412 and -40 < yf < 32
        if in_site:
            insert(doc, "BLK-TREE-COLUMNAR", x, y, Lx + "Tree", scale=max(0.9, min(1.25, dft / 20.0)), name="Columnar tree")
        else:
            insert(doc, "BLK-TREE-CANOPY", x, y, Lx + "Tree", rot=random.random() * 360,
                   scale=max(0.5, min(2.0, dft / 24.0)), name="Street tree")

    # ---- lights ---------------------------------------------------------
    for x, y, r in D["lamps"]:
        insert(doc, "BLK-LAMP-PED", x, y, Lx + "Lighting", rot=r, name="Pedestrian light")
    done = []
    for x, y in D["poles"]:
        xf, yf = x / F, y / F
        if -500 < xf < -440 or 425 < xf < 450:          # median triplets: one street light
            trip = [(px, py) for px, py in D["poles"] if abs(py - y) < 2 * F and abs(px - x) < 20 * F]
            cx = sum(p[0] for p in trip) / len(trip)
            if any(abs(cx - d[0]) < 1 and abs(y - d[1]) < 2 * F for d in done):
                continue
            done.append((cx, y))
            insert(doc, "BLK-LAMP-STREET", cx, y, Lx + "Lighting", rot=0, name="Street light")
        else:
            insert(doc, "BLK-LAMP-PED", x, y, Lx + "Lighting", name="Pedestrian light")

    # ---- furniture, entourage -------------------------------------------
    for x in (-322, -304, -286, -268):
        insert(doc, "BLK-TABLE-SET", x * F, 42 * F, Lx + "Site-Furniture", rot=10, name="Table set")
    for x in (-325, -305, -285, -265):
        insert(doc, "BLK-TABLE-SET", x * F, 20 * F, Lx + "Site-Furniture", rot=30, name="Table set")
    for x in range(-395, -170, 45):
        insert(doc, "BLK-BENCH", x * F, -15.5 * F, Lx + "Site-Furniture", name="Bench")
        insert(doc, "BLK-BENCH", (x + 20) * F, 7.5 * F, Lx + "Site-Furniture", name="Bench")
    for x in range(165, 400, 45):
        insert(doc, "BLK-BENCH", x * F, -17.0 * F, Lx + "Site-Furniture", name="Bench")
        insert(doc, "BLK-BENCH", (x + 20) * F, 8.5 * F, Lx + "Site-Furniture", name="Bench")
    zones = [((-400, -165, -14, 6), 16), ((-132, 4, -34, 12), 10), ((-132, 4, -112, -64), 8),
             ((-132, 4, -58, -40), 5), ((150, 405, -34, -16), 10), ((150, 405, 8, 28), 8),
             ((30, 125, -44, 18), 10), ((-240, -162, 42, 100), 8), ((-115, 108, 52, 90), 12),
             ((-412, -380, -115, -45), 3), ((-330, -262, 12, 48), 6)]
    for (zx0, zx1, zy0, zy1), n in zones:
        for i in range(n):
            insert(doc, "BLK-PERSON", random.uniform(zx0, zx1) * F, random.uniform(zy0, zy1) * F,
                   "40_ENTOURAGE::People", rot=random.random() * 360, scale=random.uniform(0.92, 1.06), name="Figure")
    cars = [(-508, 220, 90), (-508, 60, 90), (-508, -150, 90), (-450, 240, 270), (-450, -40, 270), (-450, -230, 270),
            (-160, 200, 90), (-136, -200, 270), (125, 230, 90), (154, -180, 270), (420, 180, 90), (450, -150, 270)]
    for x, y, r in cars:
        insert(doc, "BLK-CAR", x * F, y * F, "40_ENTOURAGE::Vehicle", rot=r, name="Car")

    # ---- diagram: the three blocks, in the axon's colours ----------------
    for nm, r, key in (("Program::Work-Social", (-418.5, -121.1, -156.4, 112.9), "MAT-DGM-1"),
                       ("Program::Dine-Rec", (-140.4, -121.1, 131.6, 112.9), "MAT-DGM-2"),
                       ("Program::Shopping", (147.6, -121.1, 411.6, 112.9), "MAT-DGM-3")):
        path = "50_DIAGRAM::" + nm
        layer(doc, path, display=DIAGRAM_COLORS[key], mat=key, width=0.25, print_rgb=DIAGRAM_COLORS[key],
              purpose="The %s block, coloured as on board 2." % nm.split("::")[1].replace("-", " + "))
        add(doc, slab(rect(*r), 0.1 * F, 0.3 * F), path, nm.split("::")[1].replace("-", " + "))

    # ---- annotation -----------------------------------------------------
    north_arrow(doc, 640 * F, -230 * F)
    names = [("01 Boomtown Coffee Co.", -350, 70, 32), ("02 Pet Supply Plus", -333, -82, 29), ("03 WorkLodge", -266, -82, 62),
             ("04 Shared Outdoor Dining", -201, 71, 44), ("05 Moore St. Dog Park", -396, -80, 8),
             ("01 Collingsworth Market", -4, 71, 44), ("02 Bosewell Greens + Stage", 78, -60, 38), ("03 Artisan Market", -64, -48, 22),
             ("01 Northside Springs", 185, 94, 8), ("02 Boomtown Coffee", 268, 71, 32), ("03 Luke's Locker", 324, 71, 26),
             ("04 Forth & Nomad", 375, 71, 34), ("05 Kaboom Books", 203, -80, 34), ("06 Central Market (mini)", 291, -80, 26),
             ("07 Bike Barn", 367, -80, 29)]
    for t, x, y, z in names:
        label(doc, t, x * F, y * F, z * F)
    section_plane(doc, "SECTION - Neighbourhood (board 1), along the promenade", (0, 0, 0), (0, -1, 0), 1300 * F, 80 * F)
    section_plane(doc, "SECTION - Detail 01 Marketplace (board 4)", (0, 71.4 * F, 0), (-1, 0, 0), 120 * F, 60 * F)
    section_plane(doc, "SECTION - Progression 02 Commercial + Dining (board 5)", (-214 * F, 0, 0), (-1, 0, 0), 260 * F, 80 * F)
    section_plane(doc, "SECTION - Progression 03 Marketplaces + Stage (board 5)", (78 * F, 0, 0), (-1, 0, 0), 260 * F, 80 * F)
    section_plane(doc, "SECTION - Progression 04 Northside Springs + Bike Shop (board 5)", (367 * F, 0, 0), (-1, 0, 0), 260 * F, 80 * F)

    # ---- views and layer states -----------------------------------------
    frame = G.BoundingBox(G.Point3d(-440 * F, -140 * F, 0), G.Point3d(420 * F, 130 * F, 40 * F))
    add_standard_views(doc, frame,
                       eye=((-405 * F, -3 * F, 5.5 * F), (0, -3 * F, 8 * F)),
                       aerial=((420 * F, -820 * F, 420 * F), (-20 * F, 0, 0)))
    add_view(doc, "ELEV-01 Dining + Retail (south)", (-330 * F, -400 * F, 14 * F), (-330 * F, 0, 14 * F), True,
             frame=G.BoundingBox(G.Point3d(-400 * F, 30 * F, 0), G.Point3d(-260 * F, 40 * F, 30 * F)))
    add_view(doc, "ELEV-02 Marketplace (south)", (-4 * F, -400 * F, 20 * F), (-4 * F, 0, 20 * F), True,
             frame=G.BoundingBox(G.Point3d(-135 * F, 30 * F, 0), G.Point3d(127 * F, 40 * F, 42 * F)))
    add_view(doc, "SECTION-01 Marketplace (looking west)", (300 * F, 71.4 * F, 20 * F), (0, 71.4 * F, 20 * F), True,
             frame=G.BoundingBox(G.Point3d(0, 30 * F, 0), G.Point3d(1, 112 * F, 42 * F)))
    add_view(doc, "PERSP-MARKET (artisan market)", (20 * F, -57 * F, 5.6 * F), (-100 * F, -15 * F, 13 * F), False, 22.0)
    purge(doc)
    layer_state(doc, "MODEL")
    layer_state(doc, "MODEL-LABELLED", on=["60_ANNOTATION::Label"])
    layer_state(doc, "UNDERLAY", on=["00_REFERENCE::Underlay"], off=GROUND_LAYERS)
    layer_state(doc, "DIAGRAM-PROGRAM", on=["50_DIAGRAM", "60_ANNOTATION::Label"], off=["40_ENTOURAGE"])
    default_visibility(doc)
    restore_view(doc, "AXO-SE")
    return audit(doc)


def stall_def(doc):
    """BLK-MARKET-STALL: a counter, four posts and a little gable roof, as in
    board 4's detail section. 8 ft along X, 6 ft deep, 10.5 ft tall."""
    if doc.InstanceDefinitions.Find("BLK-MARKET-STALL") is not None:
        return
    Fo = "20_ARCHITECTURE::Fit-Out"
    parts = [(box_mesh(-4 * F, -3 * F, 0, 4 * F, -1.5 * F, 3.5 * F), Fo)]
    for x in (-3.9, 3.7):
        for y in (-2.9, 2.7):
            parts.append((box_mesh(x * F, y * F, 0, (x + 0.2) * F, (y + 0.2) * F, 8 * F), Fo))
    for s in (-1, 1):
        b = G.Brep.CreateFromCornerPoints(G.Point3d(-4.3 * F, s * 3.4 * F, 7.8 * F), G.Point3d(4.3 * F, s * 3.4 * F, 7.8 * F),
                                          G.Point3d(4.3 * F, 0, 10.5 * F), G.Point3d(-4.3 * F, 0, 10.5 * F), 0.01)
        parts.append((b, Fo))
    _define(doc, "BLK-MARKET-STALL", "Market stall: counter, posts, gable top. 8 x 6 ft, 10.5 ft tall.", parts)
