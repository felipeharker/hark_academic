# -*- coding: utf-8 -*-
"""
Diagrams from the models: the plate. Takes a capture made by
diagram_capture.py and its .json, and the plate's text from diagram_specs.py,
and lays them out the same way every time.

    python tools/rhino/compose_plates.py [cmp|dmf|lotb ...]

Reads  source/<slug>/diagrams/capture/<abbr>-NN-<key>.png (+ .json)
Writes source/<slug>/diagrams/<abbr>-NN-<key>.png   3000 x 2000, the master
       source/<slug>/diagrams/<abbr>-NN-<key>.jpg   2000 x 1333, for the web
       source/diagrams-contact-sheet.png             every plate, for review

The plate, in the site's own type (Inter, IBM Plex Mono, from source/fonts/):
a bracketed project kicker, the title, a subtitle, place and projection at
the right, an ink rule; the drawing; a hairline, then the north arrow and the
graphic scale at the left and the legend at the right. Callouts are an ink
dot, a leader with a short shoulder and a label with a white halo.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diagram_specs import SPECS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "source", "fonts")

W, H = 3000, 2000
M = 120
INK = (17, 17, 17)
SOFT = (58, 58, 58)
MUTE = (110, 110, 110)
RULE = (229, 229, 229)
POCHE = (40, 40, 40)     # a section's cut: the legend's "Cut"
TOP, BOTTOM = 352, 1792          # the drawing area
KIND = {"plan": "PLAN", "axon": "AXONOMETRIC FROM THE SOUTH-EAST", "section": "SECTION"}


def font(kind, size, weight=400):
    try:
        if kind == "mono":
            f = ImageFont.truetype(os.path.join(FONTS, "ibm-plex-mono-latin-%d-normal.woff2" % (500 if weight >= 500 else 400)), size)
        else:
            f = ImageFont.truetype(os.path.join(FONTS, "inter-latin-wght-normal.woff2"), size)
            f.set_variation_by_axes([weight])
        return f
    except Exception:
        return ImageFont.truetype("consola.ttf" if kind == "mono" else ("segoeuib.ttf" if weight >= 500 else "segoeui.ttf"), size)


def spaced(d, xy, text, f, fill, track=0.08, anchor="l"):
    """Mono capitals with a little letterspacing, as the site sets them."""
    x, y = xy
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + track * f.size * (len(text) - 1)
    if anchor == "r":
        x -= total
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=fill)
        x += w + track * f.size
    return total


def north_arrow(d, cx, cy, vec, r=34):
    vx, vy = vec
    L = math.hypot(vx, vy) or 1
    ux, uy = vx / L, vy / L
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=3)
    tip = (cx + ux * (r - 6), cy + uy * (r - 6))
    tail = (cx - ux * (r - 6), cy - uy * (r - 6))
    px, py = -uy, ux
    d.polygon([tip, (cx + px * 13 - ux * 4, cy + py * 13 - uy * 4), (cx - px * 13 - ux * 4, cy - py * 13 - uy * 4)], fill=INK)
    d.line([tail, (cx, cy)], fill=INK, width=3)
    f = font("sans", 28, 500)
    nx, ny = cx + ux * (r + 26), cy + uy * (r + 26)
    d.text((nx, ny), "N", font=f, fill=INK, anchor="mm")


def scale_bar(d, x, y, ppf):
    """0-u-2u-4u feet, alternating, as on the boards."""
    for u in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if 4 * u * ppf >= 300:
            break
    f = font("mono", 24)
    pts = [0, u, 2 * u, 4 * u]
    h = 14
    for i in range(3):
        a, b = x + pts[i] * ppf, x + pts[i + 1] * ppf
        d.rectangle([a, y, b, y + h], fill=INK if i != 1 else (255, 255, 255), outline=INK, width=2)
    for i, p in enumerate(pts):
        d.text((x + p * ppf, y + h + 10), str(p) + (" FT" if i == 3 else ""), font=f, fill=MUTE, anchor="la" if i == 0 else "ma")
    return 4 * u * ppf


def legend(d, x, y, items, right):
    f = font("sans", 30)
    s = 34
    # right-aligned row: measure first
    widths = []
    for it in items:
        label = it[0]
        widths.append(s + (16 + d.textlength(label, font=f) if label else 0) + 34)
    total = sum(widths) - 34
    cx = right - total
    for it, w in zip(items, widths):
        label, rgb = it[0], it[1]
        dot = len(it) > 2 and it[2] == "dot"
        if dot:
            d.ellipse([cx + 7, y + 7, cx + s - 7, y + s - 7], fill=rgb, outline=(255, 255, 255), width=2)
            d.ellipse([cx + 7, y + 7, cx + s - 7, y + s - 7], outline=INK, width=1)
        else:
            d.rectangle([cx, y, cx + s, y + s], fill=rgb, outline=INK, width=2)
        if label:
            d.text((cx + s + 16, y + s / 2), label, font=f, fill=SOFT, anchor="lm")
        cx += w


def smooth(pts, n=12):
    """Catmull-Rom through the points: a network line drawn as a curve."""
    if len(pts) < 3:
        return pts
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / float(n)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def callout(d, tx, ty, dx, dy, text):
    f = font("sans", 34, 500)
    lx, ly = tx + dx, ty + dy
    side = 1 if dx >= 0 else -1
    tw = d.textlength(text, font=f)
    # keep the label inside the margins and the drawing area
    if side > 0 and lx + 46 + tw > W - M:
        lx = W - M - 46 - tw
    if side < 0 and lx - 46 - tw < M:
        lx = M + 46 + tw
    ly = min(max(ly, TOP + 24), BOTTOM - 24)
    sx = lx + side * 34
    d.line([(tx, ty), (lx, ly), (sx, ly)], fill=INK, width=3, joint="curve")
    d.ellipse([tx - 11, ty - 11, tx + 11, ty + 11], fill=(255, 255, 255))
    d.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], fill=INK)
    d.text((sx + side * 12, ly), text, font=f, fill=INK, anchor="lm" if side > 0 else "rm",
           stroke_width=8, stroke_fill=(255, 255, 255))


RELIEF = 0.15    # how much of Rhino's view-angle shading to keep: a hint, so faces read


def flatten(cap_path, relief=RELIEF, section=False):
    """The colour capture divided by the white-objects capture: every fill
    at its own colour from any angle, with a little of the shading left."""
    import numpy as np
    c = np.asarray(Image.open(cap_path).convert("RGB")).astype(np.float32)
    lp = cap_path[:-4] + ".luma.png"
    if not os.path.exists(lp):
        return Image.fromarray(c.astype(np.uint8))
    lum = np.asarray(Image.open(lp).convert("L")).astype(np.float32) / 255.0
    f = np.clip(lum, 0.18, 1.0) ** (1.0 - relief)
    out = np.clip(c / f[..., None], 0, 255)
    # a section's cut is the same in both passes (Rhino fills it whatever the
    # objects' colour, and a transparent layer's cut, glazing, comes out
    # grey): where the passes agree on anything darker than paper, that is
    # the cut, and it is drawn in the one poché colour
    if section:
        lrgb = np.asarray(Image.open(lp).convert("RGB")).astype(np.float32)
        cut = (np.abs(c - lrgb).max(axis=2) < 4) & (lrgb.max(axis=2) < 160)
        out[cut] = POCHE
    return Image.fromarray(out.astype(np.uint8))


def compose(abbr, P, project, capdir, outdir):
    name = "%s-%s-%s" % (abbr, P["id"], P["key"])
    # a plan is drawn flat (its relief would only show the facets of a
    # terrain mesh; the contours carry the topography)
    cap = flatten(os.path.join(capdir, name + ".png"), relief=0.0 if P["kind"] == "plan" else RELIEF,
                  section=P["kind"] == "section")
    info = json.load(open(os.path.join(capdir, name + ".png.json")))
    plate = Image.new("RGB", (W, H), "white")
    # the drawing, fitted into its area
    aw, ah = W - 2 * M, BOTTOM - TOP
    s = min(aw / cap.size[0], ah / cap.size[1])
    dw, dh = int(cap.size[0] * s), int(cap.size[1] * s)
    ox, oy = M + (aw - dw) // 2, TOP + (ah - dh) // 2
    plate.paste(cap.resize((dw, dh), Image.LANCZOS), (ox, oy))
    d = ImageDraw.Draw(plate)

    def at(key):
        x, y = info["anchors"][key]
        return ox + x * s, oy + y * s
    # light overlays
    if "dots" in P:
        r = P["dots"]["r"]
        for k in info["anchors"]:
            if k.startswith("dot"):
                x, y = at(k)
                d.ellipse([x - r - 2, y - r - 2, x + r + 2, y + r + 2], fill=(255, 255, 255))
                d.ellipse([x - r, y - r, x + r, y + r], fill=P["dots"]["color"])
    # line overlays: networks, drawn bold over the plan, smoothed through their points
    for i, ln in enumerate(P.get("lines", [])):
        pts = [at("L%d_%d" % (i, k)) for k in range(len(ln["pts"]))]
        pts = smooth(pts) if ln.get("smooth", True) else pts
        w = ln.get("width", 16)
        d.line(pts, fill=(255, 255, 255), width=w + 8, joint="curve")
        d.line(pts, fill=ln["color"], width=w, joint="curve")
    # header
    spaced(d, (M, 100), "[ %s ]" % project["name"].upper(), font("mono", 30), MUTE)
    d.text((M, 146), P["title"], font=font("sans", 80, 500), fill=INK)
    d.text((M, 252), P["subtitle"], font=font("sans", 36), fill=SOFT)
    spaced(d, (W - M, 102), project["place"].upper(), font("mono", 26), MUTE, anchor="r")
    kind = KIND[P["kind"]]
    if P["kind"] == "section":
        cd = info.get("camera_dir", [0, 0, 0])
        heading = math.degrees(math.atan2(cd[1], cd[0])) % 360
        dirs = ["EAST", "NORTH-EAST", "NORTH", "NORTH-WEST", "WEST", "SOUTH-WEST", "SOUTH", "SOUTH-EAST"]
        kind = "SECTION, LOOKING " + dirs[int(((heading + 22.5) % 360) // 45)]
    spaced(d, (W - M, 144), kind, font("mono", 26), MUTE, anchor="r")
    d.line([(M, 322), (W - M, 322)], fill=INK, width=3)
    # callouts
    for i, c in enumerate(P.get("callouts", [])):
        key = "c%d" % i
        if key in info["anchors"]:
            x, y = at(key)
            callout(d, x, y, c[2][0], c[2][1], c[0])
    # footer
    d.line([(M, 1822), (W - M, 1822)], fill=RULE, width=2)
    fx = M
    if P["kind"] in ("plan", "axon"):
        north_arrow(d, M + 40, 1888, info["north"])
        fx = M + 130
    if P["kind"] in ("plan", "section") and info.get("parallel"):
        scale_bar(d, fx, 1866, info["px_per_ft_x"] * s)
    elif P["kind"] == "axon":
        spaced(d, (fx, 1874), "NOT TO SCALE", font("mono", 24), MUTE)
    legend(d, 0, 1870, P.get("legend", []), W - M)
    os.makedirs(outdir, exist_ok=True)
    png = os.path.join(outdir, name + ".png")
    plate.save(png, optimize=True)
    plate.resize((2000, 1333), Image.LANCZOS).save(os.path.join(outdir, name + ".jpg"), quality=90, optimize=True)
    return png


def contact_sheet(paths, out):
    cols = 5
    tw, th = 900, 600
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 20, rows * th + (rows + 1) * 20), (244, 244, 244))
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (20 + (i % cols) * (tw + 20), 20 + (i // cols) * (th + 20)))
    sheet.save(out)
    return out


def main(keys):
    made = []
    for abbr in keys or ["lotb", "dmf", "cmp"]:
        project = SPECS[abbr]
        base = os.path.join(ROOT, "source", project["slug"], "diagrams")
        for P in project["plates"]:
            cap = os.path.join(base, "capture", "%s-%s-%s.png" % (abbr, P["id"], P["key"]))
            if os.path.exists(cap):
                made.append(compose(abbr, P, project, os.path.join(base, "capture"), base))
                print("plate", made[-1])
    if made:
        print("sheet", contact_sheet(made, os.path.join(ROOT, "source", "diagrams-contact-sheet.png")))


if __name__ == "__main__":
    main(sys.argv[1:])
