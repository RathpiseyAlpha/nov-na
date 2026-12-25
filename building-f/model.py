"""Building F of ITC as geometry, in campus coordinates (metres).

Measured: roof shapes from the satellite picture of 4 April 2026; floors, ledges, windows and fins from two drone
photos in ITC's 2024 booklets (used for looking and measuring only). ASSUMED marks what no source shows.
"""
import math
from kit import Soup, Path, arc, wall, strip, flat, block, bar, ring, tank, lin, noise, tone

CX, CY = 143.0, 36.2                       # centre of the round tower
FL = 4.0                                   # floor to floor
STEM = 12.6                                # roof tiles of the side parts (three storeys)
LOW = 8.6                                  # roof tiles of the south wing and the north-east block (two storeys)
TOP = 15.5                                 # roof tiles of the tower (four storeys)
METAL = 13.75                              # edge of the metal roof on the north wing
S0, S1 = -6.6, 5.0                         # south wing, south to north
N0, N1 = 67.2, 77.6                        # north wing
Y0, Y1 = 6.3, 66.3                         # the two side parts end here on their top floor
W_S, W_N, W_ST = 118.2, 117.7, 137.9       # west ends of the wings and of the side parts
WALLX = [151.6, 151.1, 150.5]              # east wall, floor by floor: it steps back going up
WALLR = [13.3, 13.0, 12.4, 11.65]          # tower wall on the east, floor by floor
LEDGEX = [152.9, 152.3, 151.6]
LEDGER = [14.9, 14.3, 13.5]
GAL = 2.2                                  # depth of the open corridors
BX, BAY, HALF = 145.5, 14.2, 30.0          # the west front is a flatter curve than the tower: its centre, radius and half angle

C = {k: lin(v) for k, v in dict(wall='#f3f1ec', trim='#fbfaf7', inner='#e6e1d6', tile='#ffffff', ledge='#ffffff', soffit='#e9e5db', metal='#ffffff', frame='#4a4f50', bay='#f7f8f6', groove='#8f9492', dark='#5b4038', door='#6b5a49', steel='#c9cfd2', ac='#e4e4df', plinth='#cfc9bd', floor='#cdbfae', fin='#f6f4ef').items()}


def east(xe, r, y0, y1, n=22):
    """the line of the east side: straight, round the tower, straight again, from south to north"""
    a = math.degrees(math.acos((xe - CX) / r))
    return [(xe, y0)] + arc(CX, CY, r, -a, a, n) + [(xe, y1)]


def build():
    so, glass = Soup(), []

    def window(h, panes=2, transom=0., kind='room', bars=.07, col=None):
        """frame and glass inside an opening made by wall()"""
        a, b, n, z0, z1 = h['a'], h['b'], h['n'], h['z0'], h['z1']
        w = math.dist(a, b)
        d = ((b[0] - a[0]) / w, (b[1] - a[1]) / w)
        col = col or C['frame']
        glass.append(dict(a=a, b=b, z0=z0, z1=z1, n=n, kind=kind))
        o = .035
        P = lambda s, z: (a[0] + d[0] * s + n[0] * o, a[1] + d[1] * s + n[1] * o, z)
        N = (n[0], n[1], 0)
        for s in [bars / 2] + [w * i / panes for i in range(1, panes)] + [w - bars / 2]:
            bar(so, P(s, z0), P(s, z1), bars, bars, col, up=N, ends=False, skip=(0,))
        for z in [z0 + bars / 2, z1 - bars / 2] + ([z1 - transom] if transom else []):
            bar(so, P(0, z), P(w, z), bars, bars, col, up=N, ends=False, skip=(0,))

    def rail(path, z, h=.95, gap=1.7, closed_low=.22, s0=0., s1=None):
        """white concrete roof rail: low kerb, posts and a beam"""
        s1 = path.L if s1 is None else s1
        S = sorted({s0, s1, *[s for s in path.s if s0 < s < s1]})
        for a, b in zip(S, S[1:]):
            n = max(1, round((b - a) / gap))
            p, q = path.at(a), path.at(b)
            bar(so, (*p, z + closed_low / 2), (*q, z + closed_low / 2), .22, closed_low, C['trim'], parts=n)
            bar(so, (*p, z + h - .08), (*q, z + h - .08), .24, .16, C['trim'], parts=n)
            for i in range(n + 1):
                x, y = path.at(a + (b - a) * i / n)
                bar(so, (x, y, z), (x, y, z + h - .16), .17, .17, C['trim'], up=(*path.out(min(a + .01, b)), 0), ends=False)

    # ------------------------------------------------------------------ outer walls, floor by floor, from the south-west corner round to the north-west
    for k in range(3):
        z0, z1 = k * FL, (k + 1) * FL - .18                    # stops under the ledge, which slopes
        xe, r = WALLX[k], WALLR[k]
        P = Path([(W_S, S1), (W_S, S0)] + east(xe, r, S0, N1) + [(W_N, N1), (W_N, N0 + GAL)] if k < 2 else [(W_ST, Y0)] + east(xe, r, Y0, Y1) + [(140.3, Y1), (140.3, N1), (W_N, N1), (W_N, N0 + GAL)])
        lo_y, hi_y = (S0, N1) if k < 2 else (Y0, Y1)
        H = []

        def hole(s, w, lo, hi, **k2):
            H.append(dict(s0=s - w / 2, s1=s + w / 2, z0=z0 + lo, z1=z0 + hi, **k2))
        at = lambda x, y: P.near(x, y)
        # south face (ASSUMED: same wide windows as the east side) and the two west ends
        if k < 2:
            for i in range(7):
                hole(at(W_S + 2.7 + i * 4.6, S0), 2.7, .95, 2.65, panes=4, transom=.5)
            for y in (S0 + 3.4, S0 + 8.2):
                hole(at(W_S, y), 1.1, 1.0, 2.6, panes=2, transom=.5)
        # east face of the south wing and the south side part, then tower, then north, each side counted from the tower
        yo = math.sqrt(r * r - (xe - CX) ** 2)
        for side in (-1, 1):
            base = CY + side * yo
            for i in range(9):
                w = 1.15 if i == 0 and k == 2 else 2.7
                y = base + side * (6.1 + i * 4.05)
                if lo_y + 1.6 < y < hi_y - 1.6:
                    hole(at(xe, y), w, .95, 2.65, panes=2 if w < 2 else 4, transom=.5)
        for a in (-39, -14.8, 0, 14.8, 39):
            hole(at(CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a))), .85, 1.05, 2.45, panes=1, transom=.0)
        # north face (ASSUMED)
        for i in range(7 if k < 2 else 5):
            hole(at(W_N + 2.7 + i * 4.5, N1), 2.2, .95, 2.65, panes=3, transom=.5)
        for y in (N1 - 3.1, N1 - 6.4):
            hole(at(W_N, y), 1.1, 1.0, 2.6, panes=2, transom=.5)
        for h in wall(so, P, z0, z1, C['wall'], H, foot=.16 if k == 0 else 0., zextra=(.45,) if k == 0 else ()):
            window(h, h['panes'], h['transom'])
        if k < 2:      # the last bit up to the next floor, where there is no ledge
            for q in ([(W_S, S1), (W_S, S0)], [(W_N, N1), (W_N, N0 + GAL)]):
                wall(so, Path(q), z1, z1 + .18, C['wall'])
        else:          # the low wall round the roofs beside the tower; the tower itself has none (photo)
            yi = math.sqrt(WALLR[3] ** 2 - (xe - CX) ** 2)
            for q in ([(W_ST, Y0), (xe, Y0), (xe, CY - yi)], [(xe, CY + yi), (xe, Y1), (140.3, Y1), (140.3, N1), (W_N, N1), (W_N, N0 + GAL)]):
                wall(so, Path(q), z1, STEM + .12, C['wall'])
        # thin upright ribs between the windows of the east side
        for side in (-1, 1):
            for i in range(0, 10):
                y = CY + side * (yo + 4.05 * i + 4.07)
                if lo_y + .5 < y < hi_y - .5:
                    bar(so, (xe + .04, y, z0), (xe + .04, y, min(z1, z0 + 3.85)), .22, .12, C['wall'], up=(1, 0, 0), ends=False, skip=(0,), parts=2)

        # the ledge above this floor, all round the outside
        xl, rl = LEDGEX[k], LEDGER[k]
        zz, up = z0 + FL, min(k + 1, 2)
        ix, ir = (WALLX[up], WALLR[up + 0] if k < 2 else WALLR[3])
        if k == 2:
            ix = WALLX[2]
        o = .75
        if k < 2:
            inner = [(W_S, S0)] + east(ix, ir, S0, N1) + [(W_N, N1)]
            below = [(W_S, S0)] + east(xe, r, S0, N1) + [(W_N, N1)]
            outer = [(W_S, S0 - o)] + east(xl, rl, S0 - o, N1 + o) + [(W_N, N1 + o)]
        else:
            inner, below, outer = east(ix, ir, Y0, Y1), east(xe, r, Y0, Y1), east(xl, rl, Y0, Y1)
        drop = .14
        lift = lambda pts, z: [(*p, z) for p in pts]
        strip(so, lift(outer, zz - drop), lift(inner, zz), C['ledge'], 'ledge', .1)
        strip(so, lift(outer, zz - drop - .2), lift(outer, zz - drop), C['trim'], uneven=.09)
        strip(so, lift(below, zz - .2), lift(outer, zz - drop - .2), C['soffit'])
        for x, y0, y1 in ((W_S, S0 - o, S0), (W_N, N1, N1 + o)) if k < 2 else ():
            wall(so, Path([(x, y1), (x, y0)]), zz - drop - .2, zz, C['trim'])
        if k == 2:
            wall(so, Path([(ix, Y0), (xl, Y0)]), zz - drop - .2, zz, C['trim'])
            wall(so, Path([(xl, Y1), (ix, Y1)]), zz - drop - .2, zz, C['trim'])

    # ------------------------------------------------------------------ courtyard side: open corridors on two sides of each half
    def gallery(outer, inner, floors, roof):
        O, I = Path(outer), Path(inner)
        for k in floors:
            z0, top = k * FL, (k + 1) * FL
            lift = lambda pts, z: [(*p, z) for p in pts]
            zf = z0 + (.12 if k == 0 else 0)
            strip(so, lift(outer, zf), lift(inner, zf), C['floor'], uneven=.06)                               # walkway
            strip(so, lift(inner, top - .32), lift(outer, top - .32), C['soffit'])                            # ceiling
            strip(so, lift(outer, top - .32), lift(outer, top + (roof if k == floors[-1] else 0)), C['trim'], uneven=.05)
            if k == 0:
                strip(so, lift(outer, 0), lift(outer, .12), C['plinth'])
            # rooms behind: a door and a wide window, again and again (ASSUMED rhythm)
            H = []
            for i, (a, b) in enumerate(zip(I.s, I.s[1:])):
                n = max(1, round((b - a) / 4.4))
                for j in range(n):
                    m = a + (b - a) * (j + .5) / n
                    if b - a > 3:
                        H.append(dict(s0=m - 1.75, s1=m - .75, z0=zf, z1=zf + 2.25, door=1, depth=.12))
                        H.append(dict(s0=m - .35, s1=m + 1.75, z0=zf + .95, z1=zf + 2.45, depth=.14))
            for h in wall(so, I, zf, top - .32, C['inner'], H):
                if h.get('door'):
                    window(h, 1, .45, 'door', .09, C['door'])
                else:
                    window(h, 3, 0)
            # columns, and on the upper floors a balustrade
            for a, b in zip(O.s, O.s[1:]):
                n = max(1, round((b - a) / 4.1))
                for j in range(n + 1):
                    s = min(max(a + (b - a) * j / n, a + .2), b - .2)
                    x, y = O.at(s)
                    nx, ny = O.out(a + .01, b - .01)
                    bar(so, (x - nx * .2, y - ny * .2, zf), (x - nx * .2, y - ny * .2, top - .32), .34, .34, C['trim'], up=(nx, ny, 0), ends=False, parts=3)
                if k:
                    nx, ny = O.out(a + .01, b - .01)
                    q = lambda s: (O.at(s)[0] - nx * .1, O.at(s)[1] - ny * .1)
                    m = max(1, round((b - a) / 2.05))
                    bar(so, (*q(a), z0 + .98), (*q(b), z0 + .98), .22, .14, C['trim'], parts=m)
                    bar(so, (*q(a), z0 + .14), (*q(b), z0 + .14), .16, .28, C['trim'], parts=m, ends=False)
                    t = round((b - a) / .34)
                    for j in range(1, t):
                        x, y = q(a + (b - a) * j / t)
                        bar(so, (x, y, z0 + .28), (x, y, z0 + .91), .15, .1, C['trim'], up=(nx, ny, 0), ends=False)
        for a, b in ((outer[0], inner[0]), (inner[-1], outer[-1])):                                            # closed ends
            pass

    nb, sb = 53.8, 18.6                                             # where the solid stair blocks end
    gallery([(W_N, N0), (W_ST, N0), (W_ST, nb)], [(W_N, N0 + GAL), (W_ST + GAL, N0 + GAL), (W_ST + GAL, nb)], (0, 1, 2), STEM - 3 * FL + .1)
    gallery([(W_ST, sb), (W_ST, S1), (W_S, S1)], [(W_ST + GAL, sb), (W_ST + GAL, S1 - GAL), (W_S, S1 - GAL)], (0, 1), LOW - 2 * FL + .1)
    gallery([(W_ST, sb), (W_ST, Y0)], [(W_ST + GAL, sb), (W_ST + GAL, Y0)], (2,), STEM - 3 * FL + .1)
    for x0, x1, y, flip in ((W_ST, W_ST + GAL, nb, 0), (W_ST, W_ST + GAL, sb, 1)):          # sides of the stair blocks seen from the corridors
        q = [(x1, y), (x0, y)] if not flip else [(x0, y), (x1, y)]
        wall(so, Path(q), 0, 3 * FL, C['wall'])
    for x, y0, y1, face in ((W_N, N0 + GAL, N0, 0), (W_S, S1, S1 - GAL, 0)):                # end walls of the corridors, low part
        for k in range(1, 3):
            bar(so, (x + .1, y0, k * FL + .98), (x + .1, y1, k * FL + .98), .2, .14, C['trim'])
            bar(so, (x + .1, y0, k * FL + .14), (x + .1, y1, k * FL + .14), .16, .28, C['trim'], ends=False)
            for j in range(1, 6):
                y = y0 + (y1 - y0) * j / 6
                bar(so, (x + .1, y, k * FL + .28), (x + .1, y, k * FL + .91), .15, .1, C['trim'], up=(1, 0, 0), ends=False)

    # ------------------------------------------------------------------ west front: stair blocks, slanted corners and the round glazed front
    nw, sw = (133.2, CY + 7.1), (133.2, CY - 7.1)
    front = lambda r, a: (BX + r * math.cos(math.radians(180 + a)), CY + r * math.sin(math.radians(180 + a)))       # a point of the west front
    curve = lambda r, n=28: arc(BX, CY, r, 180 - HALF, 180 + HALF, n)
    bayarc = curve(BAY)
    corner = 135.9
    for k in range(4):
        z0, z1 = k * FL, (k + 1) * FL if k < 3 else TOP - .3
        lowN = [(W_ST, nb), (W_ST, CY + 10.1)]
        lowS = [(W_ST, CY - 10.1), (W_ST, sb)]
        if k < 3:
            legs = [lowN + [(corner, CY + 10.1), nw], [sw, (corner, CY - 10.1)] + lowS]
        else:
            a = math.degrees(math.asin(10.1 / WALLR[3]))
            legs = [[sw, (corner, CY - 10.1)] + arc(CX, CY, WALLR[3], -a, a, 26) + [(corner, CY + 10.1), nw]]
        for leg in legs:
            P, H = Path(leg), []
            zt = z1 if k != 2 else STEM + .95                       # the stair blocks end in a solid parapet

            def tall(x, y, w=.72, lo=.95, hi=3.05):
                s = P.near(x, y)
                H.append(dict(s0=s - w / 2, s1=s + w / 2, z0=z0 + lo, z1=z0 + hi))
            for t in (.3, .7):
                for (ax, ay), (bx, by) in (((corner, CY + 10.1), nw), (sw, (corner, CY - 10.1))):
                    x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                    if min(math.dist((x, y), P.at(P.near(x, y))), 9) < .01:
                        tall(x, y)
            if k < 3:
                for t in (1.45, 3.75, 6.05):
                    for y in (CY + 10.1 + t, CY - 10.1 - t):
                        if min(p[1] for p in leg) < y < max(p[1] for p in leg):
                            tall(W_ST, y)
            else:
                for a in (-51, -39, -14.8, 0, 14.8, 39, 51):
                    s = P.near(CX + WALLR[3] * math.cos(math.radians(a)), CY + WALLR[3] * math.sin(math.radians(a)))
                    H.append(dict(s0=s - .45, s1=s + .45, z0=z0 + .75, z1=z0 + 3.15, tr=1.15))
            for h in wall(so, P, z0, zt, C['wall'], H, foot=.16 if k == 0 else 0., zextra=(.45,) if k == 0 else ()):
                window(h, 1, h.get('tr', .55))
        # round front: pale panels with fine upright lines, four slim dark windows on each floor
        if k == 0:
            continue
        P = Path(bayarc)
        H = []
        for a in (-26, -15, 15, 26):
            s = P.near(*front(BAY, a))
            H.append(dict(s0=s - .4, s1=s + .4, z0=z0 + .3, z1=z0 + 3.55, depth=.1))
        for h in wall(so, P, z0, z1, C['bay'], H):
            window(h, 1, 1.0)
        for zg in (z0 + .16, z0 + 3.68):
            for i in range(28):
                p, q = P.at(P.L * i / 28), P.at(P.L * (i + 1) / 28)
                nx, ny = P.out(P.L * i / 28, P.L * (i + 1) / 28)
                bar(so, (p[0] + nx * .02, p[1] + ny * .02, zg), (q[0] + nx * .02, q[1] + ny * .02, zg), .1, .1, C['groove'], ends=False, skip=(3,))
        n = 22
        for i in range(n + 1):
            s = P.L * i / n
            if any(h['s0'] - .12 < s < h['s1'] + .12 for h in H):
                continue
            x, y = P.at(s)
            nx, ny = P.out(max(0, s - .05), min(P.L, s + .05))
            wide = i in (0, n)
            bar(so, (x + nx * .05, y + ny * .05, z0 + .2), (x + nx * .05, y + ny * .05, z0 + 3.65), .3 if wide else .07, .22 if wide else .12, C['trim'], up=(nx, ny, 0), ends=False, skip=(0,), parts=2)

    # ground floor of the west front (ASSUMED, no photo shows it): columns under the round front and a glazed entrance set back
    r0 = BAY - 2.7
    back = curve(r0, 20)
    P = Path([nw] + back + [sw])
    H = []
    for a in (-20, -10, 0, 10, 20):
        s = P.near(*front(r0, a))
        H.append(dict(s0=s - .82, s1=s + .82, z0=.14, z1=2.75, depth=.12))
    for h in wall(so, P, .12, FL - .3, C['wall'], H):
        window(h, 2, .5, 'hall', .08)
    lift = lambda pts, z: [(*p, z) for p in pts]
    a, b = [nw] + bayarc[1:-1] + [sw], [nw] + curve(r0)[1:-1] + [sw]
    strip(so, lift(a, .12), lift(b, .12), C['floor'])
    strip(so, lift(b, FL - .3), lift(a, FL - .3), C['soffit'])
    strip(so, lift(a, FL - .3), lift(a, FL), C['trim'])
    strip(so, lift(a, 0), lift(a, .12), C['plinth'])
    for i in range(6):
        t = -25 + 10 * i
        x, y = front(BAY - .4, t)
        t = math.radians(180 + t)
        bar(so, (x, y, .12), (x, y, FL - .3), .38, .38, C['trim'], up=(math.cos(t), math.sin(t), 0), ends=False, parts=3)

    # ------------------------------------------------------------------ roofs
    # tower: tiles, a thin edge, the white crescent and the strip of roof glass behind it
    a = math.degrees(math.asin(10.1 / 11.8))
    rin, rg = BAY - 2.9, BAY - 1.75
    tiles = [(corner, CY - 10.1)] + arc(CX, CY, 11.8, -a, a, 30) + [(corner, CY + 10.1), nw] + curve(rin, 20) + [sw]
    flat(so, tiles, TOP, C['tile'], 'tile', 1.7, .1)
    edge = [sw, (corner, CY - 10.1)] + arc(CX, CY, 11.8, -a, a, 30) + [(corner, CY + 10.1), nw]
    g = lambda d: [(CX + (x - CX) * (1 + d / math.dist((x, y), (CX, CY))), CY + (y - CY) * (1 + d / math.dist((x, y), (CX, CY)))) for x, y in edge]
    strip(so, lift(g(.22), TOP - .34), lift(g(.22), TOP + .1), C['trim'], uneven=.09)
    strip(so, lift(g(.22), TOP + .1), lift(g(-.08), TOP + .1), C['trim'], uneven=.12)
    strip(so, lift(g(-.08)[::-1], TOP), lift(g(-.08)[::-1], TOP + .1), C['trim'])
    strip(so, lift([p for p in [sw, (corner, CY - 10.1)] + arc(CX, CY, WALLR[3], -a, a, 30) + [(corner, CY + 10.1), nw]], TOP - .32), lift(g(.22), TOP - .34), C['soffit'])
    co, ci = curve(BAY + .22), curve(rg)
    # the crescent rises towards its outer edge
    strip(so, lift(co, TOP + .5), lift(ci, TOP + .12), C['trim'], uneven=.04)
    strip(so, lift(co, TOP - .34), lift(co, TOP + .5), C['trim'])
    strip(so, lift(bayarc, TOP - .32), lift(co, TOP - .34), C['soffit'])
    for p, q, f in ((co[0], ci[0], 1), (co[-1], ci[-1], 0)):
        so.face([(*(q if f else p), TOP - .3), (*(p if f else q), TOP - .3), (*(p if f else q), TOP + (.5 if f else .12)), (*(q if f else p), TOP + (.12 if f else .5))], [(0, 0), (2.3, 0), (2.3, .7), (0, .7)], so.island(), None, 'plain', C['trim'])
    m = 16
    for i in range(m):
        t0, t1 = -HALF + 2 * HALF * i / m, -HALF + 2 * HALF * (i + 1) / m
        p = front
        glass.append(dict(quad=[(*p(rg, t0), TOP + .1), (*p(rg, t1), TOP + .1), (*p(rin, t1), TOP + .62), (*p(rin, t0), TOP + .62)], kind='roof', a=p(rg, t0), b=p(rg, t1), z0=TOP, z1=TOP + .6, n=(0, 0)))
        bar(so, (*p(rg + .02, t0), TOP + .13), (*p(rin - .02, t0), TOP + .65), .1, .08, C['trim'], ends=False)
    bar(so, (*p(rg + .02, t1), TOP + .13), (*p(rin - .02, t1), TOP + .65), .1, .08, C['trim'], ends=False)
    ring(so, BX, CY, rin, TOP + .66, .12, C['trim'], 24, 180 - HALF, 180 + HALF)
    strip(so, lift(curve(rin, 24)[::-1], TOP), lift(curve(rin, 24)[::-1], TOP + .62), C['trim'])

    # the ring of ten hooked fins with round rails between them
    R = 8.0
    for i in range(10):
        t = math.radians(180 + 36 * i)
        c, s = math.cos(t), math.sin(t)
        T = (-s, c, 0)
        prof = [(R + .3, 0), (R + .22, 2.55), (R + .05, 2.95), (R - 1.45, 3.3), (R - 1.5, 3.1), (R - .3, 2.45), (R - .32, 0)]
        q = [[(CX + c * r - s * w, CY + s * r + c * w, TOP + z) for r, z in prof] for w in (-.13, .13)]
        so.face(q[0], mat='small', col=C['fin'])
        so.face(q[1][::-1], mat='small', col=C['fin'])
        for j in range(len(prof)):
            k = (j + 1) % len(prof)
            so.face([q[0][k], q[0][j], q[1][j], q[1][k]], mat='small', col=C['fin'])
    for z in (.5, .95, 1.4, 1.85, 2.3):
        ring(so, CX, CY, R + .02, TOP + z, .075, C['fin'], 60)
    block(so, CX + .6, CY - .3, CX + 1.1, CY + .1, TOP, TOP + .3, lin('#6d6a64'))

    # side parts and the east half of the wings: tiles behind rails
    e = WALLX[2]
    yo = 9.95
    flat(so, [(W_ST, CY + 10.1)] + [(x, CY + math.sqrt(11.5 ** 2 - (x - CX) ** 2)) for x in (148.7, 149.4, 150., e)] + [(e, Y1), (W_ST, Y1)], STEM, C['tile'], 'tile2', 1.8, .12)
    flat(so, [(W_ST, Y0), (e, Y0)] + [(x, CY - math.sqrt(11.5 ** 2 - (x - CX) ** 2)) for x in (e, 150., 149.4, 148.7)] + [(W_ST, CY - 10.1)], STEM, C['tile'], 'tile', 1.8, .12)
    flat(so, [(W_S, S0), (e, S0), (e, Y0), (W_ST, Y0), (W_ST, S1), (W_S, S1)], LOW, C['tile'], 'tile', 1.8, .08)
    flat(so, [(140.3, Y1), (e, Y1), (e, N1), (140.3, N1)], LOW, C['tile'], 'tile', 1.8, .08)
    rail(Path([(e - .08, CY + yo + .6), (e - .08, Y1 - .1), (W_ST + .1, Y1 - .1), (W_ST + .1, nb)]), STEM)
    rail(Path([(W_ST + .1, sb), (W_ST + .1, Y0 + .1), (e - .08, Y0 + .1), (e - .08, CY - yo - .6)]), STEM)
    # white parapets round the two lower roofs
    for pts in ([(W_S, S1), (W_S, S0), (e, S0), (e, Y0)], [(e, Y1), (e, N1), (140.3, N1)]):
        ins = [(x + (.22 if x == W_S else -.22 if x == e else 0), y + (.22 if y == S0 else -.22 if y == N1 else 0)) for x, y in pts]
        strip(so, lift(pts, 2 * FL), lift(pts, LOW + .6), C['trim'], uneven=.07)
        strip(so, lift(pts, LOW + .6), lift(ins, LOW + .6), C['trim'], uneven=.1)
        strip(so, lift(ins[::-1], LOW), lift(ins[::-1], LOW + .6), C['trim'])
    block(so, W_S, S1 - .22, W_ST, S1, LOW, LOW + .3, C['trim'])
    block(so, 139.7, S0 + .25, 139.85, S1, LOW, LOW + .07, lin('#8a6a58'))                 # joint in the roof
    wall(so, Path([(W_ST, Y0 + .2), (W_ST, S1)]), LOW, LOW + .3, C['trim'])

    # stair blocks: inner side and top of the solid parapet
    for y0, y1 in ((CY + 10.1, nb), (sb, CY - 10.1)):
        strip(so, [(W_ST, y1, STEM + .95), (W_ST, y0, STEM + .95)], [(W_ST + .22, y1, STEM + .95), (W_ST + .22, y0, STEM + .95)], C['trim'], uneven=.1)
        wall(so, Path([(W_ST + .22, y0), (W_ST + .22, y1)]), STEM, STEM + .95, C['trim'])

    # north wing: pale metal roof with a raised edge, on short walls above the third floor
    x1 = 140.3
    wall(so, Path([(x1, N0 + .2), (x1, N1), (W_N, N1), (W_N, N0 + .2), (x1, N0 + .2)]), STEM + .1, METAL - .1, C['wall'])
    wall(so, Path([(W_ST + GAL, N0 + .2), (x1, N0 + .2)]), LOW, STEM + .1, C['wall'])
    o = .45
    rf = [(W_N - o, N0 - o), (x1 + o, N0 - o), (x1 + o, N1 + o), (W_N - o, N1 + o)]
    slope = lambda x, y: METAL + .25 + .55 * (1 - abs(y - (N0 + N1) / 2) / ((N1 - N0) / 2 + o))
    flat(so, rf, METAL, C['metal'], 'metal', 2.4, .04, height=slope)
    q = rf + rf[:1]
    qi = [(x + (.16 if x < 130 else -.16), y + (.16 if y < 70 else -.16)) for x, y in q]
    strip(so, lift(q, METAL - .25), lift(q, METAL + .42), C['trim'], uneven=.06)
    strip(so, lift(q, METAL + .42), lift(qi, METAL + .42), C['trim'])
    strip(so, lift(qi[::-1], METAL + .2), lift(qi[::-1], METAL + .42), C['trim'])
    strip(so, lift([(W_N, N0 + .2), (x1, N0 + .2), (x1, N1), (W_N, N1), (W_N, N0 + .2)], METAL - .25), lift(q, METAL - .25), C['soffit'])

    # stair heads on the north block, brown metal boxes in the photo
    for x0, y0, xx, yy, z in ((142.4, 67.0, 146.8, 70.0, 2.5), (144.4, 71.0, 146.8, 76.4, 2.1)):
        block(so, x0 + .2, y0 + .2, xx - .2, yy - .2, LOW, LOW + z, C['wall'], top=C['dark'])
        block(so, x0, y0, xx, yy, LOW + z, LOW + z + .14, C['dark'], bottom=True)

    # steel water tanks on both side parts, with their stand and pipes
    for x, y in ((144.2, 54.2), (144.3, 17.7)):
        for i in range(3):
            X = x + (i - 1) * 1.1
            tank(so, (X, y - 1, STEM + 1.3), (X, y + 1, STEM + 1.3), .49, C['steel'])
        for dy in (-.55, .55):
            bar(so, (x - 1.6, y + dy, STEM + .75), (x + 1.6, y + dy, STEM + .75), .1, .12, C['steel'])
            for dx in (-1.4, 0, 1.4):
                bar(so, (x + dx, y + dy, STEM), (x + dx, y + dy, STEM + .7), .09, .09, C['steel'], up=(1, 0, 0), ends=False)
        s = -1 if y > CY else 1
        bar(so, (x - 1.9, y + s * 1.6, STEM + .5), (x + 3.5, y + s * 1.6, STEM + .5), .07, .07, C['trim'])
        bar(so, (x, y + s * .9, STEM + .9), (x, y + s * 1.6, STEM + .5), .06, .06, C['trim'])
        bar(so, (x - 1.9, y + s * 1.6, STEM), (x - 1.9, y + s * 1.6, STEM + 1.7), .07, .07, C['trim'], up=(1, 0, 0))
        block(so, x + 1.9, y + s * 2.1 - .5, x + 2.9, y + s * 2.1 + .5, STEM, STEM + .25, C['trim'])

    # cooling units standing on the east ledges
    for k, ys in ((0, (12.2, 13.3, 21.0, 58.1)), (1, (12.1, 13.2, 14.4, 20.6, 21.7, 60.2)), (1, (56.0,))):
        for y in ys:
            x = WALLX[k + 1] + .55
            z = (k + 1) * FL
            bar(so, (x, y - .42, z + .38), (x, y + .42, z + .38), .34, .62, C['ac'])
            bar(so, (x + .175, y - .24, z + .38), (x + .175, y + .16, z + .38), .02, .4, lin('#7d8486'), ends=False)
    for y in (2.0, 28.4, 44.0, 63.8):                                # rain pipes
        for k in range(3):
            x = WALLX[k] + .1
            if abs(y - CY) > 11 and (k < 2 or Y0 < y < Y1):
                bar(so, (x, y, k * FL), (x, y, (k + 1) * FL - .2), .1, .1, C['trim'], up=(1, 0, 0), ends=False)

    # paved crescent at the foot of the tower on the east (yellowish in the satellite picture; ASSUMED to be a low step)
    a, b = arc(CX, CY, 17.6, -30, 30, 16), arc(CX, CY, 13.3, -30, 30, 16)
    strip(so, lift(a, .15), lift(b, .15), lin('#d9cfae'))
    strip(so, lift(a, 0), lift(a, .15), lin('#d0c6a6'))
    for i, j in ((0, 1), (-1, 0)):
        p, q = (b[i], a[i]) if j else (a[i], b[i])
        wall(so, Path([p, q]), 0, .15, lin('#d0c6a6'))
    return so, glass
