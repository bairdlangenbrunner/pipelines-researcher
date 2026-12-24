# Routes for the new US natural gas liquids lines, 2026-12-24

Route candidates for all 58 new rows staged in `../discovery-ngl-20261224/`: 29 rated high, 7 medium, 12 low and 10 very low (straight sketches). Nothing here has been written to the sheet or the routes repository.

## How it was built

- `source_geometry/<slug>.geojson` holds the source lines picked for each row, with a `selection` block that names the source, the pieces and the reason.
- `selection_scripts/` holds the scripts that made those picks. They read map downloads that are not kept here.
- `build_routes.py` turns the picks into `candidate_routes/`, `candidates.json`, `staged_resolutions.json` and `worklist.json`. To change a line, change its source file and run it again.
- No gap inside a mapped line is bridged. Ten rows with no map are straight sketches between places with a published location. Thunder Creek is partly mapped, with one straight last part that is marked in the source file and stated in the note.

## Sources

- **Texas Railroad Commission, highly volatile liquid lines** (21 rows). The operator's own filings, drawn in detail. https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13
- **Phillips 66 public pipeline maps** (9 rows). https://services.arcgis.com/BJSFD9jkIf27Xnpf/arcgis/rest/services/Philips_66_Midstream_Map/FeatureServer/2 and https://services.arcgis.com/BJSFD9jkIf27Xnpf/arcgis/rest/services/publicpipeupdate/FeatureServer/0
- **OpenStreetMap** (9 rows). Way numbers are in each note. Open Database License, credit OpenStreetMap contributors.
- **FracTracker Alliance maps** (3 rows: Mariner East 2X, Majorsville to Houston, and Bluegrass). The layer addresses are in each note.
- **Williams map of the Monarch Pipeline** (1 row). A PDF with map coordinates. https://www.williams.com/wp-content/uploads/sites/14/2019/12/Monarch-Pipeline-map-A.pdf
- **Federal hydrocarbon gas liquids map**, last resort (5 rows as the main source). It draws a whole line with few points, so every one of these is marked low. https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Hydrocarbon_Gas_Liquids_Pipelines_1/FeatureServer/0
- **Census Bureau 2024 place gazetteer** (10 rows), for the ends of straight sketches. https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip

The Williams map has the word Confidential in its header, although Williams posts it on its public website. Ask Baird before committing that route.

## Length checks that did not pass

- Louisiana Pipeline System, 302 against 930 miles. Only part of the network could be identified on a map.
- Sherwood to Majorsville, 40 against 27 miles. The two plants are about 28 miles apart in a straight line, so the 27 miles on the row looks too short.

## Other things to know

- Mariner South uses the older 14-inch and 16-inch pieces, which add up to 67 miles. The first draft used the separate 20-inch Mariner South 2 line by mistake.
- Powder River stops in Weld County, Colorado, where the row ends. The company map also shows a part south to Texas, which was not used.
- Targa's Galena Park expansion is planned. The drawn line is the existing Targa corridor.
- Permit filings with the North Dakota Public Service Commission hold a route map for Stateline to Sidney. Tracing it would replace the straight sketch: https://www.psc.nd.gov/webdocs/case/11-0683/006-050.pdf
