# Buildings A, G and I of ITC, made in Blender

The Main Conference Hall (G), Building A and Building I in the detail of [Building F](../building-f/README.md). They stand in the map of the app (`../app`).

| File | What it does |
| --- | --- |
| `a.py`, `g.py`, `i.py` | One building each, in campus metres. `build()` returns its surfaces, windows and lamps |
| `parts.py` | Parts they share: louvred walls, bands, window frames, rails, stairs. It builds on `../building-f/kit.py` |
| `textures.py` | Draws the surface pictures in `surfaces/`: slats, block lattice, the name over the entrance (no photo is used) |
| `bake.py` | Puts A, G and I in one scene, with F, the simple buildings, trees and vehicles around them, and calculates the light |
| `denoise.py`, `lightpics.py`, `export.py` | Clean the light, write the light pictures, write the web models |
| `f_scene.py` | Puts A, G and I into the scene of Building F, so that F gets the right shadows |
| `measure/` | Works out the sizes from photos |
| `clay.py` | Plain pictures from given cameras, to lay over photos |
| `vehicles.json` | Cars and motorcycles where the map puts them, so that their shadows are in the light |

    B=<blender.exe>; W=<an empty work folder, full path>
    python textures.py <Moul.ttf>                                          # the font is only needed for the name over the entrance
    $B -b --factory-startup -P bake.py -- make $W
    for x in a g i ground: $B -b $W/campus.blend -P bake.py -- light $W day 384 $x        # then evening 768; about one minute each
    $B -b --factory-startup -P denoise.py -- $W a-matte-day g-matte-day ...               # and ground-patch-day, the same for evening
    for x in a g i: $B -b $W/campus.blend -P export.py -- $W $x
    python lightpics.py $W
    # Building F: its own model and scripts, with the real A, G and I beside it
    for n in day evening: $B -b ../building-f/building-f.blend -P f_scene.py -- $W $n, then building-f's bake.py (light), denoise.py, export.py and lightpics.py on $W/f-$n.blend
    python ../app/tools/build_places.py

`lightpics.py` and `export.py` write into `../app/places/itc/`. One picture of ground light covers A, F, G and I together. Calculate `ground` again when the shape of any of the four changes, also when Building F changes.

## Sizes

| Building | Measured |
| --- | --- |
| A | Long bar 158.5 x 12.7 m (15.1 m deep in the east), roof edge 16.6 m. Entrance front 72 m, 16 bays of 4.5 m, roof edge 12.45 m. Ground floor and three floors, two over the entrance |
| G | Hall 53.9 x 36.6 m, 11 bays of 4.83 m, floor 5.5 m above the ground. Side roofs 15.5 m, middle roof 17.6 m |
| I | 112.0 x 12.4 m, wall 25.3 m, roof houses 27.3 m. Ground floor and five floors of 3.9 m, boxes 2.2 m wide with a plain strip around them |

Plan: satellite picture (Esri World Imagery, 4 April 2026) with the lean of the roofs taken out. Heights: ground photos and one aerial photo, solved together with the satellite picture by [`measure/solver.py`](measure/README.md), which gives a 95 % range for every size. A: about 0.3 m in the entrance front; the roof of the long bar in the west may be up to 1 m lower than drawn. G: about 0.3 m for the floors and walls, 0.5 m for the roofs, 0.7 m for its length and depth. I: 0.1 m for a floor, 0.7 m for the top of the wall and about 0.9 m for where the windows start. One taped length on G would make its scale sure. The photos were only looked at and measured. None of them is in this repository.

## What is assumed

No source shows these parts, so they are guesses until someone sends a photo:

- A: the garden side of the entrance block, the slope of the red roof, the rooms behind the open hall.
- G: the south side (it repeats the north side; the real one has a curved canopy and wide stairs in the middle), the lower stair flights, the rooms on the open ground floor.
- I: the north side (it repeats the south side) and the windows of the three stair houses.

The app no longer uses `app/places/itc/f/ground-*.webp`: the shared picture in `ground/` took their place. The surfaces of all four buildings are in `app/places/itc/surfaces/`.

## Walking under and between the buildings

`open` in `campus.json` lists where people can walk although the outlines or the plain ground say otherwise: the open entrance hall of A (seen in the ground photos: you look straight through it to the covered way to B) and the paved lane north and west of I. The route finder (`app/engine/path.js`) reads it. After changing an outline, compare the routes to every place: a gap that becomes narrower can send people the long way round.
