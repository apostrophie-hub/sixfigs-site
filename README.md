# Six Figs

Jobs that pay $100K+. Live at https://sixfigs.apostrophie.org. An Apostrophie company.

## Files
- `index.html`: the whole site (markup, styles and script). Fonts: Space Grotesk and Inter from Google Fonts.
- `data/roles.js`: the roles, generated. Do not edit by hand.
- `build/build.py`: makes `data/roles.js` from the newest files in `build/source/`.
- `build/jobtypes.py`: puts every role in Creative, Media, CXM or PR. The rule is written at the top of the file.
- `build/source/exec-YYYY-MM-DD.json`: executive roles (VP and up) at agencies, brands, platforms, tech companies and retail media networks, posted in the last 30 days, each opened on the employer's own site.
- `build/source/roles-YYYY-MM-DD.json`: a wide pull of roles from employer career sites.
- `build/source/updates-YYYY-MM-DD.json`: wide pull roles that were opened again later, with the pay from the posting.
- `assets/`: logo, favicon and share image.

## Refresh the roles
1. Add a new `exec-YYYY-MM-DD.json` to `build/source/` for the executive section, or a new `roles-YYYY-MM-DD.json` for the wide list (same format as the current files).
2. Run `python3 build/build.py` (add `--today YYYY-MM-DD` to set the date the 30 day rule counts from).
3. Commit `data/roles.js` with the new source file. GitHub Pages is live within a few minutes.

## Rules the data follows
- Executive section: only roles posted in the last 30 days. The browser checks this again on each visit, so old roles drop off on their own.
- Wide list: the November 2026 pull, first posted on or after September 13, 2026. The page says when it was checked.
- Every role has one job type: Creative, Media, CXM or PR.
- Every role has one company type: agency, brand, platform or publisher, tech, or retail media. The executive file sets it in `group`. The wide list takes it from the employer type (`groupOf` in `index.html`).
- Employers in `EXCLUDE` in `build/build.py` are not listed.
- Pay: when a posting lists pay, put it at index 12 of the role as `[lowK, highK]` and the site shows it as posted pay. Otherwise the site estimates base pay, marks it EST and shows the factors. Roles with a midpoint under $100K are not shown.
- Agency estimates use their own bands (`BASE_AG` and `titleAg` in `index.html`). They follow 931 agency postings that listed pay on December 28, 2026.
- Brands, platforms, publishers, tech and retail media each have their own bands (`BASE_BY` and `titleK`). They follow about 800 postings that listed pay on the same day. Check all bands again at each wide pull.

## Forms
Intro requests, employer requests and alert signups open the visitor's email app with a message to jason@apostrophie.org. Nothing sends until the visitor sends it. No data is stored.
