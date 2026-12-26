# ITC main entrance | Blender and NovNa

Open main-entrance/entrance.blend. The optional local comparison is design/reference/itc-ground/main/index.html. The blend contains the two scene collections, textures and geometry. Toggle both viewport and render visibility of collections 01 and 02 together. The two street figures are elevated with the new landing. Comparisons use identical daylight, camera and human height. The original ground, wall, A meshes, parked cars and trees were extracted from the app. Surrounding buildings and off-site objects are omitted.

## Scale and uncertainty

- [CHAIN street and hall photos](https://www.chain-cambodia.eu/partners/institute-technology-cambodia) and [WACA garden](https://www.waca.or.jp/en/growthhacking/top-3-universities-for-fresh-graduate-high-school-students-in-cambodia/) show the white sign, supports and landscaped paths. The local Building A camera study gives a 4.47 m structural bay and 12.33 m roof edge. The A geometry uses 4.50 and 12.45 m. Its three-bay plaque is 13.95 m wide including trim. The seal is [ITC’s own logo](https://itc.edu.kh/wp-content/uploads/2026/11/logoitc.png).
- In the CHAIN street photo at 828 × 602, the A plaque spans roughly 138 px and the board spans 245 × 101 px. A's roof edge and ground at rows 361 and 485 suggest about 10 px/m there. A 1.6 m camera puts the horizon near row 469. At the sign base around rows 519–525 the implied scale is about 31–35 px/m. Hence the board is roughly 7–8 m across, 3 m deep vertically, with its top around 5.5–6 m above grade. The model uses 7.42 × 3.04 m, top 5.76 m. Camera height, pavement levels and tilt are uncertain. The figures illustrate scale, they are not the calibration.
- The visible palm tips at rows 245–290 are closer than A. Approximate foreground scales of 18–24 px/m put palm heights around 9–14 m. The shade trees extend out of frame. Their modeled heights around 12–17 m use nearby rooflines, crown spread and the side views as guides. These are not individual tree surveys. Foliage and parking occupancy are illustrative. The existing 2.6 × 5 m parking module is retained.
- A_wide and A_front show a low threshold and a stair rising inside. The owner’s street photos place the monument halfway between the two walks and show low picket barriers inside the perimeter fence. The road is above campus grade. The model assumes a 0.9 m drop over 12 m, with six broad steps beside the sloping surface. The exact rise, tread count, opening widths and rail details are unmeasured. The geometry is for visualization.

## App asset

The checked-in Blender file contains all inputs needed for export. From the repository root on Windows, use Blender 4.5 and Node 22 with npm. The exporter runs gltfpack 1.3.0 via npx. It simplifies foliage for the map, embeds the crest and keeps the original Khmer and French lettering as geometry. It excludes the comparison backdrop, ground paint and stall stripes already supplied by NovNa, and Building A itself. Building A keeps its own model with calculated light in `buildings/a.py`, which takes the louvers and notice boards from this Blender file. The map loads the exported entrance through the `front` record in `app/places/itc/place.json`. Export changes stay in memory.

    tools/blender/blender.exe -b main-entrance/entrance.blend --python-exit-code 1 -P main-entrance/verify.py -P main-entrance/export.py
    python app/tools/build_places.py
    node main-entrance/test.mjs
    python app/tools/serve.py 8795

With the server running, refresh the app pictures with `python app/tools/pictures.py`. Inspect [the entrance walk](http://127.0.0.1:8795/#itc-a). The procedural map stays available until the complete asset loads. The two walks and hall threshold follow the study. Verify the route against field observations before treating it as a measured path.

## Optional comparison rebuild

Run from campus-guide. Capture the original baseline against 4d0c66e for a historical comparison. The study writes into the ignored local folder, leaving the tracked scene unchanged. prepare.py reads `buildings/a.py` and uses Chrome. lettering.py uses fontTools, uharfbuzz and Windows Khmer OS Muol, Arial Bold and Times New Roman Bold fonts. The original logo.png and local g1.jpg, g5.jpg and g13.jpg are required for the render and gallery respectively. All extracted meshes and references stay in the ignored output directory.

    python main-entrance/prepare.py
    python main-entrance/lettering.py
    tools/blender/blender.exe -b --factory-startup --python-exit-code 1 -P main-entrance/study.py
    tools/blender/blender.exe -b design/reference/itc-ground/main/entrance.blend --python-exit-code 1 -P main-entrance/verify.py
    python main-entrance/gallery.py
