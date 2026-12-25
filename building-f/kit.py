"""Small geometry kit for the Blender buildings. Plan coordinates are the campus grid: x east, y north, z up, in metres.

Three kinds of surface:
  matte  walls, roofs, ledges. Light is stored in a picture (second UV set, one island per flat or curved strip)
  small  rails, fins, frames, tanks. Light is stored in the corner colours
  glass  windows. Reflections are drawn live
Every wall path runs with the outside on its right.
"""
import math
import numpy as np

COL = {}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return tuple(out)


def noise(x, y, z=0., s=1.):
    """soft value noise, -1 to 1"""
    x, y, z = x * s + 31.7, y * s + 11.3, z * s + 5.1
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = (t * t * (3 - 2 * t) for t in (fx, fy, fz))

    def h(a, b, c):
        n = (a * 374761393 + b * 668265263 + c * 2147483647) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
    v = 0
    for a, wa in ((0, 1 - fx), (1, fx)):
        for b, wb in ((0, 1 - fy), (1, fy)):
            for c, wc in ((0, 1 - fz), (1, fz)):
                v += wa * wb * wc * h(ix + a, iy + b, iz + c)
    return v


class Soup:
    """faces with their own corners: position, texture place (metres), light place (metres + island), colour, material"""

    def __init__(self):
        self.faces = []
        self.n = 0

    def island(self):
        self.n += 1
        return self.n - 1

    def face(self, pts, uv1=None, isl=0, uv0=None, mat='plain', col=(1, 1, 1)):
        cols = col if isinstance(col[0], (tuple, list, np.ndarray)) else [col] * len(pts)
        self.faces.append(dict(p=[tuple(map(float, p)) for p in pts], u1=uv1 or [(0, 0)] * len(pts), i=isl, u0=uv0 or uv1 or [(0, 0)] * len(pts), m=mat, c=cols))


class Path:
    def __init__(self, pts, closed=False):
        self.p = [tuple(p) for p in pts] + ([tuple(pts[0])] if closed else [])
        self.s = [0.]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.L = self.s[-1]

    def at(self, s):
        s = min(max(s, 0), self.L)
        i = 0
        while i < len(self.s) - 2 and self.s[i + 1] < s - 1e-9:
            i += 1
        a, b = self.p[i], self.p[i + 1]
        t = (s - self.s[i]) / ((self.s[i + 1] - self.s[i]) or 1)
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def out(self, s0, s1=None):
        """direction to the outside, over a stretch of wall"""
        a, b = self.at(s0), self.at(s0 + .01 if s1 is None else s1)
        if s1 is None and s0 + .01 > self.L:
            a, b = self.at(s0 - .01), self.at(s0)
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        return (b[1] - a[1]) / l, -(b[0] - a[0]) / l

    def near(self, x, y):
        """length along the path of the point nearest to x, y"""
        best = (1e9, 0)
        for i, (a, b) in enumerate(zip(self.p, self.p[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            q = dx * dx + dy * dy or 1
            t = min(1, max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / q))
            d = math.hypot(a[0] + dx * t - x, a[1] + dy * t - y)
            if d < best[0]:
                best = (d, self.s[i] + t * math.sqrt(q))
        return best[1]


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def cuts(vals, lo, hi, eps=1e-4):
    out = []
    for v in sorted(vals):
        if lo - eps <= v <= hi + eps and (not out or v - out[-1] > eps):
            out.append(min(max(v, lo), hi))
    return out


def tone(col, p, amount=.05, foot=0.):
    """a little unevenness, and walls slightly darker near the ground"""
    k = 1 + amount * (.6 * noise(*p, s=.45) + .4 * noise(*p, s=1.7))
    if foot:
        k *= 1 - foot * max(0, 1 - p[2] / 1.2)
    return tuple(min(1, c * k) for c in col)


def wall(so, path, z0, z1, col, holes=(), mat='plain', depth=.22, step=4., foot=0., zextra=()):
    """a wall along a path with real openings; returns the openings with their inner plane"""
    S = [0, path.L] + path.s + [v for h in holes for v in (h['s0'], h['s1'])]
    Z = [z0, z1] + list(zextra) + [v for h in holes for v in (h['z0'], h['z1'])]
    base = cuts(S, 0, path.L)
    extra = []
    for a, b in zip(base, base[1:]):
        n = max(1, math.ceil((b - a) / step))
        extra += [a + (b - a) * i / n for i in range(1, n)]
    S, Z = cuts(base + extra, 0, path.L), cuts(Z, z0, z1)
    isl = so.island()
    P = [path.at(s) for s in S]
    for i in range(len(S) - 1):
        for j in range(len(Z) - 1):
            sm, zm = (S[i] + S[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if any(h['s0'] < sm < h['s1'] and h['z0'] < zm < h['z1'] for h in holes):
                continue
            q = [(*P[i], Z[j]), (*P[i + 1], Z[j]), (*P[i + 1], Z[j + 1]), (*P[i], Z[j + 1])]
            u = [(S[i], Z[j]), (S[i + 1], Z[j]), (S[i + 1], Z[j + 1]), (S[i], Z[j + 1])]
            so.face(q, u, isl, u, mat, [tone(col, p, .05, foot) for p in q])
    for h in holes:
        n = path.out(h['s0'], h['s1'])
        d = h.get('depth', depth)
        a, b = path.at(h['s0']), path.at(h['s1'])
        ai, bi = (a[0] - n[0] * d, a[1] - n[1] * d), (b[0] - n[0] * d, b[1] - n[1] * d)
        h.update(a=ai, b=bi, n=n)
        w, t = h['s1'] - h['s0'], h['z1'] - h['z0']
        isl2 = so.island()
        k = 0
        for q, l in (([(*a, h['z0']), (*b, h['z0']), (*bi, h['z0']), (*ai, h['z0'])], w), ([(*b, h['z0']), (*b, h['z1']), (*bi, h['z1']), (*bi, h['z0'])], t),
                     ([(*b, h['z1']), (*a, h['z1']), (*ai, h['z1']), (*bi, h['z1'])], w), ([(*a, h['z1']), (*a, h['z0']), (*ai, h['z0']), (*ai, h['z1'])], t)):
            so.face(q, [(k, 0), (k + l, 0), (k + l, d), (k, d)], isl2, None, 'plain', tuple(c * .97 for c in col))
            k += l
    return holes


def strip(so, A, B, col, mat='plain', uneven=.05):
    """a band between two lines of 3D points; the visible side is up when A is on the right of the walking direction"""
    isl = so.island()
    k = 0
    for i in range(len(A) - 1):
        l = max(math.dist(A[i], A[i + 1]), math.dist(B[i], B[i + 1]), 1e-3)
        n = max(1, math.ceil(l / 4))
        w0, w1 = math.dist(A[i], B[i]), math.dist(A[i + 1], B[i + 1])
        for j in range(n):
            t0, t1 = j / n, (j + 1) / n
            m = lambda p, q, t: tuple(p[c] + (q[c] - p[c]) * t for c in range(3))
            q = [m(A[i], A[i + 1], t0), m(A[i], A[i + 1], t1), m(B[i], B[i + 1], t1), m(B[i], B[i + 1], t0)]
            if math.dist(q[0], q[3]) < 1e-4 and math.dist(q[1], q[2]) < 1e-4:
                continue
            u = [(k + l * t0, 0), (k + l * t1, 0), (k + l * t1, w0 + (w1 - w0) * t1), (k + l * t0, w0 + (w1 - w0) * t0)]
            so.face(q, u, isl, u, mat, [tone(col, p, uneven) for p in q])
        k += l


def flat(so, poly, z, col, mat='plain', cell=2., uneven=.05, up=True, height=None):
    """a flat floor or roof of any outline, with enough points inside for uneven colour"""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    P = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        n = max(1, round(math.dist(a, b) / cell))
        P += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]

    def inside(x, y):
        c = False
        for a, b in zip(poly, poly[1:] + poly[:1]):
            if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                c = not c
        return c

    def gap(x, y):
        d = 1e9
        for a, b in zip(poly, poly[1:] + poly[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = min(1, max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1)))
            d = min(d, math.hypot(a[0] + dx * t - x, a[1] + dy * t - y))
        return d
    E = [(i, (i + 1) % len(P)) for i in range(len(P))]
    y = min(ys) + cell / 2
    row = 0
    while y < max(ys):
        x = min(xs) + cell / 2 + (row % 2) * cell / 2
        while x < max(xs):
            if inside(x, y) and gap(x, y) > cell * .45:
                P.append((x, y))
            x += cell
        y += cell * .87
        row += 1
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in P], E, [], 1, 1e-5)
    isl = so.island()
    zz = height or (lambda x, y: z)
    for t in f:
        q = [v[i] for i in t]
        A = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0])
        if (A > 0) != up:
            q = q[::-1]
        u = [(p[0], p[1]) for p in q]
        so.face([(p[0], p[1], zz(p[0], p[1])) for p in q], u, isl, u, mat, [tone(col, (p[0], p[1], z), uneven) for p in q])


def block(so, x0, y0, x1, y1, z0, z1, col, top=None, bottom=False, turn=0., mat='plain', topmat=None, step=4.):
    """a box; for the matte kind each side is its own island"""
    cx, cy, c, s = (x0 + x1) / 2, (y0 + y1) / 2, math.cos(turn), math.sin(turn)
    P = [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    wall(so, Path(P, True), z0, z1, col, mat=mat, step=step)
    if top is not False:
        strip(so, [(*P[0], z1), (*P[1], z1)], [(*P[3], z1), (*P[2], z1)], top or col, topmat or mat)
    if bottom:
        strip(so, [(*P[3], z0), (*P[2], z0)], [(*P[0], z0), (*P[1], z0)], col, mat)


def bar(so, a, b, w, h, col, up=(0, 0, 1), ends=True, parts=1, skip=()):
    """a straight bar between two 3D points: w across, h along 'up'"""
    a, b, up = np.array(a, float), np.array(b, float), np.array(up, float)
    d = b - a
    d /= np.linalg.norm(d)
    r = np.cross(d, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    C = [r * w / 2 * i + u * h / 2 * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(parts):
        p, q = a + (b - a) * k / parts, a + (b - a) * (k + 1) / parts
        for i in range(4):
            if i in skip:
                continue
            j = (i + 1) % 4
            so.face([p + C[i], p + C[j], q + C[j], q + C[i]][::-1], mat='small', col=col)
    if ends:
        so.face([a + c for c in C], mat='small', col=col)
        so.face([b + c for c in C][::-1], mat='small', col=col)


def ring(so, cx, cy, r, z, t, col, n=80, a0=0., a1=360.):
    """a round rail"""
    for i in range(n):
        A, B = (math.radians(a0 + (a1 - a0) * (i + k) / n) for k in (0, 1))
        c = [(r - t / 2, z - t / 2), (r + t / 2, z - t / 2), (r + t / 2, z + t / 2), (r - t / 2, z + t / 2)]
        for j in range(4):
            (r0, h0), (r1, h1) = c[j], c[(j + 1) % 4]
            so.face([(cx + r0 * math.cos(A), cy + r0 * math.sin(A), h0), (cx + r1 * math.cos(A), cy + r1 * math.sin(A), h1), (cx + r1 * math.cos(B), cy + r1 * math.sin(B), h1), (cx + r0 * math.cos(B), cy + r0 * math.sin(B), h0)][::-1], mat='small', col=col)


def tank(so, a, b, r, col, n=14):
    """a lying steel tank with rounded ends"""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, (0, 0, 1))
    rows = [(a - d * r * .28, .0), (a - d * r * .2, .62), (a, 1.), (a + (b - a) * .33, 1.), (a + (b - a) * .335, 1.035), (a + (b - a) * .36, 1.035), (a + (b - a) * .365, 1.), (a + (b - a) * .64, 1.), (a + (b - a) * .645, 1.035), (a + (b - a) * .67, 1.035), (a + (b - a) * .675, 1.), (b, 1.), (b + d * r * .2, .62), (b + d * r * .28, .0)]
    pt = lambda c, k, i: c + (s * math.cos(2 * math.pi * i / n) + np.array((0, 0, 1)) * math.sin(2 * math.pi * i / n)) * r * k
    for (c0, k0), (c1, k1) in zip(rows, rows[1:]):
        for i in range(n):
            q = [pt(c0, k0, i), pt(c0, k0, i + 1), pt(c1, k1, i + 1), pt(c1, k1, i)]
            q = [q[0]] + q[2:] if k0 == 0 else q[:3] if k1 == 0 else q
            so.face(q[::-1], mat='steel', col=col)
