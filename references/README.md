# ITC ground photos for Blender

The local gallery compares Building F with photos taken from the courtyard. It also indexes other ITC façades and entrance signs. The published map and its assets stay independent of this workflow.

## Build the gallery

Run in PowerShell from the repository root with Python 3.10+ and the project's Blender 4.5 installation. The Blender command is optional for a photo-only review.

    python -m pip install -r references/requirements.txt
    python references/collect.py
    $out = (Resolve-Path design/reference/itc-ground).Path
    tools/blender/blender.exe -b --factory-startup --python-exit-code 1 -P building-f/clay.py -- $out references/ground-cameras.json
    python references/gallery.py

Open `design/reference/itc-ground/index.html` locally. Run the gallery command again after changing review decisions or rendering. It works offline. Run tests with `python -m unittest discover -s references -v`.

The ignored folder under design/reference contains the candidate cache, original files, review queue, renders and comparison page. **Use ground.json for reviewed photos only.** The raw manifest includes rejected candidates and records source pages, image URLs and fetch times. Check permissions separately before reusing photographs. Keep originals out of the web app and Git.

## Add sources and review

1. Add a public page in `sources.json`. Use a narrow CSS selector for photos of the Phnom Penh main campus. Specify `attr` for lazy-loaded images, `host` for a separate media domain, or `wiki_original` for MediaWiki thumbnails. The ITC gallery references a legacy host, so `mirror` resolves that host to the same path on itc.edu.kh. Check site access rules before adding sources.
2. Run `collect.py`. Discovery is limited to listed pages and at most 20 selected URLs per page. It skips cached image URLs unless run with `--refresh`. Redirects and oversized files fail with a diagnostic. Partial results remain available if a source fails. The cache retains earlier discoveries even if a page changes.
3. Run `gallery.py` and open `queue.html`. Verify the campus, building, camera height and date visually. Exclude aerial or elevated shots, architectural renderings, interiors and uncertain sites. Even official pages include photos from several campuses. Similarity warnings are hints only.
4. Copy the full digest shown in the queue into `review.json`. Set `target` to a building ID from campus.json or `sign`, add `view` and `note`, and optionally link a camera by name. Use `target` set to `exclude` for rejected files. New bytes at an old URL require fresh review. Identical files appear once. Run `gallery.py` again.

## Building F findings

The [Fedora conference archive](https://fedoraproject.org/wiki/FUDCon:Bid_for_PhnomPenh_2015) includes two useful ground views. [ITC_PP4](https://fedoraproject.org/w/uploads/d/d2/ITC_PP4.jpg) shows two upper walkways along the south wing above the ground floor. The original model had one. The revised model has two. Look at the open stair, horizontal vents, handrails and setback of the ground-floor glazing. [ITC_PP6](https://fedoraproject.org/w/uploads/1/15/ITC_PP6.jpg) shows four window rows above the open base on the angled tower wall. The revision models all four rows and the open base. The height still needs a measured cross-check.

The [2011 west view](https://cheapiseth.wordpress.com/category/itc-gci-24/) and the conference photos show green glazing. [ITC's gallery](https://itc.edu.kh/campuses/) includes an elevated view with pale panels and narrow windows. That view is excluded from the ground set. Retain the existing finish pending recent ground photos. Archive dates do not establish capture dates.

For the before and after gallery and dimensioned elevations, see [the Blender instructions](../building-f/README.md#reproduce-the-comparison).

### Estimate height from the courtyard walker

Run `python references/gallery.py` with the two reviewed originals in the cache. Open `design/reference/itc-ground/scale-check.html` and expand **Measurements and assumptions** for the pixel coordinates and perspective correction. The page compares against the Blender dimensions with 4.4 m floor spacing. Recheck those constants if the model changes.

The 69-pixel walker in ITC_PP4 supplies the only metric reference. At an assumed 1.70 m, the two balcony intervals average 4.43 m. ITC_PP6 shows roughly five such intervals to the tower roof underside, assuming the window rows repeat at the same spacing. The planter foot is a proxy for the obscured base of the balcony. Vary the ground line and the person's height independently before drawing conclusions. A measured floor interval on site would be a stronger calibration.

## Check accuracy before baking

- Recapture the west entrance, courtyard corner, both ends, north and east sides. Use an ordinary lens, unstitched originals, straight-on and diagonal views with overlap, and a measured reference such as column spacing. Record camera height, date and direction. Avoid identifiable people and plates.
- Camera rows contain a name, [x, y, z, yaw, pitch, focal length, principal x, principal y], width and height. Units are campus metres, radians and pixels. The seven views assume a 1.6 m eye height and show F alone. The courtyard camera approximates the inner corner and horizontal slab edges in ITC_PP4. Wing and west are loose framing guides. No image here provides survey-grade scale.
- For a new photo, solve camera pose from well-distributed corners on multiple planes. Keep separate points and a second view for validation. Compare projected and observed positions in pixels at the original resolution. Record median and worst held-out errors and check scale against a measured distance. Avoid fitting the camera to the feature being tested.
- Adjust `building-f/model.py` in order of visible impact. Start with floor bands, rooflines, stair openings and access paths. Then tune windows, railings and panel spacing. Compare materials in neutral daylight before baking day and evening light. Keep fine grooves in textures for the mobile model.
