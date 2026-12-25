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
| G | Hall 52.8 x 38.5 m, floor 5.8 m above the ground. Side roofs 17.0 m, middle roof 18.55 m |
| I | 111.6 x 12.4 m, wall 24 m, roof houses 26.9 m. Ground floor and five floors of 3.9 m |

Plan: satellite picture (Esri World Imagery, 4 April 2026) with the lean of the roofs taken out. Heights: cameras of ground photos and one aerial photo, solved together with the plan. A person in the photo of Building I comes out 1.72 m tall. Two photos that were not used for the measuring agree with the models: A within 0.25 m, G within 0.5 m. The photos were only looked at and measured. None of them is in this repository.

## What is assumed

No source shows these parts, so they are guesses until someone sends a photo:

- A: the garden side of the entrance block, the slope of the red roof, the rooms behind the open hall.
- G: the south side (it repeats the north side), the lower stair flights, the rooms on the open ground floor.
- I: the north side (it repeats the south side) and the windows of the three stair houses.

The app no longer uses `app/places/itc/f/ground-*.webp`: the shared picture in `ground/` took their place. The surfaces of all four buildings are in `app/places/itc/surfaces/`.

## Walking under and between the buildings

`open` in `campus.json` lists where people can walk although the outlines or the plain ground say otherwise: the open entrance hall of A (seen in the ground photos: you look straight through it to the covered way to B) and the paved lane north and west of I. The route finder (`app/engine/path.js`) reads it. After changing an outline, compare the routes to every place: a gap that becomes narrower can send people the long way round.
