# Routes for the new US crude lines, 2026-12-23

Route candidates for 95 of the 109 new rows staged in `../discovery-crude-20261222/`: 39 rated high, 17 medium, 22 low and 17 very low (straight sketches). Nothing here has been written to the sheet or the routes repository.

## How it was built

- `source_geometry/<slug>.geojson` holds the untouched source lines picked for each row, with a `selection` block that names the source, the pieces and the reason.
- `selection_scripts/` holds the scripts that made those picks. They read map downloads that are not kept here.
- `build_routes.py` turns the picks into `candidate_routes/`, `candidates.json`, `staged_resolutions.json` and `worklist.json`. To add a line, add a source file and run it again.
- No gap inside a mapped line is bridged. Seventeen rows with no map are straight sketches between places with a published location. Six more are partly mapped, with one straight last part to a named town: Roadrunner, Russell-Lovington, Russell-Hobbs, Sour Lake-Lake Charles, Running Horse and Suncor Rocky Mountain. The straight part is marked in the source file and its miles are stated in the note. A line that belongs to a longer mapped line is cut at the junction or end point named in its note. Butte is cut at the point on the federal line nearest the north end of the Wyoming line.

The rows have no ProjectID yet. Each candidate is keyed `new:<slug>` and its file is `candidate_routes/new-<slug>.geojson`. Rename it when the row is appended.

## Sources

- **Texas Railroad Commission, crude oil layer.** The operator's own filings, drawn in detail. https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13
- **Federal offshore map, fourth quarter 2024.** https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Oil_And_Natural_Gas_Pipelines_Gulf_2024Q4/FeatureServer/0
- **Wyoming pipeline layer** (Casper-Sinclair, Guernsey-Casper, Cheyenne-Guernsey, Red Butte, SLC Core, Wyoming part of Butte). It sits on the state environmental agency's public map server and gives no origin. It was judged safe to use because it has none of the federal mapping system's operator numbers or system fields, and it uses old company names and state-style abbreviations. https://gis.deq.wyo.gov/arcgis/rest/services/RS_RMP_WEB_MAP/WY_BLM_WPCI_ELECTRIC_COMPARE/MapServer/279
- **Utah pipeline layer** (Chevron Rangely-Salt Lake). https://services5.arcgis.com/Mc2lczOZGUNC7Ov5/arcgis/rest/services/ENERGY_AND_MINING_Oil_and_Gas/FeatureServer/17
- **Michigan crude layer** (Marysville-Toledo). https://services3.arcgis.com/943LBv9FP414WfDO/arcgis/rest/services/LIQUID_TRANSMISSION_PIPELINES_CRUDE_SIMPLE_MI/FeatureServer/15
- **Liberty Bridge project map**, a vector PDF on the project website. The drawn line was read from the PDF and placed with nine state corners from the Census Bureau's 2023 state boundary file. The fit is second order, average error 1.23 km, 3.73 km when each corner is left out in turn. The working files are in `packets/liberty-bridge-oil-pipeline/`. https://libertybridgepipeline.com/wp-content/uploads/2026/09/Liberty-Bridge-Project-Map2.pdf
- **OpenStreetMap** (Jay, Mississippi, Bonefish, and 13 lines added in the second batch, whose way numbers are in each note). Open Database License, credit OpenStreetMap contributors. Baird cleared OpenStreetMap and any other public online geometry for routes on 2026-12-23. OpenStreetMap was used because it draws these systems in detail, one to five points per mile, and the lines carry the operator's name. The federal crude map does not show Jay or Bonefish. It does show the Mississippi system, but only about 168 of 207 miles and with 51 points in all, against 201 miles in OpenStreetMap.
- **Federal crude oil trunk line map**, last resort (Butte in Montana, Front Range, Chicap, Mustang, Line 200, Line O, Magnolia, West Texas Gulf, Osage, Phillips 66 Oklahoma Mainline, TexNew-Mex). It draws a whole line with 4 to 18 points, so every one of these is marked `low`. https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Crude_Oil_Trunk_Pipelines_1/FeatureServer/0

- **Census Bureau 2024 place gazetteer** and U.S. Geological Survey place names, for the ends of straight sketches. https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip

## What was searched before using the federal map

- State layers: Texas, Wyoming, Utah, Michigan, Louisiana and Indiana.
- ArcGIS Online searches for Montana, New Mexico, California, Oklahoma, Colorado, Kansas and Ohio.
- OpenStreetMap. It has Chicap and Mustang in detail for about two thirds of their length, but not between about 39.25 and 40.40 degrees north. It has about 140 of 389 miles of Front Range.
- Web searches for route maps of SLC Core, Red Butte, Rockies South, KLM and San Pablo Bay, Uinta Express, Suncor Rocky Mountain and M-70. None gave a usable map.
- Texas's state map was checked for West Texas Gulf. The line that looked right turned out to be Permian Express, so it was rejected.

## Left alone on purpose

- County copies of the National Pipeline Mapping System, which is restricted.
- Department of Energy and Texas 2019 layers that ask for a login.
- A contractor's Liberty Bridge centerline on ArcGIS Online that looks like a private working file. It is not used here and no copy is kept in this repository.
- A small "Pipelines" layer (ModMob2018) whose fields look like a commercial or restricted dataset.

## Not whole lines

- Marysville-Toledo stops at the Ohio line. Chevron Rangely-Salt Lake stops at the Colorado line.
- TexNew-Mex has the main line only. The 76 mile piece to T Station is missing.
- Front Range has no branches.
- Twelve rows have no route. Line 100, Line 300, Line 400, M1, Collierville and Swanson River: the only map found, or a straight line, covers too little of the length. Lowrance-Wynnewood: an end point could not be located. Ringgold-Wasson (P8463) and Wasson-Ardmore (P8493) got routes on 2026-12-24 from Sunoco's map files, see `../route-creation-crude-sunoco-20261224/`. Saddle Butte, Rockies South, Southern California and TexStar East Texas: the sources name only a region or a network. Trans-Foreland: a straight line covers only about half of the length, and the project was cancelled.
- Seven lines from the Wyoming and Michigan state maps are rated medium because those maps carry fewer than one point every two kilometers. No finer public copy was found on 2026-12-23. The federal trunk-line map is coarser still (low). The offshore lines match the finest version the agency publishes (December 2026 file).

## Two edits made for the routes repo's checks (2026-12-23)

- P8413 Front Range (Montana to the Canadian border): the first point sat just past the border line the check uses, so about 1.3 km was trimmed along the line's own path.
- P8460 Puget Sound: the pieces were put in order so the one at the border comes first. No points changed.
