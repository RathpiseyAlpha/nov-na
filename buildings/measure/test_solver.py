"""Made-up building with known sizes, photographed by cameras like the real ones. The 95 % ranges must hold the truth about 95 % of the time."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np, sys
from multiprocessing import Pool
from solver import *
TRUE = dict(FX0=-26.2, BAY=4.5, YF=-9.1, YG=-7.7, YB=-6.3, XE=9.8, BASE=.15, SLAB=4.1, SOF=11.85, TALL=16.6)
CAMS = dict(front=((1, -36, 1.6, 1.55, .1, .005, 808, 400, 230, -.03), 800, 400), wide=((-1, -50, 1.7, 1.54, .07, -.004, 1500, 660, 390, -.02), 1700, 700), along=((-2, -27, 1.6, .9, .13, .01, 647, 400, 260, -.05), 800, 400))


def make(rng, lens):
    h = [k for k in TRUE]; sig = dict(FX0=2, BAY=.5, YF=1.5, YG=1.5, YB=1.5, XE=2, BASE=.5, SLAB=2, SOF=3, TALL=4)
    T = np.array([TRUE[k] for k in h]); b = Building({k: (TRUE[k] + rng.normal() * sig[k], sig[k]) for k in h})
    pts = [(f'FX0+{i}*BAY', 'YF', z) for i in range(0, 14) for z in ('BASE', 'SLAB', 'SOF')] + [(f'FX0+{i}*BAY', 'YG', 'SOF') for i in range(1, 14, 2)] + [('XE', 'YB', 'TALL'), ('FX0', 'YB', 'TALL'), ('FX0+3*BAY', 'YB', 'TALL')]
    for n, (c, W, H) in CAMS.items():
        c = np.array(c, float); s0 = np.array([6, 6, .2, .08, .05, .02, c[6] * .015 if lens else c[6] * .3, 4, 60, .04])
        b.photo(n, c + rng.normal(size=10) * s0 * np.array([1] * 7 + [1, 1, 0]), s0)
        for P in pts:
            A = b._pt(P); X = A[0] + A[1] @ T; u, z = project(c, X[None]); u = u[0]
            if z[0] < 3 or not (0 < u[0] < W and 0 < u[1] < H) or rng.random() < .3: continue
            u = u + rng.normal(size=2) * np.hypot(.7, .03 * c[6] / z[0]) + (rng.normal(size=2) * 12 if rng.random() < .03 else 0)
            b.point(n, P, u, px=.7)
    lean = (-.35, .21); b.photo('sat', (*(np.array(lean) + rng.normal(size=2) * .01), 0, 0), (.01, .01, 1e-4, 1e-4), True)
    for P, Q in ((('FX0', 'YF', 'SOF'), ('FX0+16*BAY', 'YF', 'SOF')), (('FX0', 'YF', 'SOF'), ('FX0', 'YB', 'SOF')), (('FX0+16*BAY', 'YF', 'SOF'), ('FX0+16*BAY', 'YB', 'SOF')), (('XE', 'YB', 'TALL'), ('XE', '-YB', 'TALL')), (('FX0', 'YB', 'TALL'), ('XE', 'YB', 'TALL'))):
        A, B = b._pt(P), b._pt(Q); p, q = (project_sat(np.r_[lean, 0, 0], (a[0] + a[1] @ T)[None])[0][0] for a in (A, B)); d = (q - p) / np.hypot(*(q - p)); o = rng.normal() * .2
        b.edge('sat', P, Q, [p + (q - p) * t + np.array([-d[1], d[0]]) * o for t in (.3, .7)], px=.2, m=0)
    return b


def one(a):
    s, lens = a; b = make(np.random.default_rng(s), lens).solve().errors()
    t = b.table(); q = {k: (t[k][0] - TRUE[k], t[k][1]) for k in TRUE}
    for n, e in (('SLAB-BASE', 3.95), ('SOF-BASE', 11.7), ('TALL-BASE', 16.45), ('YB-YF', 2.8)): v = b.value(n); q[n] = (v[0] - e, v[1])
    return q


if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    with Pool(6) as P:
        for lens in (True, False):
            R = P.map(one, [(s, lens) for s in range(N)], 2)
            print('lens known' if lens else 'lens unknown', '| truth inside the 95 % range:', f'{np.mean([abs(v[0]) < v[1] for q in R for v in q.values()]):.1%}')
            for k in R[0]: d, e = np.array([q[k] for q in R]).T; print(f'   {k:10s} inside {np.mean(abs(d) < e):4.0%}  middle error {np.median(abs(d)):.3f} m  range given {np.median(e):.3f} m')
