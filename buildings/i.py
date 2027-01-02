"""Building I of ITC as geometry, in campus coordinates (metres).

Measured with measure/solver.py: an aerial photo, a photo from the lane in front and the satellite picture of 4 April 2026 in one calculation.
Ground floor and five floors above it, 3.9 m each. The wall is made of boxes 2.2 m wide, with a window in every third one.
The north side is measured from one ground photo ITC posted on 31 December 2026 (looking west along it), with the camera worked out by the same solver.
ASSUMED marks what no source shows.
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
OUT = .6                                   # north side: every floor has a ledge this deep. YN is its edge, seen from above
YW = YN - OUT                              # and the wall itself
B0, LED = 4.12, .28                        # underside of the first ledge, its thickness
HALF, PIER = 4.41, .285                    # half a bay (two boxes of the south side) and half the width of the pier at a post
POSTS = [8.55 + 2 * HALF * i for i in range(6)], [60.55] + [64.96 + 2 * HALF * i for i in range(6)]      # metres from the east end
# air conditioners that stand on the ledges, by floor, in campus x. The photo cuts off the upper floors in the east: ASSUMED there
COOL = {0: (34.5, 33, 25.8, 24, 12.3, 9), 1: (47, 45.6, 43.8, 42.2, 41, 38.5, 35, 33.2, 9, 6.3, -23, -28.5, -44), 2: (46, 44.4, 40, 36, 6, -18, -23.5, -28), 3: (45.5, 42, 38, 24), 4: (44, 41, 27, 12, -14, -18.5, -22.5, -31)}
C = {k: lin(v) for k, v in dict(wall='#eceeee', white='#f6f7f7', frame='#f4f5f4', slat='#e9ebea', sash='#dfe6e8', tile='#f4e6dc', metal='#f2f3ef', soffit='#e6e8e8', ground='#cfd4d8', pier='#8f979c', grille='#e9ecec', floor='#d8dad8', lattice='#e9dfc6', gable='#e8ebeb', north='#f1ede3', ledge='#f4f2ec', strip='#e3e6e6', shade='#c9ced0').items()}


def north(so, glass):
    """The garden side: on every floor a ledge, a low wall, windows, block lattice over them and a beam. Two lattices between two posts.
    The three stairs have a plain wall with lattice."""
    F = Face((X1, YW), (X0, YW))
    L, w = F.L, HALF - PIER - .125
    A, B = POSTS
    bays = [(A[0] - PIER - w, A[0] - PIER)] + [q for p in A[:-1] for q in ((p + PIER, p + PIER + w), (p + 2 * HALF - PIER - w, p + 2 * HALF - PIER))]
    bays += [(B[0] + PIER, B[1] - PIER)] + [q for p in B[1:-1] for q in ((p + PIER, p + PIER + w), (p + 2 * HALF - PIER - w, p + 2 * HALF - PIER))]
    for k in range(N):
        z = B0 + k * ST
        run(so, F, 0, L, [(-.02, z), (OUT, z), (OUT, z + LED), (0, z + LED)], C['ledge'])
        H = [(.6, 3.4, z + .55, z + 1.73, 'lattice'), (.6, 3.4, z + 2.33, z + 3.58, 'lattice'), (L - 2.55, L - .5, z + .55, z + 1.73, 'lattice'), (L - 2.55, L - .5, z + 2.33, z + 3.58, 'lattice'),
             (53.7, 56.6, z + 1.25, z + 3.3, 'lattice'), (57.5, 59.1, z + 1.25, z + 3.3, 'lattice')]
        for a, b in bays:
            H += [(a, b, z + .97, z + 2.58, 'glass'), (a, b, z + 2.83, z + 3.58, 'lattice')]
            pane(glass, F, a, b, z + .97, z + 2.58, -.08)
            frame(so, F, a, b, z + .97, z + 2.58, -.05, .055, C['sash'], [a + (b - a) * i / 6 for i in range(1, 6)], (z + 2.08,))
        panel(so, F, 0, L, z + LED, z + ST, C['north'], H, (.76, .47))
        run(so, F, A[0] - PIER - w - .1, A[-1], [(0, z + .9), (.05, z + .9), (.05, z + .96), (0, z + .96)], C['ledge'])
        run(so, F, B[0], B[-1], [(0, z + .9), (.05, z + .9), (.05, z + .96), (0, z + .96)], C['ledge'])
        for p in A + B:
            post(so, F, p, .24, z + LED, z + ST, 0, .1, C['ledge'], 2)
        for x in COOL.get(k, ()):
            cooler(so, F, X1 - x, z + LED + .04)
    # ground floor: in line with the wall above, lattice under the first ledge. Its lower part is behind a fence in the photo: ASSUMED
    door = (53.1, 60.1)
    H = [(*door, 0, 3.85, None)]
    for a, b in bays:
        H += [(a, b, .95, 2.65, 'glass'), (a, b, 2.9, 3.8, 'lattice')]
        pane(glass, F, a, b, .95, 2.65, -.08)
        frame(so, F, a, b, .95, 2.65, -.05, .055, C['sash'], [a + (b - a) * i / 6 for i in range(1, 6)], (2.15,))
    panel(so, F, 0, L, 0, B0, C['north'], H, (.76, .47))
    for p in A + B:
        post(so, F, p, .24, 0, B0, 0, .1, C['ledge'], 2)
    for x in (32.2, 28.4, 26.6, 19, 17):
        cooler(so, F, X1 - x, 3.05, .06)
    a, b = door                                                       # the dark way in under the middle stair; its depth is ASSUMED
    for G in (Face(F(a, 0)[:2], F(a, 0, -2.2)[:2]), Face(F(b, 0, -2.2)[:2], F(b, 0)[:2])):
        sheet(so, G, 0, G.L, .15, 3.85, 0, C['ground'])
    run(so, F, a, b, [(-2.2, 3.85), (0, 3.85)], C['soffit'])
    sheet(so, F, a, b, .15, 3.85, -2.2, C['ground'])
    window(so, glass, F, a + 1.6, b - 1.6, .15, 2.75, C['white'], -2.2, up=3, across=(2.2,), kind='hall')
    # the roof ledge and the wall around the roof; the rain pipe at the east corner
    z = B0 + N * ST
    run(so, F, 0, L, [(-.02, z), (OUT, z), (OUT, z + LED), (0, z + LED), (0, ROOF), (-.5, ROOF), (-.5, ROOF - .85)], C['ledge'])
    post(so, F, .12, .14, 0, z, .02, .16, C['white'], 6)
    for k in range(N + 1):                                            # ends of the ledges
        z = B0 + k * ST
        for G in (Face((X1, YW), (X1, YN)), Face((X0, YN), (X0, YW))):
            rect(so, G, 0, OUT, z, z + LED, 0, C['ledge'])


def build():
    so, glass = Soup(), []
    S = Face((X0, YS), (X1, YS))
    a, b, L = ST0 - X0, ST1 - X0, X1 - X0
    # south: a plain strip, half a box, then the first window. The last window stands one box before the plain strip in the east
    screen(so, glass, S, a, Z0, ROW, 3, ST, N, C, s0=END, pw=PW, windows=lambda k: (PW / 2, 3 * PW))
    screen(so, glass, S, L - END, Z0, ROW, 3, ST, N, C, s0=b, pw=PW, grid=END + 26 * PW, windows=lambda k: (1.5 * PW, 3 * PW))
    north(so, glass)
    run(so, S, 0, L, [(-SET - .1, UNDER), (.05, UNDER), (.05, Z0 - .07), (-.24, Z0 - .07)], C['white'])
    run(so, S, 0, L, [(-.24, TOP + .07), (.02, TOP + .07), (.02, ROOF), (-1.15, ROOF), (-1.15, ROOF - .85)], C['strip'])
    for p, q, e in ((0, END, END), (L - END, L, L - END)):
        sheet(so, S, p, q, Z0 - .07, TOP + .07, .02, C['strip'])
        f, g = S(e, 0, .02)[:2], S(e, 0, -.24)[:2]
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
    wall(so, Path([(X1, YS), (X1, YW)]), UNDER, ROOF, C['gable'], step=3)
    wall(so, Path([(X0, YW), (X0, YS)]), UNDER, ROOF, C['gable'], step=3)
    # roof: pale sheets with a low ridge along the middle, a little lower than the wall around them
    P = [X0 + (X1 - X0) * i / 20 for i in range(21)]
    ym = (YS + YN) / 2 + .8
    strip(so, [(x, YS + 1.1, ROOF - .8) for x in P], [(x, ym, ROOF + .1) for x in P], C['metal'], 'metal', .05)
    strip(so, [(x, YN - 1.1, ROOF - .05) for x in P[::-1]], [(x, ym, ROOF + .1) for x in P[::-1]], C['metal'], 'metal', .05)
    for x, s in ((X0, 1), (X1, -1)):
        A, B = [(x, YS + 1.1, ROOF), (x, YN - 1.1, ROOF)], [(x + s * .35, YS + 1.1, ROOF), (x + s * .35, YN - 1.1, ROOF)]
        strip(so, B if s > 0 else A, A if s > 0 else B, C["white"])
    # stair houses with tiled tops: west (in line with the end wall), middle, east
    for x0, x1, y0 in ((X0 - .02, X0 + 3.8, 67.3), (-1.6, 7.8, 67.4), (55.4, X1 + .02, 67.4)):
        h, y1 = 27.05, 78.0
        block(so, x0, y0, x1, YN, ROOF - 1., h, C['gable'], top=False, bottom=True, step=3)
        block(so, x0 - .45, y0 - .45, x1 + .45, y1 + .45, h, h + .24, C['white'], top=C['tile'], bottom=True, topmat='tile')
        rect(so, Face((x0, y0), (x1, y0)), 1.2, 2.2, ROOF - .1, h - .15, .02, C['pier'])
    # ground floor, set back: lattice above, windows and doors below, a pier every 4.5 m
    F = Face((X0 + .6, YS + SET), (X1 - .6, YS + SET))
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
        if i % 4 == 2:
            m = (p + q) / 2
            window(so, glass, F, p, m - .1, .95, 2.95, C['grille'], up=1, across=(2.25,))
            pane(glass, F, m, q, .15, 2.95, .02, 'hall')
            frame(so, F, m, q, .15, 2.95, .05, .1, C['white'], [(m + q) / 2], (2.3,))
        else:
            window(so, glass, F, p, q, .95, 2.95, C['grille'], up=2, across=(2.25,))
    # ends at the ground: the east one has a thin ledge and a row of dark windows with white bars. Two of them show in the photo, the others are ASSUMED
    y = YS + SET
    wall(so, Path([(X1 - .6, y), (X1, y), (X1, YW)]), 0, UNDER, C['ground'])
    wall(so, Path([(X0, YW), (X0, y), (X0 + .6, y)]), 0, UNDER, C['ground'])
    E = Face((X1, y), (X1, YW))
    run(so, E, 0, E.L, [(0, 4.24), (.1, 4.24), (.1, 4.33), (0, 4.33)], C['white'])
    rect(so, Face((X1 + .1, YW), (X1, YW)), 0, .1, 4.24, 4.33, 0, C['white'])
    for i in range(5):
        b = E.L - .6 - 1.7 * i
        window(so, glass, E, b - 1.4, b, 2.42, 3.7, C['white'], up=8, w=.04)
    strip(so, [(X0, YS + .2, .15), (X1, YS + .2, .15)], [(X0, YW, .15), (X1, YW, .15)], C['floor'])
    run(so, S, 0, L, [(-.2, 0), (-.2, .15)], C['shade'])
    lamps = [(x, YS + 1.2, 3.6, 30) for x in range(-46, 60, 9)] + [((ST0 + ST1) / 2, YS + 2.2, Z0 + 2.4 + k * ST, 90) for k in range(N)]
    return so, glass, dict(lamps=lamps, letter=ROOF + .7, size=2048)
