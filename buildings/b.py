"""Building B of ITC. The model is made in ../building-b (see its README for the sources and what is assumed); here it only gets lamps and its light."""
import blend


def build():
    so, glass, people, M = blend.load('building-b/building-b.blend', lambda x, z: (int((x + 61) // 4.067) + 2 * int(z // 3.8)) % 5 in (0, 3))
    from mathutils import Vector
    at = lambda x, y, z, p: (*(M @ Vector((x, y, z))), p)
    lamps = [at(x, y, 3.3, 30) for x in range(-55, 60, 11) for y in (-7.9, 7.2)]
    return so, glass, dict(lamps=lamps, letter=11.76, size=2048, people=people)
