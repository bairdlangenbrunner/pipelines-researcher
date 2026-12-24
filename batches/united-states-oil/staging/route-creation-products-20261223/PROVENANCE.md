# Routes for the new US refined products lines, 2026-12-23

Route candidates for 119 of the 121 new rows staged in `../discovery-products-20261223/`: 58 rated high, 7 medium, 41 low and 13 very low (straight sketches). Nothing here has been written to the sheet or the routes repository.

## How it was built

- `source_geometry/<slug>.geojson` holds the source lines picked for each row, with a `selection` block that names the source, the pieces and the reason.
- `selection_scripts/` holds the scripts that made those picks. They read map downloads that are not kept here.
- `build_routes.py` turns the picks into `candidate_routes/`, `candidates.json`, `staged_resolutions.json` and `worklist.json`. To add a line, add a source file and run it again.
- No gap inside a mapped line is bridged. Thirteen rows with no map are straight sketches between places with a published location. A few more are partly mapped, with one straight last part that is marked in the source file and stated in the note.

The rows were appended to the sheet on 2026-12-24 as P8503 to P8623. Each candidate is now keyed and named by its ProjectID, and `project_ids.json` maps the original short names to the ProjectIDs.

## Sources

- **Texas Railroad Commission, refined products lines** (28 rows). The operator's own filings, drawn in detail. Filter: COMMODITY begins with REFINED. https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13
- **OpenStreetMap** (28 rows, including Colonial, Plantation, Bengal and Centennial). Way numbers are in each note. Open Database License, credit OpenStreetMap contributors.
- **Phillips 66 public pipeline maps** (12 rows). https://services.arcgis.com/BJSFD9jkIf27Xnpf/arcgis/rest/services/publicpipeupdate/FeatureServer/0 and https://services.arcgis.com/BJSFD9jkIf27Xnpf/arcgis/rest/services/Philips_66_Midstream_Map/FeatureServer/1
- **Sunoco pipeline page map files** (4 rows). https://www.sunocolp.com/js/kml/
- **Indiana Geological and Water Survey** (4 rows). https://portal.igs.indiana.edu/arcgis/rest/services/Energy_Pipelines_Oil_Gas/MapServer/0
- **Michigan petroleum products layer** (2 rows). https://services3.arcgis.com/943LBv9FP414WfDO/arcgis/rest/services/MI_PETROLEUM_PRODUCTS_PIPELINES_SIMPLE/FeatureServer/5
- **Federal petroleum products pipeline map**, last resort (28 rows). It draws a whole line with few points, so nearly every one of these is marked low. https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Petroleum_Products_Pipelines_1/FeatureServer/0
- **Census Bureau 2024 place gazetteer**, Natural Resources Canada place names and Mexico's national statistics institute, for the ends of straight sketches. https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip

## Lines that stand in for another line

These rows are projects or replacements with no map of their own. The drawn line is the existing pipe they would follow, and the note says so.

- CALNEV expansion, Colonial third mainline, and the Plantation Knoxville replacement.

## Two rows with no route

- Bromley to Cincinnati: the row says 22.2 miles, but the towns are about 5 miles apart. A straight sketch would mislead.
- Inland: a 610-mile Ohio network with many branches. No map shows which pipes belong to it.

## Length checks that did not pass

Four drawn lines are much shorter than the length on the row. Each note gives the reason.

- CALNEV, 224 against 566 miles. The 566 is a total for the whole system.
- Champaign to Hammond, 103 against 140 miles. OpenStreetMap has only part of the line.
- Frontera Juarez, 27 against 48 miles. Only the Texas side is mapped.
- Philadelphia to Montello, 121 against 210 miles. The row counts parallel pipes and branches.

## Other things to know

- JC Nolan has two parallel pipes on the Texas map for much of its length. One was followed. It measures 540 miles against 502 on the row.
- Baytown to San Antonio uses only the pieces the Texas map marks as in use.
- McKee to Southlake crosses Oklahoma, where the Texas map stops. That part comes from the Sunoco map file.
- Yellowstone has a gap of about 76 miles in western Montana on the company's own map.
- Robinson to Louisville left out a Marathon piece near Hammond, Indiana, and Wood River to Clermont left out a Pennsylvania line that was picked by mistake in the first draft.
- The Wyoming state map's products layer returned a server error, so it was not used.
