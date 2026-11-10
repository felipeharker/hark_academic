# -*- coding: utf-8 -*-
"""
Living Outside the Box (Caixa Social): bring the existing model (v0.5.0) to
the Hark model standard. Run inside Rhino 8 after the standard, with `doc`
the document:

    exec(open(r"...\\tools\\rhino\\hark_model_standard.py").read())
    exec(open(r"...\\tools\\rhino\\restructure_lotb.py").read())
    restructure(doc)

The geometry is not touched: every object keeps its shape, name, groups and
user text. What changes is where it lives and how it is set up: the
standard's layer tree, the shared material palette (67 duplicated materials
become the palette's), by-layer attributes, the diagram sets under
50_DIAGRAM, the metadata, location, sun, notes, views and layer states.
The original file stays as it was.
"""
import os
import System
import Rhino
import Rhino.Geometry as G

SRC_LOTB = os.path.join(academic_root(), "source", "living-outside-the-box")
ORIGINAL = os.path.join(SRC_LOTB, "living_outside_the_box_v0.5.0.3dm")
TARGET = os.path.join(SRC_LOTB, "living-outside-the-box-model.3dm")

PROJECT_LOTB = dict(
    name="Living Outside the Box",
    slug="living-outside-the-box",
    abbr="lotb",
    location="Lagoa, Rio de Janeiro, RJ, Brazil",
    lat=-22.9605, lon=-43.2120, tz=-3,     # the foothills below Parque Lage, approximately
    sources="living-outside-the-box-boards.pdf (22 boards): the box, house options, cluster, units, "
            "terraces, shared spaces, community; the model v0.5.0 (August 2026), restructured",
    version="1.0",
)

NOTES_LOTB = [
    "WHAT THE MODEL SHOWS",
    "Caixa Social: a hillside community in Rio built from one pre-fabricated concrete box. A box",
    "makes a room, two make a house, five houses make a cluster, three clusters a community.",
    "Boxes carry different walls, windows, doors and vents by programme and position; walkways",
    "every three levels; cores with lifts; terraces and balconies for every unit; the terrain.",
    "",
    "WHAT CHANGED FROM v0.5.0",
    "The geometry is v0.5.0's, untouched. It now sits on the standard's layer tree: the community",
    "on 20_ARCHITECTURE, the terrain on 10_CONTEXT, and the five diagram sets (wall types, module,",
    "unit section, cluster, circulation) each under 50_DIAGRAM with their own view and layer state.",
    "Its 45 render materials (copies of 11 finishes, one per layer) are the palette's 11; every",
    "object is by layer; the empty layers are gone. Groups, names, annotation styles and the",
    "generator's data (Document User Text lotb.v03.* and lotb.v04.*: units, modules, cores,",
    "walkway levels, wall types) are kept as they were.",
    "North is assumed to be +Y (the boards do not fix it); the location is approximate.",
    "",
    "LAYER STATES: MODEL, MODEL-LABELLED, one DIAGRAM-* state per diagram set.",
]

# old element layer name -> standard layer under 20_ARCHITECTURE
ELEMENT = {
    "Slab-Floor": "Slab-Floor", "Slab-Roof": "Slab-Roof", "Wall": "Wall", "Glazing": "Glazing",
    "Circulation-Walkway": "Circulation", "Glazing-Mullion": "Glazing-Mullion", "Door": "Door",
    "Railing": "Railing", "Railing-Glass": "Railing-Glass", "Window-Sash": "Window-Sash",
    "Vent-Grate": "Vent-Grate",
    "Core-Floorplate": "Core::Floorplate", "Core-Mullion": "Core::Mullion", "Core-Glazing": "Core::Glazing",
    "Core-Hoistway": "Core::Hoistway", "Core-Door": "Core::Door",
    "Section-Cut": "Section-Cut", "Context-Mass": "Context",
}
CORE = {   # the core's own finishes, as v0.5.0 had them
    "Core::Floorplate": ((160, 160, 160), "MAT-CONC-GREY"),
    "Core::Mullion": ((70, 72, 76), "MAT-METAL-ANTHRACITE"),
    "Core::Glazing": ((120, 150, 165), "MAT-GLASS-TINT"),
    "Core::Hoistway": ((95, 95, 95), "MAT-CONC-DARK"),
    "Core::Door": ((64, 64, 64), "MAT-METAL-ANTHRACITE"),
}
DIAGRAMS = {
    "D08_WALL-TYPES": "D08-Wall-Types",
    "D09_MODULE-AXON": "D09-Module-Axon",
    "D10_UNIT-SECTION-AXON": "D10-Unit-Section-Axon",
    "D11_CLUSTER-AXON": "D11-Cluster-Axon",
    "D12_CIRCULATION-AXON": "D12-Circulation-Axon",
}


def target_layer(old):
    """The standard layer for an object on old layer path `old`."""
    parts = old.split("::")
    if parts[0] == "01_CAIXA":
        return "20_ARCHITECTURE::" + ELEMENT.get(parts[-1], parts[-1])
    if parts[0] == "02_SITE":
        return "10_CONTEXT::Terrain"
    if parts[0] == "03_DIAGRAM" and len(parts) >= 3:
        dg = DIAGRAMS.get(parts[1], parts[1])
        if parts[2] == "MODEL":
            return "50_DIAGRAM::%s::%s" % (dg, ELEMENT.get(parts[-1], parts[-1]))
        if parts[2] == "DGM-ANNO":
            return "50_DIAGRAM::%s::Annotation" % dg
        return "50_DIAGRAM::%s::%s" % (dg, parts[2].replace("DGM-", "").title())
    return "20_ARCHITECTURE::" + parts[-1]


def diagram_layer(doc, path):
    """Diagram sublayers take the finish of the element they show."""
    leaf = path.split("::")[-1]
    std = "20_ARCHITECTURE::" + leaf
    if leaf in ("Floorplate", "Mullion", "Glazing", "Hoistway", "Door") and "::Core::" in path:
        disp, mat = CORE["Core::" + leaf]
        return layer(doc, path, display=disp, mat=mat)
    if leaf == "Section-Cut":
        return layer(doc, path, display=(20, 20, 20), mat="MAT-DGM-CUT", width=0.5, print_rgb=(0, 0, 0),
                     purpose="The cut faces of the section axon.")
    if leaf == "Context":
        return layer(doc, path, display=(235, 235, 235), mat="MAT-DGM-GHOST", width=0.09,
                     purpose="The rest of the community, ghosted.")
    if leaf == "Annotation":
        return layer(doc, path, display=(20, 20, 20), width=0.13, print_rgb=(0, 0, 0),
                     purpose="The diagram's labels and leaders.")
    if leaf in ("Ghost",):
        return layer(doc, path, display=(185, 185, 185), width=0.09, print_rgb=(150, 150, 150),
                     purpose="Ghosted linework.")
    spec = LAYERS.get(std)
    if spec:
        return layer(doc, path, display=spec[0], mat=spec[1], width=spec[2], print_rgb=spec[3], purpose=spec[4])
    return layer(doc, path)


def restructure(doc):
    fresh(doc)
    setup(doc, PROJECT_LOTB)
    set_notes(doc, PROJECT_LOTB, NOTES_LOTB)
    f = Rhino.FileIO.File3dm.Read(ORIGINAL)
    old_views = [(v.Name, v) for v in f.AllNamedViews]
    f = None
    # import keeps groups, user text and the annotation styles
    if not doc.Import(ORIGINAL):
        raise IOError("import failed: " + ORIGINAL)
    for L in doc.Layers:
        if not L.IsDeleted:
            L.IsLocked = False
            L.IsVisible = True
    # v0.5.0's materials go (its 67 were 11 finishes, copied per layer); the
    # palette is laid back onto the standard's layers
    for rm in list(doc.RenderMaterials):
        doc.RenderMaterials.Remove(rm)
    _mat_cache.clear()
    for L in doc.Layers:
        if not L.IsDeleted and L.FullPath in LAYERS and LAYERS[L.FullPath][1]:
            L.RenderMaterial = material(doc, LAYERS[L.FullPath][1])
    # the core layers carry their own finishes
    for sub, (disp, mat) in CORE.items():
        layer(doc, "20_ARCHITECTURE::" + sub, display=disp, mat=mat,
              purpose="The circulation cores: " + sub.split("::")[-1].lower() + ".")
    std_tops = set(n for n, _ in TOP_LAYERS)
    cache = {}
    # make the target layers first, in the standard's order, so the layer
    # panel reads the same as in the other models
    order = list(LAYERS.keys())

    def rank(p):
        parts = p.split("::")
        if p in LAYERS:
            return (0, order.index(p), "")
        if parts[0] == "50_DIAGRAM":
            leaf = "20_ARCHITECTURE::" + "::".join(parts[2:])
            return (1, parts[1], order.index(leaf) if leaf in order else 999, p)
        return (0, 999, p)
    targets = set()
    for o in all_objects(doc):
        old = doc.Layers[o.Attributes.LayerIndex].FullPath
        if old.split("::")[0] not in std_tops:
            targets.add(target_layer(old))
    for p in sorted(targets, key=rank):
        cache[p] = diagram_layer(doc, p) if p.startswith("50_DIAGRAM") else layer(doc, p)
    moved = 0
    for o in all_objects(doc):
        old = doc.Layers[o.Attributes.LayerIndex].FullPath
        if old.split("::")[0] in std_tops:
            continue
        path = target_layer(old)
        if path not in cache:
            cache[path] = diagram_layer(doc, path) if path.startswith("50_DIAGRAM") else layer(doc, path)
        a = o.Attributes.Duplicate()
        a.LayerIndex = cache[path]
        a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromLayer
        a.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromLayer
        a.PlotWeightSource = Rhino.DocObjects.ObjectPlotWeightSource.PlotWeightFromLayer
        a.PlotColorSource = Rhino.DocObjects.ObjectPlotColorSource.PlotColorFromLayer
        a.WireDensity = -1
        a.Visible = True
        doc.Objects.ModifyAttributes(o.Id, a, True)
        moved += 1
    # v0.5.0's layers, now empty, and its materials, now unused
    for L in list(doc.Layers):
        if not L.IsDeleted and L.ParentLayerId == System.Guid.Empty and L.Name not in std_tops:
            doc.Layers.Purge(L.Index, True)
    gmap = {g.Index: g for g in doc.Groups}
    # the views: v0.5.0's diagram views, renamed; the standard's around the community
    main = G.BoundingBox.Empty
    for o in all_objects(doc):
        p = doc.Layers[o.Attributes.LayerIndex].FullPath
        if p.startswith("20_ARCHITECTURE"):
            main.Union(o.Geometry.GetBoundingBox(True))
    c = main.Center
    d = main.Diagonal.Length
    add_standard_views(doc, main,
                       eye=((c.X + 0.35 * d, c.Y - 0.35 * d, main.Min.Z + 5.5 * 12), (c.X, c.Y, main.Min.Z + 0.25 * (main.Max.Z - main.Min.Z))),
                       aerial=((c.X + 0.7 * d, c.Y - 0.9 * d, c.Z + 0.55 * d), (c.X, c.Y, c.Z)))
    for name, nv in old_views:
        if name in DIAGRAMS:
            nv.Name = "DGM-" + DIAGRAMS[name]
            doc.NamedViews.Add(nv)
    north_arrow(doc, main.Max.X + 0.08 * d, main.Min.Y, size=0.05 * d)
    label(doc, "Caixa Social", c.X, c.Y, main.Max.Z + 120)
    purge(doc)
    layer_state(doc, "MODEL")
    layer_state(doc, "MODEL-LABELLED", on=["60_ANNOTATION::Label"])
    for old, dg in DIAGRAMS.items():
        if doc.Layers.FindByFullPath("50_DIAGRAM::" + dg, -1) >= 0:
            layer_state(doc, "DIAGRAM-" + dg.upper(), on=["50_DIAGRAM::" + dg],
                        off=["20_ARCHITECTURE", "10_CONTEXT", "30_LANDSCAPE", "40_ENTOURAGE"])
    default_visibility(doc)
    print("objects moved", moved, "groups", len(gmap), "views", [doc.NamedViews[i].Name for i in range(doc.NamedViews.Count)])
    return audit(doc)
