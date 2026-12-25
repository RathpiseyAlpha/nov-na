"""The Main Conference Hall (building G) of ITC as geometry, in campus coordinates (metres).

Measured: plan from the satellite picture of 4 April 2026 with the lean of the roofs taken out; heights from two photos (the east end, seen straight on,
and the north-east corner), solved together. The hall floor is one storey up, on columns; the rows of seats rise to the east.
ASSUMED marks what no source shows: the stairs on the south side repeat the north side.
"""
import math
from parts import *

XW, XE, YS, YN = 49.8, 102.6, -9.1, 29.4   # walls
BAY = 4.8
XA, XB = XW + 3 * BAY, XE - 3 * BAY        # 64.2 and 88.2: the higher middle part
YR = [-9.1, -4.05, 3.2, 7.9, 15.1, 22.3, 29.4]          # ribs of the east wall
FLOOR, BEAM, LOWN = 5.8, 6.55, 5.07        # terrace, underside of the raised hall, underside of the north bay
GRO, LED, MLED = 9.42, 12.55, 14.35        # groove, ledge, ledge of the middle part
C = {k: lin(v) for k, v in dict(wall='#e4e5ea', low='#f1f2f4', white='#f7f7f7', rib='#eceef1', metal='#c6cac5', soffit='#eceded', door='#93452a', sash='#f2f3f3', curtain='#4d5654', floor='#d6cfc0', under='#dfe0df', steel='#d5dadc', ac='#e8e8e4', dark='#3f4648', rail='#e8ebee', lattice='#f4f4f2').items()}
CY, HY = (YS + YN) / 2, 20.5


def zside(y):
    """top of the two side roofs: they curve from south to north"""
    return 17.0 - 2.65 * ((y - CY) / HY) ** 2


def zmid(x):
    """top of the middle roof: it curves from west to east"""
    return 18.55 - 1.75 * ((x - (XA + XB) / 2) / 13.2) ** 2


def curved(so, x0, x1, y0f, y1f, z, along, col, thick=.42, n=20):
    """a curved roof with a white edge and underside. along='y': the curve follows y and the sheets run with it"""
    if along == 'y':
        Y = [y0f(0) + (y1f(0) - y0f(0)) * i / n for i in range(n + 1)]
        up = lambda x, dz: [(x, y, z(y) + dz) for y in Y]
        strip(so, up(x1, 0), up(x0, 0), col, 'metal2', .05)
        strip(so, up(x0, -thick), up(x1, -thick), C['soffit'])
        strip(so, up(x1, -thick), up(x1, .05), C['white'])
        strip(so, up(x0, -thick)[::-1], up(x0, .05)[::-1], C['white'])
        for y, a, b in ((Y[0], x0, x1), (Y[-1], x1, x0)):
            strip(so, [(a, y, z(y) - thick), (b, y, z(y) - thick)], [(a, y, z(y) + .05), (b, y, z(y) + .05)], C['white'])
    else:
        X = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        up = lambda f, dz: [(x, f(x), z(x) + dz) for x in X]
        strip(so, up(y0f, 0), up(y1f, 0), col, 'metal2', .05)
        strip(so, up(y1f, -thick), up(y0f, -thick), C['soffit'])
        strip(so, up(y0f, -thick), up(y0f, .05), C['white'])
        strip(so, up(y1f, -thick)[::-1], up(y1f, .05)[::-1], C['white'])
        for x, a, b in ((x1, y0f(x1), y1f(x1)), (x0, y1f(x0), y0f(x0))):
            strip(so, [(x, a, z(x) - thick), (x, b, z(x) - thick)], [(x, a, z(x) + .05), (x, b, z(x) + .05)], C['white'])


def rib(so, F, s, z0, z1, d0, d1, start, w=.34, n=9):
    """an upright that bends outwards towards the roof"""
    s = min(max(s, w / 2), F.L - w / 2)
    P = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        t = max(0, (z - start) / (z1 - start))
        P.append((d0 + (d1 - d0) * t ** 1.9, z))
    for (o, z), (p, y) in zip(P, P[1:]):
        for q in ([F(s - w / 2, z, 0), F(s - w / 2, z, o), F(s - w / 2, y, p), F(s - w / 2, y, 0)], [F(s - w / 2, z, o), F(s + w / 2, z, o), F(s + w / 2, y, p), F(s - w / 2, y, p)], [F(s + w / 2, z, o), F(s + w / 2, z, 0), F(s + w / 2, y, 0), F(s + w / 2, y, p)]):
            so.face(q, mat='small', col=C['rib'])


def louvre(so, glass, F, a, b, z0, z1):
    """a long opening with glass slats in a white frame"""
    n = max(2, round((b - a) / .55))
    m = 2 if z1 - z0 > .9 else 1
    window(so, glass, F, a, b, z0, z1, C['sash'], up=n - 1, across=[z0 + (z1 - z0) * (i + 1) / (m + 1) for i in range(m)] if m > 1 else [(z0 + z1) / 2], w=.08)


def cooler(so, F, s, z, o=.05):
    post(so, F, s, .82, z, z + .72, o, o + .36, C['ac'])
    a = F(s, 0, o + .36)
    pts = [(math.cos(math.pi * i / 6) * .25, math.sin(math.pi * i / 6) * .25) for i in range(12)]
    so.face([F(s + x - .08, z + .36 + y, o + .365) for x, y in pts], mat='small', col=C['dark'])
    so.face([F(s - .41, z + .72, o), F(s - .41, z + .72, o + .36), F(s + .41, z + .72, o + .36), F(s + .41, z + .72, o)][::1], mat='small', col=C['ac'])


def build():
    so, glass = Soup(), []
    zu = lambda y: zside(y) - .42
    # ---------------------------------------------------------------- east and west ends
    for F, y_of, east in ((Face((XE, YS), (XE, YN)), lambda s: YS + s, True), (Face((XW, YN), (XW, YS)), lambda s: YN - s, False)):
        R = sorted(y - YS if east else YN - y for y in YR)
        for i, (a, b) in enumerate(zip(R, R[1:])):
            north = (i == 5) if east else (i == 0)
            z0 = LOWN if north else BEAM
            sheet(so, F, a, b, z0, GRO, 0, C['low'])
            m = max(2, round((b - a) / 1.6))
            strip(so, [F(a + (b - a) * j / m, GRO) for j in range(m + 1)], [F(a + (b - a) * j / m, zu(y_of(a + (b - a) * j / m)) + .1) for j in range(m + 1)], C['wall'])
            louvre(so, glass, F, a + .95, b - .95, 10.5, 11.32)
            c = zu(y_of((a + b) / 2))
            if min(zu(y_of(a)), zu(y_of(b))) > 14.2 or i in (1, 4):
                louvre(so, glass, F, a + .95, b - .95, 12.95, 13.95)
                cooler(so, F, a + .6, LED + .12, .12)
                if b - a > 6:
                    cooler(so, F, b - .75, LED + .12, .12)
            else:
                louvre(so, glass, F, a + 1.6 if i == 0 else a + .6, b - .6 if i == 0 else b - 1.6, 12.9, 13.5)
            run(so, F, a, b, [(.02, GRO - .03), (.02, GRO + .03)], C['curtain'], uneven=0)
            run(so, F, a, b, [(0, z0), (-.4, z0)][::-1], C['soffit'])
        run(so, F, -.5, F.L + .5, [(0, LED - .14), (.6, LED - .1), (.6, LED + .12), (0, LED + .12)], C['white'])
        for s in R:
            y = y_of(s)
            rib(so, F, s, 0 if s not in (R[0], R[-1]) else 0, zu(y) + .05, .1, .95, 11.2)
    # ---------------------------------------------------------------- north and south sides, bay by bay from the east
    kinds = ['four', 'win', 'door', 'win', 'win', 'door', 'win', 'win', 'door', 'win', 'win']
    for F, x_of, north in ((Face((XE, YN), (XW, YN)), lambda s: XE - s, True), (Face((XW, YS), (XE, YS)), lambda s: XW + s, False)):
        for i in range(11):
            a, b = i * BAY, (i + 1) * BAY
            k = kinds[i] if north else kinds[10 - i]
            mid = 3 <= i <= 7
            yy = YN if north else YS
            sheet(so, F, a, b, FLOOR - .6, GRO, 0, C['wall'])
            m = 3
            top = (lambda s: zmid(x_of(s)) - .4) if mid else (lambda s: zu(yy) + .1)
            strip(so, [F(a + (b - a) * j / m, GRO) for j in range(m + 1)], [F(a + (b - a) * j / m, top(a + (b - a) * j / m)) for j in range(m + 1)], C['wall'])
            c = (a + b) / 2
            if k == 'door':
                for p, q in ((c - 1.62, c - .82), (c - .8, c), (c + .02, c + .82), (c + .84, c + 1.62)):
                    rect(so, F, p, q, FLOOR, FLOOR + 3.0, .03, C['door'])
            elif k == 'four':
                for j in range(4):
                    window(so, glass, F, a + .75 + j * .92, a + 1.32 + j * .92, 6.9, 8.85, C['white'], w=.09)
            else:
                window(so, glass, F, c - 1.35, c + 1.35, 6.75, 8.9, C['curtain'], up=3, across=(8.25,), w=.08)
                frame(so, F, c - 1.47, c + 1.47, 6.63, 9.02, .045, .12, C['white'])
            louvre(so, glass, F, c - 1.25, c + 1.25, 10.5, 11.25)
            rect(so, F, c - .75, c + .75, 9.62, 9.78, .04, C['floor'])
            if mid:
                louvre(so, glass, F, c - 1.1, c + 1.1, 12.65, 13.7)
                louvre(so, glass, F, c - 1.0, c + 1.0, 14.8, 15.75)
                run(so, F, a + .17, b - .17, [(0, MLED - .1), (.8, MLED - .08), (.8, MLED + .1), (0, MLED + .1)], C['white'])
                cooler(so, F, c - .75, MLED + .1, .3)
                cooler(so, F, c + .35, MLED + .1, .3)
            else:
                louvre(so, glass, F, c - 1.35, c + 1.35, 12.85, 13.7)
                run(so, F, a, b, [(0, LED - .14), (.6, LED - .1), (.6, LED + .12), (0, LED + .12)], C['white'])
        for i in range(12):
            s = i * BAY
            mid = 3 <= i <= 8
            z1 = zmid(x_of(s)) - .4 if mid else zu(YN) + .05
            rib(so, F, s, FLOOR, z1, .16, (1.45 + .75 * math.sin(math.pi * (i - 3) / 5)) if mid else .95, 11.2 if not mid else 10.2)
    # walls of the middle part above the side roofs, with coolers in the step
    for x, F in ((XB, Face((XB, YS), (XB, YN))), (XA, Face((XA, YN), (XA, YS)))):
        n = 16
        S = [F.L * i / n for i in range(n + 1)]
        strip(so, [F(s, zside(F(s, 0)[1]) - .1) for s in S], [F(s, zmid(x) - .35) for s in S], C['white'])
        for s in ((6, 8.2, 16, 18.2, 27, 32.5, 34.4) if x == XB else (8, 20, 30)):
            z = zside(F(s, 0)[1])
            if zmid(x) - .5 - z > .2:
                cooler(so, F, s, min(z + .1, zmid(x) - 1.2), .1)
    # ---------------------------------------------------------------- roofs
    c = lambda v: (lambda _: v)
    curved(so, XB - .1, XE + 1.3, c(CY - HY), c(CY + HY), zside, 'y', C['metal'])
    curved(so, XW - 1.8, XA + .1, c(CY - HY), c(CY + HY), zside, 'y', C['metal'])
    bulge = lambda x: 1 - ((x - (XA + XB) / 2) / 13.2) ** 2
    curved(so, XA - 1.2, XB + 1.2, lambda x: YS - 1.3 - .9 * bulge(x), lambda x: YN + 1.2 + 1.3 * bulge(x), zmid, 'x', C['metal'])
    bar(so, (76, 24, 18.4), (76, 24, 22.4), .05, .05, C['steel'], up=(1, 0, 0))
    # ---------------------------------------------------------------- the open ground floor
    strip(so, [(XW, YS - 3, .15), (XE + .4, YS - 3, .15)], [(XW, YN + 3, .15), (XE + .4, YN + 3, .15)], C['floor'])
    for F in (Face((XE + .4, YS - 3), (XE + .4, YN + 3)), Face((XW, YS - 3), (XE + .4, YS - 3)), Face((XE + .4, YN + 3), (XW, YN + 3))):
        run(so, F, 0, F.L, [(0, 0), (0, .15)], C['under'])
    strip(so, [(XW, 22.3, BEAM), (XE - .4, 22.3, BEAM)], [(XW, YS, BEAM), (XE - .4, YS, BEAM)], C['under'])
    strip(so, [(XW, YN, LOWN), (XE - .4, YN, LOWN)], [(XW, 22.3, LOWN), (XE - .4, 22.3, LOWN)], C['under'])
    wall(so, Path([(XE, 22.3), (XW, 22.3)][::-1]), LOWN, BEAM, C['under'])
    for i in range(12):
        x = XE - i * BAY
        x = min(max(x, XW + .25), XE - .25)
        for j, y in enumerate(YR):
            y = min(max(y, YS + .25), YN - .25)
            block(so, x - .25, y - .25, x + .25, y + .25, .15, LOWN if y > 22 else BEAM, C['rib'], top=False)
        if 0 < i < 11:
            block(so, x - .18, YS, x + .18, 22.1, BEAM - .55, BEAM, C['under'], top=False, bottom=True, step=9)
    block(so, 66, 2, 73, 12, .15, BEAM, C['low'], top=False)                       # rooms and inside stairs (ASSUMED)
    # ---------------------------------------------------------------- terraces, rails and outside stairs on both long sides
    D, W = 3.0, 1.5
    for sy, y in ((1, YN), (-1, YS)):
        F = Face((XE, YN), (XW, YN)) if sy > 0 else Face((XW, YS), (XE, YS))
        sx = (lambda x: XE - x) if sy > 0 else (lambda x: x - XW)
        run(so, F, 0, F.L, [(0, FLOOR - .32), (D, FLOOR - .32), (D, FLOOR), (0, FLOOR)], C['white'])
        run(so, F, 0, F.L, [(D - .02, FLOOR - .55), (D + .1, FLOOR - .55), (D + .1, FLOOR + .06), (D - .1, FLOOR + .06)], C['white'])
        ye, yo = y + sy * D, y + sy * (D + W)
        H = 2.95                                                                  # half way: the landings
        def stair(xt, xl, lower):
            """from the terrace edge down to a landing outside, then back under the hall to the ground"""
            d = 1 if xl > xt else -1
            flight(so, (xt, ye, FLOOR), (xl, ye, H), (0, sy), W, C['white'])
            for q in (ye + sy * .06, yo - sy * .06):
                rail(so, (xt, q, FLOOR), (xl, q, H), col=C['rail'], gap=1.6)
            if lower:
                flight(so, (xl, y - sy * 1.8, H), (xt, y - sy * 1.8, .15), (0, sy), W, C['white'])
            x0, x1 = sorted((xl, xl + d * 1.5))
            yl = sorted((y - sy * 1.8 if lower else ye, yo))
            block(so, x0, yl[0], x1, yl[1], H - .24, H, C['white'], bottom=True)
            rail(so, (x0, yo - sy * .06, H), (x1, yo - sy * .06, H), col=C['rail'])
            return tuple(sorted((xt, xt - d * 0)))
        gaps = [(93.4, 98.2), (84.4, 80.0), (72.1, 76.9), (60.6, 55.5)]
        for k, (xt, xl) in enumerate(gaps):                   # the first ends inside the corner room; the middle pair shares one lower flight
            stair(xt, xl, k in (1, 3))
        # the rail stays open where a stair begins: a stair lands on the terrace edge just beside its top step
        open_ = sorted((xt - 1.5, xt) if xl > xt else (xt, xt + 1.5) for xt, xl in gaps)
        x = XW + .1
        for p, q in open_ + [(XE - .1, None)]:
            if p - x > .3:
                rail(so, (x, ye - sy * .05, FLOOR), (p, ye - sy * .05, FLOOR), col=C['rail'])
            x = q
        for x in (XW + .1, XE - .1):
            rail(so, (x, y + sy * .1, FLOOR), (x, ye - sy * .05, FLOOR), col=C['rail'], gap=1.5)
        for i in range(1, 11):                                                    # brackets under the terrace
            x = XE - i * BAY
            block(so, x - .16, *sorted((y, y + sy * (D - .2)))[:1], x + .16, sorted((y, y + sy * (D - .2)))[1], FLOOR - .6, FLOOR - .3, C['under'], top=False, bottom=True)
        P = [(76.2, y + sy * .9), (79.0, y + sy * .9), (79.0, ye - sy * .1), (76.2, ye - sy * .1)]      # store under the middle stairs
        block(so, 76.2, min(P[0][1], P[2][1]), 79.0, max(P[0][1], P[2][1]), 0, 2.7, C['low'], top=False)
        Q = Face((79.0, ye - sy * .1), (76.2, ye - sy * .1)) if sy > 0 else Face((76.2, ye - sy * .1), (79.0, ye - sy * .1))
        rect(so, Q, 1.0, 1.8, .15, 2.3, .03, C['dark'])
    # the room at the north-east corner, with lattice openings; its roof is part of the terrace
    # its upper half is narrower: the first stair lands on the lower half
    x0, xm, y1, zl = 97.6, 99.8, YN + D + .7, 2.95
    block(so, x0, YN, xm, y1, 0, zl, C['low'], top=C['floor'], step=3)
    block(so, xm, YN, XE + .02, y1, 0, FLOOR + .04, C['low'], top=C['floor'], step=3)
    for F, a, b, up in ((Face((XE + .02, YN), (XE + .02, y1)), .5, 3.1, 1.8), (Face((XE + .02, y1), (x0, y1)), .75, 4.25, 1.4)):
        for p, q, z0, z1 in ((a, b, 2.3, 2.84), (a - .42, a - .14, 2.4, 2.76), (b + .1, b + .38, 2.4, 2.76), (up - .7, up + .7, 4.75, 5.2)):
            pane(glass, F, p, q, z0, z1, .015)
            frame(so, F, p, q, z0, z1, .04, .07, C['lattice'], [p + (q - p) * i / 8 for i in range(1, 8)] if q - p > 2 else [(p + q) / 2] if q - p > .6 else [], [(z0 + z1) / 2])
    rail(so, (xm + .1, y1 - .1, FLOOR + .04), (XE - .1, y1 - .1, FLOOR + .04), col=C['rail'])
    rail(so, (xm + .1, YN + D, FLOOR + .04), (xm + .1, y1 - .1, FLOOR + .04), col=C['rail'], gap=1)
    rail(so, (XE - .08, YN + .1, FLOOR + .04), (XE - .08, y1 - .1, FLOOR + .04), col=C['rail'])
    # upright steel tank on the terrace
    n = 16
    for z, r in ((FLOOR + .1, .62),):
        ringp = [(math.cos(2 * math.pi * i / n) * r + 101.2, math.sin(2 * math.pi * i / n) * r + 31.0) for i in range(n)]
        H = [0, .3, .32, .36, .38, .7, .72, .76, .78, 1.1, 1.12, 1.16, 1.18, 1.6]
        K = [1, 1, 1.05, 1.05, 1, 1, 1.05, 1.05, 1, 1, 1.05, 1.05, 1, 1]
        for (h0, k0), (h1, k1) in zip(zip(H, K), zip(H[1:], K[1:])):
            for i in range(n):
                p, q = [((x - 101.2), (y - 31.0)) for x, y in (ringp[i], ringp[(i + 1) % n])]
                so.face([(101.2 + p[0] * k0, 31 + p[1] * k0, z + h0), (101.2 + q[0] * k0, 31 + q[1] * k0, z + h0), (101.2 + q[0] * k1, 31 + q[1] * k1, z + h1), (101.2 + p[0] * k1, 31 + p[1] * k1, z + h1)], mat='steel', col=C['steel'])
        so.face([(x, y, z + 1.6) for x, y in ringp], mat='small', col=C['steel'])
    lamps = [(XE - BAY * (i + .5), y, 4.6, 45) for i in range(0, 11, 2) for y in (0, 12, 26)] + [(XE - BAY * (i + .5), y, 8.9, 26) for i in (2, 5, 8) for y in (YN + 1.4, YS - 1.4)]
    return so, glass, dict(lamps=lamps, letter=19.3, size=2048)
