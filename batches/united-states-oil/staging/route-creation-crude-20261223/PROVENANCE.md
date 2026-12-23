# Routes for the new US crude lines, 2026-12-23

Route candidates for 51 of the 109 new rows staged in `../discovery-crude-20261222/`, longest lines first. Nothing here has been written to the sheet or the routes repository.

## How it was built

- `source_geometry/<slug>.geojson` holds the untouched source lines picked for each row, with a `selection` block that names the source, the pieces and the reason.
- `selection_scripts/` holds the scripts that made those picks. They read map downloads that are not kept here.
- `build_routes.py` turns the picks into `candidate_routes/`, `candidates.json`, `staged_resolutions.json` and `worklist.json`. To add a line, add a source file and run it again.
- No gap is bridged and no point is typed by hand. A line that belongs to a longer mapped line is cut at the junction or end point named in its note. Butte is cut at the point on the federal line nearest the north end of the Wyoming line.

The rows have no ProjectID yet. Each candidate is keyed `new:<slug>` and its file is `candidate_routes/new-<slug>.geojson`. Rename it when the row is appended.

## Sources

- **Texas Railroad Commission, crude oil layer.** The operator's own filings, drawn in detail. https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13
- **Federal offshore map, fourth quarter 2024.** https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Oil_And_Natural_Gas_Pipelines_Gulf_2024Q4/FeatureServer/0
- **Wyoming pipeline layer** (Casper-Sinclair, Guernsey-Casper, Cheyenne-Guernsey, Red Butte, SLC Core, Wyoming part of Butte). It sits on the state environmental agency's public map server and gives no origin. It was judged safe to use because it has none of the federal mapping system's operator numbers or system fields, and it uses old company names and state-style abbreviations. https://gis.deq.wyo.gov/arcgis/rest/services/RS_RMP_WEB_MAP/WY_BLM_WPCI_ELECTRIC_COMPARE/MapServer/279
- **Utah pipeline layer** (Chevron Rangely-Salt Lake). https://services5.arcgis.com/Mc2lczOZGUNC7Ov5/arcgis/rest/services/ENERGY_AND_MINING_Oil_and_Gas/FeatureServer/17
- **Michigan crude layer** (Marysville-Toledo). https://services3.arcgis.com/943LBv9FP414WfDO/arcgis/rest/services/LIQUID_TRANSMISSION_PIPELINES_CRUDE_SIMPLE_MI/FeatureServer/15
- **Liberty Bridge project map**, a vector PDF on the project website. The drawn line was read from the PDF and placed with nine state corners from the Census Bureau's 2023 state boundary file. The fit is second order, average error 1.23 km, 3.73 km when each corner is left out in turn. The working files are in `packets/liberty-bridge-oil-pipeline/`. https://libertybridgepipeline.com/wp-content/uploads/2026/09/Liberty-Bridge-Project-Map2.pdf
- **OpenStreetMap** (Jay, Mississippi, Bonefish). Open Database License, credit OpenStreetMap contributors. Whether these lines may go in the routes repository is Baird's call. OpenStreetMap was used because it draws these systems in detail, one to five points per mile, and the lines carry the operator's name. The federal crude map does not show Jay or Bonefish. It does show the Mississippi system, but only about 168 of 207 miles and with 51 points in all, against 201 miles in OpenStreetMap.
- **Federal crude oil trunk line map**, last resort (Butte in Montana, Front Range, Chicap, Mustang, Line 200, Line O, Magnolia, West Texas Gulf, Osage, Phillips 66 Oklahoma Mainline, TexNew-Mex). It draws a whole line with 4 to 18 points, so every one of these is marked `low`. https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Crude_Oil_Trunk_Pipelines_1/FeatureServer/0

## What was searched before using the federal map

- State layers: Texas, Wyoming, Utah, Michigan, Louisiana and Indiana.
- ArcGIS Online searches for Montana, New Mexico, California, Oklahoma, Colorado, Kansas and Ohio.
- OpenStreetMap. It has Chicap and Mustang in detail for about two thirds of their length, but not between about 39.25 and 40.40 degrees north. It has about 140 of 389 miles of Front Range.
- Web searches for route maps of SLC Core, Red Butte, Rockies South, KLM and San Pablo Bay, Uinta Express, Suncor Rocky Mountain and M-70. None gave a usable map.
- Texas's state map was checked for West Texas Gulf. The line that looked right turned out to be Permian Express, so it was rejected.

## Left alone on purpose

- County copies of the National Pipeline Mapping System, which is restricted.
- Department of Energy and Texas 2019 layers that ask for a login.
- A contractor's Liberty Bridge centerline on ArcGIS Online that looks like a private working file. It was not downloaded.
- A small "Pipelines" layer (ModMob2018) whose fields look like a commercial or restricted dataset.

## Not whole lines

- Marysville-Toledo stops at the Ohio line. Chevron Rangely-Salt Lake stops at the Colorado line.
- TexNew-Mex has the main line only. The 76 mile piece to T Station is missing.
- Front Range has no branches.
- Lines where a source covers only a small part were not staged: Running Horse (Utah only), Hooker-Clawson to McKee (Texas only), Sour Lake-Lake Charles, Sweeny.
