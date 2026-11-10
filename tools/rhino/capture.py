# -*- coding: utf-8 -*-
"""Capture a view of the active document to PNG, for checking a model.

    capture(doc, path, view=None, size=(1600, 1000), mode="Shaded",
            box=None, camera=None, layers_off=())

view: a named view to restore first. box: (min, max) world points to
frame. camera: ((x, y, z) location, (x, y, z) target, lens or None for
parallel). layers_off: layer paths hidden for this capture only.
"""
import System
import System.Drawing as SD
import Rhino
import Rhino.Geometry as G


def capture(doc, path, view=None, size=(1600, 1000), mode="Shaded", box=None,
            camera=None, layers_off=(), grid=False, layers_on=()):
    v = doc.Views.Find("Perspective", False)
    if v is None:
        v = [x for x in doc.Views if x.MainViewport.Name not in ("Top", "Front", "Right", "Bottom", "Back", "Left")][0]
    doc.Views.ActiveView = v
    vp = v.ActiveViewport
    hidden = []
    shown = []
    for p in layers_on:
        parts = p.split("::")
        for k in range(1, len(parts) + 1):
            i = doc.Layers.FindByFullPath("::".join(parts[:k]), -1)
            if i >= 0 and not doc.Layers[i].IsVisible:
                doc.Layers[i].IsVisible = True
                shown.append(i)
    for p in layers_off:
        i = doc.Layers.FindByFullPath(p, -1)
        if i >= 0 and doc.Layers[i].IsVisible:
            doc.Layers[i].IsVisible = False
            hidden.append(i)
    try:
        if view:
            i = doc.NamedViews.FindByName(view)
            doc.NamedViews.Restore(i, vp)
            vp.Name = "Perspective"
        if camera:
            loc, tgt, lens = camera
            if lens:
                vp.ChangeToPerspectiveProjection(True, lens)
            else:
                vp.ChangeToParallelProjection(True)
            vp.SetCameraLocations(G.Point3d(*tgt), G.Point3d(*loc))
            flat = abs(loc[0] - tgt[0]) + abs(loc[1] - tgt[1]) < 1e-6
            vp.CameraUp = G.Vector3d.YAxis if flat else G.Vector3d.ZAxis
        if box:
            vp.ZoomBoundingBox(G.BoundingBox(G.Point3d(*box[0]), G.Point3d(*box[1])))
        dm = Rhino.Display.DisplayModeDescription.FindByName(mode)
        if dm:
            vp.DisplayMode = dm
        v.Redraw()
        vc = Rhino.Display.ViewCapture()
        vc.Width, vc.Height = size
        vc.DrawGrid = grid
        vc.DrawAxes = False
        vc.DrawGridAxes = False
        vc.TransparentBackground = False
        bmp = vc.CaptureToBitmap(v)
        if bmp is None:
            bmp = v.CaptureToBitmap(SD.Size(size[0], size[1]), grid, False, False)
        bmp.Save(path, SD.Imaging.ImageFormat.Png)
        return path
    finally:
        for i in hidden:
            doc.Layers[i].IsVisible = True
        for i in shown:
            doc.Layers[i].IsVisible = False
