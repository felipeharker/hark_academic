# -*- coding: utf-8 -*-
"""
The Hark model standard, as code.

Every Rhino model of an academic project is set up by this file, so the
three models share one layer tree, one material palette, one set of blocks
(trees, lights, figures, furniture), one set of named views and one check.
Run inside Rhino 8 (CPython 3), with the target document as `doc`:

    exec(open(r"...\\tools\\rhino\\hark_model_standard.py").read())
    setup(doc, PROJECT)          # layers, materials, metadata, sun, blocks
    ...                          # the project's own geometry
    add_standard_views(doc, ...) # PLAN, AXO-*, PERSP-*
    print(audit(doc))            # what is not to the standard

MODELS.md, beside this folder's parent, describes the standard in words.
"""
import math
import datetime
import System
import System.Drawing as SD
import Rhino
import Rhino.Geometry as G
from Rhino.DocObjects import (Layer, ObjectAttributes, ObjectColorSource,
                              ObjectMaterialSource, ObjectPlotWeightSource,
                              ObjectPlotColorSource)

STANDARD = "hark-model 1.0"


def academic_root():
    """The hark_academic folder: HARK_ACADEMIC, set by the caller before the
    builders are run (or in the environment)."""
    import os
    r = globals().get("HARK_ACADEMIC") or os.environ.get("HARK_ACADEMIC")
    if not r:
        raise ValueError("set HARK_ACADEMIC to the hark_academic folder before running a builder")
    return r
UNITS = Rhino.UnitSystem.Inches
FT = 12.0  # inches per foot: every dimension below is written in feet * FT

# ---------------------------------------------------------------------------
# Materials: one palette for every model. (rgb, roughness, metallic, opacity)
# Physically based, so Rendered, Raytraced and any renderer read them alike.
# ---------------------------------------------------------------------------
MATERIALS = {
    "MAT-CONTEXT":          ((238, 237, 234), 0.90, 0.0, 1.0),
    "MAT-GROUND":           ((226, 224, 218), 0.95, 0.0, 1.0),
    "MAT-ASPHALT":          ((112, 112, 114), 0.90, 0.0, 1.0),
    "MAT-CONC-LT":          ((218, 216, 212), 0.80, 0.0, 1.0),
    "MAT-CONC-GREY":        ((178, 176, 172), 0.80, 0.0, 1.0),
    "MAT-CONC-DARK":        ((95, 95, 95),    0.80, 0.0, 1.0),
    "MAT-PAVING":           ((208, 203, 193), 0.85, 0.0, 1.0),
    "MAT-BRICK":            ((166, 98, 74),   0.85, 0.0, 1.0),
    "MAT-METAL-CLAD":       ((198, 200, 202), 0.45, 0.6, 1.0),
    "MAT-METAL-ANTHRACITE": ((58, 60, 64),    0.40, 0.7, 1.0),
    "MAT-METAL-DARK":       ((40, 40, 42),    0.40, 0.7, 1.0),
    "MAT-GLASS-CLEAR":      ((170, 200, 215), 0.05, 0.0, 0.35),
    "MAT-GLASS-TINT":       ((120, 150, 165), 0.05, 0.0, 0.55),
    "MAT-WOOD-OAK":         ((160, 112, 62),  0.70, 0.0, 1.0),
    "MAT-PV":               ((34, 44, 64),    0.25, 0.4, 1.0),
    "MAT-TERRAIN":          ((170, 160, 140), 0.95, 0.0, 1.0),
    "MAT-LAWN":             ((136, 166, 104), 0.95, 0.0, 1.0),
    "MAT-PLANTING":         ((106, 136, 86),  0.95, 0.0, 1.0),
    "MAT-FOLIAGE":          ((122, 154, 100), 0.90, 0.0, 1.0),
    "MAT-FOLIAGE-DARK":     ((84, 114, 80),   0.90, 0.0, 1.0),
    "MAT-BARK":             ((96, 84, 72),    0.90, 0.0, 1.0),
    "MAT-WATER":            ((118, 164, 190), 0.05, 0.0, 0.85),
    "MAT-FIGURE":           ((244, 244, 242), 0.80, 0.0, 1.0),
    "MAT-DGM-CUT":          ((20, 20, 20),    0.90, 0.0, 1.0),
    "MAT-DGM-GHOST":        ((235, 235, 235), 0.90, 0.0, 0.5),
    # the diagram palette: one hue per category, the same order in every model
    "MAT-DGM-1":            ((59, 110, 180),  0.90, 0.0, 0.65),   # blue
    "MAT-DGM-2":            ((236, 120, 72),  0.90, 0.0, 0.65),   # orange
    "MAT-DGM-3":            ((164, 32, 52),   0.90, 0.0, 0.65),   # crimson
    "MAT-DGM-4":            ((92, 150, 80),   0.90, 0.0, 0.65),   # green
    "MAT-DGM-5":            ((128, 96, 168),  0.90, 0.0, 0.65),   # purple
    "MAT-DGM-6":            ((222, 178, 52),  0.90, 0.0, 0.65),   # ochre
}
DIAGRAM_COLORS = {k: v[0] for k, v in MATERIALS.items() if k.startswith("MAT-DGM-")}

# ---------------------------------------------------------------------------
# Layers. Top-level layers are always present, in this order; a sublayer is
# made only when something is put on it (see layer()). Each entry:
#   path: (display rgb, material, print width mm, print rgb, purpose)
# Print widths and colours are for Make2D drawings; display colours follow
# the materials, so Shaded reads like Rendered.
# ---------------------------------------------------------------------------
TOP_LAYERS = [
    ("00_REFERENCE",   "Board images and traced linework. Hidden and locked; never rendered."),
    ("10_CONTEXT",     "The city around the site, as found: plain, light masses."),
    ("20_ARCHITECTURE", "What was designed: the buildings, by element."),
    ("30_LANDSCAPE",   "What was designed outside: ground, planting, water, lighting, furniture."),
    ("40_ENTOURAGE",   "Scale: people and vehicles. Off in diagram views."),
    ("50_DIAGRAM",     "Overlays for diagrams: programme, districts, phases, networks."),
    ("60_ANNOTATION",  "North arrow, labels, section planes."),
]
BLACK, GREY, LIGHT = (0, 0, 0), (110, 110, 110), (170, 170, 170)
LAYERS = {
    "00_REFERENCE::Underlay":        ((160, 160, 160), None, 0.0, LIGHT, "Board images placed to scale."),
    "00_REFERENCE::Trace":           ((230, 0, 140), None, 0.0, LIGHT, "Linework traced from the boards, kept for checking."),
    "10_CONTEXT::Ground":            ((226, 224, 218), "MAT-GROUND", 0.09, LIGHT, "Ground outside the site."),
    "10_CONTEXT::Terrain":           ((170, 160, 140), "MAT-TERRAIN", 0.09, LIGHT, "Terrain mesh."),
    "10_CONTEXT::Street":            ((140, 140, 142), "MAT-ASPHALT", 0.09, LIGHT, "Carriageways and the ground between blocks."),
    "10_CONTEXT::Block":             ((214, 212, 207), "MAT-CONTEXT", 0.13, GREY, "Blocks and their sidewalks, raised a curb's height."),
    "10_CONTEXT::Building":          ((200, 200, 198), "MAT-CONTEXT", 0.18, GREY, "Existing buildings as plain masses."),
    "10_CONTEXT::Highway":           ((150, 150, 152), "MAT-ASPHALT", 0.13, GREY, "Highways and their frontage roads."),
    "10_CONTEXT::Water":             ((118, 164, 190), "MAT-WATER", 0.13, GREY, "Bayous, channels and lakes outside the site."),
    "20_ARCHITECTURE::Massing":      ((236, 235, 232), "MAT-CONC-LT", 0.25, BLACK, "Buildings as volumes, where the scale is the district."),
    "20_ARCHITECTURE::Slab-Floor":   ((190, 190, 190), "MAT-CONC-GREY", 0.25, BLACK, "Floor slabs and platforms."),
    "20_ARCHITECTURE::Slab-Roof":    ((210, 210, 210), "MAT-CONC-LT", 0.25, BLACK, "Flat roofs and roof slabs."),
    "20_ARCHITECTURE::Roof":         ((196, 198, 200), "MAT-METAL-CLAD", 0.25, BLACK, "Pitched roofs."),
    "20_ARCHITECTURE::Wall":         ((225, 225, 225), "MAT-CONC-LT", 0.35, BLACK, "Walls, in the light finish."),
    "20_ARCHITECTURE::Wall-Brick":   ((166, 98, 74), "MAT-BRICK", 0.35, BLACK, "Walls, in brick."),
    "20_ARCHITECTURE::Wall-Metal":   ((198, 200, 202), "MAT-METAL-CLAD", 0.35, BLACK, "Walls, in corrugated metal."),
    "20_ARCHITECTURE::Structure":    ((90, 90, 92), "MAT-METAL-DARK", 0.25, BLACK, "Columns, beams, trusses."),
    "20_ARCHITECTURE::Glazing":      ((150, 170, 180), "MAT-GLASS-CLEAR", 0.13, GREY, "Glass."),
    "20_ARCHITECTURE::Glazing-Mullion": ((70, 72, 76), "MAT-METAL-ANTHRACITE", 0.09, GREY, "Mullions and frames."),
    "20_ARCHITECTURE::Window-Sash":  ((140, 140, 140), "MAT-METAL-ANTHRACITE", 0.09, GREY, "Operable sashes."),
    "20_ARCHITECTURE::Door":         ((160, 112, 62), "MAT-WOOD-OAK", 0.13, GREY, "Doors and overhead doors."),
    "20_ARCHITECTURE::Railing":      ((60, 60, 62), "MAT-METAL-DARK", 0.09, GREY, "Railing posts and rails."),
    "20_ARCHITECTURE::Railing-Glass": ((150, 170, 180), "MAT-GLASS-CLEAR", 0.09, GREY, "Glass balustrades."),
    "20_ARCHITECTURE::Vent-Grate":   ((105, 105, 105), "MAT-METAL-DARK", 0.09, GREY, "Ventilation grates."),
    "20_ARCHITECTURE::Circulation":  ((178, 176, 172), "MAT-CONC-GREY", 0.25, BLACK, "Walkways, stairs, bridges."),
    "20_ARCHITECTURE::Canopy":       ((210, 210, 210), "MAT-CONC-LT", 0.25, BLACK, "Canopies and shade structures."),
    "20_ARCHITECTURE::Solar-PV":     ((34, 44, 64), "MAT-PV", 0.09, GREY, "Photovoltaic panels."),
    "20_ARCHITECTURE::Skylight":     ((150, 170, 180), "MAT-GLASS-CLEAR", 0.09, GREY, "Skylights."),
    "20_ARCHITECTURE::Fit-Out":      ((160, 112, 62), "MAT-WOOD-OAK", 0.09, GREY, "Stalls, counters and fixtures inside."),
    "20_ARCHITECTURE::Core":         ((95, 95, 95), "MAT-CONC-DARK", 0.25, BLACK, "Vertical circulation cores."),
    "30_LANDSCAPE::Hardscape":       ((208, 203, 193), "MAT-PAVING", 0.13, GREY, "Paving: plazas, walks, sidewalks of the site."),
    "30_LANDSCAPE::Hardscape-Accent": ((166, 98, 74), "MAT-BRICK", 0.13, GREY, "Accent paving: brick, crosswalks."),
    "30_LANDSCAPE::Street":          ((112, 112, 114), "MAT-ASPHALT", 0.09, LIGHT, "Streets the project redesigned."),
    "30_LANDSCAPE::Lawn":            ((136, 166, 104), "MAT-LAWN", 0.09, GREY, "Lawn."),
    "30_LANDSCAPE::Planting":        ((106, 136, 86), "MAT-PLANTING", 0.09, GREY, "Beds, meadow, marsh grasses."),
    "30_LANDSCAPE::Water":           ((118, 164, 190), "MAT-WATER", 0.13, GREY, "Ponds, pools, streams, marsh water."),
    "30_LANDSCAPE::Tree":            ((122, 154, 100), "MAT-FOLIAGE", 0.09, GREY, "Tree instances (blocks)."),
    "30_LANDSCAPE::Tree::Canopy":    ((122, 154, 100), "MAT-FOLIAGE", 0.09, GREY, "Tree canopies, inside the tree blocks."),
    "30_LANDSCAPE::Tree::Canopy-Dark": ((84, 114, 80), "MAT-FOLIAGE-DARK", 0.09, GREY, "Columnar tree canopies, inside the tree blocks."),
    "30_LANDSCAPE::Tree::Trunk":     ((96, 84, 72), "MAT-BARK", 0.09, GREY, "Tree trunks, inside the tree blocks."),
    "30_LANDSCAPE::Lighting":        ((50, 50, 52), "MAT-METAL-DARK", 0.09, GREY, "Street and pedestrian lights, string lights."),
    "30_LANDSCAPE::Site-Furniture":  ((218, 216, 212), "MAT-CONC-LT", 0.09, GREY, "Benches, tables, umbrellas, shelters, signs."),
    "40_ENTOURAGE::People":          ((244, 244, 242), "MAT-FIGURE", 0.09, LIGHT, "Figures."),
    "40_ENTOURAGE::Vehicle":         ((218, 216, 212), "MAT-CONC-LT", 0.09, LIGHT, "Cars, buses."),
    "60_ANNOTATION::North":          ((20, 20, 20), None, 0.25, BLACK, "North arrow."),
    "60_ANNOTATION::Label":          ((20, 20, 20), None, 0.13, BLACK, "Text dots naming parts of the project."),
    "60_ANNOTATION::Section":        ((230, 0, 140), None, 0.13, BLACK, "Clipping planes at the boards' sections."),
}


def C(rgb):
    return SD.Color.FromArgb(255, int(rgb[0]), int(rgb[1]), int(rgb[2]))


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------
_mat_cache = {}


def material(doc, key):
    """The palette's render material `key`, made once per document."""
    if key in _mat_cache and _mat_cache[key][0] == doc.RuntimeSerialNumber:
        return _mat_cache[key][1]
    for rm in doc.RenderMaterials:
        if rm.Name == key:
            _mat_cache[key] = (doc.RuntimeSerialNumber, rm)
            return rm
    rgb, rough, metal, opacity = MATERIALS[key]
    m = Rhino.DocObjects.Material()
    m.Name = key
    m.DiffuseColor = C(rgb)
    m.ToPhysicallyBased()
    pb = m.PhysicallyBased
    pb.BaseColor = Rhino.Display.Color4f(C(rgb))
    pb.Roughness = rough
    pb.Metallic = metal
    pb.Opacity = opacity
    rm = Rhino.Render.RenderMaterial.FromMaterial(m, doc)
    rm.Name = key
    doc.RenderMaterials.Add(rm)
    rm = [r for r in doc.RenderMaterials if r.Name == key][-1]
    _mat_cache[key] = (doc.RuntimeSerialNumber, rm)
    return rm


def layer(doc, path, display=None, mat=None, width=None, print_rgb=None, purpose=None):
    """Index of layer `path` ("10_CONTEXT::Building"), made with its parents
    and the standard's settings if missing. Unknown sublayers inherit their
    parent's settings unless given their own."""
    idx = doc.Layers.FindByFullPath(path, -1)
    if idx >= 0:
        return idx
    parts = path.split("::")
    parent_id = System.Guid.Empty
    if len(parts) > 1:
        pidx = layer(doc, "::".join(parts[:-1]))
        parent_id = doc.Layers[pidx].Id
    spec = LAYERS.get(path)
    if spec is None and len(parts) > 1:
        ps = LAYERS.get("::".join(parts[:-1]))
        spec = ps if ps else ((128, 128, 128), None, 0.13, GREY, "")
    if spec is None:
        spec = ((0, 0, 0), None, 0.0, BLACK, dict(TOP_LAYERS).get(path, ""))
    disp, m, w, prgb, purp = spec
    L = Layer()
    L.Name = parts[-1]
    L.ParentLayerId = parent_id
    L.Color = C(display or disp)
    L.PlotColor = C(print_rgb or prgb)
    L.PlotWeight = width if width is not None else w
    idx = doc.Layers.Add(L)
    L = doc.Layers[idx]
    mk = mat or m
    if mk:
        L.RenderMaterial = material(doc, mk)
    L.SetUserString("HARK_PURPOSE", purpose or purp or "")
    return idx


def setup(doc, project):
    """Units, tolerances, the top-level layers, metadata, location and sun.
    `project` is a dict: name, slug, abbr, location, lat, lon, tz, sources,
    summary, version."""
    doc.ModelUnitSystem = UNITS
    doc.ModelAbsoluteTolerance = 0.01
    doc.ModelAngleToleranceDegrees = 1.0
    doc.ModelRelativeTolerance = 0.0
    for name, purpose in TOP_LAYERS:
        idx = layer(doc, name, purpose=purpose)
    # reference layers: hidden and locked
    ref = doc.Layers[doc.Layers.FindByFullPath("00_REFERENCE", -1)]
    ref.IsVisible = False
    ref.IsLocked = True
    # the layer new objects land on, so nothing is drawn on Default
    doc.Layers.SetCurrentLayerIndex(doc.Layers.FindByFullPath("20_ARCHITECTURE", -1), True)
    for L in list(doc.Layers):
        if L.ParentLayerId == System.Guid.Empty and L.Name not in dict(TOP_LAYERS) and not L.IsDeleted:
            doc.Layers.Delete(L.Index, True)
    # metadata: Document User Text, read by scripts and by the Notes below
    meta = {
        "HARK_STANDARD": STANDARD,
        "HARK_PROJECT": project["name"],
        "HARK_SLUG": project["slug"],
        "HARK_ABBR": project["abbr"],
        "HARK_LOCATION": project["location"],
        "HARK_LATLON": "%.4f, %.4f" % (project["lat"], project["lon"]),
        "HARK_SOURCES": project["sources"],
        "HARK_MODEL_VERSION": project["version"],
        "HARK_UPDATED": datetime.date.today().isoformat(),
        "HARK_UNITS": "inches; 1 unit = 1 in; north = +Y; z = 0 at grade",
    }
    for k, v in meta.items():
        doc.Strings.SetString(k, v)
    # where the model is on the earth: maps, sun studies
    ea = Rhino.DocObjects.EarthAnchorPoint()
    ea.EarthBasepointLatitude = project["lat"]
    ea.EarthBasepointLongitude = project["lon"]
    ea.EarthBasepointElevation = 0.0
    ea.ModelBasePoint = G.Point3d.Origin
    ea.ModelNorth = G.Vector3d.YAxis
    ea.ModelEast = G.Vector3d.XAxis
    ea.Name = project["location"]
    doc.EarthAnchorPoint = ea
    try:
        # the sun on 21 April at 3 pm local: long light, legible shadows
        rs = doc.RenderSettings
        sun = rs.Sun
        sun.Enabled = True
        sun.ManualControl = False
        sun.Latitude = project["lat"]
        sun.Longitude = project["lon"]
        sun.TimeZone = project.get("tz", 0)
        sun.DaylightSaving = False
        sun.SetDateTime(System.DateTime(2026, 4, 21, 15, 0, 0), System.DateTimeKind.Local)
        rs.BackgroundStyle = Rhino.Display.BackgroundStyle.SolidColor
        rs.BackgroundColorTop = C((255, 255, 255))
        doc.RenderSettings = rs
        gp = doc.GroundPlane
        gp.Enabled = True
        gp.ShadowOnly = True
        gp.AutoAltitude = True
    except Exception as e:
        print("render settings not set:", e)
    define_blocks(doc)


def attrs(doc, path, name=None, **user):
    """Object attributes on layer `path`, everything by layer."""
    a = ObjectAttributes()
    a.LayerIndex = layer(doc, path)
    a.ColorSource = ObjectColorSource.ColorFromLayer
    a.MaterialSource = ObjectMaterialSource.MaterialFromLayer
    a.PlotWeightSource = ObjectPlotWeightSource.PlotWeightFromLayer
    a.PlotColorSource = ObjectPlotColorSource.PlotColorFromLayer
    a.WireDensity = -1          # no isocurves: edges only, in every display mode
    if name:
        a.Name = name
    for k, v in user.items():
        a.SetUserString(k.upper(), str(v))
    return a


def add(doc, geom, path, name=None, **user):
    """Add geometry on `path`; returns the id. A Box is stored as an
    Extrusion: the lightest closed solid a file can hold."""
    a = attrs(doc, path, name, **user)
    if isinstance(geom, G.Box):
        ex = geom.ToExtrusion()
        geom = ex if ex is not None else geom.ToBrep()
    if isinstance(geom, G.Brep):
        return doc.Objects.AddBrep(geom, a)
    if isinstance(geom, G.Extrusion):
        return doc.Objects.AddExtrusion(geom, a)
    if isinstance(geom, G.Mesh):
        return doc.Objects.AddMesh(geom, a)
    if isinstance(geom, G.Curve):
        return doc.Objects.AddCurve(geom, a)
    if isinstance(geom, G.Point3d):
        return doc.Objects.AddPoint(geom, a)
    if isinstance(geom, G.TextDot):
        return doc.Objects.AddTextDot(geom, a)
    if isinstance(geom, G.Surface):
        return doc.Objects.AddSurface(geom, a)
    return doc.Objects.Add(geom, a)


# ---------------------------------------------------------------------------
# Geometry helpers. Points are (x, y) in inches unless noted.
# ---------------------------------------------------------------------------
def pline(pts, z=0.0, close=True):
    p = [G.Point3d(x, y, z) for x, y in pts]
    if close and p[0].DistanceTo(p[-1]) > 0.01:
        p.append(p[0])
    pl = G.Polyline(p)
    pl.ReduceSegments(0.05)
    pl.DeleteShortSegments(0.5)
    return pl.ToPolylineCurve()


def prism(pts, z0, z1):
    """A closed solid from a plan outline, from z0 to z1: an Extrusion,
    which stays light in the file and draws cleanly."""
    crv = pline(pts, 0.0)
    if crv.ClosedCurveOrientation(G.Vector3d.ZAxis) == G.CurveOrientation.Clockwise:
        crv.Reverse()
    ex = G.Extrusion.Create(crv, z1 - z0, True)
    if ex is None:
        return None
    ex.Translate(0, 0, z0) if z0 else None
    return ex


def box(x0, y0, z0, x1, y1, z1):
    return G.Box(G.BoundingBox(G.Point3d(min(x0, x1), min(y0, y1), min(z0, z1)),
                               G.Point3d(max(x0, x1), max(y0, y1), max(z0, z1)))).ToExtrusion()


def obox(origin, xdir, lx, ly, lz):
    """An oriented box: `origin` is a corner (x, y, z), `xdir` the direction
    of its length lx along the ground; width ly to the left of xdir."""
    xd = G.Vector3d(xdir[0], xdir[1], 0)
    xd.Unitize()
    yd = G.Vector3d.CrossProduct(G.Vector3d.ZAxis, xd)
    pl = G.Plane(G.Point3d(*origin), xd, yd)
    return G.Box(pl, G.Interval(0, lx), G.Interval(0, ly), G.Interval(0, lz))


def planar(pts, z=0.0):
    """A flat surface (Brep) from an outline, at height z."""
    b = G.Brep.CreatePlanarBreps(pline(pts, z), 0.01)
    return b[0] if b else None


def slab(pts, z0, z1):
    return prism(pts, z0, z1)


def icosphere(radius, level=1):
    """A faceted sphere: the trees' canopy, flat-shaded."""
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
         (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
         (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
         (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [G.Vector3d(*p) for p in v]
    for p in v:
        p.Unitize()
    for _ in range(level):
        nf = []
        cache = {}

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = v[a] + v[b]
                m.Unitize()
                v.append(m)
                cache[k] = len(v) - 1
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    m = G.Mesh()
    for p in v:
        m.Vertices.Add(p.X * radius, p.Y * radius, p.Z * radius)
    for a, b, c in f:
        m.Faces.AddFace(a, b, c)
    m.Normals.ComputeNormals()
    m.Compact()
    return m


def cyl_mesh(r, z0, z1, sides=10, x=0.0, y=0.0):
    """A vertical cylinder, as a closed Brep (the name is historical)."""
    c = G.Cylinder(G.Circle(G.Plane(G.Point3d(x, y, z0), G.Vector3d.ZAxis), r), z1 - z0)
    return c.ToBrep(True, True)


def box_mesh(x0, y0, z0, x1, y1, z1):
    """An axis-aligned box, as a closed Brep (the name is historical)."""
    return G.Box(G.BoundingBox(G.Point3d(x0, y0, z0), G.Point3d(x1, y1, z1))).ToBrep()


def frustum(r0, z0, r1, z1):
    """A closed truncated cone about Z, radius r0 at z0 to r1 at z1."""
    prof = G.LineCurve(G.Point3d(r0, 0, z0), G.Point3d(r1, 0, z1))
    rev = G.RevSurface.Create(prof, G.Line(G.Point3d(0, 0, 0), G.Point3d(0, 0, 1)))
    return rev.ToBrep().CapPlanarHoles(0.01)


def ellipsoid(cx, cy, cz, rx, ry, rz):
    """A smooth ellipsoid Brep: tree canopies, heads."""
    s = G.Sphere(G.Point3d(0, 0, 0), 1.0).ToNurbsSurface()
    s.Transform(G.Transform.Scale(G.Plane.WorldXY, rx, ry, rz))
    s.Transform(G.Transform.Translation(cx, cy, cz))
    return s.ToBrep()


# ---------------------------------------------------------------------------
# Blocks: the shared library, identical in every model.
# Insertion point at the base, on the ground; +X is "forward".
# ---------------------------------------------------------------------------
TREE_CANOPY_DIAMETER = 24 * FT   # BLK-TREE-CANOPY at scale 1
TREE_COLUMNAR_DIAMETER = 8 * FT  # BLK-TREE-COLUMNAR at scale 1


def _define(doc, name, desc, parts):
    """parts: list of (geometry, layer path)."""
    if doc.InstanceDefinitions.Find(name) is not None:
        return
    geoms, atts = [], []
    for g, path in parts:
        geoms.append(g)
        atts.append(attrs(doc, path))
    doc.InstanceDefinitions.Add(name, desc, G.Point3d.Origin, geoms, atts)


def define_blocks(doc):
    T = "30_LANDSCAPE::Tree::"
    # deciduous street and park tree: 24 ft canopy, about 30 ft tall
    _define(doc, "BLK-TREE-CANOPY", "Deciduous tree, 24 ft canopy at scale 1. Scale to the plan's canopy.",
            [(cyl_mesh(0.6 * FT, 0, 12 * FT), T + "Trunk"),
             (ellipsoid(0, 0, 19.5 * FT, 12 * FT, 12 * FT, 9.5 * FT), T + "Canopy")])
    # columnar tree (cypress): 8 ft wide, 30 ft tall
    _define(doc, "BLK-TREE-COLUMNAR", "Columnar tree (cypress), 8 ft wide, 30 ft tall at scale 1.",
            [(cyl_mesh(0.35 * FT, 0, 4 * FT), T + "Trunk"),
             (ellipsoid(0, 0, 16.5 * FT, 4 * FT, 4 * FT, 13.5 * FT), T + "Canopy-Dark")])
    # palm: for Rio
    _define(doc, "BLK-TREE-PALM", "Palm, 14 ft crown, 37 ft tall at scale 1.",
            [(cyl_mesh(0.45 * FT, 0, 33 * FT), T + "Trunk"),
             (ellipsoid(0, 0, 34 * FT, 7 * FT, 7 * FT, 3.2 * FT), T + "Canopy")])
    Lg = "30_LANDSCAPE::Lighting"
    # street light: 25 ft pole, two arms
    sl = [cyl_mesh(0.33 * FT, 0, 25 * FT, 8)]
    sl.append(box_mesh(-6 * FT, -0.15 * FT, 24.5 * FT, 6 * FT, 0.15 * FT, 24.8 * FT))
    sl.append(box_mesh(-6.8 * FT, -0.6 * FT, 24.1 * FT, -4.8 * FT, 0.6 * FT, 24.6 * FT))
    sl.append(box_mesh(4.8 * FT, -0.6 * FT, 24.1 * FT, 6.8 * FT, 0.6 * FT, 24.6 * FT))
    _define(doc, "BLK-LAMP-STREET", "Street light, 25 ft, two arms along +/-X.", [(g, Lg) for g in sl])
    # pedestrian light: 12 ft pole and lantern
    pl_ = [cyl_mesh(0.22 * FT, 0, 11.2 * FT), cyl_mesh(0.45 * FT, 11.2 * FT, 12.4 * FT),
           box_mesh(-0.6 * FT, -0.6 * FT, 12.4 * FT, 0.6 * FT, 0.6 * FT, 12.6 * FT)]
    _define(doc, "BLK-LAMP-PED", "Pedestrian light, 12 ft, lantern top.", [(g, Lg) for g in pl_])
    # bollard light
    _define(doc, "BLK-BOLLARD", "Bollard, 3 ft.", [(cyl_mesh(0.3 * FT, 0, 3 * FT, 8), Lg)])
    F = "30_LANDSCAPE::Site-Furniture"
    bench = [box_mesh(-3 * FT, -0.8 * FT, 1.3 * FT, 3 * FT, 0.8 * FT, 1.55 * FT),
             box_mesh(-2.6 * FT, -0.7 * FT, 0, -2.2 * FT, 0.7 * FT, 1.3 * FT),
             box_mesh(2.2 * FT, -0.7 * FT, 0, 2.6 * FT, 0.7 * FT, 1.3 * FT)]
    _define(doc, "BLK-BENCH", "Bench, 6 ft along X.", [(g, F) for g in bench])
    ts = [cyl_mesh(1.4 * FT, 2.4 * FT, 2.55 * FT, 16), cyl_mesh(0.15 * FT, 0, 2.4 * FT, 6)]
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        ts.append(cyl_mesh(0.6 * FT, 0, 1.5 * FT, 10, math.cos(ang) * 2.4 * FT, math.sin(ang) * 2.4 * FT))
    _define(doc, "BLK-TABLE-SET", "Bistro table with four stools, 7 ft across.", [(g, F) for g in ts])
    um = [cyl_mesh(0.12 * FT, 0, 8.5 * FT)]
    cone = G.Cone(G.Plane(G.Point3d(0, 0, 9.6 * FT), -G.Vector3d.ZAxis), 1.6 * FT, 4.5 * FT)
    um.append(cone.ToBrep(True))
    _define(doc, "BLK-UMBRELLA", "Market umbrella, 9 ft diameter.", [(g, F) for g in um])
    shelter = [box_mesh(-6 * FT, -2.5 * FT, 8.5 * FT, 6 * FT, 2.5 * FT, 9 * FT),
               box_mesh(-6 * FT, 1.9 * FT, 0, 6 * FT, 2.1 * FT, 8.5 * FT),
               box_mesh(-6 * FT, -2.5 * FT, 0, -5.6 * FT, 2.1 * FT, 8.5 * FT),
               box_mesh(5.6 * FT, -2.5 * FT, 0, 6 * FT, 2.1 * FT, 8.5 * FT),
               box_mesh(-4 * FT, 0.8 * FT, 1.4 * FT, 4 * FT, 1.9 * FT, 1.7 * FT)]
    _define(doc, "BLK-BUS-SHELTER", "Bus shelter, 12 ft along X, open to -Y.", [(g, F) for g in shelter])
    sign = [box_mesh(-1.5 * FT, -0.3 * FT, 0, 1.5 * FT, 0.3 * FT, 8 * FT),
            box_mesh(-1.7 * FT, -0.35 * FT, 8 * FT, 1.7 * FT, 0.35 * FT, 9 * FT)]
    _define(doc, "BLK-SIGN-TOTEM", "Wayfinding totem, 9 ft.", [(g, F) for g in sign])
    P = "40_ENTOURAGE::People"
    # figure: legs, a tapered body, a head; 5 ft 8 in
    body = [cyl_mesh(0.42 * FT, 0, 2.7 * FT),
            frustum(0.5 * FT, 2.6 * FT, 0.74 * FT, 4.75 * FT),
            ellipsoid(0, 0, 5.3 * FT, 0.4 * FT, 0.4 * FT, 0.46 * FT)]
    _define(doc, "BLK-PERSON", "Figure, 5 ft 8 in.", [(b, P) for b in body])
    V = "40_ENTOURAGE::Vehicle"
    car = [box_mesh(-7.5 * FT, -3 * FT, 1 * FT, 7.5 * FT, 3 * FT, 3.4 * FT),
           box_mesh(-3.8 * FT, -2.7 * FT, 3.4 * FT, 3.2 * FT, 2.7 * FT, 5 * FT)]
    for sx in (-4.6, 4.6):
        for sy in (-2.7, 2.7):
            w = G.Cylinder(G.Circle(G.Plane(G.Point3d(sx * FT, sy * FT - 0.35 * FT, 1.1 * FT), G.Vector3d.YAxis), 1.1 * FT), 0.7 * FT).ToBrep(True, True)
            car.append(w)
    _define(doc, "BLK-CAR", "Car, 15 ft along X.", [(g, V) for g in car])
    bus = [box_mesh(-20 * FT, -4.2 * FT, 1.2 * FT, 20 * FT, 4.2 * FT, 10.5 * FT)]
    _define(doc, "BLK-BUS", "Bus, 40 ft along X.", [(g, V) for g in bus])


def insert(doc, block_name, x, y, path, z=0.0, rot=0.0, scale=1.0, name=None, **user):
    """Place block `block_name` at (x, y, z), rotated `rot` degrees about Z, scaled."""
    idef = doc.InstanceDefinitions.Find(block_name)
    xf = G.Transform.Translation(x, y, z)
    if rot:
        xf = xf * G.Transform.Rotation(math.radians(rot), G.Vector3d.ZAxis, G.Point3d.Origin)
    if scale != 1.0:
        xf = xf * G.Transform.Scale(G.Point3d.Origin, scale)
    return doc.Objects.AddInstanceObject(idef.Index, xf, attrs(doc, path, name, **user))


# ---------------------------------------------------------------------------
# Views: the same names in every model.
# ---------------------------------------------------------------------------
def _view(doc, name, loc, tgt, parallel, lens=50.0, frame=None):
    view = perspective_view(doc)
    vp = view.ActiveViewport
    if parallel:
        vp.ChangeToParallelProjection(True)
    else:
        vp.ChangeToPerspectiveProjection(True, lens)
    vp.SetCameraLocations(G.Point3d(*tgt), G.Point3d(*loc))
    vp.CameraUp = G.Vector3d.ZAxis if (abs(loc[0] - tgt[0]) + abs(loc[1] - tgt[1])) > 1e-6 else G.Vector3d.YAxis
    if frame is not None:
        vp.ZoomBoundingBox(frame)
    i = doc.NamedViews.FindByName(name)
    if i >= 0:
        doc.NamedViews.Delete(i)
    doc.NamedViews.Add(name, vp.Id)


def add_standard_views(doc, frame, eye=None, aerial=None):
    """PLAN, AXO-SE/SW/NE/NW (true isometric), PERSP-AERIAL and, if given,
    PERSP-EYE = (camera (x, y, z), target (x, y, z)). `frame` is the
    BoundingBox the views fit."""
    c = frame.Center
    d = frame.Diagonal.Length
    _view(doc, "PLAN", (c.X, c.Y, c.Z + d), (c.X, c.Y, c.Z), True, frame=frame)
    for nm, sx, sy in (("AXO-SE", 1, -1), ("AXO-SW", -1, -1), ("AXO-NE", 1, 1), ("AXO-NW", -1, 1)):
        _view(doc, nm, (c.X + sx * d, c.Y + sy * d, c.Z + d * 2 ** 0.5 * math.tan(math.radians(35.264))), (c.X, c.Y, c.Z), True, frame=frame)
    if aerial is None:
        aerial = ((c.X + 0.55 * d, c.Y - 0.75 * d, c.Z + 0.45 * d), (c.X, c.Y, c.Z))
    _view(doc, "PERSP-AERIAL", aerial[0], aerial[1], False, 35.0)
    if eye:
        _view(doc, "PERSP-EYE", eye[0], eye[1], False, 28.0)


def add_view(doc, name, loc, tgt, parallel=True, lens=50.0, frame=None):
    _view(doc, name, loc, tgt, parallel, lens, frame)


def perspective_view(doc):
    """The view called Perspective, or the first view that is not a plan or
    elevation (restoring a named view renames its viewport)."""
    v = doc.Views.Find("Perspective", False)
    if v is None:
        v = [x for x in doc.Views if x.MainViewport.Name not in ("Top", "Front", "Right", "Bottom", "Back", "Left")][0]
        v.MainViewport.Name = "Perspective"
    return v


def restore_view(doc, name):
    view = perspective_view(doc)
    i = doc.NamedViews.FindByName(name)
    if i >= 0:
        doc.NamedViews.Restore(i, view.ActiveViewport)
        view.ActiveViewport.Name = "Perspective"
        view.Redraw()
    return view


# ---------------------------------------------------------------------------
# Starting over, underlays, layer states, section planes, labels.
# ---------------------------------------------------------------------------
def fresh(doc):
    """Empty the document: objects, blocks, views, layer states, materials,
    layers, user text. setup() then lays the standard down on it."""
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects = True
    s.LockedObjects = True
    s.ReferenceObjects = True
    s.IncludeLights = True
    for o in list(doc.Objects.GetObjectList(s)):
        doc.Objects.Unlock(o.Id, True)
        doc.Objects.Show(o.Id, True)
        doc.Objects.Delete(o.Id, True)
    for d in list(doc.InstanceDefinitions):
        if not d.IsDeleted:
            doc.InstanceDefinitions.Delete(d.Index, True, True)
    while doc.NamedViews.Count:
        doc.NamedViews.Delete(0)
    for n in list(doc.NamedLayerStates.Names or []):
        doc.NamedLayerStates.Delete(n)
    for g in list(doc.Groups):
        doc.Groups.Delete(g.Index)
    tmp = Layer()
    tmp.Name = "_fresh"
    ti = doc.Layers.Add(tmp)
    doc.Layers.SetCurrentLayerIndex(ti, True)
    for L in list(doc.Layers):
        if not L.IsDeleted and L.Index != ti and L.ParentLayerId == System.Guid.Empty:
            doc.Layers.Purge(L.Index, True)
    for rm in list(doc.RenderMaterials):
        doc.RenderMaterials.Remove(rm)
    for bmp in list(doc.Bitmaps):                 # embedded pictures of a previous model
        try:
            doc.Bitmaps.DeleteBitmap(bmp.FileName)
        except Exception:
            pass
    for i in range(doc.Strings.Count - 1, -1, -1):
        doc.Strings.Delete(doc.Strings.GetKey(i))
    _mat_cache.clear()


def underlay(doc, png, xmin, ymin, xmax, ymax, z=-24.0, name="Underlay"):
    """A board image as a picture frame, embedded, on 00_REFERENCE::Underlay."""
    pl = G.Plane(G.Point3d(xmin, ymin, z), G.Vector3d.XAxis, G.Vector3d.YAxis)
    oid = doc.Objects.AddPictureFrame(pl, png, False, xmax - xmin, ymax - ymin, False, True)
    o = doc.Objects.FindId(oid)
    a = o.Attributes.Duplicate()
    a.LayerIndex = layer(doc, "00_REFERENCE::Underlay")
    a.Name = name
    a.MaterialSource = ObjectMaterialSource.MaterialFromObject   # the picture is its own material
    doc.Objects.ModifyAttributes(o, a, True)
    try:
        doc.Bitmaps.AddBitmap(png, True)                          # embedded in the .3dm on save
    except Exception as e:
        print("bitmap not embedded:", e)
    return oid


DEFAULT_OFF = ("00_REFERENCE", "50_DIAGRAM", "60_ANNOTATION::Label", "60_ANNOTATION::Section")
# what lies over an underlay, switched off in the UNDERLAY layer state
GROUND_LAYERS = ["10_CONTEXT::Ground", "10_CONTEXT::Street", "10_CONTEXT::Block", "10_CONTEXT::Terrain",
                 "30_LANDSCAPE::Hardscape", "30_LANDSCAPE::Hardscape-Accent", "30_LANDSCAPE::Lawn",
                 "30_LANDSCAPE::Planting", "30_LANDSCAPE::Street", "30_LANDSCAPE::Water", "10_CONTEXT::Water"]


def default_visibility(doc):
    """The MODEL state: everything on but the reference, the diagrams, the
    labels and the section planes."""
    for L in doc.Layers:
        if L.IsDeleted:
            continue
        L.IsVisible = not any(L.FullPath == p or L.FullPath.startswith(p + "::") for p in DEFAULT_OFF)


def layer_state(doc, name, on=(), off=()):
    """Save a named layer state: the standard's default visibility (see
    DEFAULT_OFF), then `on` and `off` applied."""
    before = {L.Index: L.IsVisible for L in doc.Layers if not L.IsDeleted}
    default_visibility(doc)
    for path in on:
        parts = path.split("::")
        for k in range(1, len(parts) + 1):
            i = doc.Layers.FindByFullPath("::".join(parts[:k]), -1)
            if i >= 0:
                doc.Layers[i].IsVisible = True
        i = doc.Layers.FindByFullPath(path, -1)
        if i >= 0:
            for L in doc.Layers:
                if not L.IsDeleted and L.FullPath.startswith(path + "::"):
                    L.IsVisible = True
    for path in off:
        i = doc.Layers.FindByFullPath(path, -1)
        if i >= 0:
            doc.Layers[i].IsVisible = False
    vp = (doc.Views.Find("Perspective", False) or doc.Views.ActiveView).ActiveViewport
    doc.NamedLayerStates.Save(name, vp.Id)
    for i, v in before.items():
        doc.Layers[i].IsVisible = v


def section_plane(doc, name, origin, normal, width, height):
    """A clipping plane at one of the boards' sections, on
    60_ANNOTATION::Section, clipping no view until it is switched on."""
    pl = G.Plane(G.Point3d(*origin), G.Vector3d(*normal))
    vp = (doc.Views.Find("Top", False) or doc.Views.ActiveView).ActiveViewport
    ids = System.Collections.Generic.List[System.Guid]()
    ids.Add(vp.Id)
    oid = doc.Objects.AddClippingPlane(pl, width, height, ids, attrs(doc, "60_ANNOTATION::Section", name))
    o = doc.Objects.FindId(oid)
    if o is not None:
        o.RemoveClipViewport(vp, True)
        a = o.Attributes.Duplicate()   # a renderer may rename new clipping planes
        a.Name = name
        doc.Objects.ModifyAttributes(o, a, True)
    return oid


def label(doc, text, x, y, z):
    """A text dot naming a part of the project."""
    return add(doc, G.TextDot(text, G.Point3d(x, y, z)), "60_ANNOTATION::Label", text)


# ---------------------------------------------------------------------------
# Notes, north arrow, check.
# ---------------------------------------------------------------------------
def north_arrow(doc, x, y, size=40 * FT):
    s = size
    pts = [(x, y + s * 0.5), (x + s * 0.18, y - s * 0.5), (x, y - s * 0.3), (x - s * 0.18, y - s * 0.5)]
    add(doc, pline(pts, 0.5), "60_ANNOTATION::North", "North")
    add(doc, G.TextDot("N", G.Point3d(x, y + s * 0.75, 0.5)), "60_ANNOTATION::North", "North")


def set_notes(doc, project, body):
    head = [
        "%s — model" % project["name"],
        "Standard: %s (hark_academic/MODELS.md)" % STANDARD,
        "Units: inches. North is +Y. z = 0 is grade at the site.",
        "Location: %s (%.4f, %.4f), set as the Earth anchor point." % (project["location"], project["lat"], project["lon"]),
        "Sources: %s" % project["sources"],
        "",
    ]
    doc.Notes = "\r\n".join(head) + "\r\n".join(body)


def all_objects(doc):
    """Every object, including those hidden, locked or on layers that are off."""
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects = True
    s.LockedObjects = True
    s.NormalObjects = True
    s.ReferenceObjects = True
    s.ActiveObjects = True
    s.VisibleFilter = False
    return list(doc.Objects.GetObjectList(s))


def audit(doc):
    """What is not to the standard. An empty report is a clean model."""
    out = []
    tops = dict(TOP_LAYERS)
    counts = {}
    for o in all_objects(doc):
        counts[o.Attributes.LayerIndex] = counts.get(o.Attributes.LayerIndex, 0) + 1
        a = o.Attributes
        L = doc.Layers[a.LayerIndex]
        if L.ParentLayerId == System.Guid.Empty:
            out.append("object on a top-level layer: %s %s" % (L.Name, o.Id))
        if not o.IsValid:
            out.append("invalid object %s on %s" % (o.Id, L.FullPath))
        by_layer = a.ColorSource == ObjectColorSource.ColorFromLayer and a.MaterialSource == ObjectMaterialSource.MaterialFromLayer
        if not by_layer and not L.FullPath.startswith("00_REFERENCE"):
            out.append("not by layer: %s on %s" % (o.Id, L.FullPath))
    # layers used inside block definitions count as used
    for idef in doc.InstanceDefinitions:
        if idef.IsDeleted:
            continue
        for o in idef.GetObjects():
            counts[o.Attributes.LayerIndex] = counts.get(o.Attributes.LayerIndex, 0) + 1
    for L in doc.Layers:
        if L.IsDeleted:
            continue
        top = L.FullPath.split("::")[0]
        if top not in tops:
            out.append("layer outside the standard: %s" % L.FullPath)
        if L.ParentLayerId != System.Guid.Empty:
            n = counts.get(L.Index, 0)
            kids = [k for k in doc.Layers if not k.IsDeleted and k.ParentLayerId == L.Id]
            if n == 0 and not kids:
                out.append("empty sublayer: %s" % L.FullPath)
    used = set()
    for L in doc.Layers:
        rm = L.RenderMaterial
        if rm is not None:
            used.add(rm.Name)
    for rm in doc.RenderMaterials:
        if rm.Name.startswith("MAT-") and rm.Name not in used:
            out.append("unused material: %s" % rm.Name)
        elif not rm.Name.startswith("MAT-") and rm.Name not in MATERIALS:
            pass   # an object's own material: a picture frame's image
    for idef in doc.InstanceDefinitions:
        if not idef.IsDeleted and not idef.GetReferences(0):
            out.append("unused block: %s" % idef.Name)
    return out


def save_model(doc, path, hero="AXO-SE", mode="Shaded"):
    """Write the model: the MODEL layer state, the hero view in `mode` for
    the file's thumbnail, bitmaps embedded. Reads the file back and returns
    a summary of what it holds."""
    import os
    default_visibility(doc)
    v = restore_view(doc, hero)
    doc.Views.ActiveView = v
    v.ActiveViewport.DisplayMode = Rhino.Display.DisplayModeDescription.FindByName(mode)
    v.Redraw()
    o = Rhino.FileIO.FileWriteOptions()
    o.SuppressDialogBoxes = True
    o.IncludeBitmapTable = True
    o.IncludePreviewImage = True
    o.IncludeRenderMeshes = False
    o.IncludeHistory = False
    if not doc.WriteFile(path, o):
        raise IOError("not written: " + path)
    f = Rhino.FileIO.File3dm.Read(path)
    ea = getattr(f, "EarthAnchorPoint", None) or getattr(f.Settings, "EarthAnchorPoint", None)
    return dict(
        path=path,
        mb=round(os.path.getsize(path) / 1e6, 2),
        objects=len(f.Objects),
        layers=len(f.AllLayers),
        materials=len(f.AllMaterials),
        blocks=len(f.AllInstanceDefinitions),
        views=[n.Name for n in f.AllNamedViews],
        units=str(f.Settings.ModelUnitSystem),
        latlon=(ea.EarthBasepointLatitude, ea.EarthBasepointLongitude) if ea else doc.Strings.GetValue("HARK_LATLON"),
        strings=f.Strings.Count,
        notes=len(f.Notes.Notes) if f.Notes else 0,
        embedded=[e.Filename for e in f.EmbeddedFiles] if hasattr(f, "EmbeddedFiles") else None,
    )


def purge(doc):
    """Remove unused blocks, materials and empty sublayers."""
    for idef in list(doc.InstanceDefinitions):
        if not idef.IsDeleted and not idef.GetReferences(0):
            doc.InstanceDefinitions.Delete(idef.Index, True, True)
    changed = True
    while changed:
        changed = False
        counts = {}
        for o in all_objects(doc):
            counts[o.Attributes.LayerIndex] = 1
        for idef in doc.InstanceDefinitions:
            if idef.IsDeleted:
                continue
            for o in idef.GetObjects():
                counts[o.Attributes.LayerIndex] = 1
        for L in list(doc.Layers):
            if L.IsDeleted or L.ParentLayerId == System.Guid.Empty:
                continue
            kids = [k for k in doc.Layers if not k.IsDeleted and k.ParentLayerId == L.Id]
            if not counts.get(L.Index) and not kids:
                if doc.Layers.Delete(L.Index, True):
                    changed = True
    used = set(L.RenderMaterial.Name for L in doc.Layers if not L.IsDeleted and L.RenderMaterial is not None)
    for rm in list(doc.RenderMaterials):
        if rm.Name.startswith("MAT-") and rm.Name not in used:   # palette only: a picture keeps its own
            doc.RenderMaterials.Remove(rm)
