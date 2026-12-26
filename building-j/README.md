# Building J · ITC Phnom Penh

The map shows this building through `../buildings/j.py`, which reads the Blender file and adds calculated light. The web export described below (`app/places/itc/j/building-j.glb`) is not used by the map.

The editable Blender scene contains the original d6b71c6 NovNa geometry in hidden collection 01, the revised building in 02, an illustrative plaza and two 1.70 m figures. The lane faces E. Two owner-supplied ground photos show the paired louvred doors at the west end, the recessed east opening, the tiled base, transoms and projecting white canopy. The plaques are blank. Door sizes, the dark inner gate, concealed sides and evening lighting are approximations. The app retains the mapped footprint and routing destination.

The [ITC booklet](https://itc.edu.kh/wp-content/uploads/2024/07/Short_ITC_booklet_ver-5.pdf#page=17) shows both blue vaults and eight bays. Run `python building-j/estimate.py` to check the projected window pitch and roof heights using the page 6 camera fit. The model uses a 3.8 m interval, eaves at 30.5 m and a crest near 33 m. These are photo estimates.

## Rebuild from the repository root

    tools/blender/blender.exe -b building-j/building-j.blend --python-exit-code 1 -P building-j/verify.py -P building-j/export.py
    python app/tools/build_places.py
    python app/tools/serve.py 8795

Check [the J route](http://127.0.0.1:8795/#itc-j). With the server running, use `python app/tools/pictures.py` to refresh the ITC pictures. The exporter instances local boxes and roof ribs, preserves the vault profiles and exports both figures. The app uses the procedural building for picking and during loading.

## Optional study regeneration

    python building-j/baseline.py
    tools/blender/blender.exe -b --factory-startup --python-exit-code 1 -P building-j/study.py
    python building-j/gallery.py

The first command captures the current fallback. To reproduce the original comparison capture it before updating model.js from d6b71c6. The study replaces the saved scene. Add `-- --build-only` to skip renders. Gallery generation uses the original booklet images from pages 6 and 17 as p6-68.jpeg and p17-370.jpeg in the ignored design/reference/itc-ground/J directory. Keep photos and previews local.
