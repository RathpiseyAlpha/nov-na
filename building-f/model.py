"""Building F of ITC as geometry, in campus coordinates (metres).

Roof outlines from April 2026 imagery. ITC gallery pp7 and Fedora ITC_PP4/PP6 show
the upper levels above a recessed base. See references/README.md for the sources.
Dimensions, unseen elevations, and the layout behind the arcade remain estimates.
"""
import math
from kit import Soup, Path, arc, wall, strip, flat, block, bar, ring, tank, lin, noise, tone

CX, CY = 143.0, 36.2                       # centre of the round tower
FL = 4.4                                   # estimated from courtyard slab spacing, not surveyed
STEM = 4 * FL + .35                        # ground and three upper galleries
LOW = 3 * FL + .35                         # ground and two upper galleries
TOP = 5 * FL - .2                          # open base and four rows on the tower
METAL = STEM + 1.15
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

C = {k: lin(v) for k, v in dict(wall='#f3f1ec', trim='#fbfaf7', inner='#e4e6e5', tile='#ffffff', ledge='#ffffff', soffit='#e9e5db', metal='#ffffff', frame='#ced7d7', bay='#f7f8f6', groove='#8f9492', dark='#5b4038', door='#5e7774', steel='#c9cfd2', ac='#e4e4df', plinth='#cfc9bd', floor='#cdbfae', fin='#f6f4ef').items()}


def east(xe, r, y0, y1, n=22):
    """the line of the east side: straight, round the tower, straight again, from south to north"""
    a = math.degrees(math.acos((xe - CX) / r))
    return [(xe, y0)] + arc(CX, CY, r, -a, a, n) + [(xe, y1)]


def build():
    so, glass = Soup(), []

    def lift(pts, z):
        return [(*p,z) for p in pts]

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
    for k in range(-1, 3):  # -1 is the ground floor below the three stepped elevations
        z0, z1 = (k + 1) * FL, (k + 2) * FL - .18                    # stops under the ledge, which slopes
        xe, r = WALLX[max(0, k)], WALLR[max(0, k)]
        P = Path([(W_S, S1), (W_S, S0)] + east(xe, r, S0, N1) + [(W_N, N1), (W_N, N0 + GAL)] if k < 2 else [(W_ST, Y0)] + east(xe, r, Y0, Y1) + [(140.3, Y1), (140.3, N1), (W_N, N1), (W_N, N0 + GAL)])
        lo_y, hi_y = (S0, N1) if k < 2 else (Y0, Y1)
        H = []

        def hole(s, w, lo, hi, **k2):
            H.append(dict(s0=s - w / 2, s1=s + w / 2, z0=z0 + lo, z1=z0 + hi, **k2))
        at = lambda x, y: P.near(x, y)
        # south face (ASSUMED: same wide windows as the east side) and the ends of the wings
        if k < 2:
            for i in range(7):
                hole(at(W_S + 2.7 + i * 4.6, S0), 2.7, .95, 2.65, panes=4, transom=.5)
            # South end in ITC_PP6 has a continuous glass base and a solid panel above.
            if k == -1:
                for y in (S0 + 2.4, S0 + 7.0):
                    hole(at(W_S, y), 4.1, .63, 3.14, panes=4, transom=.72)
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
        for h in wall(so, P, z0, z1, C['wall'], H, foot=.16 if k == -1 else 0., zextra=(.45,) if k == -1 else ()):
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
        if k == -1:
            wall(so, Path(east(xe, r, S0, N1)), z1, FL, C['wall'])
            wall(so, Path([(W_S, S0), (xe, S0)]), z1, FL, C['wall'])
            wall(so, Path([(xe, N1), (W_N, N1)]), z1, FL, C['wall'])
            continue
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
        strip(so, lift(outer, zz - drop), lift(inner, zz), C['ledge'], 'ledge', .1)
        strip(so, lift(outer, zz - drop - .2), lift(outer, zz - drop), C['trim'], uneven=.09)
        strip(so, lift(below, zz - .2), lift(outer, zz - drop - .2), C['soffit'])
        for x, y0, y1 in ((W_S, S0 - o, S0), (W_N, N1, N1 + o)) if k < 2 else ():
            wall(so, Path([(x, y1), (x, y0)]), zz - drop - .2, zz, C['trim'])
        if k == 2:
            wall(so, Path([(ix, Y0), (xl, Y0)]), zz - drop - .2, zz, C['trim'])
            wall(so, Path([(xl, Y1), (ix, Y1)]), zz - drop - .2, zz, C['trim'])

    # ------------------------------------------------------------------ courtyard side: open corridors on two sides of each half

    def fascia(O, z):
        """Three horizontal slots in each white spandrel panel, as in ITC_PP4."""
        for a, b in zip(O.s, O.s[1:]):
            n = max(1, round((b - a) / 1.95))
            nx, ny = O.out(a, b)
            p = lambda t, h: (O.at(t)[0] + .035 * nx, O.at(t)[1] + .035 * ny, z + h)
            for h, depth in ((-.40, .095), (-.245, .068), (-.105, .068), (.045, .115)):
                bar(so, p(a,h), p(b,h), .115, depth, C['trim'], ends=True, parts=n)
            for j in range(n + 1):
                s = a + (b-a)*j/n
                bar(so, p(s,-.36), p(s,.04), .13, .12, C['trim'], up=(nx,ny,0), ends=False)

    def guard(O, z):
        for a, b in zip(O.s, O.s[1:]):
            nx, ny = O.out(a, b)
            p = lambda t, h: (O.at(t)[0] - .09*nx, O.at(t)[1] - .09*ny, z + h)
            n = max(1, round((b-a)/2.05))
            for h in (.29, .50, .71):
                bar(so, p(a,h), p(b,h), .034, .034, C['steel'], parts=n, ends=False)
            bar(so, p(a,.94), p(b,.94), .16, .115, C['trim'], parts=n)
            for i in range(n+1):
                s = a + (b-a)*i/n
                bar(so, p(s,0), p(s,.9), .12, .12, C['trim'], up=(nx,ny,0), ends=False)

    def gallery(outer, inner, floors, roof):
        O, I = Path(outer), Path(inner)
        for k in floors:
            z0, top = k * FL, (k + 1) * FL
            zf = z0 if k else .28
            strip(so, lift(outer, zf), lift(inner, zf), C['floor'], uneven=.06)
            strip(so, lift(inner, top - .38), lift(outer, top - .38), C['soffit'])
            strip(so, lift(outer, top - .38), lift(outer, top), lin('#8b8882'))
            fascia(O, top)
            if k == 0:
                strip(so, lift(outer, 0), lift(outer, zf), C['plinth'])
            if k == floors[-1]:
                strip(so, lift(outer, top), lift(outer, top + roof), C['trim'])
            # Fewer doors and wider grouped windows. Exact room partitions unknown.
            H = []
            for a, b in zip(I.s, I.s[1:]):
                n = max(1, round((b-a) / (5.6 if k else 6.4)))
                for j in range(n):
                    start, width = a + j*(b-a)/n, (b-a)/n
                    if k == 0:
                        # Corner opening visible beneath the walkway in PP4.
                        if a > 0 and j == 0 and outer[0][0] == W_ST:
                            H.append(dict(s0=start+.1, s1=start+2.65, z0=zf, z1=top-.38, depth=2., passage=True))
                            start, width = start+2.65, width-2.65
                        H.append(dict(s0=start+.26, s1=start+width-.26, z0=.85, z1=3.13, depth=.14))
                    else:
                        H.append(dict(s0=start+.36, s1=start+1.42, z0=zf, z1=zf+2.34, door=True, depth=.12))
                        H.append(dict(s0=start+1.99, s1=min(start+4.65,start+width-.38), z0=zf+.87, z1=zf+2.55, depth=.12))
            for h in wall(so, I, zf, top - .38, C['inner'], H):
                if h.get('passage'):
                    wall(so,Path([h['a'],h['b']]),zf,top-.38,lin('#59625e'))
                elif h.get('door'):
                    window(h, 1, .46, 'door', .065, C['door'])
                    a, b = h['a'], h['b']
                    for i in range(3):
                        z = zf+2.65+i*.115
                        bar(so, (*a,z), (*b,z), .29, .053, C['groove'], ends=False)
                else:
                    window(h, 4 if k else 5, .5 if k else .72, bars=.045)
            # Cantilevered upper walkways. Only the base has a row of piers.
            for a, b in zip(O.s, O.s[1:]):
                nx, ny = O.out(a, b)
                n = max(1, round((b-a) / (4.25 if k else 6.5)))
                for j in range(n+1):
                    x,y = O.at(min(b-.24, max(a+.24, a+(b-a)*j/n)))
                    if not k:
                        p = (x-nx*.52, y-ny*.52)
                        bar(so, (*p,zf), (*p,top-.38), .42, .42, C['trim'], up=(nx,ny,0), ends=False, parts=3)
                    bar(so, (x-.08*nx,y-.08*ny,top-.49), (x-GAL*nx,y-GAL*ny,top-.49),
                        .21, .23, C['soffit'], ends=False)
            if k:
                guard(O, zf)
        # Low step at the courtyard edge.
        if 0 in floors:
            for a,b in zip(O.s,O.s[1:]):
                nx,ny = O.out(a,b)
                p = lambda s: (O.at(s)[0]+nx*.16,O.at(s)[1]+ny*.16,.07)
                bar(so,p(a),p(b),.33,.14,lin('#d4c6ad'),parts=6)

    nb, sb = 53.8, 18.6
    gallery([(W_N, N0), (W_ST, N0), (W_ST, nb)], [(W_N, N0 + GAL), (W_ST + GAL, N0 + GAL), (W_ST + GAL, nb)], range(4), STEM - 4 * FL + .1)
    gallery([(W_ST, sb), (W_ST, S1), (W_S, S1)], [(W_ST + GAL, sb), (W_ST + GAL, S1 - GAL), (W_S, S1 - GAL)], range(3), LOW - 3 * FL)
    gallery([(W_ST, sb), (W_ST, Y0)], [(W_ST + GAL, sb), (W_ST + GAL, Y0)], (3,), STEM - 4 * FL + .1)
    for y, sign in ((nb,1), (sb,-1)):
        q = [(W_ST + GAL, y), (W_ST, y)]
        wall(so, Path(q if sign == 1 else q[::-1]), FL, 4*FL, C['wall'])
    for x, y0, y1, count in ((W_N, N0+GAL, N0, 4), (W_S, S1, S1-GAL, 3)):
        end = Path([(x,y0),(x,y1)])
        for k in range(1,count):
            guard(end, k*FL)
            fascia(end, k*FL)
        wall(so,end,0,.28,C['plinth'])
    # Solid end to the south lecture wing. Preserve the plaque proportions without
    # inventing a dedication. Lower glazing and the overhang are visible in PP6.
    for i in range(4):
        y = S0 + 1.46 + 2.12*i
        for lo,hi in ((FL+.82, FL+3.25), (FL+5.32, LOW-.65)):
            block(so,W_S-.105,y-.39,W_S+.015,y+.39,lo,hi,C['trim'],bottom=True)
    block(so,W_S-.15,S0+1.12,W_S+.01,S0+8.18,FL+3.59,FL+5.08,lin('#582e21'),bottom=True)
    for z in (FL+3.68,FL+4.99):
        bar(so,(W_S-.17,S0+1.21,z),(W_S-.17,S0+8.09,z),.055,.055,lin('#d5ad62'))
    for y in (S0+1.21,S0+8.09):
        bar(so,(W_S-.17,y,FL+3.68),(W_S-.17,y,FL+4.99),.055,.055,lin('#d5ad62'),up=(1,0,0))

    # ------------------------------------------------------------------ west front: stair blocks, slanted corners and the round glazed front
    nw, sw = (133.2, CY + 7.1), (133.2, CY - 7.1)
    front = lambda r, a: (BX + r * math.cos(math.radians(180 + a)), CY + r * math.sin(math.radians(180 + a)))       # a point of the west front
    curve = lambda r, n=28: arc(BX, CY, r, 180 - HALF, 180 + HALF, n)
    bayarc = curve(BAY)
    corner = 135.9
    for k in range(4):
        z0, z1 = (k + 1) * FL, (k + 2) * FL if k < 3 else TOP - .3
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
            for h in wall(so, P, z0, zt, C['wall'], H):
                window(h, 1, h.get('tr', 0), bars=.032)
        # round front: pale panels with fine upright lines, four slim dark windows on each floor
        P = Path(bayarc)
        H = []
        for a in (-26, -15, 15, 26):
            s = P.near(*front(BAY, a))
            H.append(dict(s0=s - .4, s1=s + .4, z0=z0 + .3, z1=z1 - .16, depth=.075))
        for h in wall(so, P, z0, z1, C['bay'], H):
            window(h, 2, (z1-z0)/2-.2, bars=.032)
        for zg in (z0 + .16, z1 - .085):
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
            bar(so, (x + nx * .05, y + ny * .05, z0 + .2), (x + nx * .05, y + ny * .05, z1 - .10), .3 if wide else .07, .22 if wide else .12, C['trim'], up=(nx, ny, 0), ends=False, skip=(0,), parts=2)

    # PP7 has alternating strips of louvres and glazing on the curved front.
    # A single narrow reveal per blade keeps the fine lines legible at walking distance.
    for angle in (-21, -10, 0, 10, 21):
        for k in range(1,5):
            cap = (k+1)*FL if k<4 else TOP-.3
            for j in range(23):
                z = k*FL+.34 + j*(cap-k*FL-.65)/22
                a, b = front(BAY+.03, angle-1.72), front(BAY+.03, angle+1.72)
                so.face([(*a,z), (*b,z), (*b,z+.029), (*a,z+.029)], mat='small', col=lin('#bec4c4'))

    # Recessed stair foyers beneath the two solid returns. The stair starts are
    # visible in PP4, their depth and the mirrored north flight are estimates.
    for side, yend in ((-1,sb),(1,nb)):
        Y = lambda d: CY + side*d
        def box(x0,d0,x1,d1,lo,hi,col,**kw):
            y0,y1 = sorted((Y(d0),Y(d1)))
            block(so,x0,y0,x1,y1,lo,hi,col,**kw)
        footprint = [(133.2,Y(7.1)),(corner,Y(10.1)),(W_ST,Y(10.1)),(W_ST,yend),
                     (W_ST+GAL,yend),(144,yend),(144,Y(7.1))]
        flat(so, footprint, FL-.29, C['soffit'], up=False)
        flat(so, footprint, .28, C['floor'])
        wall(so, Path(footprint[:4][::-side]), 0, .28, C['plinth'])
        strip(so, lift(footprint[:4][::-side],FL-.29), lift(footprint[:4][::-side],FL), C['wall'])
        box(134.3,7.10,142.1,7.34,.28,FL-.29,C['inner'])
        box(141.95,7.1,144,17.6,.28,FL-.29,C['inner'])
        box(137.9,13.65,142.1,17.6,.28,FL-.29,C['inner'])
        box(137.78,13.75,137.91,17.45,2.38,3.17,lin('#635f54'))
        for j in range(5):
            box(137.72,13.75,137.84,17.45,2.405+j*.151,2.48+j*.151,C['trim'])
        for d in (13.7,14.95,16.2,17.48):
            box(137.7,d-.04,137.85,d+.04,2.36,3.2,C['trim'])
        fascia(Path(footprint[2:4][::-side]),FL)
        box(135.9,7.4,142.1,7.8,.28,FL-.29,C['inner'])
        box(135.82,12.57,136.46,13.15,0,FL-.29,C['trim'])
        for j in range(11):
            box(136.25+j*.30,8.1,136.56+j*.30,11.2,.28,.28+(j+1)*.16,lin('#d1c9b8'))
        box(139.55,8.1,142,11.2,.28,2.04,lin('#d1c9b8'))
        for d in (8.14,11.16):
            bar(so,(136.4,Y(d),1.28),(139.6,Y(d),2.99),.071,.085,C['steel'])
            for j in (0,5,10):
                z=.44+j*.16
                bar(so,(136.4+j*.30,Y(d),z),(136.4+j*.30,Y(d),z+.85),.05,.05,C['steel'],up=(1,0,0))
        box(135.5,7.9,137.98,11.4,0,.28,C['floor'])
        box(135.14,7.9,135.52,11.4,0,.14,C['floor'])
        for j in range(2):
            box(W_ST-.70+j*.35,10.1,W_ST,17.6,0,.14*(j+1),lin('#d9ccb6'))
        # White raised planters flank the stairs. Leave the stair approaches clear.
        for x,d0,d1 in ((135.0,7.26,7.93),(137.03,14.3,18.35)):
            box(x,d0,x+.73,d1,0,.38,C['trim'],top=lin('#51453a'))
            # Low staggered clusters keep the hedge silhouette irregular.
            count = max(2, round((d1-d0)/.26))
            for j in range(count):
                y = Y(d0 + (j+.5)*(d1-d0)/count)
                radius = .31 + .05*noise(x,y,s=5.)
                h = .62 + .07*noise(x,y,s=7.)
                cx = x+.36+.04*math.sin(4*j)
                lower = arc(cx,y,radius,0,360,7)
                upper = arc(cx,y,radius*.65,0,360,7)
                for a,b,c,d in zip(lower,lower[1:],upper,upper[1:]):
                    color = tone(lin('#4d7134'),(*a,h),.32)
                    so.face([(*a,.38),(*b,.38),(*d,h),(*c,h)],mat='small',col=color)
                    so.face([(*c,h),(*d,h),(cx,y,h+.085)],mat='small',col=tone(lin('#6c8c42'),(*d,h),.32))

    # Two round supports and a wide, low stepped apron, with doors in deep shade.
    r0 = BAY - 4.45
    back = curve(r0, 20)
    P = Path([nw] + back + [sw])
    H = []
    for angle in (-21,-10.5,0,10.5,21):
        s = P.near(*front(r0, angle))
        H.append(dict(s0=s-.81, s1=s+.81, z0=.28, z1=2.91, depth=.12))
    for h in wall(so,P,.28,FL-.29,C['inner'],H):
        window(h,2,.5,'hall',.07)
    a, b = [nw] + bayarc[1:-1] + [sw], [nw] + curve(r0)[1:-1] + [sw]
    strip(so, lift(b, FL-.29), lift(a, FL-.29), C['soffit'])
    strip(so, lift(a, FL-.29), lift(a, FL), C['trim'])
    landing = curve(BAY + 1.08)
    lower = curve(BAY + 1.48)
    strip(so,lift(landing,.28),lift(b,.28),lin('#cdbda6'))
    strip(so,lift(landing,.14),lift(landing,.28),lin('#bea989'))
    strip(so,lift(lower,.14),lift(landing,.14),lin('#deceaf'))
    strip(so,lift(lower,0),lift(lower,.14),lin('#b7a78f'))
    for end in (0,-1):
        line = [lower[end],landing[end],b[end]][::1 if end else -1]
        wall(so,Path(line),0,.14,C['plinth'])
        wall(so,Path([landing[end],b[end]][::1 if end else -1]),.14,.28,C['plinth'])
    for angle in (-22,22):
        x,y = front(BAY-.85,angle)
        circle = arc(x,y,.355,0,360,24)
        wall(so,Path(circle),.28,FL-.29,C['trim'],foot=.08)
        ring(so,x,y,.36,.345,.08,C['plinth'],24)
        ring(so,x,y,.365,FL-.36,.11,C['trim'],24)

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
        strip(so, lift(pts, 3 * FL), lift(pts, LOW + .6), C['trim'], uneven=.07)
        strip(so, lift(pts, LOW + .6), lift(ins, LOW + .6), C['trim'], uneven=.1)
        strip(so, lift(ins[::-1], LOW), lift(ins[::-1], LOW + .6), C['trim'])
    guard(Path([(W_ST, S1), (W_S, S1), (W_S,S1-GAL)]), LOW)
    block(so, 139.7, S0 + .25, 139.85, S1, LOW, LOW + .07, lin('#8a6a58'))                 # joint in the roof
    wall(so, Path([(W_ST, Y0 + .2), (W_ST, S1)]), LOW, LOW + .3, C['trim'])

    guard(Path([(W_S,S1-GAL),(W_S,S0),(e,S0)]), LOW+.59)
    # stair blocks: inner side and top of the solid parapet
    for y0, y1 in ((CY + 10.1, nb), (sb, CY - 10.1)):
        strip(so, [(W_ST, y1, STEM + .95), (W_ST, y0, STEM + .95)], [(W_ST + .22, y1, STEM + .95), (W_ST + .22, y0, STEM + .95)], C['trim'], uneven=.1)
        wall(so, Path([(W_ST + .22, y0), (W_ST + .22, y1)]), STEM, STEM + .95, C['trim'])

    # north wing: pale metal roof with a raised edge, on short walls above the fourth floor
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
            z = (k + 2) * FL
            bar(so, (x, y - .42, z + .38), (x, y + .42, z + .38), .34, .62, C['ac'])
            bar(so, (x + .175, y - .24, z + .38), (x + .175, y + .16, z + .38), .02, .4, lin('#7d8486'), ends=False)
    for y in (2.0, 28.4, 44.0, 63.8):                                # rain pipes
        for k in range(3):
            x = WALLX[k] + .1
            if abs(y - CY) > 11 and (k < 2 or Y0 < y < Y1):
                bar(so, (x, y, (k + 1) * FL), (x, y, (k + 2) * FL - .2), .1, .1, C['trim'], up=(1, 0, 0), ends=False)

    # paved crescent at the foot of the tower on the east (yellowish in the satellite picture; ASSUMED to be a low step)
    a, b = arc(CX, CY, 17.6, -30, 30, 16), arc(CX, CY, 13.3, -30, 30, 16)
    strip(so, lift(a, .15), lift(b, .15), lin('#d9cfae'))
    strip(so, lift(a, 0), lift(a, .15), lin('#d0c6a6'))
    for i, j in ((0, 1), (-1, 0)):
        p, q = (b[i], a[i]) if j else (a[i], b[i])
        wall(so, Path([p, q]), 0, .15, lin('#d0c6a6'))
    return so, glass
