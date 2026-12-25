"""Building I of ITC as geometry, in campus coordinates (metres).

Measured: plan from the satellite picture of 4 April 2026 with the lean of the roofs taken out; heights from an aerial photo and a photo from the
lane in front, solved together (a person in that photo comes out 1.73 m tall). Ground floor and five floors above it, 3.9 m each.
ASSUMED marks what no source shows: the north side.
"""
import math
from parts import *

X0, X1, YS, YN = -51.0, 60.6, 65.0, 77.4
UNDER, Z0, ROW, ST, N = 3.95, 4.24, 1.17, 3.9, 5
TOP = Z0 + N * ST                          # 23.74, top of the louvred wall
ROOF = TOP + .3
ST0, ST1 = .72, 8.83                       # the glazed stair in the middle
SET = 2.3                                  # the ground floor stands back this far
C = {k: lin(v) for k, v in dict(wall='#eceeee', white='#f6f7f7', frame='#f4f5f4', slat='#e9ebea', sash='#dfe6e8', tile='#f4e6dc', metal='#f2f3ef', soffit='#e6e8e8', ground='#cfd4d8', pier='#8f979c', grille='#e9ecec', floor='#d8dad8', lattice='#e9dfc6', gable='#e8ebeb', shade='#c9ced0').items()}


def build():
    so, glass = Soup(), []
    S, NO = Face((X0, YS), (X1, YS)), Face((X1, YN), (X0, YN))
    a, b, L = ST0 - X0, ST1 - X0, X1 - X0
    # south: two equal halves with the stair between them, each counted from its own outer end
    for F, s0, s1 in ((S, 0, a), (S, b, L)):
        f = (lambda k: (1.125, 6.75)) if s0 == 0 else (lambda k: (1.03, 6.75))
        screen(so, glass, F, s1, Z0, ROW, 3, ST, N, C, s0=s0, windows=f)
    screen(so, glass, NO, L, Z0, ROW, 3, ST, N, C)                   # ASSUMED: the same wall as on the south side
    for F in (S, NO):
        run(so, F, 0, L, [(-SET - .1, UNDER), (.05, UNDER), (.05, Z0 - .07), (-.24, Z0 - .07)], C['white'])
        run(so, F, 0, L, [(-.24, TOP + .07), (.06, TOP + .07), (.06, ROOF), (-1.15, ROOF), (-1.15, ROOF - .3)], C['white'])
    # the glazed stair: white grid in front of glass, one panel after another
    run(so, S, a, b, [(-.45, TOP + .07), (-.24, TOP + .07)], C['soffit'])
    for s in (a, b):
        p = Path([S(s, 0, 0)[:2], S(s, 0, -.5)[:2]] if s == a else [S(s, 0, -.5)[:2], S(s, 0, 0)[:2]])
        wall(so, p, Z0, TOP + .1, C['white'])
    cols = 5
    for i in range(cols):
        x0, x1 = a + (b - a) * i / cols, a + (b - a) * (i + 1) / cols
        for k in range(N):
            for r in range(3):
                z = Z0 + k * ST + r * ST / 3
                pane(glass, S, x0, x1, z, z + ST / 3, -.45, 'hall')
    for i in range(cols + 1):
        s = a + (b - a) * i / cols
        post(so, S, min(max(s, a + .09), b - .09), .18, Z0, TOP + .07, -.45, -.12, C['white'], 6)
    for r in range(1, N * 3):
        z = Z0 + r * ST / 3
        w = .2 if r % 3 == 0 else .07
        run(so, S, a, b, [(-.45, z - w), (-.2, z - w), (-.2, z + w), (-.45, z + w)], C['white'])
    # ends: plain walls. The end houses stand on them on the north part
    wall(so, Path([(X1, YS), (X1, YN)]), UNDER, ROOF, C['gable'], step=3)
    wall(so, Path([(X0, YN), (X0, YS)]), UNDER, ROOF, C['gable'], step=3)
    E = Face((X1, YS), (X1, YN))
    # roof: pale sheets with a low ridge along the middle, between the flat edges
    P = [X0 + (X1 - X0) * i / 20 for i in range(21)]
    ym = (YS + YN) / 2 + .8
    strip(so, [(x, YS + 1.1, ROOF - .22) for x in P], [(x, ym, ROOF + .28) for x in P], C['metal'], 'metal', .05)
    strip(so, [(x, YN - 1.1, ROOF - .22) for x in P[::-1]], [(x, ym, ROOF + .28) for x in P[::-1]], C['metal'], 'metal', .05)
    for x, s in ((X0, 1), (X1, -1)):
        A, B = [(x, YS + 1.1, ROOF), (x, YN - 1.1, ROOF)], [(x + s * .35, YS + 1.1, ROOF), (x + s * .35, YN - 1.1, ROOF)]
        strip(so, B if s > 0 else A, A if s > 0 else B, C["white"])
    # stair houses with tiled tops: west (standing out to the west), middle, east
    for x0, x1, y0, y1, out in ((X0 - 2.7, X0 + 2.4, 67.1, 78.1, True), (-.9, 7.8, 67.4, 78.0, False), (55.9, X1 + .02, 67.4, 78.0, False)):
        h = 26.75
        block(so, x0, y0, x1, y1, .0 if out else ROOF - .5, h, C['gable'], top=False, step=3)
        if not out:                                                   # its north wall goes down to the ground
            wall(so, Path([(x1, YN), (x1, y1), (x0, y1), (x0, YN)]), 0, ROOF - .5, C['gable'], step=3)
        block(so, x0 - .45, y0 - .45, x1 + .45, y1 + .45, h, h + .24, C['white'], top=C['tile'], bottom=True, topmat='tile')
        yy = y0 - .02
        rect(so, Face((x0, y0), (x1, y0)), 1.2, 2.2, ROOF - .1, ROOF + 1.95, .02, C['pier'])
        # windows of the stairs on the north side (ASSUMED)
        G = Face((x1, y1), (x0, y1))
        for k in range(N):
            window(so, glass, G, G.L / 2 - .9, G.L / 2 + .9, Z0 + k * ST + 1.9, Z0 + k * ST + 3.3, C['white'], up=1)
    # ground floor, set back: lattice above, windows and doors below, a pier every 4.5 m
    for F, sign in ((Face((X0 + .6, YS + SET), (X1 - .6, YS + SET)), 1), (Face((X1 - .6, YN - 1.2), (X0 + .6, YN - 1.2)), 0)):
        sheet(so, F, 0, F.L, .15, UNDER, 0, C['ground'])
        n = round(F.L / 4.5)
        w = F.L / n
        for i in range(n + 1):
            s = min(max(i * w, .15), F.L - .15)
            post(so, F, s, .3, .15, UNDER, 0, .14, C['pier'])
            if i == n:
                break
            p, q = i * w + .2, (i + 1) * w - .2
            sheet(so, F, p, q, 3.1, 3.86, .03, C['lattice'], 'lattice', (.8, .76), (p, 3.1))
            if sign and i % 4 == 2:
                m = (p + q) / 2
                window(so, glass, F, p, m - .1, .95, 2.95, C['grille'], up=1, across=(2.25,))
                pane(glass, F, m, q, .15, 2.95, .02, 'hall')
                frame(so, F, m, q, .15, 2.95, .05, .1, C['white'], [(m + q) / 2], (2.3,))
            else:
                window(so, glass, F, p, q, .95, 2.95, C['grille'], up=2 if sign else 3, across=(2.25,))
    for x in (X0 + .6, X1 - .6):
        q = Path([(x, YS + SET), (x, YN - 1.2)] if x > 0 else [(x, YN - 1.2), (x, YS + SET)])
        wall(so, q, .15, UNDER, C['ground'])
    for i in range(26):                                               # beams that carry the overhang
        x = min(max(X0 + .6 + i * (X1 - X0 - 1.2) / 25, X0 + .8), X1 - .8)
        block(so, x - .15, YS + .25, x + .15, YS + SET, UNDER - .1, UNDER + .01, C['soffit'], top=False, bottom=True)
    strip(so, [(X0, YS + .2, .15), (X1, YS + .2, .15)], [(X0, YN, .15), (X1, YN, .15)], C['floor'])
    run(so, S, 0, L, [(-.2, 0), (-.2, .15)], C['shade'])
    lamps = [(x, YS + 1.2, 3.6, 30) for x in range(-46, 60, 9)] + [(4.7, YS + 2.2, Z0 + 2.4 + k * ST, 90) for k in range(N)]
    return so, glass, dict(lamps=lamps, letter=ROOF + .7, size=2048)
