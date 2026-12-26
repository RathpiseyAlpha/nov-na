# Building B · ITC Phnom Penh

The map shows this building through `../buildings/b.py`, which reads the Blender file and adds calculated light. The web export described below (`app/places/itc/b/building-b.glb`) is not used by the map.

The editable `building-b.blend` combines the courtyard screen on the south and the classroom windows along the north lane. Collection 01 is the hidden NovNa baseline from c1565dd. Collection 02 contains the combined building. The other collections provide context and two 1.70 m scale figures.

## Export to NovNa

Run these commands from the repository root.

    tools/blender/blender.exe -b building-b/building-b.blend --python-exit-code 1 -P building-b/verify.py
    tools/blender/blender.exe -b building-b/building-b.blend --python-exit-code 1 -P building-b/export.py
    python app/tools/build_places.py
    python app/tools/serve.py 8795

Open [the Building B route](http://127.0.0.1:8795/#itc-b). The map registers the model in `app/places/itc/place.json` and its generated index. Keep the simple model for picking and as a fallback during loading.

The GLB uses EXT_mesh_gpu_instancing. In collection 02 each part consists of axis-aligned boxes in a shared local frame. Edit their dimensions in study.py. The exporter reuses one cube with different transforms and colours, ignores bevel modifiers and excludes the comparison scenery. Both people are separate geometry. NovNa supplies sunlight, shadows, evening illumination and destination highlighting. The lit window selection is illustrative.

## Rebuild the Blender scene and local comparison

    python building-b/baseline.py
    python building-b/estimate.py
    tools/blender/blender.exe -b --factory-startup --python-exit-code 1 -P building-b/study.py
    python building-b/gallery.py <local-folder-with-I_lane.png-and-I_man.png>

The baseline extractor uses Chrome and the app’s Three.js imports. The study regenerates the tracked Blender file. Append `-- --build-only` to skip the ten comparison renders. Export again after rebuilding. The optional photo gallery reads the two lane originals and [AMS’s courtyard image](https://asset.ams.com.kh/central/media/2023/11/photo_2023-11-17_23-48-56-1024x682.jpg) saved as `ams.jpg` in the ignored `design/reference/itc-ground/B` directory. Keep those originals and screenshots out of Git. Open index.html in that directory for the comparison.

## Evidence and assumptions

The project owner identified the [AMS courtyard view](https://central.ams.com.kh/detail/1045707) as Building B. The six staggered rows of sunshades, recessed windows and ground-floor grilles follow that view. Its capture date is unknown. [Structurae](https://structurae.net/en/structures/institut-de-technologie-du-cambodge-building-b) dates completion to 1964. The right side of the lane looking east between I and B has dark multi-pane glazing, vents, narrow piers, slab edges, rainwater pipes and AC units.

Two alternate camera fits from the local Building I measurement set put B’s far roof edge near 11.3 and 11.8 m. The pixel readings and sensitivity test are in estimate.py. The study adopts 11.5 m and keeps the stair enclosure at 13.2 m from the simple model. The first 3.9 m and two 3.8 m upper intervals are inferred. Verify the bay count, door locations and roof equipment on site. Decorative doors do not change route endpoints.
