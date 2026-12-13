# Six Figs

Jobs that pay $100K+. Live at https://sixfigs.apostrophie.org. An Apostrophie company.

## Files
- `index.html`: the whole site (markup, styles and script). Fonts: Space Grotesk and Inter from Google Fonts.
- `data/roles.js`: the roles, generated. Do not edit by hand.
- `build/build.py`: makes `data/roles.js` from the newest file in `build/source/`.
- `build/source/roles-YYYY-MM-DD.json`: a pull of roles from employer career sites.
- `assets/`: logo, favicon and share image.

## Refresh the roles
1. Add a new pull to `build/source/` (same format as the current file).
2. Run `python3 build/build.py` (add `--today YYYY-MM-DD` to set the date the 90 day rule counts from).
3. Commit `data/roles.js` with the new source file. GitHub Pages is live within a few minutes.

## Rules the data follows
- Only roles first posted within 90 days of the build date.
- Employers in `EXCLUDE` in `build/build.py` are not listed.
- Pay: when a posting lists pay, put it at index 12 of the role as `[lowK, highK]` and the site shows it as posted pay. Otherwise the site estimates base pay, marks it EST and shows the factors. Roles with an estimated midpoint under $100K are not shown.

## Forms
Intro requests, employer requests and alert signups open the visitor's email app with a message to jason@apostrophie.org. Nothing sends until the visitor sends it. No data is stored.
