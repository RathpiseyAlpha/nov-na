# Building F: the first building made in Blender

Shows the final quality planned for the campus map. The building stands in the live campus sample (`../design`), which is not changed.

| File | What it does |
| --- | --- |
| `model.py` | The building: every size is a number at the top. `ASSUMED` marks what no source shows |
| `kit.py` | Small geometry kit: walls with real openings, ledges, rails, roofs |
| `textures.py` | Draws the tile, ledge and metal pictures (no photo is used) |
| `bake.py` | Builds the Blender file and calculates the light, day and evening |
| `denoise.py` | Takes the grain out of the evening light |
| `export.py`, `lightpics.py` | Write the web model and the light pictures into `site/f/` |
| `clay.py` | Plain pictures from the two drone viewpoints, to compare the shape with the photos |
| `vehicles.json`, `ground-colours.png` | Motorcycles and ground as the campus map draws them, so their shadows and colours are in the light |
| `building-f.blend` | The model, to open in Blender |
| `site/` | The viewer. `serve.py` runs it at http://127.0.0.1:8793 |

Blender 4.5.18 is in `../tools/blender` (about 880 MB, downloaded from blender.org). Keep that folder out of git (`../.gitignore`).

    B=../tools/blender/blender.exe; W=<an empty work folder, full path>
    python textures.py
    $B -b --factory-startup -P bake.py -- make $W 4096
    $B -b $W/building-f.blend -P bake.py -- light $W day 320       # about 3 minutes
    $B -b $W/building-f.blend -P bake.py -- light $W evening 384   # about 7 minutes
    $B -b --factory-startup -P denoise.py -- $W evening   # takes the grain out
    $B -b $W/building-f.blend -P export.py -- $W
    python lightpics.py $W

## Sources
- Roof shapes: satellite picture, Esri World Imagery, 4 April 2026 (roofs lean about 0.21 m per metre of height; moved back).
- Floors, ledges, windows, fins: two drone photos in ITC's booklets of 2024 (itc.edu.kh), used for looking and measuring only.
- Position: OpenStreetMap contributors (ODbL).

## Still to confirm at ITC
Ground floor and west entrance; the south wing (two floors, windows); the north side; doors along the corridors; the curved step on the east side.

## Measured size
35,000 triangles and 10 drawing steps. To open: 1.6 MB in daylight or 1.4 MB in the evening on a computer, about 1.3 MB on a phone. The other light loads only when asked for.
Twenty buildings like this would be about 700,000 triangles and 30 MB, more than the limits on the design page (500,000 and 5 MB). The app has to show simple models from far and load a detailed one only when the visitor comes near.
