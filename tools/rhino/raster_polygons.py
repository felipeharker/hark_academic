# -*- coding: utf-8 -*-
"""
Raster to polygons, with numpy and Pillow only: masks of a board image
become outlines (with holes) that a model can extrude. Used by
extract_dmf.py, where the master plan exists only as a picture.

    comps = components(mask, min_px=150)          # list of boolean masks + bbox
    loops = trace(mask_of_one_component)          # closed pixel-edge loops
    poly  = simplify(loop, eps=1.2)               # Douglas-Peucker
"""
import numpy as np


def shift_or(m, r):
    """Binary dilation by a square of radius r."""
    out = m.copy()
    H, W = m.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx == 0 and dy == 0:
                continue
            ys = slice(max(dy, 0), H + min(dy, 0))
            yd = slice(max(-dy, 0), H + min(-dy, 0))
            xs = slice(max(dx, 0), W + min(dx, 0))
            xd = slice(max(-dx, 0), W + min(-dx, 0))
            out[yd, xd] |= m[ys, xs]
    return out


def dilate(m, r):
    return shift_or(m, r) if r > 0 else m.copy()


def erode(m, r):
    return ~shift_or(~m, r) if r > 0 else m.copy()


def close(m, r):
    return erode(dilate(m, r), r)


def open_(m, r):
    return dilate(erode(m, r), r)


def components(mask, min_px=1):
    """8-connected components: [(ys, xs, bbox)], largest first."""
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    out = []
    ys0, xs0 = np.nonzero(mask)
    n = 0
    for y0, x0 in zip(ys0, xs0):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        pys, pxs = [], []
        while stack:
            y, x = stack.pop()
            pys.append(y)
            pxs.append(x)
            for dy in (-1, 0, 1):
                yy = y + dy
                if yy < 0 or yy >= H:
                    continue
                for dx in (-1, 0, 1):
                    xx = x + dx
                    if xx < 0 or xx >= W or lab[yy, xx] or not mask[yy, xx]:
                        continue
                    lab[yy, xx] = n
                    stack.append((yy, xx))
        if len(pys) >= min_px:
            pys = np.array(pys)
            pxs = np.array(pxs)
            out.append((pys, pxs, (pxs.min(), pys.min(), pxs.max(), pys.max())))
    out.sort(key=lambda c: -len(c[0]))
    return out


def trace(sub):
    """Closed loops along the pixel edges of a boolean array `sub`, in its
    own pixel corner coordinates (x right, y down). Outer boundaries run
    one way and holes the other; returns [[(x, y), ...], ...]."""
    H, W = sub.shape
    p = np.zeros((H + 2, W + 2), bool)
    p[1:-1, 1:-1] = sub
    nxt = {}
    # directed edges with the filled pixel on the right (y down)
    ys, xs = np.nonzero(p)
    for y, x in zip(ys, xs):
        if not p[y - 1, x]:
            nxt.setdefault((x, y), []).append((x + 1, y))         # top edge, going right
        if not p[y + 1, x]:
            nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))  # bottom edge, going left
        if not p[y, x - 1]:
            nxt.setdefault((x, y + 1), []).append((x, y))          # left edge, going up
        if not p[y, x + 1]:
            nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))  # right edge, going down
    loops = []
    while nxt:
        start = next(iter(nxt))
        loop = [start]
        cur = start
        prev_dir = None
        while True:
            outs = nxt.get(cur)
            if not outs:
                break
            if len(outs) > 1 and prev_dir is not None:
                # at a pinch, turn right first (keeps loops separate)
                def turn(o):
                    d = (o[0] - cur[0], o[1] - cur[1])
                    cross = prev_dir[0] * d[1] - prev_dir[1] * d[0]
                    return -cross
                outs.sort(key=turn)
            nx = outs.pop(0)
            if not outs:
                del nxt[cur]
            prev_dir = (nx[0] - cur[0], nx[1] - cur[1])
            cur = nx
            if cur == start:
                break
            loop.append(cur)
        if len(loop) >= 4:
            loops.append([(x - 1, y - 1) for x, y in loop])
    return loops


def simplify(pts, eps):
    """Douglas-Peucker on a closed loop; returns a closed list."""
    if len(pts) < 4:
        return pts
    # start from the point farthest from the first, so the split is stable
    a = np.array(pts, float)
    i0 = 0
    i1 = int(np.argmax(((a - a[0]) ** 2).sum(1)))

    def dp(seq):
        if len(seq) < 3:
            return seq
        s, e = np.array(seq[0], float), np.array(seq[-1], float)
        v = e - s
        L = np.hypot(*v)
        best, bi = -1, 0
        for k in range(1, len(seq) - 1):
            q = np.array(seq[k], float) - s
            d = abs(v[0] * q[1] - v[1] * q[0]) / L if L > 0 else np.hypot(*q)
            if d > best:
                best, bi = d, k
        if best <= eps:
            return [seq[0], seq[-1]]
        left = dp(seq[:bi + 1])
        right = dp(seq[bi:])
        return left[:-1] + right
    first = pts[i0:i1 + 1]
    second = pts[i1:] + pts[:1]
    out = dp(first)[:-1] + dp(second)
    return out


def area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return a / 2.0


def polygons(mask, min_px=150, eps=1.2, min_hole_px=60):
    """Every component of `mask` as (outer, [holes]) in image pixel
    coordinates, simplified."""
    res = []
    for ys, xs, (x0, y0, x1, y1) in components(mask, min_px):
        sub = np.zeros((y1 - y0 + 1, x1 - x0 + 1), bool)
        sub[ys - y0, xs - x0] = True
        loops = trace(sub)
        x0, y0 = int(x0), int(y0)
        loops = [[(int(x) + x0, int(y) + y0) for x, y in l] for l in loops]
        loops.sort(key=lambda l: -abs(area(l)))
        if not loops:
            continue
        outer = simplify(loops[0], eps)
        holes = [simplify(l, eps) for l in loops[1:] if abs(area(l)) >= min_hole_px]
        res.append(dict(outer=outer, holes=holes, px=int(len(ys)), bbox=[int(x0), int(y0), int(x1), int(y1)]))
    return res
