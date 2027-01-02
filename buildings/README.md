# Buildings A, B, G, I and J of ITC, made in Blender

The Main Conference Hall (G), Building A and Building I in the detail of [Building F](../building-f/README.md). They stand in the map of the app (`../app`), together with Building B and Building J. Those two are modelled in [`../building-b`](../building-b/README.md) and [`../building-j`](../building-j/README.md) and get their light here.

| File | What it does |
| --- | --- |
| `a.py`, `g.py`, `i.py` | One building each, in campus metres. `build()` returns its surfaces, windows and lamps |
| `a.py` also takes the slats and notice boards of the entrance hall from `../main-entrance/entrance.blend` | through `blend.py` |
| `b.py`, `j.py`, `blend.py` | Take the finished B and J from their own Blender files, leave out the faces nobody can see, and add lamps. Shapes, colours and sizes stay as they are there |
| `parts.py` | Parts they share: louvred walls, bands, window frames, rails, stairs. It builds on `../building-f/kit.py` |
| `textures.py` | Draws the surface pictures in `surfaces/`: slats, block lattice, the name over the entrance of A and the name board of G (no photo is used) |
| `bake.py` | Puts A, B, G, I and J in one scene, with F, the simple buildings, trees and vehicles around them, and calculates the light |
| `denoise.py`, `lightpics.py`, `export.py` | Clean the light, write the light pictures, write the web models |
| `f_scene.py` | Puts A, B, G, I and J into the scene of Building F, so that F gets the right shadows |
| `measure/` | Works out the sizes from photos |
| `clay.py` | Plain pictures from given cameras, to lay over photos |
| `vehicles.json` | Cars and motorcycles where the map puts them, so that their shadows are in the light |

    python textures.py board <font.ttf>                                    # only the name board of G (Khmer OS Muol Light)
    B=<blender.exe>; W=<an empty work folder, full path>
    python textures.py <Moul.ttf>                                          # the font is only needed for the name over the entrance
    $B -b --factory-startup -P bake.py -- make $W
    for x in a b g i j ground: $B -b $W/campus.blend -P bake.py -- light $W day 384 $x        # then evening 768; about one minute each
    $B -b --factory-startup -P denoise.py -- $W a-matte-day g-matte-day ...               # and ground-patch-day, the same for evening
    for x in a b g i j: $B -b $W/campus.blend -P export.py -- $W $x
    python lightpics.py $W
    # Building F: its own model and scripts, with the real A, B, G, I and J beside it
    for n in day evening: $B -b ../building-f/building-f.blend -P f_scene.py -- $W $n, then building-f's bake.py (light), denoise.py, export.py and lightpics.py on $W/f-$n.blend
    python ../app/tools/build_places.py

`lightpics.py` and `export.py` write into `../app/places/itc/`. One picture of ground light covers all six together. Calculate `ground` again when the shape of any of them changes, also when Building F changes. In B and J the parts run into each other, so `blend.py` gives every small part a free place next to each corner where its light is measured; without it the slats come out black. `light ... b-small` calculates only the small parts (under a minute). The latest light of A, I and the ground was made on a computer without a graphics card, so with fewer samples: 128 for day, and for evening 256 for A and I and 128 for the ground. `denoise.py` takes out the extra grain. B, E, F, G and J keep their earlier light, which was made before the cafés and the roofed walkway were added.

The `export.py` scripts in `../building-b` and `../building-j` write models without calculated light; the app does not use those files.

## Sizes

| Building | Measured |
| --- | --- |
| A | Long bar 158.5 x 12.7 m (15.1 m deep in the east), roof edge 16.6 m. Entrance front 72 m, 16 bays of 4.5 m, roof edge 12.45 m. Ground floor and three floors, two over the entrance. Garden side: six closed bays from x = 18.8 to the east, two gallery bays to the west of it |
| G | Hall 53.9 x 36.6 m, 11 bays of 4.83 m, floor 5.5 m above the ground. Side roofs 15.5 m, middle roof 17.6 m |
| I | 112.0 x 12.4 m, wall 25.3 m, roof houses 27.3 m. Ground floor and five floors of 3.9 m. South: boxes 2.2 m wide with a plain strip around them. North: a ledge of 0.6 m on every floor, posts every 8.8 m, two lattices with windows under them between two posts, a plain wall with lattice at the three stairs |

Plan: satellite picture (Esri World Imagery, 4 April 2026) with the lean of the roofs taken out. Heights: ground photos and one aerial photo, solved together with the satellite picture by [`measure/solver.py`](measure/README.md), which gives a 95 % range for every size. A: about 0.3 m in the entrance front; the roof of the long bar in the west may be up to 1 m lower than drawn. G: about 0.3 m for the floors and walls, 0.5 m for the roofs, 0.7 m for its length and depth. I: 0.1 m for a floor, 0.7 m for the top of the wall and about 0.9 m for where the windows start. The garden side of A and the north side of I each come from one ground photo that ITC posted (31 January 2022 and 31 December 2026). The solver worked out the two cameras from sizes that were already known. The readings then miss by about 0.1 m on A and 0.16 m on I. Along I a post may be 0.6 m off in the east and 1 m in the west, where the photo looks almost along the wall. One taped length on G would make its scale sure. The photos were only looked at and measured. None of them is in this repository.

## What is assumed

No source shows these parts, so they are guesses until someone sends a photo:

- A: the slope of the red roof and the rooms behind the open hall. On the garden side: how far the gallery on the first floor goes on under the long bar (the photo shows its first two metres), what lies behind it, and the three bays at the east end, which repeat the ones in the photo.
- G, road side (south): the order of the parts is right (doors in bays 3, 6 and 9, tall openings with slats, canopy, name board, two flights to a landing and one wide flight to the road, a shallow pool on both sides). Their sizes are made by eye to fit the measured bays, floor and roof. Only the width of the canopy, about 16 m, could be read from the satellite picture. The red plate over the middle door stays blank until a photo shows its text. Six small trees that stood in the stairs are left out: the big crowns hide where the trunks are.
- G: the lower stair flights in the north, the rooms on the open ground floor.
- I, north side: the windows of the ground floor (a fence hides them in the photo), how deep the way in under the middle stair is, and the air conditioners on the upper floors in the east (outside the photo). The open window wings in the photo are drawn closed. East end: three of the five barred windows.

The app no longer uses `app/places/itc/f/ground-*.webp`: the shared picture in `ground/` took their place. The surfaces of all six buildings are in `app/places/itc/surfaces/`.

## The two cafés and the roofed walkway

They are small, so `app/engine/model.js` draws them (`natur`, `pavilion` and `roof`); they have no light pictures of their own. `bake.py` only knows their shadows and lamps. In `campus.json` they are `x9`, `x10` and `x8`; `at` ties the café's entry to its building.

- Natur Café: two photos ITC posted. The camera was found from the panels of Building B behind it (2.03 x 1.22 m, 24 readings, 1 to 3 px off). Roof about 12.4 m long from south to north, its edge 2.6 to 3.4 m high. The panels repeat every 6.1 m, so the place along B was chosen with the second photo and a reel that shows the umbrellas from the covered way; it may be one step of 6.1 m off. Assumed: how far it goes west (9.5 m), the back, the number of umbrellas.
- Hometown Café: a reel ITC posted in August 2026. Walls about 5.8 m on the terrace side, green band 2.7 to 3.7 m high, canopy edge 2.2 m high and 2.2 m out, terrace 2.7 m deep. The size rests on the height of the camera (1.5 m), so it may be 10 % off. Its place was marked on the satellite picture by someone who knows the campus. Assumed: that the terrace faces south, the length to the north (7.4 m), the north and west walls. No photo shows a name board, so there is none.
- Roofed walkway from A past E and H to J: marked by someone who knows the campus; both ends show in the satellite picture, 4 m wide. Assumed: its height (3.3 m), the posts, the slope of the roof.
- The garden path was a straight line from an old plan, and both cafés stand on it. It now passes in front of them. Where exactly it runs is assumed.

## Walking under and between the buildings

`open` in `campus.json` lists where people can walk although the outlines or the plain ground say otherwise: the open entrance hall of A (seen in the ground photos: you look straight through it to the covered way to B) and the paved lane north and west of I. The route finder (`app/engine/path.js`) reads it. After changing an outline, compare the routes to every place: a gap that becomes narrower can send people the long way round.
