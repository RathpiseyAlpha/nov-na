"""Building E of ITC as geometry, in campus coordinates (metres).

Modelled from the user-supplied high-resolution south courtyard photograph (Building E / អគារ E)
and the surveyed satellite footprint in campus.json (-113.3..-56.9 x 42.2..57.7, 3 storeys, 11.5 m roof).
Features:
- Cantilevered ground-floor covered walkway with recessed structural soffit cross-beams & twin-tube LED fixtures
- 4-row square concrete breeze-block ventilation transoms, emerald-green glass windows, and silver expanding diamond-mesh security gates
- 3D raised dark-navy letter 'E' mounted on the east corner pier
- Two upper floors with smooth weathered concrete spandrels, deep vertical structural piers, and the signature
  5-strip alternating bay pattern (3 emerald-green glass strips + 2 tall white/grey horizontal-louvered shutter strips)
- Full-bay diamond-mesh accordion metal security grille across the Floor 2 east end corridor
"""
import math
from parts import *

X0, X1, YS, YN = -113.3, -56.9, 42.2, 57.7
N = 14
BAY = (X1 - X0) / N                                # ~4.029 m structural bay (matching Building B's 1964 modular grid)
BASE, UNDER, FL1, FL2, TOP, PAR = .15, 3.55, 3.90, 7.70, 11.50, 11.92
SET = 2.35                                         # cantilevered ground walkway depth (Photo 3)

C = {k: lin(v) for k, v in dict(
    wall='#ecece7', white='#f3f4f0', spandrel='#e2e2db', soffit='#e6e7e2',
    pier='#eceee9', sash='#eef0ec', shutter='#cfd1c9', slat='#b8b9b0',
    lattice='#e8e6dc', ground='#e6e6e0', floor='#d3cfc4', curb='#d8d7d0',
    navy='#1a336b', grille='#d6d4cc', lamp='#f4f6f8', bench='#d9d7ce',
    plaque='#d5ded8', roof='#dad8d0', dark='#343c3b',
).items()}


def _pier_letter_e(so, F, s0, z0, o=.02):
    """Raised 3D dark-navy capital serif letter 'E' mounted on the corner pier face (Photo 3)."""
    w, h, t, d = .34, .56, .085, .04
    bars = [
        (s0, s0 + t, z0, z0 + h),                          # vertical stem
        (s0, s0 + w, z0 + h - t, z0 + h),                  # top bar
        (s0, s0 + w * .84, z0 + h * .5 - t * .45, z0 + h * .5 + t * .45),  # mid bar
        (s0, s0 + w, z0, z0 + t),                          # bottom bar
    ]
    for a, b, za, zb in bars:
        post(so, F, (a + b) / 2, b - a, za, zb, o, o + d, C['navy'])


def _upper_bay(so, glass, F, a, b, fl):
    """One upper bay of Building E (Photo 3): smooth spandrel apron + 5 alternating vertical strips
    (emerald glass | white/grey horizontal shutter | emerald glass | shutter | emerald glass)."""
    z_sill = fl + 1.12
    z_top = fl + 3.54
    z_mid = fl + 2.34
    # Continuous smooth concrete spandrel wall below the window band
    sheet(so, F, a, b, fl, z_sill, .02, C['spandrel'])
    run(so, F, a, b, [(.02, z_sill - .04), (.10, z_sill), (.02, z_sill + .02)], C['white'])
    # Top head recess beam under the next slab
    sheet(so, F, a, b, z_top, fl + 3.80, .06, C['white'])
    # 5 alternating vertical strips across the bay width (exact Photo 3 rhythm)
    w = b - a
    cuts = [a, a + w * .18, a + w * .38, a + w * .62, a + w * .82, b]
    for idx in range(5):
        p, q = cuts[idx] + .025, cuts[idx + 1] - .025
        if idx % 2 == 0:
            # Tall emerald-green glazed strip with crisp white aluminum mullions & mid transom
            window(so, glass, F, p, q, z_sill + .02, z_top, C['sash'], o=-.04, across=(z_mid,), w=.055)
        else:
            # Tall closely-spaced horizontal-louvered shutter panel (white/pale-grey slats, Photo 3)
            sheet(so, F, p, q, z_sill + .02, z_top, -.02, C['shutter'], 'louvre', (q - p, .55), (p, z_sill))
            frame(so, F, p, q, z_sill + .02, z_top, .01, .055, C['sash'], across=(z_mid,))
    # Vertical aluminum divider mullions between strips
    for x in cuts[1:-1]:
        rect(so, F, x - .03, x + .03, z_sill, z_top, .015, C['sash'])


def build():
    so, glass = Soup(), []
    S = Face((X0, YS), (X1, YS))
    NO = Face((X1, YN), (X0, YN))
    L = X1 - X0

    # ---- Upper 2 floors (South courtyard & North facades)
    for F, south in ((S, True), (NO, False)):
        # Crisp cantilevered first-floor overhang fascia & soffit slab edge
        run(so, F, 0, L, [(-SET - .1, UNDER), (.06, UNDER), (.06, FL1), (-.02, FL1)], C['white'])
        # Mid-floor slab drip lip & roof parapet edge
        run(so, F, 0, L, [(.02, FL2 - .06), (.12, FL2 - .02), (.12, FL2 + .06), (.02, FL2 + .06)], C['white'])
        run(so, F, 0, L, [(.02, TOP - .08), (.16, TOP), (.16, PAR), (-.35, PAR), (-.35, TOP)], C['white'])
        for i in range(N + 1):
            s = min(max(i * BAY, .17), L - .17)
            post(so, F, s, .34, FL1, TOP, -.04, .22, C['pier'], 2)
            if i == N:
                continue
            a, b = i * BAY + .17, (i + 1) * BAY - .17
            for fl in (FL1, FL2):
                _upper_bay(so, glass, F, a, b, fl)

    # ---- Ground-floor recessed covered arcade (Photo 3: cantilevered overhang, cross-beams, linear tubes,
    #      4-row breeze-block transoms, green glass, silver accordion security grilles, and blue 'E' on east pier)
    for F, y_wall, y_out, south in (
        (Face((X0 + .4, YS + SET), (X1 - .4, YS + SET)), YS + SET, YS, True),
        (Face((X1 - .4, YN - SET), (X0 + .4, YN - SET)), YN - SET, YN, False),
    ):
        gL = F.L
        n_bays = N
        bw = gL / n_bays
        sheet(so, F, 0, gL, BASE, UNDER, 0, C['ground'])
        # Paved covered walkway slab & outer curb (cantilever soffit is already built cleanly by run() above)
        sy = 1 if south else -1
        strip(so, [(X0, y_out, BASE), (X1, y_out, BASE)], [(X0, y_wall, BASE), (X1, y_wall, BASE)], C['floor'])
        run(so, Face((X0, y_out), (X1, y_out)) if south else Face((X1, y_out), (X0, y_out)), 0, L, [(0, 0), (0, BASE)], C['curb'])
        for i in range(n_bays + 1):
            s = min(max(i * bw, .18), gL - .18)
            post(so, F, s, .34, BASE, UNDER, 0, .20, C['white'])
            # Structural transverse soffit beam projecting out under the cantilevered overhang (Photo 3)
            bx = X0 + .4 + s if south else X1 - .4 - s
            ya, yb = sorted((y_out + sy * .1, y_wall))
            block(so, bx - .15, ya, bx + .15, yb, UNDER - .38, UNDER, C['soffit'], top=False, bottom=True)
            if i == n_bays:
                break
            p, q = i * bw + .20, (i + 1) * bw - .20
            # 4-row concrete square breeze-block ventilation transom above every ground bay (Photo 3)
            sheet(so, F, p, q, 2.66, 3.44, .03, C['lattice'], 'lattice', (.72, .54), (p, 2.66))
            # Twin-tube linear fluorescent ceiling fixture mounted at center of soffit bay (Photo 3)
            cx = (X0 + .4 + (p + q) / 2) if south else (X1 - .4 - (p + q) / 2)
            ym = (y_out + y_wall) / 2
            block(so, cx - .62, ym - .08, cx + .62, ym + .08, UNDER - .09, UNDER, C['lamp'], top=False, bottom=True)
            if south and i in (0, n_bays - 1):
                # Full-bay silver expanding diamond-mesh accordion security gate (east & west end bays, Photo 3)
                sheet(so, F, p, q, BASE, 2.54, .04, C['grille'], 'grille', (1.2, 1.2), (p, BASE))
                frame(so, F, p, q, BASE, 2.54, .06, .07, C['sash'])
            elif south and i % 3 == 1:
                # Entrance bay: white-framed green-glass double doors + flanking green glass + notice plaque
                m0, m1 = p + (q - p) * .36, p + (q - p) * .80
                window(so, glass, F, p, m0 - .05, .85, 2.52, C['sash'], up=1, w=.05)
                pane(glass, F, m0, m1, BASE, 2.52, .02, 'hall')
                frame(so, F, m0, m1, BASE, 2.52, .05, .07, C['sash'], [(m0 + m1) / 2], (2.15,))
                window(so, glass, F, m1 + .05, q, .85, 2.52, C['sash'], w=.05)
                rect(so, F, p + .12, m0 - .18, 1.55, 2.15, .07, C['plaque'])
            else:
                # Classroom ground bay: emerald-green tinted windows in white aluminum frames
                window(so, glass, F, p, q, .88, 2.52, C['sash'], up=3, across=(2.10,), w=.055)
            # Concrete walkway bench every 3rd bay along south courtyard (Photo 3 bottom left)
            if south and i % 3 == 2:
                block(so, cx - .85, y_out + .35, cx + .85, y_out + .80, BASE + .38, BASE + .46, C['bench'], bottom=True)
                for lx in (cx - .65, cx + .65):
                    block(so, lx - .07, y_out + .40, lx + .07, y_out + .75, BASE, BASE + .38, C['bench'], top=False)
        if south:
            # 3D raised dark-navy serif letter 'E' mounted on the east corner pier (Photo 3)
            _pier_letter_e(so, F, (n_bays - 1) * bw - .17, 2.68, o=.20)

    # ---- East & West end walls (East end Floor 2 features the full-bay diamond-mesh accordion grille, Photo 3!)
    for x, F, east in ((X1, Face((X1, YS), (X1, YN)), True), (X0, Face((X0, YN), (X0, YS)), False)):
        # Ground recessed closure wall between south and north arcades
        gx = x - .4 if east else x + .4
        wall(so, Path([(gx, YS + SET), (gx, YN - SET)] if east else [(gx, YN - SET), (gx, YS + SET)]), BASE, UNDER, C['ground'])
        # Upper east/west wall framing (down to UNDER to close the slab edge cleanly)
        wall(so, Path([(x, YS), (x, YN)] if east else [(x, YN), (x, YS)]), UNDER, PAR, C['wall'])
        if east:
            # Floor 2 full-bay diamond-mesh expanding metal grille over the open east balcony (Photo 3 top-right!)
            sheet(so, F, 1.4, F.L - 1.4, FL1 + 1.05, FL2 - .15, .03, C['grille'], 'grille', (1.35, 1.35), (1.4, FL1 + 1.05))
            frame(so, F, 1.4, F.L - 1.4, FL1 + 1.05, FL2 - .15, .06, .12, C['white'])
            sheet(so, F, .2, F.L - .2, FL1, FL1 + 1.05, .04, C['spandrel'])

    # ---- Flat roof deck & two surveyed rooftop stair bulkheads (campus.json / model.js)
    strip(so, [(X0 + .35, YS + .35, TOP), (X1 - .35, YS + .35, TOP)], [(X0 + .35, YN - .35, TOP), (X1 - .35, YN - .35, TOP)], C['roof'], 'ledge')
    for bx in (-108.5, -61.0):
        block(so, bx - 3.0, 46.5, bx + 3.0, 53.5, TOP, TOP + 2.55, C['wall'], top=C['white'], step=3)
        block(so, bx - 3.25, 46.25, bx + 3.25, 53.75, TOP + 2.55, TOP + 2.75, C['white'], bottom=True)

    # Evening lamps: warm corridor fluorescent tubes along south/north cantilevered walkways
    lamps = ([(X0 + (i + .5) * BAY, YS + 1.2, UNDER - .25, 26) for i in range(0, N, 2)]
             + [(X0 + (i + .5) * BAY, YN - 1.2, UNDER - .25, 22) for i in range(1, N, 2)])
    return so, glass, dict(lamps=lamps, letter=PAR + .2, size=2048)
