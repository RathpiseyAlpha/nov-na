"""Measures a building from several photos and a satellite picture at once.

Unknown: the sizes of the building, and for every photo the camera (place, direction, tilt, roll, lens).
Known:   readings. A point (a corner seen at a pixel) or an edge (a pixel that lies somewhere on a straight edge of the building).
Every size gets an error range (95 %) that counts reading errors, lens, camera place and the errors of the satellite picture together.

Coordinates are written as text with the names of the sizes, e.g. ('FX0+6*BAY', 'YC', 'BASE'), and must be linear in them.
Campus metres: x east, y north, z up. Pixels: u right, v down, in the full original photo.
"""
import numpy as np

CAM = ('px', 'py', 'pz', 'yaw', 'pitch', 'roll', 'f', 'cx', 'cy', 'k1')


def project(c, P):
    """photo camera -> pixels, and the distance in front of the camera"""
    d = P - c[:3]; cy, sy, cp, sp = np.cos(c[3]), np.sin(c[3]), np.cos(c[4]), np.sin(c[4])
    fw = d[:, 0] * cy + d[:, 1] * sy; r = d[:, 0] * sy - d[:, 1] * cy
    z = fw * cp + d[:, 2] * sp; up = -fw * sp + d[:, 2] * cp; zz = np.where(z < .3, .3, z)
    a, b = r / zz, -up / zz; R = c[5]; a, b = a * np.cos(R) - b * np.sin(R), a * np.sin(R) + b * np.cos(R)
    q = 1 + c[9] * (a * a + b * b)
    return np.c_[c[7] + c[6] * a * q, c[8] + c[6] * b * q], z


def straighten(c, U):
    """pixels -> where they would be without the bending of the lens"""
    a = (U - c[7:9]) / c[6]; b = a.copy()
    for _ in range(6): b = a / (1 + c[9] * (b * b).sum(1))[:, None]
    return b


def project_sat(c, P):
    """satellite: flat map plus the lean of high things. c: lean x, lean y, shift x, shift y (metres)"""
    return np.c_[P[:, 0] + c[0] * P[:, 2] + c[2], P[:, 1] + c[1] * P[:, 2] + c[3]], np.ones(len(P))


class Building:
    def __init__(self, sizes):
        """sizes: name -> (first guess, how far it may be off (1 sigma)). Keep the second number wide: it is not a measurement."""
        self.names = list(sizes); self.g0 = np.array([sizes[n][0] for n in self.names], float); self.gs = np.array([sizes[n][1] for n in self.names], float)
        self.photos = {}; self.obs = []; self.ties = []

    def photo(self, name, start, sigma, sat=False):
        self.photos[name] = (np.array(start, float), np.array(sigma, float), sat)

    def _lin(self, t):
        """text -> constant and factor of every size"""
        if not isinstance(t, str): return float(t), np.zeros(len(self.names))
        code = compile(t, t, 'eval'); ev = lambda v: float(eval(code, {}, dict(zip(self.names, v))))
        z = np.zeros(len(self.names)); c = ev(z); m = np.array([ev(e) - c for e in np.eye(len(z))])
        t2 = self.g0 * 1.7 + .3; assert abs(ev(t2) - c - m @ t2) < 1e-6, ('not linear', t)
        return c, m

    def _pt(self, P):
        q = [self._lin(t) for t in P]; return np.array([a[0] for a in q]), np.array([a[1] for a in q])

    def point(self, photo, P, uv, px=1., m=.03, tag=''):
        """px: error of the reading in pixels. m: how well the drawn corner stands for the real one, in metres"""
        self.obs.append(dict(photo=photo, A=self._pt(P), B=None, uv=np.array(uv, float), px=px, m=m, tag=tag or str(P)))

    def edge(self, photo, P, Q, uvs, px=1., m=.03, tag=''):
        """several pixels on one edge P-Q. Together they count as one or two readings, not as many"""
        A, B = self._pt(P), self._pt(Q); n = max(1., (len(uvs) / 2.) ** .5)
        for uv in uvs: self.obs.append(dict(photo=photo, A=A, B=B, uv=np.array(uv, float), px=px * n, m=m * n, tag=tag or f'{P}-{Q}'))

    def tie(self, text, value, sigma):
        """an outside fact, e.g. a taped length"""
        c, m = self._lin(text); self.ties.append((c, m, value, sigma, text))

    # ------------------------------------------------------------------ putting it together
    def pack(self, skip=()):
        self.use = [n for n in self.photos if n not in skip and any(o['photo'] == n for o in self.obs)]
        self.groups = []; k = len(self.names)
        for n in self.use:
            O = [o for o in self.obs if o['photo'] == n]; w = len(self.photos[n][0])
            z = lambda i, key: np.array([o[key][i] for o in O])
            isE = np.array([o['B'] is not None for o in O]); B0 = np.array([(o['B'] or o['A'])[0] for o in O]); B1 = np.array([(o['B'] or o['A'])[1] for o in O])
            self.groups.append(dict(name=n, O=O, sl=slice(k, k + w), sat=self.photos[n][2], A0=z(0, 'A'), A1=z(1, 'A'), B0=B0, B1=B1, E=isE, U=np.array([o['uv'] for o in O]), px=np.array([o['px'] for o in O]), m=np.array([o['m'] for o in O]))); k += w
        self.x0 = np.r_[self.g0, np.concatenate([self.photos[n][0] for n in self.use])]; self.sg = np.r_[self.gs, np.concatenate([self.photos[n][1] for n in self.use])]

    def off(self, x, g):
        """raw misses in pixels (satellite: metres) for one photo, two numbers per reading, and the size of one metre there"""
        h, c = x[:len(self.names)], x[g['sl']]; A = g['A0'] + g['A1'] @ h
        pr = project_sat if g['sat'] else project; a, za = pr(c, A); r = np.zeros((len(A), 2)); E = g['E']
        r[~E] = (a - g['U'])[~E]; s = np.ones(len(A)) if g['sat'] else c[6] / np.maximum(za, .3)
        if E.any():
            B = (g['B0'] + g['B1'] @ h)[E]; AE = A[E]
            if g['sat']: p, q, u, k = pr(c, AE)[0], pr(c, B)[0], g['U'][E], 1.
            else:
                c0 = c.copy(); c0[6:10] = 1, 0, 0, 0; p, q, u, k = project(c0, AE)[0], project(c0, B)[0], straighten(c, g['U'][E]), c[6]
            d = q - p; L = np.hypot(*d.T); w = u - p; r[E, 0] = (d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0]) / L * k
            if not g['sat']: t = np.clip((w * d).sum(1) / L**2, 0, 1)[:, None]; s[E] = c[6] / np.maximum(project(c, AE + (B - AE) * t)[1], .3)
        return r, s, za

    def res(self, x, robust=True, raw=False):
        out = []
        for g in self.groups:
            r, s, _ = self.off(x, g); sig = np.hypot(g['px'], g['m'] * s); r = r / sig[:, None]
            if robust: n = np.hypot(*r.T) + 1e-9; r = r * np.where(n > 2.5, np.sqrt(np.maximum(5 * n - 6.25, 0)) / n, 1)[:, None]    # a wrong reading may not pull hard
            out.append(r.ravel())
        for c, m, v, s, _ in self.ties: out.append(np.array([(c + m @ x[:len(m)] - v) / s]))
        out = np.concatenate(out); return out if raw else np.r_[out, (x - self.x0) / self.sg]

    def jac(self, f, x, r):
        J = np.empty((len(r), len(x)))
        for i in range(len(x)): y = x.copy(); e = self.sg[i] * 1e-5; y[i] += e; J[:, i] = (f(y) - r) / e
        return J

    def solve(self, x=None, skip=(), rounds=120):
        self.pack(skip); x = self.x0.copy() if x is None else x.copy(); f = self.res; r = f(x); c = r @ r; lam = 1e-2
        for _ in range(rounds):
            J = self.jac(f, x, r) * self.sg; A = J.T @ J; g = J.T @ r; ok = False
            for _ in range(14):
                d = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g) * self.sg; q = f(x + d); k = q @ q
                if k < c: ok = True; break
                lam *= 4
            if not ok: break
            stop = c - k < 1e-7 * c; x, r, c = x + d, q, k; lam = max(lam / 6, 1e-10)
            if stop: break
        self.x, self.cost = x, c; return self

    def errors(self):
        """covariance of everything. The ranges grow when the fit is worse than the assumed reading errors, and never shrink"""
        f = lambda y: self.res(y); r = f(self.x); J = self.jac(f, self.x, r) * self.sg; H = J.T @ J; n = len(r) - len(self.x)
        rows = sum((~g['E']).sum() * 2 + g['E'].sum() for g in self.groups) + len(self.ties); m = r[:n]; dof = max(1, rows - np.trace(np.linalg.solve(H, J[:n].T @ J[:n])))
        self.k = max(1., float(m @ m) / dof) ** .5; C = np.linalg.inv(H) * self.sg[:, None] * self.sg[None]; self.C = C * self.k**2; return self

    def table(self):
        """name -> value, 95 % range, how much of the answer is only the first guess (0..1)"""
        n = len(self.names); s = np.sqrt(np.diag(self.C))[:n]; return {k: (float(self.x[i]), float(1.96 * s[i]), float(min(1, (s[i] / self.k / self.gs[i])**2))) for i, k in enumerate(self.names)}

    def value(self, text):
        c, m = self._lin(text); n = len(m); return float(c + m @ self.x[:n]), float(1.96 * (m @ self.C[:n, :n] @ m) ** .5)

    def cam(self, name):
        g = next(g for g in self.groups if g['name'] == name); return self.x[g['sl']]

    def report(self, worst=6):
        print(f'fit: readings miss {self.k:.2f} x as much as assumed')
        for k, (v, e, p) in self.table().items(): print(f'  {k:10s}{v:9.3f} +/- {e:.3f}' + ('   NOT MEASURED, mostly the first guess' if p > .25 else ''))
        for g in self.groups:
            r, s, z = self.off(self.x, g); n = np.hypot(*r.T); sig = np.hypot(g['px'], g['m'] * s); q = n / sig; c = self.x[g['sl']]; e = np.sqrt(np.diag(self.C))[g['sl']] * 1.96
            assert (z > .3).all(), ('behind the camera', g['name'])
            print(f" {g['name']:10s} readings {len(n):3d}, typical miss {np.sqrt((n**2).mean()):.2f}" + (' m' if g['sat'] else f' px = {np.sqrt(((n / s)**2).mean()):.3f} m') + '  camera ' + ' '.join(f'{a}={b:.3f}({d:.3f})' for a, b, d in zip(('leanx', 'leany', 'dx', 'dy') if g['sat'] else CAM, c, e)))
            for i in np.argsort(-q)[:worst]:
                if q[i] > 2.5: print(f"      far off: {g['O'][i]['tag'][:70]} miss {n[i]:.1f} px, {n[i] / s[i]:.2f} m, {q[i]:.1f} sigma")
