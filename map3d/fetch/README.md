# Fetching the 3D map's data

These scripts and workflows downloaded everything the 3D lizard map is made from (terrain, photos, seafloor,
satellite sea, places, lizard records and photos). They ran on GitHub Actions from a branch called `map-work`
on Dec 25, 2026, and left their results on side branches (`map-near`, `map-wide`, `map-sea-0-0` and so on).

Those side branches were deleted on Dec 27, 2026, once the map was finished. The live map doesn't use them.

To rebuild: make a branch `map-work`, copy the three files in `workflows/` to `.github/workflows/`, check that the
paths in them match where the scripts are now, and push. The pieces come back as `map-*` branches. Then `../stitch.py`,
`../seafloor.py` and `../bake.py` turn them into the page's files.
