# Routes for the new US petrochemical lines, 2026-12-24

Route candidates for all 61 new rows staged in `../discovery-petrochemicals-20261224/`: 54 rated high, 3 medium, 1 low and 3 very low (straight sketches). Nothing here has been written to the sheet or the routes repository.

## How it was built

- `source_geometry/<slug>.geojson` holds the source lines picked for each row, with a `selection` block that names the source, the pieces and the reason.
- `selection_scripts/` holds the scripts that made those picks. They use the helper scripts in `../route-creation-ngl-20261224/selection_scripts/` and map downloads that are not kept here.
- `build_routes.py` turns the picks into `candidate_routes/`, `candidates.json`, `staged_resolutions.json` and `worklist.json`. To change a line, change its source file and run it again.

## Sources

- **Texas Railroad Commission pipeline map**. The operator's own filings, drawn in detail. Its product field is general, so each line was matched by operator, piece name, permit and end points. https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13
- **OpenStreetMap**, mainly for Louisiana. Way numbers are in each note. Open Database License, credit OpenStreetMap contributors.
- **Census Bureau 2024 place gazetteer**, for the ends of the three sketches (Choctaw, Lake Charles PGP and Magnolia). https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip

## Lines added on 2026-12-25

44 rows take their length, diameter and status from the state map itself, after it was accepted as a source. `selection_scripts/map_routes.py` draws each one from exactly the pieces its length is cited from (the `map_where` line in the row's file under `../discovery-petrochemicals-20261224/discovery/vetted/`). So the route and the length always agree for these rows, and the match is not a separate check of the length. Lines that lie on top of each other are different products or owners in one corridor. No two of these rows use the same map piece.

## Length checks that did not pass

- Sabine, 14 against 24 miles. Only the Texas part is mapped.
- Mont Belvieu to Bayport ethylene, 21 against 29 miles. A part between Morgans Point and Bayport is missing.

## Other things to know

- North Dean and Taurus look like two separate pipes. OpenStreetMap's North Dean line stays within about 200 feet of Enterprise's 30-inch Agua Dulce to Sabine gas line. The Taurus pipe, state permit 10534, is 2 to 9 miles away for most of that stretch.
- About 48 miles in the middle of North Dean are not mapped as propylene. They were filled in from that gas line. The state map shows no propylene-size liquids line along most of the path, so the OpenStreetMap label could be old.
