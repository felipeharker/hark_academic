# -*- coding: utf-8 -*-
"""
Diagrams from the models: the Rhino side. Captures a view of the open model
in the standard's diagram display mode and records how model points map to
the picture, so compose_plates.py can put labels, scales and north arrows on
them. Run inside Rhino 8 after hark_model_standard.py.

    mode = diagram_mode()                       # HARK-DIAGRAM, made or updated
    shot = capture(doc, path, view="AXO-SE", width=5600, anchors={...})

Every capture uses the same mode, edge weight and resolution, so linework is
the same weight on every plate. Colours are the layers' (the palette); a
diagram that picks things out uses emphasise() first, then restore().
"""
import json
import math
import System
import System.Drawing as SD
import Rhino
import Rhino.Geometry as G

MODE = "HARK-DIAGRAM"
INK = (34, 34, 34)
POCHE = (40, 40, 40)
GHOST = (236, 236, 234)
GHOST_EDGE = (178, 178, 176)


def luma_mode(name=MODE + "-LUMA"):
    """Every object white, no edges or curves, white section fills: the
    shading factor of each pixel. compose_plates.py divides the colour
    capture by it, so fills come out at their own colour from any angle."""
    D = Rhino.Display.DisplayModeDescription
    dm = D.FindByName(name)
    if dm is None:
        nid = D.CopyDisplayMode(D.FindByName("Shaded").Id, name)
        dm = D.GetDisplayMode(nid)
    a = dm.DisplayAttributes
    a.ShadingEnabled = True
    a.LightingScheme = System.Enum.Parse(Rhino.Display.DisplayPipelineAttributes.LightingSchema, "None")
    a.FrontFlatShaded = True
    a.UseCustomObjectColor = True
    a.ObjectColor = SD.Color.White
    a.ShowSurfaceEdges = False
    a.ShowTangentEdges = False
    a.ShowCurves = False
    a.ShowIsoCurves = False
    a.ShowMeshEdges = False
    a.ShowPoints = False
    a.SetFill(SD.Color.White)
    a.ShowClippingFills = True
    a.ClippingPlaneFillColorUsage = type(a.ClippingPlaneFillColorUsage).SolidColor
    a.ClippingFillColor = SD.Color.White
    a.ShowClippingEdges = False
    a.ShowClippingPlanes = False
    D.UpdateDisplayMode(dm)
    return D.FindByName(name)


def diagram_mode(name=MODE, shadows=False, base="Shaded"):
    """The diagram display mode: flat colours from the layers, ink edges and
    silhouettes, white ground, black section fills, no isocurves, no mesh
    wires, no grid. Made from Technical (for its silhouettes) once, then
    kept in step on every call."""
    D = Rhino.Display.DisplayModeDescription
    dm = D.FindByName(name)
    if dm is None:
        nid = D.CopyDisplayMode(D.FindByName(base).Id, name)
        dm = D.GetDisplayMode(nid)
    a = dm.DisplayAttributes
    a.ShadingEnabled = True
    LS = Rhino.Display.DisplayPipelineAttributes.LightingSchema
    a.LightingScheme = System.Enum.Parse(LS, "None")      # flat colour, no lighting
    a.FrontFlatShaded = True
    a.UseCustomObjectColor = False
    a.UseAssignedObjectMaterial = False
    a.ShowIsoCurves = False
    a.ShowMeshEdges = False
    a.ShowPoints = False
    a.ShowSurfaceEdges = True
    # edges are each object's own colour, darkened: light context draws in
    # light grey, a coloured part in a darker shade of itself
    a.SurfaceEdgeColorUsage = type(a.SurfaceEdgeColorUsage).ObjectColor
    a.SurfaceEdgeColorReductionPercent = 70
    a.SurfaceEdgeThickness = 3            # at 2x capture: 1.5 px on the plate
    a.ShowTangentEdges = False            # no seams on tree canopies
    # lighting None renders each fill at its own colour (measured: within a
    # few levels of the palette); the other schemes light and wash it out
    a.ShowCurves = True
    a.CurveThickness = 2
    a.SetFill(SD.Color.White)
    a.ShowClippingFills = True
    a.ClippingPlaneFillColorUsage = type(a.ClippingPlaneFillColorUsage).SolidColor
    a.ClippingFillColor = SD.Color.FromArgb(*POCHE)
    a.ShowClippingEdges = True
    a.ClippingEdgeColor = SD.Color.FromArgb(0, 0, 0)
    a.ClippingEdgeThickness = 3
    a.ShowClippingPlanes = False
    a.ShadowsOn = shadows
    a.CastShadows = shadows
    try:
        a.GridPlaneVisibility = False
    except Exception:
        pass
    D.UpdateDisplayMode(dm)
    return D.FindByName(name)


def _view(doc):
    v = doc.Views.Find("Perspective", False)
    if v is None:
        v = [x for x in doc.Views if x.MainViewport.Name not in ("Top", "Front", "Right", "Bottom", "Back", "Left")][0]
    doc.Views.ActiveView = v
    return v


def set_layers(doc, on=(), off=(), only=None):
    """The standard's MODEL visibility, then `on` and `off`. `only`: a list
    of top-level layers to keep, everything else off."""
    off_default = ("00_REFERENCE", "50_DIAGRAM", "60_ANNOTATION")
    for L in doc.Layers:
        if L.IsDeleted:
            continue
        p = L.FullPath
        vis = not any(p == q or p.startswith(q + "::") for q in off_default)
        if only is not None:
            vis = any(p == q or p.startswith(q + "::") or q.startswith(p + "::") for q in only)
        L.IsVisible = vis
    for path in on:
        parts = path.split("::")
        for k in range(1, len(parts) + 1):
            i = doc.Layers.FindByFullPath("::".join(parts[:k]), -1)
            if i >= 0:
                doc.Layers[i].IsVisible = True
        for L in doc.Layers:
            if not L.IsDeleted and L.FullPath.startswith(path + "::"):
                L.IsVisible = True
    for path in off:
        i = doc.Layers.FindByFullPath(path, -1)
        if i >= 0:
            doc.Layers[i].IsVisible = False
    # turning a parent on can bring back children that were off: diagram
    # layers not asked for stay off
    for L in doc.Layers:
        p = L.FullPath
        if not L.IsDeleted and p.startswith("50_DIAGRAM::") and \
                not any(p == q or p.startswith(q + "::") or q.startswith(p + "::") for q in on):
            L.IsVisible = False


# the drawing palette: what each layer looks like on a plate. Lighter than the
# model's own colours, so the project reads and the diagram colours carry.
# Matched by the layer path's leaf (the element), the same in every model.
DRAWING = {
    "Ground": (246, 246, 244), "Street": (226, 226, 224), "Block": (246, 246, 244),
    "Building": (252, 252, 251), "Highway": (214, 214, 212), "Terrain": (240, 238, 232),
    "Water": (196, 218, 230),
    "Massing": (255, 255, 255), "Slab-Floor": (236, 236, 234), "Slab-Roof": (250, 250, 249),
    "Roof": (232, 232, 230), "Wall": (255, 255, 255), "Wall-Brick": (226, 190, 172),
    "Wall-Metal": (238, 239, 240), "Structure": (120, 120, 122), "Glazing": (204, 218, 226),
    "Glazing-Mullion": (150, 152, 156), "Window-Sash": (150, 152, 156), "Door": (214, 190, 160),
    "Railing": (120, 120, 122), "Railing-Glass": (214, 226, 232), "Vent-Grate": (160, 160, 160),
    "Circulation": (232, 232, 230), "Canopy": (246, 246, 244), "Solar-PV": (92, 104, 126),
    "Skylight": (204, 218, 226), "Fit-Out": (222, 204, 178), "Core": (200, 200, 200),
    "Floorplate": (226, 226, 224), "Mullion": (150, 152, 156), "Hoistway": (190, 190, 190),
    "Hardscape": (240, 238, 234), "Hardscape-Accent": (228, 200, 186), "Lawn": (206, 222, 186),
    "Planting": (196, 214, 178), "Canopy-Dark": (164, 190, 150), "Trunk": (150, 140, 128),
    "Lighting": (90, 90, 92), "Site-Furniture": (236, 236, 234), "People": (255, 255, 255),
    "Vehicle": (240, 240, 238),
}
DRAWING_EXACT = {"30_LANDSCAPE::Tree::Canopy": (182, 206, 164), "30_LANDSCAPE::Water": (190, 214, 230)}
_layer_saved = {}


def drawing_palette(doc):
    """Set every layer to the drawing palette (in memory; never saved)."""
    for L in doc.Layers:
        if L.IsDeleted:
            continue
        rgb = DRAWING_EXACT.get(L.FullPath) or DRAWING.get(L.Name)
        if rgb is None:
            continue
        if L.Index not in _layer_saved:
            _layer_saved[L.Index] = L.Color
        L.Color = SD.Color.FromArgb(*rgb)


def model_palette(doc):
    for i, c in _layer_saved.items():
        doc.Layers[i].Color = c
    _layer_saved.clear()


_saved = {}


def emphasise(doc, groups, ghost=True):
    """Colour objects for a diagram. groups: [(predicate(obj, layerpath), rgb)].
    Every visible object not picked is ghosted (pale fill, grey edges are the
    mode's). restore() puts every colour back."""
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects = True
    s.LockedObjects = True
    s.VisibleFilter = False
    for o in doc.Objects.GetObjectList(s):
        path = doc.Layers[o.Attributes.LayerIndex].FullPath
        col = None
        for pred, rgb in groups:
            if pred(o, path):
                col = rgb
                break
        if col is None and not ghost:
            continue
        if col is None:
            if not (path.startswith("20_") or path.startswith("10_CONTEXT::Building") or path.startswith("30_LANDSCAPE::Tree")):
                continue
            col = GHOST
        a = o.Attributes.Duplicate()
        if o.Id not in _saved:
            _saved[o.Id] = (o.Attributes.ColorSource, o.Attributes.ObjectColor)
        a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
        a.ObjectColor = SD.Color.FromArgb(*col)
        doc.Objects.ModifyAttributes(o, a, True)


def restore(doc):
    for oid, (src, col) in list(_saved.items()):
        o = doc.Objects.FindId(oid)
        if o is None:
            continue
        a = o.Attributes.Duplicate()
        a.ColorSource = src
        a.ObjectColor = col
        doc.Objects.ModifyAttributes(o, a, True)
    _saved.clear()


def _all(doc):
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects = True
    s.LockedObjects = True
    s.VisibleFilter = False
    return list(doc.Objects.GetObjectList(s))


def matcher(doc, m):
    """A predicate from a match dict: layer (prefix), user (key, value),
    name_prefix, name_has."""
    def pred(o, path):
        if "layer" in m and not (path == m["layer"] or path.startswith(m["layer"] + "::")):
            return False
        if "user" in m:
            k, v = m["user"]
            got = o.Attributes.GetUserString(k)
            if got is None or got != v:
                return False
        nm = o.Attributes.Name or ""
        if "name_prefix" in m and not nm.startswith(m["name_prefix"]):
            return False
        if "name_has" in m and m["name_has"] not in nm:
            return False
        return True
    return pred


def resolve(doc, a, plane=None):
    """An anchor (see diagram_specs) as a world point, inches."""
    if isinstance(a, (tuple, list)):
        return tuple(a)
    if "at" in a:
        return tuple(a["at"])
    if "clip_rel" in a and plane is not None:
        s, z = a["clip_rel"]
        p = plane.Origin + plane.XAxis * (s * 12.0)
        return (p.X, p.Y, z * 12.0)
    pred = matcher(doc, a)
    objs = [o for o in _all(doc) if pred(o, doc.Layers[o.Attributes.LayerIndex].FullPath)]
    if not objs:
        return None
    if "near" in a:
        n = G.Point3d(*a["near"])
        objs = [min(objs, key=lambda o: o.Geometry.GetBoundingBox(True).Center.DistanceTo(n))]
    bb = G.BoundingBox.Empty
    for o in objs:
        bb.Union(o.Geometry.GetBoundingBox(True))
    c = bb.Center
    if a.get("where") == "top":
        return (c.X, c.Y, bb.Max.Z)
    if a.get("where") == "on":
        # the point of the object (the one nearest the centre, if several)
        # closest to the centre: on an L-shaped deck, not in the air beside it
        best = None
        for o in objs:
            g = o.Geometry
            g = g.ToBrep() if isinstance(g, G.Extrusion) else g
            q = g.ClosestPoint(c) if hasattr(g, "ClosestPoint") else None
            if isinstance(q, G.Point3d) and (best is None or q.DistanceTo(c) < best.DistanceTo(c)):
                best = q
        if best is not None:
            return (best.X, best.Y, best.Z)
    return (c.X, c.Y, c.Z)


def run_project(doc, abbr, spec, outdir, only=None, width=5600):
    """Capture every plate of one project (spec from diagram_specs.SPECS) to
    outdir/<abbr>-<id>-<key>.png (+ .json). The model is changed in memory
    only, and put back after each plate."""
    import os
    if not os.path.isdir(outdir):
        os.makedirs(outdir)
    diagram_mode()
    results = {}
    for P in spec["plates"]:
        if only and P["id"] not in only:
            continue
        name = "%s-%s-%s" % (abbr, P["id"], P["key"])
        temp = []
        hidden = []
        layer_cols = {}
        plane = None
        # a locked object draws in Rhino's locked grey whatever the mode
        # (Living Outside the Box's terrain is locked): unlocked for the plate
        locked = [o.Id for o in _all(doc) if o.Attributes.Mode == Rhino.DocObjects.ObjectMode.Locked]
        for oid in locked:
            doc.Objects.Unlock(oid, True)
        try:
            drawing_palette(doc)
            set_layers(doc, on=P.get("on", ()), off=P.get("off", ()))
            for path, rgb in P.get("layer_colors", {}).items():
                i = doc.Layers.FindByFullPath(path, -1)
                if i >= 0:
                    layer_cols[i] = doc.Layers[i].Color
                    doc.Layers[i].Color = SD.Color.FromArgb(*rgb)
            if "hide_lights_outside" in P:
                (x0, y0, _), (x1, y1) = P["hide_lights_outside"][0], P["hide_lights_outside"][1][:2]
                for o in _all(doc):
                    if doc.Layers[o.Attributes.LayerIndex].FullPath == "30_LANDSCAPE::Lighting" and \
                            isinstance(o, Rhino.DocObjects.InstanceObject):
                        q = o.InsertionPoint
                        if not (x0 <= q.X <= x1 and y0 <= q.Y <= y1) and doc.Objects.Hide(o.Id, True):
                            hidden.append(o.Id)
            groups = [(matcher(doc, g["match"]), g["color"]) for g in P.get("emphasis", [])]
            if groups:
                emphasise(doc, groups, ghost=P.get("ghost", P["kind"] == "axon"))
            if "cycle" in P:
                cy = P["cycle"]
                cols = cy["colors"]
                keys = {}
                for o in _all(doc):
                    path = doc.Layers[o.Attributes.LayerIndex].FullPath
                    if path not in cy["layers"]:
                        continue
                    v = o.Attributes.GetUserString(cy["key"])
                    if not v:
                        continue
                    if v not in keys:                            # a stable colour per house
                        import zlib
                        keys[v] = cols[zlib.crc32(v.encode("utf-8")) % len(cols)]
                    a = o.Attributes.Duplicate()
                    if o.Id not in _saved:
                        _saved[o.Id] = (o.Attributes.ColorSource, o.Attributes.ObjectColor)
                    a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
                    a.ObjectColor = SD.Color.FromArgb(*keys[v])
                    doc.Objects.ModifyAttributes(o, a, True)
            terrain = []                                          # (layer index, mesh) as drawn
            for o in _all(doc):
                L = doc.Layers[o.Attributes.LayerIndex]
                if L.FullPath == "10_CONTEXT::Terrain" and isinstance(o.Geometry, G.Mesh) and L.IsVisible:
                    m, top, changed = terrain_block(o.Geometry, P.get("terrain_patch"))
                    if changed and doc.Objects.Hide(o.Id, True):
                        hidden.append(o.Id)
                        at = o.Attributes.Duplicate()
                        at.Name = "diagram terrain"
                        at.Mode = Rhino.DocObjects.ObjectMode.Normal
                        temp.append(doc.Objects.AddMesh(m, at))
                    terrain.append((o.Attributes.LayerIndex, top))
            if "contours" in P:
                iv = P["contours"]["interval_ft"] * 12.0
                for li, m in terrain:
                    bb = m.GetBoundingBox(True)
                    z0 = math.ceil(bb.Min.Z / iv) * iv
                    crvs = G.Mesh.CreateContourCurves(m, G.Point3d(0, 0, z0), G.Point3d(0, 0, bb.Max.Z), iv, 0.1)
                    at = Rhino.DocObjects.ObjectAttributes()
                    at.LayerIndex = li
                    at.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
                    at.ObjectColor = SD.Color.FromArgb(172, 164, 148)
                    for c in crvs or []:
                        c.Translate(0, 0, 2)
                        temp.append(doc.Objects.AddCurve(c, at))
            # sections: a named plane, or one made through an object
            clip = P.get("clip")
            purge_sections(doc)
            if "clip_auto" in P:
                ca = P["clip_auto"]
                p = tuple(ca["origin"]) if "origin" in ca else resolve(doc, dict(ca["through"], where="center"))
                plane = G.Plane(G.Point3d(*p), G.Vector3d(*ca["normal"]))
                ids = System.Collections.Generic.List[System.Guid]()
                ids.Add(_view(doc).ActiveViewport.Id)
                at = Rhino.DocObjects.ObjectAttributes()
                at.Name = "diagram section"
                # an unlocked layer (the first, 00_REFERENCE, is locked, and a
                # plane there can be neither moved, given a depth nor deleted)
                li = doc.Layers.FindByFullPath("60_ANNOTATION::Section", -1)
                at.LayerIndex = li if li >= 0 else doc.Layers.CurrentLayerIndex
                cid = doc.Objects.AddClippingPlane(plane, 6000 * 12.0, 6000 * 12.0, ids, at)
                temp.append(cid)
                o = doc.Objects.FindId(cid)
                o.RemoveClipViewport(_view(doc).ActiveViewport, True)
                a2 = o.Attributes.Duplicate()
                a2.Name = "diagram section"
                doc.Objects.ModifyAttributes(o, a2, True)
                clip = "diagram section"
            if clip and plane is None:
                for o in [x for x in _all(doc) if isinstance(x, Rhino.DocObjects.ClippingPlaneObject)]:
                    if o.Attributes.Name == clip:
                        plane = o.ClippingPlaneGeometry.Plane
            camera = None
            frame = P.get("frame")
            if P.get("camera", {}).get("top"):
                (x0, y0, _), (x1, y1, _) = frame
                cx, cy_ = (x0 + x1) / 2, (y0 + y1) / 2
                camera = ((cx, cy_, 50000.0), (cx, cy_, 0.0), True, 50.0)
            if P["kind"] == "section" and not P.get("view") and plane is not None:
                n = plane.ZAxis
                n = G.Vector3d(n.X, n.Y, 0)
                n.Unitize()
                # Rhino keeps what lies on the side the normal points to and
                # hides the rest, so the camera stands on the hidden side and
                # looks along the normal, at the cut faces and the slice
                # (section_depth_ft) beyond them
                o = plane.Origin
                camera = ((o.X - n.X * 9000, o.Y - n.Y * 9000, o.Z), (o.X, o.Y, o.Z), True, 50.0)
                hx = G.Vector3d.CrossProduct(n, G.Vector3d.ZAxis)    # the picture's right: clip_rel's +s
                hw = P.get("section_width_ft", 300) * 6.0
                h0, h1 = P.get("section_height", (None, None))
                if h0 is None:
                    bbz = G.BoundingBox.Empty
                    for ob in _all(doc):
                        pth = doc.Layers[ob.Attributes.LayerIndex].FullPath
                        if pth.startswith("20_") or pth.startswith("10_CONTEXT::Terrain"):
                            gb = ob.Geometry.GetBoundingBox(True)
                            if abs((gb.Center - o) * n) < 200 * 12:
                                bbz.Union(gb)
                    h0, h1 = bbz.Min.Z / 12.0 - 5, bbz.Max.Z / 12.0 + 8
                frame = ((o.X - hx.X * hw, o.Y - hx.Y * hw, h0 * 12.0), (o.X + hx.X * hw, o.Y + hx.Y * hw, h1 * 12.0))
                plane = G.Plane(o, hx, G.Vector3d.ZAxis)
            anchors = {}
            for i, c in enumerate(P.get("callouts", [])):
                p = resolve(doc, c[1], plane)
                if p is not None:
                    anchors["c%d" % i] = p
            for i, ln in enumerate(P.get("lines", [])):
                for k, q in enumerate(ln["pts"]):
                    anchors["L%d_%d" % (i, k)] = q
            if "dots" in P:
                k = 0
                for o in _all(doc):
                    if doc.Layers[o.Attributes.LayerIndex].FullPath == P["dots"]["layer"] and \
                            isinstance(o, Rhino.DocObjects.InstanceObject):
                        q = o.InsertionPoint
                        if frame and not (frame[0][0] <= q.X <= frame[1][0] and frame[0][1] <= q.Y <= frame[1][1]):
                            continue
                        anchors["dot%d" % k] = (q.X, q.Y, q.Z)
                        k += 1
            path = os.path.join(outdir, name + ".png")
            depth = P.get("section_depth_ft", 70) * 12.0 if P["kind"] == "section" else None
            info = capture(doc, path, view=P.get("view"), camera=camera, frame=frame, width=width,
                           anchors=anchors, clip=clip, magnify=0.94, depth=depth)
            results[name] = info
            print(name, info["size"], len(info["anchors"]))
        finally:
            restore(doc)
            for i, c in layer_cols.items():
                doc.Layers[i].Color = c
            for oid in hidden:
                doc.Objects.Show(oid, True)
            for oid in locked:
                doc.Objects.Lock(oid, True)
            for oid in temp:
                # purge, not delete: a clipping plane lands on the first
                # layer, 00_REFERENCE, which is locked, and Delete refuses it
                ob = doc.Objects.FindId(oid)
                if ob is not None:
                    doc.Objects.Purge(ob)
            purge_sections(doc)
            model_palette(doc)
    return results


def terrain_block(mesh, patch=None, skirt_ft=30.0):
    """The terrain as a plate draws it: facing up (a mesh whose faces point
    down shows its back, one flat grey in both passes) and, given `patch`
    (x0, y0, x1, y1 in feet), trimmed to that rectangle and closed with
    sides and a base `skirt_ft` below its lowest point, so an axonometric
    shows a block of ground and a section can fill its cut. Returns
    (mesh to draw, its top surface, whether it differs from `mesh`)."""
    m = mesh.DuplicateMesh()
    m.FaceNormals.ComputeFaceNormals()
    step = max(1, m.FaceNormals.Count // 2000)
    changed = False
    if sum(m.FaceNormals[i].Z for i in range(0, m.FaceNormals.Count, step)) < 0:
        m.Flip(True, True, True)
        changed = True
    if not patch:
        return m, m, changed
    x0, y0, x1, y1 = [v * 12.0 for v in patch]
    V = m.Vertices
    inside = [x0 <= V[i].X <= x1 and y0 <= V[i].Y <= y1 for i in range(V.Count)]
    drop = []
    for fi in range(m.Faces.Count):
        f = m.Faces[fi]
        if not (inside[f.A] and inside[f.B] and inside[f.C] and inside[f.D]):
            drop.append(fi)
    m.Faces.DeleteFaces(System.Collections.Generic.List[int](drop), True)
    m.Normals.ComputeNormals()
    top = m.DuplicateMesh()
    bb = m.GetBoundingBox(True)
    zb = bb.Min.Z - skirt_ft * 12.0
    c = bb.Center
    block = m.DuplicateMesh()
    for pl in m.GetNakedEdges() or []:
        side = G.Mesh()
        for k in range(pl.Count - 1):
            a, b = pl[k], pl[k + 1]
            n = side.Vertices.Count
            side.Vertices.Add(a)
            side.Vertices.Add(b)
            side.Vertices.Add(b.X, b.Y, zb)
            side.Vertices.Add(a.X, a.Y, zb)
            # face outwards, away from the block's centre
            out = G.Vector3d(b.Y - a.Y, -(b.X - a.X), 0)
            mid = G.Point3d((a.X + b.X) / 2, (a.Y + b.Y) / 2, 0)
            if out * G.Vector3d(mid.X - c.X, mid.Y - c.Y, 0) < 0:
                side.Faces.AddFace(n, n + 1, n + 2, n + 3)
            else:
                side.Faces.AddFace(n, n + 3, n + 2, n + 1)
        block.Append(side)
        base = G.Polyline([G.Point3d(q.X, q.Y, zb) for q in pl])
        bm = G.Mesh.CreateFromClosedPolyline(base)
        if bm is not None:
            bm.FaceNormals.ComputeFaceNormals()
            if bm.FaceNormals.Count and bm.FaceNormals[0].Z > 0:
                bm.Flip(True, True, True)
            block.Append(bm)
    block.Vertices.CombineIdentical(True, True)
    block.Normals.ComputeNormals()
    block.FaceNormals.ComputeFaceNormals()
    return block, top, True


def purge_sections(doc):
    """Remove every temporary section plane (named "diagram section"; the
    V-Ray plugin renames a new clipping plane, so run_project renames it
    back). A stale one would go on clipping the view and spoil the next
    section."""
    for o in list(_all(doc)):
        if isinstance(o, Rhino.DocObjects.ClippingPlaneObject) and o.Attributes.Name == "diagram section":
            doc.Objects.Purge(o)


def set_camera(vp, loc, tgt, parallel=True, lens=50.0, up=None):
    if parallel:
        vp.ChangeToParallelProjection(True)
    else:
        vp.ChangeToPerspectiveProjection(True, lens)
    vp.SetCameraLocations(G.Point3d(*tgt), G.Point3d(*loc))
    flat = abs(loc[0] - tgt[0]) + abs(loc[1] - tgt[1]) < 1e-6
    vp.CameraUp = G.Vector3d(*up) if up else (G.Vector3d.YAxis if flat else G.Vector3d.ZAxis)


SECTION_LAYERS = ("20_ARCHITECTURE", "10_CONTEXT::Building", "10_CONTEXT::Terrain", "10_CONTEXT::Block",
                  "30_LANDSCAPE::Hardscape", "30_LANDSCAPE::Lawn", "30_LANDSCAPE::Planting")


def section_style(doc, rgb):
    """Give every cut layer a solid section fill of `rgb` (None: remove)."""
    for L in doc.Layers:
        if L.IsDeleted or not any(L.FullPath == p or L.FullPath.startswith(p + "::") for p in SECTION_LAYERS):
            continue
        if rgb is None:
            L.RemoveCustomSectionStyle()
            continue
        st = Rhino.DocObjects.SectionStyle()
        st.BackgroundFillMode = Rhino.DocObjects.SectionBackgroundFillMode.SolidColor
        st.BackgroundFillColor = SD.Color.FromArgb(*rgb)
        st.BoundaryVisible = True
        st.BoundaryColor = SD.Color.FromArgb(0, 0, 0) if rgb != (255, 255, 255) else SD.Color.White
        st.BoundaryWidthScale = 1.6
        st.SectionFillRule = Rhino.DocObjects.ObjectSectionFillRule.ClosedCurves
        L.SetCustomSectionStyle(st)


def capture(doc, path, view=None, camera=None, frame=None, width=5600, mode=MODE, anchors=None,
            clip=None, magnify=0.92, depth=None):
    """Capture to `path` (PNG) and write `path`.json: the picture's size,
    feet per pixel (parallel views), the screen direction of north, and each
    anchor's pixel position. view: a named view; camera: (loc, tgt, parallel,
    lens); frame: (min, max) world box to fit; clip: name of a clipping plane
    to switch on for this capture. anchors: {name: (x, y, z) in inches}."""
    v = _view(doc)
    vp = v.ActiveViewport
    if view:
        doc.NamedViews.Restore(doc.NamedViews.FindByName(view), vp)
        vp.Name = "Perspective"
    if camera:
        set_camera(vp, *camera)
    if frame:
        vp.ZoomBoundingBox(G.BoundingBox([G.Point3d(*frame[0]), G.Point3d(*frame[1])]))   # corners in any order
        if magnify and magnify != 1.0:
            vp.Magnify(magnify, False)
    vp.DisplayMode = Rhino.Display.DisplayModeDescription.FindByName(mode)
    cp = None
    depth_was = None
    if clip:
        for o in [x for x in _all(doc) if isinstance(x, Rhino.DocObjects.ClippingPlaneObject)]:
            if o.Attributes.Name == clip:
                cp = o
        if cp is not None:
            cp.AddClipViewport(vp, True)
            if depth:
                try:                                   # show only a slice behind the cut
                    g = cp.ClippingPlaneGeometry
                    depth_was = (g.PlaneDepth, g.PlaneDepthEnabled)
                    g.PlaneDepth = depth
                    g.PlaneDepthEnabled = True
                    cp.CommitChanges()
                except Exception as e:
                    print("no clipping depth:", e)
    try:
        v.Redraw()
        sw, sh = vp.Size.Width, vp.Size.Height
        height = int(round(width * sh / float(sw)))
        # the view's own capture, given the mode, honours it (ViewCapture and
        # the overload without a mode do not)
        vp.WorldAxesVisible = False
        vp.ConstructionGridVisible = False
        vp.ConstructionAxesVisible = False
        if cp is not None:
            section_style(doc, POCHE)
        bmp = v.CaptureToBitmap(SD.Size(width, height), Rhino.Display.DisplayModeDescription.FindByName(mode))
        bmp.Save(path, SD.Imaging.ImageFormat.Png)
        if cp is not None:
            section_style(doc, (255, 255, 255))           # the cut is white in the shading pass
        lum = v.CaptureToBitmap(SD.Size(width, height), luma_mode())
        lum.Save(path[:-4] + ".luma.png", SD.Imaging.ImageFormat.Png)
        if cp is not None:
            section_style(doc, None)
        k = width / float(sw)
        xf = vp.GetTransform(Rhino.DocObjects.CoordinateSystem.World, Rhino.DocObjects.CoordinateSystem.Screen)

        def px(p):
            q = G.Point3d(*p)
            q.Transform(xf)
            return [round(q.X * k, 1), round(q.Y * k, 1)]
        info = dict(size=[width, height], parallel=vp.IsParallelProjection, anchors={})
        o = vp.CameraTarget
        a, b = px((o.X, o.Y, o.Z)), px((o.X + 1200, o.Y, o.Z))         # 100 ft along X
        c, d = px((o.X, o.Y, o.Z)), px((o.X, o.Y + 1200, o.Z))         # 100 ft along Y
        e = px((o.X, o.Y, o.Z + 1200))
        info["px_per_ft_x"] = math.hypot(b[0] - a[0], b[1] - a[1]) / 100.0
        info["north"] = [d[0] - c[0], d[1] - c[1]]                     # screen direction of +Y
        info["up"] = [e[0] - a[0], e[1] - a[1]]
        dirn = vp.CameraDirection
        info["camera_dir"] = [dirn.X, dirn.Y, dirn.Z]
        if vp.IsParallelProjection and abs(dirn.Z) < 0.05:
            # an elevation or section: the scale is along the view's horizontal
            xa = vp.CameraX
            q0, q1 = px((o.X, o.Y, o.Z)), px((o.X + xa.X * 1200, o.Y + xa.Y * 1200, o.Z + xa.Z * 1200))
            info["px_per_ft_x"] = math.hypot(q1[0] - q0[0], q1[1] - q0[1]) / 100.0
        for name, p in (anchors or {}).items():
            info["anchors"][name] = px(p)
        with open(path + ".json", "w") as fh:
            json.dump(info, fh)
        return info
    finally:
        if cp is not None:
            if depth_was is not None:
                g = cp.ClippingPlaneGeometry
                g.PlaneDepth, g.PlaneDepthEnabled = depth_was
                cp.CommitChanges()
            cp.RemoveClipViewport(vp, True)
