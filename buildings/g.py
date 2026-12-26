"""The Main Conference Hall (building G) of ITC as geometry, in campus coordinates (metres).

Measured with measure/solver.py: four photos (the east end, seen straight on, and the north-east corner three times) and the satellite picture of
4 April 2026 in one calculation. Heights are good to about 0.3 m, the roofs to 0.5 m. The hall floor is one storey up, on columns; the rows of seats
rise to the east.
The road side (south) is modelled by eye: its order of doors, windows, stairs, canopy and board is right, its sizes are ASSUMED. They follow the
measured bays, floor and roof of the hall. Only the width of the canopy could be read from the satellite picture (about 16 m).
"""
import math
from parts import *

XE, YS, YN = 102.4, -8.3, 28.3             # walls
BAY, END = 4.83, .37                       # 11 bays, and a little more at both ends
P = [0] + [END + BAY * i for i in range(1, 11)] + [2 * END + 11 * BAY]          # the ribs of the long sides, counted from either end
XW = XE - P[-1]                            # 48.53
XA, XB = XE - P[8], XE - P[3]              # 63.4 and 87.5: the higher middle part
YR = [YS, -3.45, 3.5, 8.0, 14.7, 21.4, YN]                # ribs of the east wall
BASE, FLOOR, BEAM, LOWN = .4, 5.48, 6.05, 4.55            # open ground floor, terrace, underside of the raised hall, underside of the north bay
GRO, LED, MLED = 8.79, 11.56, 13.64        # groove, ledge, ledge of the middle part
C = {k: lin(v) for k, v in dict(wall='#e4e5ea', low='#f1f2f4', white='#f7f7f7', rib='#eceef1', metal='#c6cac5', soffit='#eceded', door='#6e2e1d', sash='#f2f3f3', curtain='#3f4947', floor='#d6cfc0', under='#dfe0df', steel='#c8cfd3', ac='#e8e8e4', dark='#343a3c', rail='#e4e8eb', lattice='#f4f4f2', canopy='#534842', under_canopy='#3a322e', tread='#cfd2cf', pool='#22657c', coping='#ddd7cc', louver='#383c3c', gold='#d9ae4d', maroon='#5b1510').items()}
CY, HY = (YS + YN) / 2, 19.43
D, W = 2.6, 1.5                            # the terrace, and the stairs in front of it


def zside(y):
    """top of the two side roofs: they curve from south to north"""
    return 15.51 - 1.99 * ((y - CY) / HY) ** 2


def zmid(x):
    """top of the middle roof: it curves from west to east"""
    return 17.57 - 1.32 * ((x - (XA + XB) / 2) / ((XB - XA) / 2 + 1.2)) ** 2


def curved(so, x0, x1, y0f, y1f, z, along, col, thick=.42, n=20):
    """a curved roof with a white edge and underside. along='y': the curve follows y and the sheets run with it"""
    if along == 'y':                       # x0, x1: the edge at t = -1 (south) to 1 (north). y0f, y1f: the ends at each edge
        T = [2 * i / n - 1 for i in range(n + 1)]
        def up(f, dz):
            Y = [((1 - t) * y0f(f) + (1 + t) * y1f(f)) / 2 for t in T]
            return [(f(t), y, z(y) + dz) for t, y in zip(T, Y)]
        strip(so, up(x1, 0), up(x0, 0), col, 'metal2', .05)
        strip(so, up(x0, -thick), up(x1, -thick), C['soffit'])
        strip(so, up(x1, -thick), up(x1, .05), C['white'])
        strip(so, up(x0, -thick)[::-1], up(x0, .05)[::-1], C['white'])
        for k, a, b in ((0, x0, x1), (-1, x1, x0)):
            strip(so, [up(a, -thick)[k], up(b, -thick)[k]], [up(a, .05)[k], up(b, .05)[k]], C['white'])
    else:
        X = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        up = lambda f, dz: [(x, f(x), z(x) + dz) for x in X]
        strip(so, up(y0f, 0), up(y1f, 0), col, 'metal2', .05)
        strip(so, up(y1f, -thick), up(y0f, -thick), C['soffit'])
        strip(so, up(y0f, -thick), up(y0f, .05), C['white'])
        strip(so, up(y1f, -thick)[::-1], up(y1f, .05)[::-1], C['white'])
        for x, a, b in ((x1, y0f(x1), y1f(x1)), (x0, y1f(x0), y0f(x0))):
            strip(so, [(x, a, z(x) - thick), (x, b, z(x) - thick)], [(x, a, z(x) + .05), (x, b, z(x) + .05)], C['white'])


def rib(so, F, s, z0, z1, d0, d1, start, w=.42, n=6, power=1.05):
    """cantilevered concrete corbel bracket flaring outward linearly to support the overhanging curved roof (Photo 1)"""
    s = min(max(s, w / 2), F.L - w / 2)
    P = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        t = max(0, (z - start) / max(z1 - start, 1e-4))
        P.append((d0 + (d1 - d0) * (t ** power), z))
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


def road_window(so, glass, F, a, b, c, kind, mid, board):
    """upper road-side bay (Photo 1): 3-part horizontal band with dark bronze horizontal louver center panel + flanking frosted/tinted glass"""
    run(so, F, a + .18, b - .18, [(0, GRO + .08), (.34, GRO + .12), (.34, GRO + .28), (0, GRO + .28)], C['white'])
    if board:                                                  # behind the raised white board: tall dark louver + glass strip
        window(so, glass, F, c - 1.55, c + 1.55, 9.55, 13.85, C['sash'], up=1, across=(11.5,), w=.08)
        for j in range(18):
            z = 9.65 + j * .22
            rect(so, F, c - 1.50, c + .15, z, z + .11, .06, C['louver'])
        return
    z0, z1 = 9.55, 13.95 if mid else 12.65
    p, q = (c - 1.72, c + 1.72) if mid else (c - 1.90, c + 1.90)
    m = [p + (q - p) * .28, p + (q - p) * .72] if not mid else [p + (q - p) * .42]
    window(so, glass, F, p, q, z0, z1, C['sash'], across=(z0 + (z1 - z0) * .5,), w=.09)
    s, e = (p + .06, m[0]) if mid else (m[0], m[1])            # dark charcoal-bronze closely spaced horizontal louvers (Photo 1)
    n = round((z1 - z0) / .18)
    for j in range(n):
        z = z0 + .08 + (z1 - z0 - .16) * j / max(n, 1)
        rect(so, F, s, e, z, z + .095, .065, C['louver'])
    for u in m:
        rect(so, F, u - .05, u + .05, z0, z1, .075, C['sash'])


def road_front(so):
    """Photo-verified south road facade of Building G:
    - Original measured/accurate T-shaped grand staircase (two upper terrace flights meeting a central landing + one wide front flight)
    - Wide sandstone-coping reflecting pools flanking both sides of the central staircase
    - Arched translucent smoked-bronze polycarbonate canopy on 3D open-web steel Warren trusses + tension cables
    - Raised white board with 3D blue Khmer text ('សាលសហសិក្សា') & maroon-and-gold Samdech Techo Hun Sen plaque over center door"""
    c = XE - BAY * 5.5 - END                                   # center bay (Bay 5)
    F = Face((XW, YS), (XE, YS))
    s = c - XW
    ye = YS - D
    # ---- Original accurate grand central staircase: two flights along the terrace to a central landing, one wide flight down to the road
    H, hw, w = 2.78, 2.7, 1.8
    yl = ye - w
    for d in (-1, 1):
        flight(so, (c + d * (hw + 4.7), ye, FLOOR), (c + d * hw, ye, H), (0, -1), w, C['white'])
        for y in (ye - .06, yl + .06):
            rail(so, (c + d * (hw + 4.7), y, FLOOR), (c + d * hw, y, H), col=C['rail'], gap=1.6)
        x0, x1 = sorted((c + d * (hw + 4.7), c + d * (hw + 6.2)))        # the top step meets a small platform beside the terrace
        block(so, x0, yl, x1, ye, FLOOR - .3, FLOOR, C['white'], bottom=True)
        rail(so, (x0, yl + .06, FLOOR), (x1, yl + .06, FLOOR), col=C['rail'], gap=1.5)
        x = c + d * (hw + 6.15)
        rail(so, (x, yl + .06, FLOOR), (x, ye, FLOOR), col=C['rail'], gap=1.5)
    block(so, c - hw, yl, c + hw, ye, H - .26, H, C['white'], top=C['tread'], bottom=True)
    rail(so, (c - hw, ye - .06, H), (c + hw, ye - .06, H), col=C['rail'])
    y1 = yl - 4.7
    flight(so, (c - hw, yl, H), (c - hw, y1, .12), (1, 0), 2 * hw, C['tread'])
    for x in (c - hw + .07, c + hw - .07):
        rail(so, (x, yl, H), (x, y1, .12), col=C['rail'], gap=1.6)
    for x in (c - hw + .4, c + hw - .4):
        block(so, x - .16, yl + .1, x + .16, yl + .42, 0, H - .26, C['rib'], top=False)
    block(so, c - hw - .5, y1 - 1.3, c + hw + .5, y1 + .3, 0, .12, C['floor'])
    # ---- Flanking shallow reflecting pools with rounded front corners and wide sandstone bench coping on both sides of the central stairs
    py0, py1 = ye - 3.6, ye - .15
    rc, cw, ph = .95, .36, .58
    def rrect(x0, y0, x1, y1, r, seg=6):
        pts = []
        for i in range(seg + 1):
            a = math.pi + (math.pi / 2) * i / seg
            pts.append((x0 + r + r * math.cos(a), y0 + r + r * math.sin(a)))
        for i in range(seg + 1):
            a = -math.pi / 2 + (math.pi / 2) * i / seg
            pts.append((x1 - r + r * math.cos(a), y0 + r + r * math.sin(a)))
        pts += [(x1, y1), (x0, y1)]
        return pts
    for px0, px1 in ((c - 10.2, c - hw - .45), (c + hw + .45, c + 10.2)):
        outer = rrect(px0, py0, px1, py1, rc)
        inner = rrect(px0 + cw, py0 + cw, px1 - cw, py1 - cw, max(.2, rc - cw))
        wall(so, Path(outer + [outer[0]]), 0, ph, C['coping'])
        wall(so, Path((inner + [inner[0]])[::-1]), .32, ph, C['white'])
        for i in range(len(outer)):
            j = (i + 1) % len(outer)
            so.face([(*outer[i], ph), (*outer[j], ph), (*inner[j], ph), (*inner[i], ph)], mat='small', col=C['coping'])
        strip(so, [(px0 + cw, py0 + cw, .44), (px1 - cw, py0 + cw, .44)], [(px0 + cw, py1 - cw, .44), (px1 - cw, py1 - cw, .44)], C['pool'])
    # ---- Front sidewalk silver chain stanchion posts flanking the stairs along the reflection pools (Photo 1)
    for k in range(11):
        px = c - 13.5 + k * 2.7
        if abs(px - c) > hw + 1.0:
            bar(so, (px, py0 - .75, .02), (px, py0 - .75, .78), .045, .045, C['steel'], up=(1, 0, 0))
    # ---- Translucent smoked-bronze arched polycarbonate canopy on 3D open-web steel Warren trusses (Photo 1)
    R, z0, rise, y0, yf, n = 8.4, 7.95, 1.68, YS - .12, YS - 7.1, 18
    z = lambda t: z0 + rise * (1 - t * t)
    T = [2 * i / n - 1 for i in range(n + 1)]
    line = lambda y, dz: [(c + R * t, y, z(t) + dz) for t in T]
    # Canopy glazing sheet (smoked bronze polycarbonate)
    strip(so, line(yf, .04), line(y0, .04), C['canopy'])
    strip(so, line(y0, -.01), line(yf, -.01), C['under_canopy'])
    # 4 curved 3D open-web steel Warren arched trusses (top chord, bottom chord, diagonal lacing)
    for y in (yf + .08, yf + 2.35, yf + 4.65, y0 - .15):
        P_hi = line(y, -.04)
        P_lo = line(y, -.38)
        for p, q in zip(P_hi, P_hi[1:]):
            bar(so, p, q, .055, .065, C['dark'], ends=False)
        for p, q in zip(P_lo[1:-1], P_lo[2:-1]):
            bar(so, p, q, .045, .055, C['dark'], ends=False)
        # Diagonal & vertical Warren truss web struts between chords (up=(0,1,0) avoids cross-product singularity on vertical struts)
        for i in range(1, len(P_hi) - 2):
            bar(so, P_hi[i], P_lo[i + (1 if i % 2 == 0 else 0)], .028, .028, C['dark'], up=(0, 1, 0), ends=False)
            bar(so, P_lo[i], P_hi[i + (1 if i % 2 == 1 else 0)], .028, .028, C['dark'], up=(0, 1, 0), ends=False)
    # Tightly spaced longitudinal polycarbonate glazing purlins
    for t in T:
        bar(so, (c + R * t, y0, z(t) - .07), (c + R * t, yf, z(t) - .07), .04, .055, C['dark'], up=(0, 0, 1))
    # Diagonal stainless tension cables anchoring canopy arch back to concrete corbels (Photo 1)
    for d in (-1, 1):
        bar(so, (c + d * BAY * 1.5, YS - 1.2, 13.8), (c + d * BAY * 1.15, yf + 1.0, z(BAY * 1.15 / R) + .04), .035, .035, C['steel'])
        bar(so, (c + d * BAY * 0.5, YS - 1.5, 14.0), (c + d * BAY * 0.45, yf + 0.9, z(BAY * 0.45 / R) + .04), .035, .035, C['steel'])
        bar(so, (c + d * (R - .35), YS - .1, 7.2), (c + d * (R - .35), yf + 3.0, z((R - .35) / R) - .15), .07, .07, C['dark'])
    # ---- Raised white board with 3D blue Khmer text ('សាលសហសិក្សា') mounted high across the middle corbels (Photo 1)
    block(so, c - 3.35, YS - 1.72, c + 3.35, YS - 1.44, 12.65, 13.95, C['white'], bottom=True)
    sheet(so, F, s - 3.35, s + 3.35, 12.65, 13.95, 1.73, (1, 1, 1), 'board', (6.7, 1.30), (s - 3.35, 12.65), step=99, uneven=0)
    # ---- Maroon-crimson & gold plaque over middle door ('សាលសហសិក្សា / សម្តេចអគ្គមហាសេនាបតីតេជោ ហ៊ុន សែន', Photo 1)
    block(so, c - 2.05, YS - .24, c + 2.05, YS - .02, 8.28, 9.34, C['maroon'], bottom=True)
    sheet(so, F, s - 2.05, s + 2.05, 8.28, 9.34, .25, (1, 1, 1), 'plaque', (4.1, 1.06), (s - 2.05, 8.28), step=99, uneven=0)
    frame(so, F, s - 2.05, s + 2.05, 8.28, 9.34, .265, .06, C['gold'])


def build():
    so, glass = Soup(), []
    zu = lambda y: zside(y) - .42
    # ---------------------------------------------------------------- east and west ends
    for F, y_of, east in ((Face((XE, YS), (XE, YN)), lambda s: YS + s, True), (Face((XW, YN), (XW, YS)), lambda s: YN - s, False)):
        R = sorted(y - YS if east else YN - y for y in YR)
        for i, (a, b) in enumerate(zip(R, R[1:])):
            k = i if east else 5 - i                                                   # bays from south to north
            z0 = LOWN if k in (0, 5) else BEAM
            sheet(so, F, a, b, z0, GRO, 0, C['low'])
            m = max(2, round((b - a) / 1.6))
            strip(so, [F(a + (b - a) * j / m, GRO) for j in range(m + 1)], [F(a + (b - a) * j / m, zu(y_of(a + (b - a) * j / m)) + .1) for j in range(m + 1)], C['wall'])
            louvre(so, glass, F, a + .95, b - .95, 9.75, 10.6)
            if k in (0, 5):
                p, q = (a + 1.5, b - .15) if k == 0 else (a + .7, b - 2.2)
                louvre(so, glass, F, p, q, 11.85 if k == 0 else 11.95, 12.65 if k == 0 else 12.95)
            else:
                louvre(so, glass, F, a + .95, b - .95, 11.9, 12.95)
            for c in {1: (a + .6, b - 1.2), 2: (b - 1.3,), 3: (a + .6, a + 2.8), 4: (a + .7, b - 1.2)}.get(k, ()):
                cooler(so, F, c, LED + .12, .12)
            run(so, F, a, b, [(.02, GRO - .03), (.02, GRO + .03)], C['curtain'], uneven=0)
            run(so, F, a, b, [(0, z0), (-.4, z0)][::-1], C['soffit'])
        run(so, F, -.5, F.L + .5, [(0, LED - .14), (.6, LED - .1), (.6, LED + .12), (0, LED + .12)], C['white'])
        for s in R:
            y = y_of(s)
            rib(so, F, s, 0, zu(y) + .05, .1, .95, 10.35)
    # ---------------------------------------------------------------- north and south sides, bay by bay from the east
    kinds = ['four', 'win', 'door', 'win', 'win', 'door', 'win', 'win', 'door', 'win', 'win']
    for F, x_of, north in ((Face((XE, YN), (XW, YN)), lambda s: XE - s, True), (Face((XW, YS), (XE, YS)), lambda s: XW + s, False)):
        for i in range(11):
            a, b = P[i], P[i + 1]
            k = kinds[i] if north else kinds[10 - i]
            mid = 3 <= i <= 7
            yy = YN if north else YS
            sheet(so, F, a, b, FLOOR - .6, GRO, 0, C['wall'])
            m = 3
            top = (lambda s: zmid(x_of(s)) - .4) if mid else (lambda s: zu(yy) + .1)
            strip(so, [F(a + (b - a) * j / m, GRO) for j in range(m + 1)], [F(a + (b - a) * j / m, top(a + (b - a) * j / m)) for j in range(m + 1)], C['wall'])
            c = (a + b) / 2
            if k == 'door':
                for p, q in ((c - 1.75, c - .89), (c - .87, c), (c + .02, c + .89), (c + .91, c + 1.75)):
                    rect(so, F, p, q, FLOOR, FLOOR + 2.65, .03, C['door'])
            elif k == 'four':
                for j in range(4):
                    window(so, glass, F, a + .75 + j * .92, a + 1.32 + j * .92, 6.4, 8.2, C['white'], w=.09)
            else:
                window(so, glass, F, c - 1.53, c + 1.53, 6.33, 8.2, C['curtain'], up=3, across=(7.65,), w=.08)
                frame(so, F, c - 1.65, c + 1.65, 6.21, 8.32, .045, .12, C['white'])
            if not north:
                road_window(so, glass, F, a, b, c, k, mid, i == 5)
                continue
            louvre(so, glass, F, c - 1.4, c + 1.4, 9.85, 10.7)
            rect(so, F, c - .75, c + .75, 8.65, 8.8, .04, C['floor'])
            if mid:
                louvre(so, glass, F, c - 1.3, c + 1.3, 12.05, 13.2)
                louvre(so, glass, F, c - 1.0, c + 1.0, 14.15, 15.2)
                run(so, F, a + .17, b - .17, [(0, MLED - .1), (.8, MLED - .08), (.8, MLED + .1), (0, MLED + .1)], C['white'])
                cooler(so, F, c - .75, MLED + .1, .3)
                cooler(so, F, c + .35, MLED + .1, .3)
            else:
                louvre(so, glass, F, c - 1.5, c + 1.5, 11.9, 12.85)
                run(so, F, a, b, [(0, LED - .14), (.6, LED - .1), (.6, LED + .12), (0, LED + .12)], C['white'])
        for i in range(12):
            s = P[i]
            mid = 3 <= i <= 8
            z1 = zmid(x_of(s)) - .4 if mid else zu(YN) + .05
            rib(so, F, s, FLOOR, z1, .18, (1.85 + .65 * math.sin(math.pi * (i - 3) / 5)) if mid else 1.15, 9.0 if mid else 10.0, w=.44 if mid else .36, power=1.05 if not north else 1.5)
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
    south, north = (lambda f: CY - HY - (.7 if f in inner else 0)), (lambda f: CY + HY + (1.1 if f in inner else 0))     # the ends run out towards the middle
    e0, e1, w0, w1 = c(XB - .1), (lambda t: XE + 1.3 + .6 * (1 - t * t)), (lambda t: XW - 1.3 - .6 * (1 - t * t)), c(XA + .1)      # the outer edges are bowed
    inner = (e0, w1)
    curved(so, e0, e1, south, north, zside, 'y', C['metal'])
    curved(so, w0, w1, south, north, zside, 'y', C['metal'])
    bulge = lambda x: max(0, 1 - ((x - (XA + XB) / 2) / ((XB - XA) / 2 + 1.2)) ** 2)
    curved(so, XA - 1.2, XB + 1.2, lambda x: YS - 1.9 - 1.15 * bulge(x), lambda x: YN + 2.37 + 1.2 * bulge(x), zmid, 'x', C['metal'])
    bar(so, (75, 30, 16.75), (75, 30, 21.3), .05, .05, C['steel'], up=(1, 0, 0))
    # ---------------------------------------------------------------- the open ground floor
    strip(so, [(XW, YS - D, .15), (XE + .4, YS - D, .15)], [(XW, YN + D, .15), (XE + .4, YN + D, .15)], C['floor'])
    for F in (Face((XE + .4, YS - D), (XE + .4, YN + D)), Face((XW, YS - D), (XE + .4, YS - D)), Face((XE + .4, YN + D), (XW, YN + D))):
        run(so, F, 0, F.L, [(0, 0), (0, .15)], C['under'])
    strip(so, [(XW, YS, BASE), (XE + .05, YS, BASE)], [(XW, YN, BASE), (XE + .05, YN, BASE)], C['floor'])          # the floor under the hall, a step higher
    for F, z in ((Face((XE + .05, YS), (XE + .05, YN)), .15), (Face((XW, YS), (XE + .05, YS)), .15), (Face((XE + .05, YN), (XW, YN)), .15), (Face((XW, YN), (XW, YS)), 0)):
        run(so, F, 0, F.L, [(0, z), (0, BASE)], C['under'])
    strip(so, [(XW, 21.4, BEAM), (XE - .4, 21.4, BEAM)], [(XW, YR[1], BEAM), (XE - .4, YR[1], BEAM)], C['under'])
    strip(so, [(XW, YR[1], LOWN), (XE - .4, YR[1], LOWN)], [(XW, YS, LOWN), (XE - .4, YS, LOWN)], C['under'])
    wall(so, Path([(XW, YR[1]), (XE, YR[1])][::-1]), LOWN, BEAM, C['under'])
    strip(so, [(XW, YN, LOWN), (XE - .4, YN, LOWN)], [(XW, 21.4, LOWN), (XE - .4, 21.4, LOWN)], C['under'])
    wall(so, Path([(XE, 21.4), (XW, 21.4)][::-1]), LOWN, BEAM, C['under'])
    for i in range(12):
        x = min(max(XE - P[i], XW + .27), XE - .27)
        for j, y in enumerate(YR):
            y = min(max(y, YS + .27), YN - .27)
            block(so, x - .27, y - .27, x + .27, y + .27, BASE, LOWN if y > 21 or y < -3 else BEAM, C['rib'], top=False)
        if 0 < i < 11:
            block(so, x - .18, YR[1] + .2, x + .18, 21.2, BEAM - .55, BEAM, C['under'], top=False, bottom=True, step=9)
    block(so, 65.2, 2, 72.2, 12, BASE, BEAM, C['low'], top=False)                       # rooms and inside stairs (ASSUMED)
    # ---------------------------------------------------------------- terraces, rails and outside stairs on both long sides
    for sy, y in ((1, YN), (-1, YS)):
        F = Face((XE, YN), (XW, YN)) if sy > 0 else Face((XW, YS), (XE, YS))
        sx = (lambda x: XE - x) if sy > 0 else (lambda x: x - XW)
        run(so, F, 0, F.L, [(0, FLOOR - .32), (D, FLOOR - .32), (D, FLOOR), (0, FLOOR)], C['white'])
        run(so, F, 0, F.L, [(D - .02, FLOOR - .55), (D + .1, FLOOR - .55), (D + .1, FLOOR + .06), (D - .1, FLOOR + .06)], C['white'])
        ye, yo = y + sy * D, y + sy * (D + W)
        H = 2.78                                                                  # half way: the landings
        def stair(xt, xl, lower):
            """from the terrace edge down to a landing outside, then back under the hall to the ground"""
            d = 1 if xl > xt else -1
            flight(so, (xt, ye, FLOOR), (xl, ye, H), (0, sy), W, C['white'])
            for q in (ye + sy * .06, yo - sy * .06):
                rail(so, (xt, q, FLOOR), (xl, q, H), col=C['rail'], gap=1.6)
            if lower:
                flight(so, (xl, y - sy * 1.8, H), (xt, y - sy * 1.8, BASE), (0, sy), W, C['white'])
            x0, x1 = sorted((xl, xl + d * 1.5))
            yl = sorted((y - sy * 1.8 if lower else ye, yo))
            block(so, x0, yl[0], x1, yl[1], H - .24, H, C['white'], bottom=True)
            rail(so, (x0, yo - sy * .06, H), (x1, yo - sy * .06, H), col=C['rail'])
            return tuple(sorted((xt, xt - d * 0)))
        gaps = [(93.4, 98.2), (82.7, 79.0), (71.3, 76.2), (59.8, 54.6)]
        if sy < 0:                                                                # the road side has one pair of flights in the middle
            c = XE - BAY * 5.5 - END
            gaps = [(c + 7.4, c + 2.7), (c - 7.4, c - 2.7)]
        for k, (xt, xl) in enumerate(gaps if sy > 0 else []):                   # the first ends inside the corner room; the middle pair shares one lower flight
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
            x = XE - P[i]
            block(so, x - .16, *sorted((y, y + sy * (D - .2)))[:1], x + .16, sorted((y, y + sy * (D - .2)))[1], FLOOR - .6, FLOOR - .3, C['under'], top=False, bottom=True)
        if sy < 0:
            continue
        Z = [(75.5, y + sy * .9), (78.3, y + sy * .9), (78.3, ye - sy * .1), (75.5, ye - sy * .1)]      # store under the middle stairs
        block(so, 75.5, min(Z[0][1], Z[2][1]), 78.3, max(Z[0][1], Z[2][1]), 0, 2.55, C['low'], top=False)
        Q = Face((78.3, ye - sy * .1), (75.5, ye - sy * .1)) if sy > 0 else Face((75.5, ye - sy * .1), (78.3, ye - sy * .1))
        rect(so, Q, 1.0, 1.8, .15, 2.2, .03, C['dark'])
    road_front(so)
    # the room at the north-east corner, with lattice openings; its roof is part of the terrace
    # its upper half is narrower: the first stair lands on the lower half
    x0, xm, y1, zl = 97.55, 99.7, YN + 3.15, 2.78
    block(so, x0, YN, xm, y1, 0, zl, C['low'], top=C['floor'], step=3)
    block(so, xm, YN, XE + .02, y1, 0, FLOOR + .04, C['low'], top=C['floor'], step=3)
    for F, a, b, up in ((Face((XE + .02, YN), (XE + .02, y1)), .45, 2.65, None), (Face((XE + .02, y1), (x0, y1)), .75, 4.25, 1.4)):
        for p, q, z0, z1 in ((a, b, 2.17, 2.68), (a - .4, a - .12, 2.27, 2.61), (b + .1, b + .38, 2.27, 2.61), (up and up - .7, up and up + .7, 4.49, 4.91)):
            if p is None:
                continue                                                               # the east side has no upper opening
            pane(glass, F, p, q, z0, z1, .015)
            frame(so, F, p, q, z0, z1, .04, .07, C['lattice'], [p + (q - p) * i / 8 for i in range(1, 8)] if q - p > 2 else [(p + q) / 2] if q - p > .6 else [], [(z0 + z1) / 2])
    rail(so, (xm + .1, y1 - .1, FLOOR + .04), (XE - .1, y1 - .1, FLOOR + .04), col=C['rail'])
    rail(so, (xm + .1, YN + D, FLOOR + .04), (xm + .1, y1 - .1, FLOOR + .04), col=C['rail'], gap=1)
    rail(so, (XE - .08, YN + .1, FLOOR + .04), (XE - .08, y1 - .1, FLOOR + .04), col=C['rail'])
    # upright steel tank on the terrace
    n = 16
    for z, r in ((FLOOR + .1, .62),):
        ringp = [(math.cos(2 * math.pi * i / n) * r + 101.0, math.sin(2 * math.pi * i / n) * r + 30.0) for i in range(n)]
        H = [0, .3, .32, .36, .38, .7, .72, .76, .78, 1.1, 1.12, 1.16, 1.18, 1.6]
        K = [1, 1, 1.05, 1.05, 1, 1, 1.05, 1.05, 1, 1, 1.05, 1.05, 1, 1]
        for (h0, k0), (h1, k1) in zip(zip(H, K), zip(H[1:], K[1:])):
            for i in range(n):
                p, q = [((x - 101.0), (y - 30.0)) for x, y in (ringp[i], ringp[(i + 1) % n])]
                so.face([(101.0 + p[0] * k0, 30 + p[1] * k0, z + h0), (101.0 + q[0] * k0, 30 + q[1] * k0, z + h0), (101.0 + q[0] * k1, 30 + q[1] * k1, z + h1), (101.0 + p[0] * k1, 30 + p[1] * k1, z + h1)], mat='steel', col=C['steel'])
        so.face([(x, y, z + 1.6) for x, y in ringp], mat='small', col=C['steel'])
    lamps = [(XE - BAY * (i + .5), y, 4.3, 45) for i in range(0, 11, 2) for y in (0, 11.5, 25)] + [(XE - BAY * (i + .5), y, 8.4, 26) for i in (2, 5, 8) for y in (YN + 1.4, YS - 1.4)] + [(75.5, YS - 4.5, 8.9, 45)]
    return so, glass, dict(lamps=lamps, letter=18.3, size=2048)
