# NovNa (នៅណា)

**Know the way before you arrive.** NovNa ("Where is it?") is a 3D guide to large places for people who visit one for the first time: campuses, hospitals, markets, museums and stations. You search for a place or something inside it, and the 3D map shows the walking route in blue and the destination in yellow. English and Khmer, day and evening.

The first open place is the Institute of Technology of Cambodia (ITC) in Phnom Penh.

![The front page picture: an example town, not a real place](app/pictures/hero-wide-day.webp)

## Run it

Nothing to install or build, only Python 3 and an internet connection (Three.js and the font come from the web).

    cd app
    python tools/serve.py 8795

Then open http://127.0.0.1:8795

## Folders

| Folder | What is in it |
| --- | --- |
| `app/` | The site: front page, 3D map, one folder per place. Start with [app/README.md](app/README.md), which also says how to add a place |
| `town/` | The example town on the front page, made in Blender |
| `building-f/` | ITC's Building F, the first building modelled in detail in Blender |
| `building-b/`, `building-j/` | ITC's Buildings B and J in Blender |
| `main-entrance/` | ITC's main gate, monument, landing and garden in front of Building A, in Blender |
| `buildings/` | ITC's Building A, Building I and the Main Conference Hall (G), measured from satellite and ground pictures and made in Blender |
| [`references/`](references/README.md) | Collect and review ground photos locally and compare Building F with Blender |
| `design/` | The first design sample, kept as a record. Its rooms in Building H are invented |

The Blender scripts expect Blender 4.5 in `tools/blender/`, which is not in this repository.

## State

- Outside of buildings only: no rooms or floors yet.
- The map engine still has parts written only for ITC. They must change before a second place can open.
- The Khmer wording still needs a check by a native speaker.

## Where the map comes from

- Outlines, paths and streets: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License (ODbL).
- Trees, roofs and parking were measured from Esri World Imagery, picture of 4 April 2026. This part is for non-commercial use.
