"""Building A of ITC as geometry, in campus coordinates (metres).

Measured: plan from the satellite picture of 4 April 2026 with the lean of the roofs taken out; heights from two photos (the entrance front and the
south-west corner), solved together. The front block is 16 bays of 4.5 m, the louvred bar is made of boxes 2.25 m wide.
The garden side of the front block: one ground photo ITC posted on 31 January 2022, seen from the covered way, with the camera worked out by the same solver.
ASSUMED marks what no source shows.
"""
import math
from parts import *
import blend

X0, X1 = -148.7, 9.8                       # the tall louvred bar
YS, YN = -6.3, 6.4                         # its long sides
XE, YE = -25.9, 8.8                        # from here to the east it is deeper on the north side
FX0, BAY, N = -26.2, 4.5, 16               # the front block: 16 bays
FX1 = FX0 + BAY * N
FY, GY, BY = -9.3, -7.75, 9.6              # front edge of its roof, its glass, its back
BASE, UNDER, FL1 = .15, 4.1, 4.5           # floor of the open hall, underside and top of the first slab
Z0, ROW, ST = 4.5, 1.3, 3.9                # first louvre row, row height, floor to floor
TOP = 16.6                                 # roof edge of the bar
SOF, ROOF = 11.85, 12.45                   # front block: ceiling under the roof edge, top of the roof edge
B1, B2 = 8.05, 8.48                        # beam between its two glazed floors

C = {k: lin(v) for k, v in dict(wall='#e9ebec', white='#f4f5f5', gable='#d9dddd', frame='#ece7da', slat='#e6d6b8', sash='#d4d8d8', red='#d68781', faded='#d99d95', seam='#6e2f2c', tile='#a58d78', ground='#d8dcdc', pink='#d8b8a4',
     floor='#d9cfbe', dark='#3a3836', louv='#c9c8bf', soffit='#e2e2dd', grille='#4a4e50', board='#7a1f1a', ac='#e6e6e2', steel='#c9cfd2', blue='#2256a8', coping='#dcdad2', deck='#e0d8cc', joint='#aeb3b2', cream='#eadfce', pipe='#d9d4c8', door='#3d3f3a', hand='#c4473c').items()}


def garden(so, glass):
    """The north side of the front block. Six closed bays in the east, like the closed bays of the front. Then two bays with an open gallery on the
    first floor and block lattice over it. The gallery goes on under the louvred bar."""
    B, x = Face((FX1, BY), (FX0, BY)), lambda s: FX1 - s
    G0, G1, L = 6 * BAY, 8 * BAY, B.L                                 # the gallery bays; the bar starts at G1
    CE = B1                                                           # ceiling of the gallery
    # closed bays: narrow windows on both sides of every bay line, small upright openings under the roof
    for i in range(6):
        for a, b in ((i * BAY + .22, i * BAY + 1.04), ((i + 1) * BAY - 1.04, (i + 1) * BAY - .22)):
            for z0, z1, bars in ((FL1 + .05, 7.95, (5.38, 6.22, 7.08)), (8.4, 9.95, (9.17,)), (10.3, 11.75, (11.02,))):
                window(so, glass, B, a, b, z0, z1, C['white'], across=bars, w=.06)
        for r in range(4):
            for c in range(4 - r % 2):
                s, z = i * BAY + 1.6 + c * .42 + (r % 2) * .21, 11.42 - r * .35
                rect(so, B, s - .055, s + .055, z, z + .32, .012, C['grille'])
        cooler(so, B, i * BAY + 1.53, 4.78, .1, .85, .78, .34)         # seen in the sixth bay, ASSUMED in the others
    panel(so, B, 0, G0, UNDER, ROOF - .4, C['white'])
    # gallery bays: lattice from the floor of the second storey to the roof, a round vent in both upper corners of a bay
    H = [(i * BAY + .32, (i + 1) * BAY - .32, B2 + .04, 11.8, 'lattice') for i in (6, 7)]
    panel(so, B, G0, G1, B2, ROOF - .4, C['white'], H, (.76, .57))
    for a, b, *_ in H:
        for s in (a + .27, b - .27):
            rect(so, B, s - .27, s + .27, 11.26, 11.8, .0, C['white'])
            for r, o, c in ((.22, .012, 'pipe'), (.16, .02, 'grille')):
                so.face([B(s + r * math.cos(t), 11.53 + r * math.sin(t), o) for t in (math.pi * k / 6 for k in range(12))], mat='small', col=C[c])
    run(so, B, 0, G1, [(0, ROOF - .4), (.42, ROOF - .34), (.42, ROOF), (-.35, ROOF), (-.35, ROOF - .1)], C['white'])
    # the first slab along the whole side, the beam over the gallery
    run(so, B, 0, L, [(-.1, UNDER), (.02, UNDER), (.02, FL1), (0, FL1)], C['white'])
    run(so, B, G0, G1, [(-.3, CE), (-.3, B2 - .06), (.05, B2 - .06), (.05, B2), (-.02, B2)], C['white'])
    run(so, B, G1, L, [(-.02, CE), (.02, CE), (.02, B2), (YE - BY, B2)], C['white'])      # under the bar; the height of its edge is ASSUMED
    for s, q in ((G1, [(0, ROOF - .4), (0, ROOF), (.42, ROOF), (.42, ROOF - .34)]), (0, [(0, ROOF - .4), (.42, ROOF - .34), (.42, ROOF), (0, ROOF)]),
                 (G1, [(-.3, CE), (.02, CE), (.02, B2), (-.3, B2)]), (G0, [(-.3, CE), (-.3, B2), (0, B2), (0, CE)])):      # ends of these bands
        so.face([B(s, z, o) for o, z in q], mat='small', col=C['white'])
    # inside: floor, ceiling, back walls. How deep it goes is ASSUMED, but for the two cross walls with their dark doors
    deep, lobby = -2.0, x(G1) - 2 * BAY                               # the bar: two bays deep to a hall, then a corridor 3.2 m wide
    for a, b, y, e in ((x(G0), x(G1), deep, BY - .3), (x(G1), lobby, deep, BY), (lobby, FX0, YN, BY)):
        strip(so, [(b, y, FL1), (a, y, FL1)], [(b, BY, FL1), (a, BY, FL1)], C['floor'])
        strip(so, [(b, e, CE), (a, e, CE)], [(b, y, CE), (a, y, CE)], C['soffit'])
        W = Face((a, y), (b, y))
        sheet(so, W, 0, W.L, FL1, CE, 0, C['cream'])
        n = round(W.L / BAY)
        for i in range(n):
            s = (i + .5) * W.L / n
            if y == deep:
                window(so, glass, W, s - 1.5, s + 1.5, FL1, FL1 + 2.6, C['white'], up=3, across=(FL1 + 2.1,), kind='hall')
            else:
                window(so, glass, W, s - 1.9, s + .7, FL1 + .95, FL1 + 2.6, C['white'], up=3, w=.05)
                rect(so, W, s + .9, s + 1.8, FL1, FL1 + 2.2, .03, C['door'])
    for X, y, d0, d1, h in ((x(G0) - .15, deep, 7.75, 5.3, 2.2), (x(G1) - .15, deep, 6.4, 3.6, 3.05)):
        W = Face((X, BY - .3), (X, y))                                # the face we see looks west
        sheet(so, W, 0, W.L, FL1, CE, 0, C['cream'])
        pane(glass, W, BY - .3 - d0, BY - .3 - d1, FL1, FL1 + h, .02, 'hall')
        frame(so, W, BY - .3 - d0, BY - .3 - d1, FL1, FL1 + h, .05, .07, C['door'], [BY - .3 - (d0 + d1) / 2])
    for X, y0, y1 in ((x(G1) + .15, deep, BY - .3), (lobby, deep, YN), (FX0 + .03, YN, BY)):       # and the sides that look east
        W = Face((X, y0), (X, y1))
        sheet(so, W, 0, W.L, FL1, CE, 0, C['cream'])
    wall(so, Path([(FX0, BY), (FX0, YN)]), UNDER, B2, C['gable'])
    strip(so, [(FX0, YN, B2), (XE, YN, B2)], [(FX0, BY, B2), (XE, BY, B2)], C['white'])
    for W in (Face((XE + .01, YE - .24), (XE + .01, YE)), Face((X1 - .01, YE), (X1 - .01, YE - .24))):      # the ends of the louvred wall over it
        sheet(so, W, 0, .24, B2, TOP - .1, 0, C['frame'])
    # posts: a slim one in front of every bay line from the ground to the roof, and the thick columns of the gallery behind it
    for i in range(9):
        post(so, B, max(i * BAY, .15), .24, BASE, ROOF - .4, .02, .24, C['white'], 4)
    for i in range(6, 17):
        s = min(i * BAY, L - .25) + (.25 if i == 8 else .18 if i == 6 else 0)
        w = .7 if i == 8 else .44
        X = x(s)
        block(so, X - w / 2, BY - .6, X + w / 2, BY - .02, FL1, B2 - .06 if i < 9 else CE, C['white'], top=False)
        # the rail from this column to the next: flat white bars, two wires and a red handrail
        if i < 16 and i != 9:                                         # the covered way to Building B joins in the tenth bay
            a, b = s + w / 2, min((i + 1) * BAY, L - .25) + (.25 if i == 7 else 0) - (.35 if i == 7 else .22)
            bands = [(FL1 + .06, FL1 + .13, .05, 'white'), (FL1 + .24, FL1 + .33, .05, 'white'), (FL1 + .55, FL1 + .565, .015, 'grille'), (FL1 + .7, FL1 + .715, .015, 'grille'), (FL1 + .88, FL1 + .97, .08, 'hand')]
            for z0, z1, d, c in bands:
                bar(so, B(a, (z0 + z1) / 2, -.12), B(b, (z0 + z1) / 2, -.12), d, z1 - z0, C[c], ends=False, parts=3 if d > .02 else 1)
            n = round((b - a) / 1.15)
            for k in range(1, n):
                q = B(a + (b - a) * k / n, 0, -.12)
                bar(so, (*q[:2], FL1), (*q[:2], FL1 + .88), .09, .05, C['white'], up=(1, 0, 0), ends=False)


def build():
    so, glass = Soup(), []
    S, NW, NE = Face((X0, YS), (X1, YS)), Face((XE, YN), (X0 + 3, YN)), Face((X1, YE), (XE, YE))
    L = X1 - X0
    win = lambda k: (1.125, 6.75) if k != 1 else (4.5, 6.75)       # the first window of each floor, read off the photo
    # ---------------------------------------------------------------- the louvred bar
    front = FX0 - X0
    screen(so, glass, S, front, Z0, ROW, 3, ST, 3, C, windows=win, reset=False)
    tall = Face((X0 + 36 * 2.25 * 1.5, YS), (X1, YS))              # behind the front block only the top floor shows
    s1 = X1 - tall.a[0]
    screen(so, glass, tall, s1, Z0, ROW, 3, ST, 3, C, windows=lambda k: (5.625, 6.75), only=ROOF, reset=False)
    screen(so, glass, NW, NW.L, Z0, ROW, 3, ST, 3, C, windows=win, reset=False)
    screen(so, glass, NE, NE.L, Z0, ROW, 3, ST, 3, C, windows=win, only=B2 - .05, reset=False)      # its first floor is an open gallery, see garden()
    top = Z0 + 3 * ST
    for F, a, b in ((S, 0, L), (NW, 0, NW.L), (NE, 0, NE.L)):
        run(so, F, a, b, [(-.24, top + .06), (.04, top + .06), (.04, TOP - .08), (-.35, TOP - .08)], C['frame'])
        run(so, F, a, b, [(0, TOP - .08), (.14, TOP - .08), (.14, TOP + .04), (-.4, TOP + .04)], C['red'], uneven=.02)
    for F, a, b in ((S, 0, front), (NW, 0, NW.L)):                 # edge of the first slab
        run(so, F, a, b, [(-1.6, UNDER), (.02, UNDER), (.02, Z0 - .07), (-.3, Z0 - .07)], C['white'])
    # west end: large panels with fine joints; the north corner is cut out
    W = Path([(X0 + 3, YN), (X0 + 3, 2.9), (X0, 2.9), (X0, YS)])
    wall(so, W, UNDER, TOP, C['gable'], step=3)
    F = Face((X0, 2.9), (X0, YS))
    for i in range(1, 9):
        rect(so, F, 0, F.L, UNDER + i * 1.38, UNDER + i * 1.38 + .03, .012, C['joint'])
    for i in range(1, 4):
        rect(so, F, F.L * i / 4, F.L * i / 4 + .03, UNDER, TOP, .012, C['joint'])
    # east end above the low roof, with its small red door; the step on the north side
    wall(so, Path([(X1, YS), (X1, YE)]), ROOF - .1, TOP, C['white'], step=3)
    E = Face((X1, YS), (X1, YE))
    rect(so, E, .5, 1.5, ROOF + .15, ROOF + 2.2, .03, C['red'])
    wall(so, Path([(XE, YE), (XE, YN)]), B2, TOP, C['gable'])
    # roof: red sheets, falling a little to the north (ASSUMED), dark joints where the building parts meet
    def roof(x0, x1, y0, y1, z0, z1, c):
        n = 1 if x1 - x0 < 6 else math.ceil((x1 - x0) / 4.5)
        P = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        strip(so, [(x, y0, z0) for x in P], [(x, y1, z1) for x in P], c, 'metal', .06)
    seams = [-114.8, -83.6, -52.4, -26.0]
    zr = lambda y: TOP + .02 - (y - YS) * .02
    for a, b in zip([X0] + seams, seams + [X1]):
        yn = YE if a >= XE - .5 else YN
        if a == X0:
            roof(X0, X0 + 3, YS + .1, 2.9, zr(YS), zr(2.9), C['red'])
            a = X0 + 3
        roof(a + .12, b - .12, YS + .1, yn, zr(YS), zr(yn), C['red'])
        strip(so, [(b - .13, YS + .1, zr(YS) - .1), (b + .13, YS + .1, zr(YS) - .1)], [(b - .13, yn, zr(yn) - .1), (b + .13, yn, zr(yn) - .1)], C['seam'])
    # stair and lift houses on the roof
    for x0, y0, x1, y1, h in ((-93.6, -1.6, -87.4, 6.9, 2.2), (-75.4, 2.4, -65.2, 7.2, 2.3), (-31.8, -1.6, -25.4, 8.4, 2.3)):
        block(so, x0 + .45, y0 + .45, x1 - .45, y1 - .45, TOP - .3, TOP + h, C['white'], top=False)
        block(so, x0, y0, x1, y1, TOP + h, TOP + h + .16, C['white'], top=C['tile'], bottom=True)
        rect(so, Face((x1 - .45, y0 + .45), (x1 - .45, y1 - .45)), .8, 1.7, TOP, TOP + 1.95, .02, C['dark'])
    for x in (-59.4, -45.2, -37.0):                                # steel water tanks on the north edge
        tank(so, (x - .9, 5.3, TOP + .9), (x + .9, 5.3, TOP + .9), .62, C['steel'])
    # ground floor of the bar: set back under the slab
    g0, g1 = X0 + 5.6, FX0
    GS, GN = Face((g0, YS + 1.5), (g1, YS + 1.5)), Face((g1, YN - 1.6), (g0, YN - 1.6))
    sheet(so, GS, 0, GS.L, BASE, UNDER, 0, C['ground'])
    sheet(so, GN, 0, GN.L, BASE, UNDER, 0, C['ground'])
    for i in range(int(GS.L // BAY) + 1):
        s = i * BAY
        post(so, GS, min(s, GS.L - .2), .36, 0, UNDER, 0, .16, C['wall'])
        run(so, Face((g0 + s - .15, YS + 1.5), (g0 + s + .15, YS + 1.5)), 0, .3, [(0, UNDER - .34), (1.3, UNDER - .1)], C['soffit'])
        if s + BAY < GS.L + .3:
            window(so, glass, GS, s + .28, min(s + BAY - .28, GS.L - .1), 2.62, 3.82, C['grille'], up=5, w=.05)
    for i in range(int(GN.L // BAY) + 1):                          # garden side: block lattice over windows, and doors
        s = i * BAY
        post(so, GN, min(s, GN.L - .2), .36, 0, UNDER, 0, .16, C['wall'])
        if s + BAY > GN.L + .3:
            continue
        a, b = s + .24, min(s + BAY - .24, GN.L - .05)
        sheet(so, GN, a, b, 3.25, 3.95, .03, C['frame'], 'lattice', (.8, .7), (a, 3.25))
        if i % 6 == 3:
            pane(glass, GN, a + 1.4, b - 1.4, BASE, 2.95, .03, 'hall')
            frame(so, GN, a + 1.4, b - 1.4, BASE, 2.95, .06, .08, C['grille'], [(a + b) / 2])
            window(so, glass, GN, a, a + 1.3, 1.05, 3.05, C['grille'], up=2, w=.05)
            window(so, glass, GN, b - 1.3, b, 1.05, 3.05, C['grille'], up=2, w=.05)
        else:
            window(so, glass, GN, a, b, 1.05, 3.05, C['grille'], up=4, across=(2.3,), w=.05)
    strip(so, [(g0, YS, .12), (g1, YS, .12)], [(g0, YS + 1.5, .12), (g1, YS + 1.5, .12)], C['floor'])
    # west end at the ground: open stair behind two columns
    strip(so, [(X0, YS, .12), (g0, YS, .12)], [(X0, YN, .12), (g0, YN, .12)], C['floor'])
    wall(so, Path([(g0, YN - 1.6), (g0, YS + 1.5)]), .12, UNDER, C['pink'])
    rect(so, Face((g0, YN - 1.6), (g0, YS + 1.5)), 5.6, 6.6, .12, 2.3, .03, C['grille'])
    strip(so, [(X0, 2.9, UNDER), (g0, 2.9, UNDER)], [(X0, YS, UNDER), (g0, YS, UNDER)], C['soffit'])        # the cut-out corner stays open to the sky
    strip(so, [(X0 + 3, YN, UNDER), (g0, YN, UNDER)], [(X0 + 3, 2.9, UNDER), (g0, 2.9, UNDER)], C['soffit'])
    for x, y, w, d in ((X0 + .5, YS + .75, .9, .5), (X0 + .5, 2.2, .9, .5), (X0 + 4.6, YS + .75, .4, .4), (X0 + 4.4, YN - .6, .4, .4)):
        block(so, x - w / 2, y - d / 2, x + w / 2, y + d / 2, 0, UNDER, C['wall'], top=False)
    flight(so, (X0 + .35, 2.0, .12), (X0 + .35, -3.9, UNDER), (1, 0), 1.5, C['wall'], .5)
    V = Face((X0 + .12, 2.9), (X0 + .12, YS))                       # its side wall, a blue door and an iron grille
    isl = so.island()
    for p, q in (((0, .12, 2.5), (1.3, .12, 2.5)), ((1.3, .12, 2.5), (2.6, .12, 2.75))):
        so.face([V(p[0], p[1]), V(q[0], q[1]), V(q[0], q[2]), V(p[0], p[2])], [(p[0], p[1]), (q[0], q[1]), (q[0], q[2]), (p[0], p[2])], isl, None, 'plain', C['wall'])
    rect(so, V, 1.75, 2.5, .12, 2.15, .03, C['blue'])
    rect(so, V, .3, 1.2, 1.35, 1.9, .03, C['dark'])
    for i in range(30):
        s = 2.7 + i * .2
        rect(so, V, s, s + .045, .12, min(3.9, 2.8 + (s - 2.6) * .5), 0, C['pink'])
    # ---------------------------------------------------------------- the front block
    F = Face((FX0, GY), (FX1, GY))
    out = GY - FY
    # floor, first slab, beams to the front, ceiling
    strip(so, [(FX0, FY - .2, BASE), (FX1, FY - .2, BASE)], [(FX0, BY, BASE), (FX1, BY, BASE)], C['floor'])
    run(so, Face((FX0, FY - .2), (FX1, FY - .2)), 0, F.L, [(0, 0), (0, BASE)], C['ground'])
    strip(so, [(x, BY, UNDER) for x in (FX0, FX1)], [(x, FY + .1, UNDER) for x in (FX0, FX1)], C['soffit'])
    run(so, F, 0, F.L, [(out - .1, UNDER), (out - .1, FL1), (0, FL1)], C['white'])
    for i in range(N + 1):
        x = FX0 + BAY * i
        w = .44 if i != 8 else .9                                   # the double column stands where the two parts meet
        x = min(max(x, FX0 + .22), FX1 - .22)
        block(so, x - w / 2, -9.0, x + w / 2, -8.45, BASE, UNDER, C['white'], top=False)
        block(so, x - .16, -8.45, x + .16, BY - .2, UNDER - .32, UNDER, C['soffit'], top=False, bottom=True)
        for y in (-4.3, .3, 4.9):
            # Interior open-hall columns clad in dark charcoal mosaic tiles with subtle colored accents (Reel 1 3:21-3:31)
            for cf in (Face((x - .27, y - .27), (x + .27, y - .27)), Face((x + .27, y - .27), (x + .27, y + .27)),
                       Face((x + .27, y + .27), (x - .27, y + .27)), Face((x - .27, y + .27), (x - .27, y - .27))):
                sheet(so, cf, 0, cf.L, BASE, UNDER, 0, (1, 1, 1), 'mosaic', (.9, .9), (0, BASE), step=9)
        block(so, x - w / 2, BY - .75, x + w / 2, BY - .3, BASE, UNDER, C['white'], top=False)
    # Royal-blue 3D capital letter 'A' mounted high on the 2nd column under the entrance sign (Reel 2 0:07, 0:20)
    ax_col = FX0 + BAY * 6
    a_col = Face((ax_col - .22, -9.0), (ax_col + .22, -9.0))
    for bar_s, bar_w, za, zb in ((.10, .06, 3.05, 3.68), (.34, .06, 3.05, 3.68), (.22, .28, 3.62, 3.69), (.22, .22, 3.30, 3.37)):
        post(so, a_col, bar_s, bar_w, za, zb, 0, .04, C['blue'])
    # rooms that close part of the open hall, and the main stair behind the columns
    block(so, FX0, -3.6, FX0 + 12.8, 6.6, BASE, UNDER, C['ground'], top=False)
    block(so, FX0 + 16.4, -2.2, FX0 + 22, -1.9, BASE, UNDER, C['board'], top=False)
    block(so, FX0 + 60, -3.6, FX1, 6.4, BASE, UNDER, C['ground'], top=False)
    flight(so, (FX0 + 21.8, -5.4, BASE), (FX0 + 15.2, -5.4, UNDER), (0, 1), 1.7, C['wall'], .28)
    # glazed bays: louvres left and right, glass in the middle; then the closed bays with narrow windows
    sheet(so, F, 45, F.L, FL1, SOF, 0, C['white'])
    run(so, F, 0, 45, [(0, B1), (.14, B1), (.14, B2), (0, B2)], C['white'])
    for i in range(N + 1):
        s = min(max(i * BAY, .11), F.L - .11)
        post(so, F, s, .2 if i != 8 else .32, FL1, SOF, 0, out - .32, C['white'], 3)
        if i == N:
            break
        a, b = i * BAY + .12, (i + 1) * BAY - .12
        if i < 10:
            wide = i == 7
            for z0, z1 in ((FL1, B1), (B2, SOF)):
                l0, l1 = (a + .9, b - .9) if not (wide and z0 > 6) else (a, b)
                pane(glass, F, l0, l1, z0, z1, -.02, 'hall')
                if (l0, l1) != (a, b):
                    for p, q in ((a, l0), (l1, b)):
                        sheet(so, F, p, q, z0, z1, 0, C['louv'], 'louvre', (4., 1.35), (p + .3, z0))
                        frame(so, F, p, q, z0, z1, .03, .06, C['white'])
                    frame(so, F, l0, l1, z0, z1, .04, .09, C['white'], across=(z0 + .72, z1 - .62))
                else:
                    frame(so, F, l0, l1, z0, z1, .04, .09, C['white'], up=(a + .95, b - .95), across=(z0 + .72, z1 - .62))
        else:
            for p, q in ((a + .28, a + .74), (b - .8, b - .1)):
                for z0, z1 in ((FL1 + .05, 7.95), (8.4, 9.95), (10.3, 11.75)):
                    window(so, glass, F, p, q, z0, z1, C['white'], across=(z0 + .9, z0 + 1.75) if z1 - z0 > 2 else (z0 + .75,), w=.05)
            for r in range(4):                                       # the pattern of small openings under the roof
                for c in range(5):
                    x, z = a + 1.2 + c * .3, 10.35 + r * .36 + (c % 2) * .18
                    rect(so, F, x, x + .21, z, z + .19, .012, C['grille'])
            bx = b - 1.75
            u = Face(F(bx, 0, .1)[:2], F(bx + .85, 0, .1)[:2])
            post(so, u, .42, .85, FL1 + .02, FL1 + .75, 0, .36, C['ac'])
            rect(so, u, .12, .6, FL1 + .12, FL1 + .64, .365, C['grille'])
    # its ceiling, roof edge and roofs
    strip(so, [(FX0, GY, SOF), (FX1, GY, SOF)], [(FX0, FY, SOF), (FX1, FY, SOF)], C['soffit'])
    run(so, Face((FX0, FY), (FX1, FY)), 0, F.L, [(0, SOF), (.02, SOF + .12), (.02, ROOF), (-.35, ROOF), (-.35, ROOF - .16)], C['white'])
    strip(so, [(FX0, FY + .3, ROOF - .18), (X1, FY + .3, ROOF - .18)], [(FX0, YS + .3, ROOF - .1), (X1, YS + .3, ROOF - .1)], C['deck'], 'ledge')
    ridge, cy = ROOF + .75, .4
    for y0, y1 in ((FY + .35, cy), (BY - .35, cy)):
        P = [X1 + (FX1 - .35 - X1) * i / 8 for i in range(9)]
        A, B = [(x, y0, ROOF - .1) for x in P], [(x, y1, ridge) for x in P]
        strip(so, A if y0 < y1 else A[::-1], B if y0 < y1 else B[::-1], C['faded'], 'metal', .08)
    # west and east walls of the block, and its garden side
    wall(so, Path([(FX0, YS), (FX0, FY + .3)]), UNDER, ROOF, C['white'])
    wall(so, Path([(FX1, FY + .3), (FX1, BY)]), UNDER, ROOF + .05, C['white'])
    garden(so, glass)
    wall(so, Path([(X1, BY), (X1, YE)]), B2, ROOF, C['white'])
    # metal slats beside the entrance windows and the notice boards in the open hall, from the entrance study
    blend.extra(so, 'main-entrance/entrance.blend', 'Louvers')
    # the name over the entrance. The plaque with the seal and gold letters stands in front of it (../main-entrance)
    N0, N1 = 5 * BAY - .15, 8 * BAY + .3
    P = Face(F(N0, 0, out + .02)[:2], F(N1, 0, out + .02)[:2])
    sheet(so, P, 0, P.L, 4.62, 5.86, .06, (1, 1, 1), 'sign', (P.L, 1.24), (0, 4.62), step=99, uneven=0)
    run(so, P, 0, P.L, [(.05, 5.86), (-.05, 5.86)], C['board'])
    lamps = [(FX0 + BAY * (i + .5), y, UNDER - .35, 40) for i in range(1, N, 2) for y in (-6.6, 2.6)] + [(X0 + 2.6, -1, 3.6, 40)] + [(x, YN - .8, 3.7, 22) for x in range(-138, -30, 14)] + [(FX0 + BAY * (i + .5), -5.8, z, 45) for i in range(1, 10, 2) for z in (7.4, 11.2)]
    lamps += [(x, y, B1 - .3, 28) for x, y in ((16.5, 5.5), (12., 5.5), (7.5, 5.5), (3., 5.5), (-6., 8.), (-13., 8.), (-20., 8.))]      # the gallery
    return so, glass, dict(lamps=lamps, letter=TOP + .9, size=2048)
