# Building F: the first building made in Blender

Shows the final quality planned for the campus map. The building stands in the live campus sample (`../design`), which is not changed.

| File | What it does |
| --- | --- |
| `model.py` | Parametric building in campus metres, with an estimated 4 m spacing between slabs |
| `people.py` | Two 1.70 m adults in a separate collection for scale |
| `compare.py` | Fixed Cycles inspection views for comparing revisions |
| `verify.py` | Mesh, texture, height and opening checks on the saved scene |
| `kit.py` | Small geometry kit: walls with real openings, ledges, rails, roofs |
| `textures.py` | Draws the tile, ledge and metal pictures (no photo is used) |
| `bake.py` | Builds the Blender file and calculates the light, day and evening |
| `denoise.py` | Takes the grain out of the evening light |
| `export.py`, `lightpics.py` | Write the web model and the light pictures into `site/f/` |
| `clay.py` | Plain pictures from camera lists for comparison with photos |
| `vehicles.json`, `ground-colours.png` | Motorcycles and ground as the campus map draws them, so their shadows and colours are in the light |
| `building-f.blend` | The model, to open in Blender |
| `site/` | The viewer. `serve.py` runs it at http://127.0.0.1:8793 |

Blender 4.5.18 is in `../tools/blender` (about 880 MB, downloaded from blender.org). Keep that folder out of git (`../.gitignore`).

    B=../tools/blender/blender.exe; W=<an empty work folder, full path>
    python textures.py
    $B -b --factory-startup -P bake.py -- make $W 4096
    $B -b $W/building-f.blend -P bake.py -- light $W day 192
    $B -b $W/building-f.blend -P bake.py -- light $W evening 256
    $B -b --factory-startup -P denoise.py -- $W evening   # takes the grain out
    $B -b $W/building-f.blend -P export.py -- $W
    python lightpics.py $W

## Sources
- Roof shapes: satellite picture, Esri World Imagery, 4 April 2026 (roofs lean about 0.21 m per metre of height; moved back).
- Floors, ledges, windows, fins: two drone photos in ITC's booklets of 2024 (itc.edu.kh), used for looking and measuring only.
- Position: OpenStreetMap contributors (ODbL).

- [ITC campus photo pp7](https://itc.edu.kh/campuses/) shows the current model’s panel pattern, four window bands over the entrance and two round supports.
- [Fedora conference photos PP4 and PP6](https://fedoraproject.org/wiki/FUDCon:Bid_for_PhnomPenh_2015) show the stair access, wing height, ground glazing and railings. See [the reference workflow](../references/README.md) for the historical glazing discrepancy.

## What the model assumes

The 4.4 m floor spacing gives roof decks of 13.55 m, 17.95 m and 21.8 m. The fins reach 25.1 m. These heights agree visually with an approximate camera fit to the courtyard slab edges. The fit uses the same edges for alignment and cannot establish real heights independently. Obtain a measured distance and a second photograph for validation.

The entrance has two 14 cm steps and a 2.13 m door beneath a 50 cm transom. The exact door layout, mirrored north stair, passage depth, room spacing, windows on the unseen elevations and eastern step remain estimates. The south plaque stays blank pending a readable photo. The people give a standard comparison in both versions. They are illustrative and excluded from the permanent lighting bake.

## Reproduce the comparison

From the repository root, keep separate before and after scenes. The baseline comes from the model at commit 57d454e. The local photo library and renders stay under the ignored design/reference folder. Run the following in PowerShell after collecting references and building the two scenes.

    $B = "tools/blender/blender.exe"
    $R = (Resolve-Path design/reference/itc-ground).Path
    & $B -b building-f/building-f.blend --python-exit-code 1 -P building-f/verify.py
    & $B -b "$R/before/building-f.blend" --python-exit-code 1 -P building-f/compare.py -- "$R/before" 48
    & $B -b building-f/building-f.blend --python-exit-code 1 -P building-f/compare.py -- "$R/after" 48
    & $B -b building-f/building-f.blend --python-exit-code 1 -P building-f/compare.py -- "$R/after" 24 elevation detail
    python references/gallery.py

Open `building-f.html` and `height.html` in that folder. Comparison shots share the camera and lighting setup, with simplified ground and hidden context. The orthographic views use 40 and 150 pixels per metre. Update the scale labels if any dimensions or camera settings change. To update the app, copy the GLB and six light and ground files from `site/f` into `app/places/itc/f` together.

## Web budget

The export contains 54,624 triangles including the scale figures. The viewer makes 11 draw calls including the ground. The detailed asset is intended for close views. Keep distant buildings simple and load one light set at a time. Check actual draw counts and transfer sizes in the standalone viewer after export.
