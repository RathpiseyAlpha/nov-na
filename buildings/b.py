"""Building B of ITC. Takes geometry from ../building-b/building-b.blend and layers Photo-2 verified
courtyard details: warm ochre-concrete recessed louver contrast, cantilevered soffit cross-beams & linear
fluorescent fixtures, 3D navy corner pier letter 'B', and the navy-and-gold e-Learning Center sign."""
import blend
from parts import Face, lin, block, post, sheet


def build():
    so, glass, people, M = blend.load('building-b/building-b.blend', lambda x, z: (int((x + 61) // 4.067) + 2 * int(z // 3.8)) % 5 in (0, 3))
    # Photo 2: recessed horizontal precast concrete slats are noticeably warmer/darker weathered ochre-taupe
    # against the bright white outer egg-crate grid (boost architectural depth on south courtyard).
    warm_slat = lin('#9e9079')
    old_stone = lin('#c9c6bb')
    for f in so.faces:
        if f['m'] == 'small' and f['c']:
            c0 = f['c'][0]
            if sum(abs(a - b) for a, b in zip(c0, old_stone)) < .08 and all(p[2] > 3.9 for p in f['p']):
                f['c'] = [warm_slat] * len(f['p'])

    from mathutils import Vector
    pt = lambda x, y, z: tuple(M @ Vector((x, y, z)))
    at = lambda x, y, z, p: (*pt(x, y, z), p)

    # Photo 2: cantilevered ground-floor soffit structural cross-beams + twin linear fluorescent fixtures
    bay = 122.0 / 30.0
    soffit = lin('#e7e8e3')
    lamp_col = lin('#f4f6f8')
    navy = lin('#1a336b')
    gold = lin('#d7ab4c')
    for j in range(30):
        x = (j - 14.5) * bay
        # Transverse soffit beam at pier line
        p0, p1 = pt(x - bay / 2, -5.6, 3.68), pt(x - bay / 2, -7.25, 3.68)
        x0, x1 = min(p0[0], p1[0]) - .14, max(p0[0], p1[0]) + .14
        y0, y1 = min(p0[1], p1[1]), max(p0[1], p1[1])
        block(so, x0, y0, x1, y1, 3.36, 3.68, soffit, top=False, bottom=True)
        # Centered linear twin-tube fluorescent light fixture
        c0 = pt(x, -6.55, 3.68)
        block(so, c0[0] - .58, c0[1] - .08, c0[0] + .58, c0[1] + .08, 3.60, 3.68, lamp_col, top=False, bottom=True)

    # Photo 2: 3D raised dark-navy serif letter 'B' flush on the front face of the east corner pier + 'e-Learning Center' sign
    east_x = (29 - 14.5) * bay
    # Pier front face sits at local y = -6.48 (in front of the ground glazing wall at -6.15)
    pa, pb = pt(east_x - bay / 2 - .18, -6.49, 0)[:2], pt(east_x - bay / 2 + .22, -6.49, 0)[:2]
    FP = Face(pa, pb)
    for bs, bw, za, zb in ((.08, .07, 2.58, 3.14), (.19, .22, 3.06, 3.14), (.17, .20, 2.83, 2.90), (.19, .24, 2.58, 2.66), (.28, .07, 2.89, 3.07), (.30, .07, 2.65, 2.84)):
        post(so, FP, bs, bw, za, zb, .0, .05, navy)
    fa, fb = pt(east_x - bay / 2 + .18, -6.15, 0)[:2], pt(east_x + bay / 2 - .15, -6.15, 0)[:2]
    FB = Face(fa, fb)
    # Navy-and-gold 'e-Learning Center / Multimedia Studio' sign mounted over the east ground entrance bay (Photo 2)
    s0, s1 = .04, FB.L - .04
    sheet(so, FB, s0, s1, 2.56, 3.44, .12, (1, 1, 1), 'sign-b', (s1 - s0, .88), (s0, 2.56), step=99, uneven=0)
    post(so, FB, (s0 + s1) / 2, s1 - s0 + .06, 2.54, 3.46, .04, .11, gold)

    lamps = [at(x, y, 3.3, 30) for x in range(-55, 60, 11) for y in (-7.9, 7.2)]
    return so, glass, dict(lamps=lamps, letter=11.76, size=2048, people=people)
