"""Building I of ITC as geometry, in campus coordinates (metres).

Measured with measure/solver.py: an aerial photo, a photo from the lane in front and the satellite picture of 4 April 2026 in one calculation.
Ground floor and five floors above it, 3.9 m each. The wall is made of boxes 2.2 m wide, with a window in every third one.
ASSUMED marks what no source shows: the north side.
"""
import math
from parts import *

X0, X1, YS, YN = -51.9, 60.1, 65.0, 77.4
PW = 2.205                                 # one box
UNDER, Z0, ROW, ST, N = 3.95, 4.24, 1.17, 3.9, 5
TOP = Z0 + N * ST                          # 23.74, top of the louvred wall
ROOF = TOP + 1.6                           # a plain strip of wall above the boxes
END = .7                                   # and one at each end
ST0, ST1 = -.9, 6.7                        # the glazed stair in the middle
SET = 2.3                                  # the ground floor stands back this far
C = {k: lin(v) for k, v in dict(wall='#eceeee', white='#f6f7f7', frame='#f4f5f4', slat='#e9ebea', sash='#dfe6e8', tile='#f4e6dc', metal='#f2f3ef', soffit='#e6e8e8', ground='#cfd4d8', pier='#8f979c', grille='#e9ecec', floor='#d8dad8', lattice='#e9dfc6', gable='#e8ebeb', strip='#e3e6e6', shade='#c9ced0').items()}


def build():
    so, glass = Soup(), []
    S, NO = Face((X0, YS), (X1, YS)), Face((X1, YN), (X0, YN))
    a, b, L = ST0 - X0, ST1 - X0, X1 - X0
    # south: a plain strip, half a box, then the first window. The last window stands one box before the plain strip in the east
    screen(so, glass, S, a, Z0, ROW, 3, ST, N, C, s0=END, pw=PW, windows=lambda k: (PW / 2, 3 * PW))
    screen(so, glass, S, L - END, Z0, ROW, 3, ST, N, C, s0=b, pw=PW, grid=END + 26 * PW, windows=lambda k: (1.5 * PW, 3 * PW))
    screen(so, glass, NO, L - END, Z0, ROW, 3, ST, N, C, s0=END, pw=PW, windows=lambda k: (PW / 2, 3 * PW))       # ASSUMED: the same wall as on the south side
    for F in (S, NO):
        run(so, F, 0, L, [(-SET - .1, UNDER), (.05, UNDER), (.05, Z0 - .07), (-.24, Z0 - .07)], C['white'])
        run(so, F, 0, L, [(-.24, TOP + .07), (.02, TOP + .07), (.02, ROOF), (-1.15, ROOF), (-1.15, ROOF - .85)], C['strip'])
        for p, q, e in ((0, END, END), (L - END, L, L - END)):
            sheet(so, F, p, q, Z0 - .07, TOP + .07, .02, C['strip'])
            f, g = F(e, 0, .02)[:2], F(e, 0, -.24)[:2]
            wall(so, Path([f, g] if e == END else [g, f]), Z0 - .07, TOP + .07, C['strip'])
    # the glazed stair: white grid in front of glass, one panel after another
    run(so, S, a, b, [(-.45, TOP + .07), (-.24, TOP + .07)], C['soffit'])
    for s in (a, b):
        p = Path([S(s, 0, 0)[:2], S(s, 0, -.5)[:2]] if s == a else [S(s, 0, -.5)[:2], S(s, 0, 0)[:2]])
        wall(so, p, Z0, TOP + .1, C['white'])
    cols = 4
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
    # roof: pale sheets with a low ridge along the middle, a little lower than the wall around them
    P = [X0 + (X1 - X0) * i / 20 for i in range(21)]
    ym = (YS + YN) / 2 + .8
    strip(so, [(x, YS + 1.1, ROOF - .8) for x in P], [(x, ym, ROOF + .1) for x in P], C['metal'], 'metal', .05)
    strip(so, [(x, YN - 1.1, ROOF - .05) for x in P[::-1]], [(x, ym, ROOF + .1) for x in P[::-1]], C['metal'], 'metal', .05)
    for x, s in ((X0, 1), (X1, -1)):
        A, B = [(x, YS + 1.1, ROOF), (x, YN - 1.1, ROOF)], [(x + s * .35, YS + 1.1, ROOF), (x + s * .35, YN - 1.1, ROOF)]
        strip(so, B if s > 0 else A, A if s > 0 else B, C["white"])
    # stair houses with tiled tops: west (in line with the end wall), middle, east
    for x0, x1, y0, y1, out in ((X0 - .02, X0 + 3.8, 67.3, 78.0, True), (-1.6, 7.8, 67.4, 78.0, False), (55.4, X1 + .02, 67.4, 78.0, False)):
        h = 27.05
        block(so, x0, y0, x1, y1, 0. if out else ROOF - 1., h, C['gable'], top=False, step=3)
        if not out:                                                   # its north wall goes down to the ground
            wall(so, Path([(x1, YN), (x1, y1), (x0, y1), (x0, YN)]), 0, ROOF - .5, C['gable'], step=3)
        block(so, x0 - .45, y0 - .45, x1 + .45, y1 + .45, h, h + .24, C['white'], top=C['tile'], bottom=True, topmat='tile')
        yy = y0 - .02
        rect(so, Face((x0, y0), (x1, y0)), 1.2, 2.2, ROOF - .1, h - .15, .02, C['pier'])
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
    strip(so, [(X0, YS + .2, .15), (X1, YS + .2, .15)], [(X0, YN, .15), (X1, YN, .15)], C['floor'])
    run(so, S, 0, L, [(-.2, 0), (-.2, .15)], C['shade'])
    lamps = [(x, YS + 1.2, 3.6, 30) for x in range(-46, 60, 9)] + [((ST0 + ST1) / 2, YS + 2.2, Z0 + 2.4 + k * ST, 90) for k in range(N)]
    return so, glass, dict(lamps=lamps, letter=ROOF + .7, size=2048)
