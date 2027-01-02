"""Build the sample's campus.json.

Usage: python build.py <campus osm json> <city osm json> <folder with campus.png and city.png> <out.json> [check.png]

Grid: metres, x east, y north, turned 7 degrees so Building A is level.
The garden, paths, trees and door at the main entrance of ITC were corrected afterwards in campus.json (see ../../main-entrance): a new run must add them again. So were eleven tree trunks that stood in the walkway x8, in the cafés x9 and x10 or on the path to them.
Footprints, paths and streets: OpenStreetMap contributors (ODbL). Hand corrections (marked HAND) were read from the
satellite picture of 4 April 2026 and from the institute's 2022 master plan. Trees are detected from the same picture.
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

LAT0, LON0, TURN = 11.5703, 104.8981, math.radians(7)
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574
osm = json.load(open(sys.argv[1], encoding="utf-8"))["elements"]
city = json.load(open(sys.argv[2], encoding="utf-8"))["elements"]
sat = sys.argv[3]
C, S = math.cos(TURN), math.sin(TURN)


def xy(p):
    x, y = (p["lon"] - LON0) * KX, (p["lat"] - LAT0) * KY
    return [round(x * C + y * S, 1), round(-x * S + y * C, 1)]


def shape(way):
    p = [xy(q) for q in way["geometry"]]
    return p[:-1] if p[0] == p[-1] else p


def mid(p):
    return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)


def inside(p, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def box(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


way = {e["id"]: e for e in osm if e["type"] == "way"}
fp = lambda i: shape(way[i])

# The campus edge, widened on the west to take in the campus road seen in the picture (HAND)
campus = [[-197, 97], [156.5, 97.3], [160.8, 94.1], [186.6, -27.2], [186.7, -45], [183.8, -55], [178, -62.5], [173.5, -66.4],
          [165.5, -68.8], [2, -68.8], [-40, -73], [-128, -85.5], [-185, -97.5], [-197, -97.5]]

# style: slab = floors with a parapet, barrel = curved metal roof, saw = row of small ridges, hall, shed, roof = one-storey roof on posts
# floors: "osm" from the map, otherwise counted from the campus picture and still to be checked
B = [
    # A, G and I: measured for the Blender models (../../buildings): satellite picture with the lean taken out, heights from photos
    dict(id="A", name="Building A", km="អគារ A", style="slab", floors=4, roof="red",
         p=[[-148.7, -6.3], [-26.2, -6.3], [-26.2, -9.3], [45.8, -9.3], [45.8, 9.6], [9.8, 9.6], [9.8, 8.8], [-25.9, 8.8], [-25.9, 6.4], [-145.7, 6.4], [-145.7, 2.9], [-148.7, 2.9]]),
    dict(id="B", name="Building B", km="អគារ B", style="slab", floors=3, roof="white", p=fp(288473594)),
    dict(id="C", name="Building C", km="អគារ C", style="saw", floors=1, roof="rust", p=fp(291874952)),
    dict(id="D", name="Building D", km="អគារ D", style="saw", floors=1, roof="rust", p=fp(291874951)),
    dict(id="E", name="Building E", km="អគារ E", style="slab", floors=3, roof="white", p=fp(291411104)),
    dict(id="F", name="Building F", km="អគារ F", style="slab", floors=4, roof="terrace", p=fp(289975941)),
    dict(id="G", name="Main Conference Hall", km="សាលសម្តេចហ៊ុនសែន", style="hall", floors=2, roof="steel",
         p=[[48.5, -8.3], [102.4, -8.3], [102.4, 31.4], [97.5, 31.4], [97.5, 28.3], [48.5, 28.3]]),
    dict(id="H", name="Building H", sub="Research and Innovation Center", km="អគារ H", style="slab", floors=4, src="osm", roof="terrace",
         p=fp(322626797)),
    dict(id="I", name="Building I", km="អគារ I", style="slab", floors=6, roof="white", ends=1,
         p=[[-51.9, 65], [60.1, 65], [60.1, 78], [55.4, 78], [55.4, 77.4], [7.8, 77.4], [7.8, 78], [-1.6, 78], [-1.6, 77.4], [-48.1, 77.4], [-48.1, 78], [-51.9, 78]]),
    dict(id="J", name="Building J", sub="Laboratory", km="អគារ J", style="barrel", floors=8, roof="blue",
         p=box(-113.5, 66, -62, 79), p2=box(-113.5, 79.5, -79, 90)),                                                  # HAND: two roofs
    dict(id="K", name="Building K", sub="Laboratory and workshop", km="អគារ K", style="barrel", floors=4, roof="blue", p=fp(1071432015)),
    dict(id="M", name="ITC Canteen", km="អាហារដ្ឋាន", style="roof", floors=1, roof="red", p=fp(291411136)),
    dict(id="M2", letter="M", name="East canteen", km="អាហារដ្ឋាន", style="roof", floors=1, roof="white",
         p=[[118, 80.5], [151, 80.5], [149, 94.5], [118, 95.5]]),                                                      # HAND
    dict(id="x1", name="", style="shed", floors=2, roof="dark", p=fp(1071432016)),
    dict(id="x2", name="", style="bridge", floors=1, roof="white", p=box(-.3, 9.6, 5.4, 43.3)),
    dict(id="x3", name="", style="shed", floors=1, roof="white", p=fp(1280966710)),
    dict(id="x4", name="", style="roof", floors=1, roof="white", p=box(-181, 91.6, -120, 95.6)),                       # HAND: shed behind C
    dict(id="x5", name="", style="roof", floors=1, roof="white", p=box(-175, 21.5, -133, 27.6)),                       # HAND: shed by D
    dict(id="x6", name="", style="roof", floors=1, roof="white", p=box(-77, -12.6, -29.5, -7)),                        # HAND: car shade
    dict(id="x7", name="", style="roof", floors=1, roof="grey", p=box(-60, 84.5, 3, 95)),                              # HAND: motorcycle shed
    dict(id="x8", name="", style="roof", floors=1, roof="dark", over=.1, p=box(-119.4, 6.6, -115.4, 71)),                       # HAND: roofed walkway from A past E and H to J, marked by someone who knows the campus; both ends show in the picture, its height is ASSUMED
    dict(id="x9", name="", style="natur", floors=1, roof="red", p=box(-26.5, 24.2, -17, 36.6), umbrellas=[[-9.7, 31.3], [-11.6, 33.9], [-13, 25.6], [-9.3, 25.9], [-10.6, 36.7], [-13.9, 36.4]], sign=[-17.25, 30.9, 3.0, ["NATUR", "Café"]]),      # HAND: Natur Café, measured in two photos (buildings/README.md); how far it goes west is ASSUMED
    dict(id="x10", name="", style="pavilion", floors=1, roof="green", p=box(-107.2, 28.6, -101.4, 36)),      # HAND: Hometown Café, measured in a reel (buildings/README.md); which way it faces is ASSUMED
]

ground = {
    "lawn": [[[-186, 21], [-152, 21], [-152, -3], [-186, -3]], [[-120, 38.5], [-3, 39.5], [-3, 15.5], [-120, 12]],
             [[8, 40.5], [99, 41], [99, 34], [44, 34], [44, 15.5], [8, 15.5]], [[62, 95], [104, 95], [104, 45], [70, 45], [62, 62]],
             [[-150, -13], [-3, -12], [-3, -24], [-150, -25]], [[15, -10], [105, -14], [105, -24], [15, -23.5]],
             [[116, -13], [172, -13], [181, -24], [116, -24]], [[-186, -31], [-147, -31], [-147, -84], [-186, -91]],
             [[-147, -31], [-127, -31], [-127, -82], [-147, -86]], [[-126, -65], [-12, -61], [-12, -71], [-40, -73], [-126, -85]],
             [[-10.5, -31], [-7, -31], [-7, -69], [-10.5, -69.5]], [[7, -31], [17, -31], [17, -68], [7, -68]],
             [[158, 92], [168, 45], [180, -10], [156, -8], [156, 78], [152, 92]]],
    "earth": [[[-147, -34], [-128, -34], [-128, -62], [-147, -62]]],
    "lot": [[[-186, -5], [-153, -5], [-153, -23], [-186, -23]], [[-151, -7], [-20, -6.6], [-20, -14], [-151, -14]],
            [[-75, -35], [-13, -35], [-13, -59], [-75, -59]], [[17, -31.5], [172, -30], [179, -50], [166, -67.5], [17, -67.5]]],
    "pad": [box(-102.5, -61, -75, -35.5)],
    "court": box(112, -2, 134, 86),
    "pitch": box(-125.5, -64.5, -103, -35.5),
    "badminton": [box(-93, -45.6, -86.4, -39.2), box(-85.6, -45.6, -79, -39.2), box(-93, -53, -86.4, -46.6), box(-85.6, -53, -79, -46.6)],
    "basin": box(-172.5, -74, -148, -37),
    "garden": [122, 35],
    "plaza": box(-9, -30, 13, -5),
}
# rows of parking bays: x0, x1, y, depth, how full, kind (HAND, from the picture)
bays = [[-150, -80, -9.6, 5, .5, "car"], [-184, -156, -8, 5, .3, "car"], [-184, -156, -20, 5, .2, "car"], [-73, -16, -38.5, 5, .3, "car"],
        [-73, -20, -52.5, 5, .2, "car"], [24, 165, -36, 5, .25, "car"], [68, 164, -47.6, 5, .12, "car"], [68, 164, -54.4, 5, .12, "car"],
        [24, 165, -64, 5, .2, "car"], [115, 133, 65, 2, .95, "moto"], [115, 133, 61.5, 2, .95, "moto"], [115, 133, 58, 2, .9, "moto"],
        [5, 60, 92, 2, .55, "moto"], [5, 60, 88, 2, .45, "moto"]]
bays_ns = [[108.2, 2, 52, "moto"], [106.4, 2, 92, "moto"]]

roads = []
for i, w in way.items():
    k = w.get("tags", {}).get("highway")
    if k in ("service", "footway", "steps") and any(inside(xy(q), campus) for q in w["geometry"]):
        roads.append({"k": "road" if k == "service" else k, "p": [xy(q) for q in w["geometry"]]})
roads += [{"k": "road", "p": [[-191.5, -96], [-191.5, 95]]},                                       # HAND: west road
          {"k": "footway", "p": [[-5.6, -30], [-5.6, -68.5]]}, {"k": "footway", "p": [[5.6, -30], [5.6, -68.5]]},   # HAND: front path
          {"k": "footway", "p": [[0, -4], [0, -27]]}, {"k": "footway", "p": [[66, 63], [66, 45], [70, 40.6]]},
          {"k": "footway", "p": [[-117.4, 7.4], [-117.4, 27], [-118, 27], [-118, 40]]}, {"k": "footway", "p": [[-118, 27], [-111, 24.4], [-97, 24.4], [-90, 27.2], [-32, 27.6], [-28.5, 22.3], [-7, 22.3], [-5, 28.3]]},          # master plan: garden path, straight there; led past the fronts of the two cafés, which stand on that line
          {"k": "footway", "p": [[0, 28], [-5, 28.3], [-14.2, 29.1]]},          # photo: tiles from the covered way to Natur Café
          {"k": "road", "p": [[-191.5, 95], [156, 95.8]][:1] + [[-184, 95]]}]
roads = [r for r in roads if len(r["p"]) > 1]

places = [
    dict(id="east", kind="gate", name="East entrance", km="ច្រកចូលខាងកើត", p=[184, -27.1]),
    dict(id="main", kind="gate", name="Main entrance", note="On foot only", km="ច្រកចូលចំពីមុខ", p=[0, -67.5]),
    dict(id="west", kind="gate", name="South-west entrance", km="ច្រកចូលខាងត្បូង", p=[-191.5, -94]),
    dict(id="cafe", kind="food", name="Natur Café", km="ហាងកាហ្វេ Natur", p=[-21.8, 30.4], at="x9", door=[-15.4, 31]),
    dict(id="hometown", kind="food", name="Hometown Café", note="In front of Building E", km="ហាងកាហ្វេ Hometown", p=[-103, 30], at="x10", door=[-104.4, 26.4]),   # HAND: the café with the green roof in a reel ITC posted on 27 August 2026. Place marked on the satellite picture by someone who knows the campus: the middle of a circle 15 m wide. Trees hide the roof
    dict(id="lakg", kind="food", name="Lak-G", km="Lak-G", p=[122.9, 68]),
    dict(id="wcA", kind="toilet", name="Toilets, Building A", km="បង្គន់ អគារ A", p=[-88.3, 5.9]),
    dict(id="wcB", kind="toilet", name="Toilets, Building B", km="បង្គន់ អគារ B", p=[-4.5, 45.8]),
    dict(id="wcI", kind="toilet", name="Toilets, Building I", km="បង្គន់ អគារ I", p=[50, 67]),
    dict(id="wcG", kind="toilet", name="Toilets, Main Conference Hall", km="បង្គន់ សាលសម្តេចហ៊ុនសែន", p=[52.7, 26.7]),
    dict(id="elearn", kind="office", name="eLearning Center", km="មជ្ឈមណ្ឌល eLearning", p=[60, 54.4]),
    dict(id="ird", kind="office", name="IRD research office", km="ការិយាល័យ IRD", p=[34.3, 47.3]),
    dict(id="pE", kind="parking", name="East car park", km="ចំណតរថយន្តខាងកើត", p=[92, -50.8]),
    dict(id="pA", kind="parking", name="Car park, Building A", km="ចំណតរថយន្ត អគារ A", p=[-104, -10]),
    dict(id="pM", kind="parking", name="Motorcycle parking", km="ចំណតម៉ូតូ", p=[34, 90]),
    dict(id="pitch", kind="sport", name="Football pitch", km="ទីលានបាល់ទាត់", p=[-114, -50]),
    dict(id="bad", kind="sport", name="Badminton courts", km="ទីលានវាយសី", p=[-86, -46]),
]


# ---- trees from the picture ------------------------------------------------------------------------------------------------
def shrink(mask, steps):
    """How many cells of canopy surround each cell (0 outside, up to steps), by peeling the edge off one cell at a time."""
    depth, m = np.zeros(mask.shape, np.int16), mask.copy()
    for k in range(steps):
        depth += m
        n = m.copy()
        n[1:] &= m[:-1]; n[:-1] &= m[1:]; n[:, 1:] &= m[:, :-1]; n[:, :-1] &= m[:, 1:]
        if k % 2:
            n[1:, 1:] &= m[:-1, :-1]; n[:-1, :-1] &= m[1:, 1:]; n[1:, :-1] &= m[:-1, 1:]; n[:-1, 1:] &= m[1:, :-1]
        m = n
    return depth


def canopy(path, cell, to_xy, skip, biggest, smallest, limit, pick=.62):
    im = Image.open(path).convert("RGB")
    im = im.resize((round(im.width / cell), round(im.height / cell)), Image.BOX)
    a = np.asarray(im).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (g > r * 1.06) & (g > b * 1.08) & (g < 135) & (g > 22)
    h, w = mask.shape
    for poly in skip:
        d = Image.new("1", (w, h))
        ImageDraw.Draw(d).polygon([to_xy(q, w, h) for q in poly], fill=1)
        mask &= ~np.asarray(d)
    return mask, h, w


def plant(mask, metres, biggest, smallest, limit, back, overlap):
    """Set trees in the canopy, the widest first; crowns may overlap a little, as real ones do."""
    free, out = mask.copy(), []
    h, w = mask.shape
    rng = np.random.default_rng(7)
    for size in np.arange(biggest, smallest - .01, -.6):
        need = max(1, int(round(size / metres)))
        depth = shrink(free, need)
        ys, xs = np.nonzero(depth >= need)
        order = rng.permutation(len(ys))
        for i in order:
            y, x = ys[i], xs[i]
            if not free[y, x]:
                continue
            k = need
            y0, y1, x0, x1 = max(0, y - k), min(h, y + k + 1), max(0, x - k), min(w, x + k + 1)
            if free[y0:y1, x0:x1].mean() < overlap:
                continue
            out.append([*back(x, y, w, h), round(float(size) * float(rng.uniform(.92, 1.12)), 1)])
            yy, xx = np.ogrid[y0:y1, x0:x1]
            free[y0:y1, x0:x1] &= (yy - y) ** 2 + (xx - x) ** 2 > (k * .92) ** 2
            if len(out) >= limit:
                return out
    return out


tall = [b["p"] for b in B if b["id"][0] != "x"]
not_trees = [ground["pitch"], [[-174, -36], [-146, -36], [-146, -64], [-174, -64]], ground["court"]]
mask, h, w = canopy(f"{sat}/campus.png", 2.5, lambda q, w, h: ((q[0] + 200) * w / 400, (105 - q[1]) * h / 210), not_trees, 0, 0, 0)
to_campus = lambda x, y, w, h: [round((x + .5) * 400 / w - 200 + 1.2, 1), round(105 - (y + .5) * 210 / h - 1.2, 1)]  # -1.2: the camera leans
found = plant(mask, 400 / w, 6.4, 1.6, 900, to_campus, .55)


def near_edge(p, poly, d):
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        L = (x2 - x1) ** 2 + (y2 - y1) ** 2
        t = 0 if L == 0 else max(0, min(1, ((p[0] - x1) * (x2 - x1) + (p[1] - y1) * (y2 - y1)) / L))
        if math.hypot(p[0] - x1 - t * (x2 - x1), p[1] - y1 - t * (y2 - y1)) < d:
            return True
    return False


def on_road(p, d):
    for r in roads:
        for a, b in zip(r["p"], r["p"][1:]):
            if near_edge(p, [a, b], d if r["k"] == "road" else d * .55):
                return True
    return False


solid = [b["p"] for b in B if b["style"] != "bridge"] + [b["p2"] for b in B if "p2" in b]
front = [[66.9, -20], [84.1, -20], [84.1, -8], [66.9, -8]]      # HAND: stairs and canopy on the road side of G; the big crowns hide where the trunks stand
trees = []
for x, y, r in found:
    p = [x, y]
    if inside(p, front):
        continue
    if not inside(p, campus) or any(inside(p, s) for s in solid) or on_road(p, 2.4):
        continue
    if any(near_edge(p, s, r * .55) for s in solid):
        r = round(r * .7, 1)
    trees.append([x, y, r])

# ---- the city around ---------------------------------------------------------------------------------------------------------
pic = np.asarray(Image.open(f"{sat}/city.png").convert("RGB")).astype(float)
around, streets = [], []
R = 505
for e in city:
    p = [[round(v) if False else v for v in xy(q)] for q in e["geometry"]]
    t = e["tags"]
    if "building" in t:
        p = p[:-1]
        c = mid(p)
        if len(p) < 3 or max(abs(c[0]), abs(c[1])) > R or inside(c, campus):
            continue
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
        lv = t.get("building:levels", "")
        ht = int(float(lv)) * 3.3 if lv.replace(".", "").isdigit() else 5 + (hash((round(c[0]), round(c[1]))) % 5) * 1.7 + (4 if area > 500 else 0)
        X, Y = int(520 + c[0]), int(520 - c[1])
        col = pic[max(0, Y - 1):Y + 2, max(0, X - 1):X + 2].reshape(-1, 3).mean(0) if 0 <= X < 1040 and 0 <= Y < 1040 else np.array([200, 200, 200])
        around.append([round(min(ht, 60), 1), "%02x%02x%02x" % tuple(int(v) for v in col), [v for q in p for v in (round(q[0], 1), round(q[1], 1))]])
    elif "highway" in t:
        wide = {"trunk": 13, "primary": 13, "secondary": 12, "tertiary": 9, "secondary_link": 7, "trunk_link": 7}.get(t["highway"], 6.5)
        streets.append([wide, [v for q in p for v in q]])

# Many houses near the campus have no outline on the map. The rows are read from the picture: a lot counts as a house when its
# colour is a roof colour, it is not on a street, and no mapped building is there. Shapes are simplified; this is background only.
taken = np.zeros((1040, 1040), bool)
d = Image.new("1", (1040, 1040))
dr = ImageDraw.Draw(d)
px = lambda x, y: (520 + x, 520 - y)
for _, _, f in around:
    dr.polygon([px(*q) for q in zip(f[::2], f[1::2])], fill=1)
for wide, f in streets:
    dr.line([px(*q) for q in zip(f[::2], f[1::2])], fill=1, width=int(wide + 5))
dr.polygon([px(a[0] * 1.03, a[1] * 1.06) for a in campus], fill=1)
for open_land in (box(198, -72, 430, 128), box(-385, -112, -199, 100), box(-520, 118, 520, 158)):
    dr.polygon([px(*q) for q in open_land], fill=1)
taken = np.asarray(d)
rng2 = np.random.default_rng(3)
filled = 0
for gy in np.arange(-430, 430, 15.5):
    gx = -470.0
    while gx < 470:
        wd = float(rng2.uniform(6, 13))
        x0, x1, y0, y1 = int(520 + gx), int(520 + gx + wd), int(520 - gy - 13), int(520 - gy)
        cell, lot = pic[y0:y1, x0:x1].reshape(-1, 3), taken[y0:y1, x0:x1]
        c = cell.mean(0)
        green = c[1] > c[0] * 1.03 and c[1] > c[2] * 1.05
        if lot.size and lot.mean() < .06 and c.mean() > 78 and not green:
            h = 4.5 + float(rng2.gamma(2.2, 2.0))
            around.append([round(min(h, 24), 1), "%02x%02x%02x" % tuple(int(v) for v in c),
                           [round(v, 1) for q in box(gx + .3, gy, gx + wd - .3, gy + float(rng2.uniform(10.5, 13.5))) for v in q]])
            filled += 1
        gx += wd
print("houses filled in from the picture:", filled)

cmask, ch, cw = canopy(f"{sat}/city.png", 2, lambda q, w, h: ((q[0] + 520) * w / 1040, (520 - q[1]) * h / 1040), [[[a[0] * 1.0, a[1]] for a in campus]], 0, 0, 0)
to_city = lambda x, y, w, h: [round((x + .5) * 1040 / w - 520, 1), round(520 - (y + .5) * 1040 / h, 1)]
city_trees = [t for t in plant(cmask, 1040 / cw, 6, 3.2, 2600, to_city, .6) if not inside(t[:2], campus) and math.hypot(*t[:2]) < 400]

# ground floors people walk through: the entrance hall of A is open from the forecourt to the covered way to B (HAND, from ground photos)
halls = [dict(id="A", p=[[-3.5, -9.8], [33, -9.8], [33, 10.2], [-3.5, 10.2]]),
         dict(p=[[-61, 78.7], [62, 78.7], [62, 86.8], [-61, 86.8]]), dict(p=[[-61, 62.5], [-54.2, 62.5], [-54.2, 79], [-61, 79]]),       # and the paved lane north and west of I
         dict(p=box(-119.4, 6.6, -115.4, 71))]       # and the roofed walkway from A to E and J
out = dict(credit="© OpenStreetMap contributors", measured="Esri World Imagery, 4 April 2026", campus=campus, buildings=B, open=halls, ground=ground, bays=bays,
           baysNS=bays_ns, roads=roads, places=places, trees=trees, city=around, streets=streets, cityTrees=city_trees)
json.dump(out, open(sys.argv[4], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print({k: len(v) for k, v in out.items() if isinstance(v, (list, dict))})

if len(sys.argv) > 5:
    im = Image.open(f"{sat}/campus.png").convert("RGB")
    d = ImageDraw.Draw(im)
    f = lambda q: ((q[0] + 200) * 5, (105 - q[1]) * 5)
    for b in B:
        d.polygon([f(q) for q in b["p"]], outline=(255, 60, 60), width=2)
    for r in roads:
        d.line([f(q) for q in r["p"]], fill=(80, 160, 255), width=3)
    for x, y, r in trees:
        X, Y = f([x, y]); d.ellipse((X - r * 5, Y - r * 5, X + r * 5, Y + r * 5), outline=(255, 255, 80))
    for q in places:
        X, Y = f(q["p"]); d.rectangle((X - 5, Y - 5, X + 5, Y + 5), fill=(255, 0, 200))
    im.save(sys.argv[5])
