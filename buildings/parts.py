"""Building parts that A, G and I share, on top of the small geometry kit of Building F (../building-f/kit.py)."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'building-f'))
from kit import Soup, Path, wall, strip, flat, block, bar, tank, lin, noise, tone      # noqa: F401


class Face:
    """a straight facade: a start point, a direction and the outside on the right. s runs along it, o points out."""

    def __init__(self, a, b):
        self.a, self.L = np.array(a, float), math.dist(a, b)
        self.t = (np.array(b, float) - self.a) / self.L
        self.n = np.array((self.t[1], -self.t[0]))

    def __call__(self, s, z, o=0.):
        p = self.a + self.t * s + self.n * o
        return float(p[0]), float(p[1]), float(z)


def run(so, F, s0, s1, prof, col, mat='plain', step=4.5, uneven=.03):
    """one folded band along a facade: prof is a list of (out, z), walked so that the visible side is on the outside"""
    isl, n = so.island(), max(1, math.ceil((s1 - s0) / step))
    v = [0.]
    for p, q in zip(prof, prof[1:]):
        v.append(v[-1] + math.dist(p, q))
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        for j, (p, q) in enumerate(zip(prof, prof[1:])):
            pts = [F(a, p[1], p[0]), F(b, p[1], p[0]), F(b, q[1], q[0]), F(a, q[1], q[0])]
            u = [(a, v[j]), (b, v[j]), (b, v[j + 1]), (a, v[j + 1])]
            so.face(pts, u, isl, u, mat, [tone(col, x, uneven) for x in pts])


def sheet(so, F, s0, s1, z0, z1, o, col, mat='plain', unit=None, phase=(0., 0.), step=4.5, uneven=.04):
    """a flat piece of facade; with unit=(w, h) one repeat of the surface picture covers w by h metres, counted from the phase"""
    isl, n = so.island(), max(1, math.ceil((s1 - s0) / step))
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        pts = [F(a, z0, o), F(b, z0, o), F(b, z1, o), F(a, z1, o)]
        u = [(a, z0), (b, z0), (b, z1), (a, z1)]
        w = [((x - phase[0]) / unit[0], (y - phase[1]) / unit[1]) for x, y in u] if unit else u
        so.face(pts, u, isl, w, mat, [tone(col, p, uneven) for p in pts])


def rect(so, F, s0, s1, z0, z1, o, col):
    """a small flat piece whose light is kept in its corners"""
    so.face([F(s0, z0, o), F(s1, z0, o), F(s1, z1, o), F(s0, z1, o)], mat='small', col=col)


def post(so, F, s, w, z0, z1, o0, o1, col, parts=1):
    """an upright: front and both sides"""
    for k in range(parts):
        a, b = z0 + (z1 - z0) * k / parts, z0 + (z1 - z0) * (k + 1) / parts
        for p, q in (((s - w / 2, o0), (s - w / 2, o1)), ((s - w / 2, o1), (s + w / 2, o1)), ((s + w / 2, o1), (s + w / 2, o0))):
            so.face([F(p[0], a, p[1]), F(q[0], a, q[1]), F(q[0], b, q[1]), F(p[0], b, p[1])], mat='small', col=col)


def pane(glass, F, s0, s1, z0, z1, o, kind='room'):
    glass.append(dict(a=F(s0, 0, o)[:2], b=F(s1, 0, o)[:2], z0=z0, z1=z1, kind=kind))


def frame(so, F, s0, s1, z0, z1, o, w, col, up=(), across=()):
    """a window frame seen from the front: border, uprights and cross bars"""
    for a, b, c, d in ((s0, s1, z0, z0 + w), (s0, s1, z1 - w, z1), (s0, s0 + w, z0 + w, z1 - w), (s1 - w, s1, z0 + w, z1 - w)):
        rect(so, F, a, b, c, d, o, col)
    for u in up:
        rect(so, F, u - w * .4, u + w * .4, z0 + w, z1 - w, o, col)
    for c in across:
        rect(so, F, s0 + w, s1 - w, c - w * .4, c + w * .4, o, col)


def window(so, glass, F, s0, s1, z0, z1, col, o=.0, up=0, across=(), w=.07, kind='room'):
    """a window set on a wall: glass just in front of the wall and a frame just in front of the glass"""
    pane(glass, F, s0, s1, z0, z1, o + .02, kind)
    frame(so, F, s0, s1, z0, z1, o + .05, w, col, [s0 + (s1 - s0) * (i + 1) / (up + 1) for i in range(up)], across)


def rail(so, P, Q, h=.95, col=(.8, .8, .82), gap=2.4, lines=4, t=.045):
    """a steel rail between two floor points, level or sloping"""
    P, Q = np.array(P, float), np.array(Q, float)
    n = max(1, round(math.dist(P, Q) / gap))
    for k in range(lines):
        z = np.array((0, 0, h * (k + 1) / lines))
        w = t * (1.5 if k == lines - 1 else .7)
        bar(so, P + z, Q + z, w, w, col, ends=False, parts=n)
    for i in range(n + 1):
        x = P + (Q - P) * i / n
        bar(so, x, x + (0, 0, h), t, t, col, up=(1, 0, 0), ends=False)


def flight(so, P, Q, across, width, col, thick=.22):
    """a straight stair between two points on one edge; across is the direction of its width. Real steps on top, a sloping underside"""
    P, Q, A = np.array(P, float), np.array(Q, float), np.array((*across, 0), float) * width
    if P[2] > Q[2]:
        P, Q = Q, P
    n = max(2, round((Q[2] - P[2]) / .17))
    d = np.array((*(Q - P)[:2], 0)) / n
    r = np.array((0, 0, (Q[2] - P[2]) / n))
    flip = np.cross(d, A)[2] < 0

    def f(q):
        so.face(q[::-1] if flip else q, mat='small', col=col)
    for i in range(n):
        a = P + (d + r) * i
        f([a, a + A, a + A + r, a + r][::-1])
        f([a + r, a + r + d, a + r + d + A, a + r + A])
    dz = np.array((0, 0, -thick))
    k = 3
    for i in range(k):
        a, b = P + (Q - P) * i / k, P + (Q - P) * (i + 1) / k
        f([a + dz, a + dz + A, b + dz + A, b + dz])
        f([a + dz, b + dz, b + r, a + r])
        f([a + dz + A, a + r + A, b + r + A, b + dz + A])


def screen(so, glass, F, L, z0, row, rows, storey, storeys, C, s0=0., pw=2.25, windows=lambda k: (1.125, 6.75), depth=.24, skip=(), only=None, posts=.13, band=.14, reset=True, grid=None):
    """The louvred wall of A and I: rows of boxes with slats, every second row moved by half a box, and a window in every third box of the
    middle row. windows(k) gives, for storey k, where the first window starts and how far to the next.
    skip: stretches (a, b) left open; only: the lowest height that is drawn; grid: where the boxes are counted from, when not from s0."""
    grid = s0 if grid is None else grid
    spans = []
    a = s0
    for p, q in sorted(skip):
        spans.append((a, p))
        a = q
    spans.append((a, L))
    lines = []
    for k in range(storeys):
        zk = z0 + k * storey
        for r in range(rows):
            lo = zk + r * row
            hi = zk + (r + 1) * row if r < rows - 1 or rows * row > storey - .2 else zk + rows * row
            if only and hi < only:
                continue
            idx = r if reset else k * rows + r
            half = idx % 2 == 1
            f, step = windows(k)
            W = []
            if r == rows // 2:
                s = grid + f
                while s + pw < L + .01:
                    W.append(s)
                    s += step
            for a, b in spans:
                sheet(so, F, a, b, lo, hi, -depth, C['slat'], 'louvre', (pw, row), (grid + (pw / 2 if half else 0), lo))
                s = grid + (pw / 2 if half else 0)
                while s < b + .01:
                    if a - .01 <= s:
                        post(so, F, min(max(s, a + posts / 2), b - posts / 2), posts, lo + band / 2, hi - band / 2, -depth, 0, C['frame'])
                    s += pw
                for w in W:
                    if a - .01 <= w and w + pw < b + .01:
                        x0, x1 = w + posts / 2, w + pw - posts / 2
                        pane(glass, F, x0, x1, lo + band / 2, hi - band / 2, -.05)
                        frame(so, F, x0, x1, lo + band / 2, hi - band / 2, -.02, .06, C['sash'])
            lines.append((lo, hi))
        if rows * row < storey - .2:
            lines.append((zk + rows * row, zk + storey))
    # the flat bands between the rows
    edges = sorted({round(v, 3) for l in lines for v in l})
    for a, b in spans:
        for i, z in enumerate(edges):
            thick = [e for e in edges if 0 < e - z < storey / rows - .5]
            if any(0 < z - e < storey / rows - .5 for e in edges):
                continue
            t = thick[0] if thick else z
            run(so, F, a, b, [(-depth, z - band / 2), (0, z - band / 2), (0, t + band / 2), (-depth, t + band / 2)], C['frame'])
