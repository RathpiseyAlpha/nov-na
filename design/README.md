# Campus Guide: design sample

A 3D campus map that guides new people to buildings, rooms and facilities. ITC is the first place. This folder is the
design proposal, not the app: a live sample plus the design system on one page.

- `index.html`, `style.css` (design tokens at the top), `app.js` (search, steps, floors, pins, Khmer and English)
- `model.js` builds the 3D scene from data; `path.js` finds walking routes
- `data/campus.json` is made by `data/build.py`; `data/satellite.py` fetches the measuring picture (not kept here, not republished)
- `reference/` holds ITC's 2022 master plan and campus picture (not published with the page)

Open it through a local web server that serves `.js` as JavaScript; `#no-3d` at the end of the address shows the flat plan.

Sources: OpenStreetMap contributors (ODbL); Esri World Imagery, 4 April 2026, for measuring; ITC master plan, December 2022.
The new Library and Building L are future plans and are left out. Rooms in Building H are invented for the sample.
