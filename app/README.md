# NovNa (នៅណា, “Where is it?”), the app

A 3D guide to many kinds of large places. ITC is the first one open. The name is in `words.js` (`NAME`), and in the `<title>` and the logo of `index.html`. The folder is still called `campus-guide`.

The front page (search over every place, list of places) and the 3D map of each place. Plain HTML, CSS and ES modules: nothing to install or build.

    python tools/serve.py 8795        then open http://127.0.0.1:8795

| File | What it is |
| --- | --- |
| `index.html`, `landing.css`, `landing.js` | The front page. It names no place; everything comes from `places/index.json` |
| `words.js` | The name of the guide (`NAME`) and every word in English and Khmer |
| `map.js`, `style.css`, `engine/` | The map, grown from `../design` (that folder stays as the approved record). No invented rooms |
| `engine/explore.js` | Walking at eye level and flying as a drone. It reads floors, steps, walls, cars and hedges from the drawn models themselves, so a new building needs no extra data |
| `places/<id>/` | One folder per place |
| `tools/build_places.py` | Writes `places/index.json` and refuses incomplete places |
| `tools/pictures.py`, `pictures.html` | Take a place's pictures (card and opening screen) from its 3D model |

## Add a place
1. Make `places/<id>/` (small letters and digits; it becomes the address `#<id>`).
2. Add `campus.json` (same form as ITC's), and `place.json`: names, city, kind (`campus`, `hospital`, `office`, `museum`, `market`, `station`), the start entrance and `credit` (where the map comes from, both languages). `also` holds other names people type for the place, only for the search.
   Buildings made in Blender go in `models` (building, folder, height of the roof letter, height) and the shared ground light in `ground`. The map shows simple shapes first, then puts the finished buildings in one after another, the destination first.
3. Take the pictures: `hero-wide`, `hero-tall` and `card`, each `-day` and `-evening`, plus `hero.json`. `tools/pictures.py` still has ITC's camera positions in it.
4. Run `python tools/build_places.py`.

The card is the same for one place or many: a single one lies on its side, two or more become a grid, with filters when there is more than one kind. Addresses: `#itc`, `#itc-f` (a building), `#itc-food` (a kind).

## The front page belongs to no place
Its pictures (`pictures/`) show an invented town, made in Blender by `../town/town.py` and packed by `../town/pack.py`, which also writes where the line and labels go (`scene.json`). Kind labels in the picture are not buttons, because most kinds have no open place yet. The blue line stays inside one place: the maps do not guide through a city.

## Known limits
- The engine still has some of ITC in it: the walking grid in `engine/path.js` is sized for ITC, some roofs in `engine/model.js` are drawn by building letter, and `engine/building.js` knows the size of ITC's ground picture, and `engine/model.js` knows ITC's entrance garden and the slope at its gate. These must become data before the second place.
- Khmer wording must be read by a native speaker.
- Trees and grey houses were found by software in Esri pictures: non-commercial use only.

## Moving around the map

Four ways to look, in one row of buttons: **Map**, **Walk** (eye level), **Drone** and **Rotate** (turns slowly by itself). The round stick moves you in all of them; on a phone it shows only in Walk and Drone.

| Keys | Map, Rotate | Walk | Drone |
|---|---|---|---|
| W A S D | move the map | walk | fly |
| Arrows | move the map | walk, turn | fly, turn |
| Q, E | turn | turn | down, up |
| Page Up, Page Down | zoom out, in | | up, down |
| Shift | faster | faster | faster |
| Esc | leave full screen, then back to Map | same | same |

Drag looks around in Walk and Drone, and the wheel goes forward and back. Keys are read by their place on the keyboard, so they also work with a Khmer layout.
