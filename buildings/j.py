"""Building J of ITC. The model is made in ../building-j (see its README for the sources and what is assumed); here it only gets lamps and its light."""
import blend


def build():
    so, glass, people, M = blend.load('building-j/building-j.blend', lambda x, z: (int((x + 17.5) // 4.25) + 2 * int(z // 3.8)) % 5 in (0, 3))
    from mathutils import Vector
    at = lambda x, y, z, p: (*(M @ Vector((x, y, z))), p)
    lamps = [at(x, -7.6, 3.2, 26) for x in range(-22, 26, 6)] + [at(-28.4, 8.9, 3.2, 30)]
    return so, glass, dict(lamps=lamps, letter=33.31, size=2048, people=people)
