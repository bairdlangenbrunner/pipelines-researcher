# Buckeye products pipeline routes, 2026-12-19

Route candidates for the eight new rows staged in `../discovery-buckeye-20261218/` (six Buckeye Products Pipeline segments, West Shore Products Pipeline, Wood River Products Pipeline). Staged for review in the review app. Nothing here has been written to the sheet or to the routes repo.

## Where the lines come from

Every line is copied from the pipelines layer of Buckeye Partners' public asset map (https://www.buckeye.com/what-we-do/asset-map). The map reads its lines from a public map service, layer 2 of `gis.buckeye.com/hosting/rest/services/Hosted/PublicWebsiteData_PublicView/FeatureServer`. The discovery batch saved that layer on 2026-12-18 in its `source_geometry/` folder. A fresh download on 2026-12-19 returned the same file, byte for byte, so the saved lines are the full detail the service gives.

No point was typed, moved or added. `build_routes.py` only chooses which of the map's lines go to which row, then joins connected parts and rounds to six decimals.

## Accuracy

Suggested accuracy is `medium` for all eight. The lines come from the operator, but Buckeye draws them with few points. Portland to Bangor is 16 points over about 120 miles. The lines show the corridor, not the exact pipe position.

## The rows have no ProjectID yet

The eight rows are not on the sheet, so each candidate is keyed to its new-row card (`project_id` is `new:<slug>`) and its file is `candidate_routes/new-<slug>.geojson`. When a row is appended, rename its file to `<ProjectID>.geojson` and set the record's `project_id` before any routes-repo step. The routes-repo format check refuses the current file names for that reason only. `build_routes.py` records that as a warning, not a failure.

## How the northeast network was split

Buckeye's map draws two companies' systems in Pennsylvania, New Jersey and New York as one network and does not say which line belongs to which. The two rows are:

- `northeast-a`, Linden-New York-Pittsburgh, Buckeye Pipe Line Company. Its tariff index lists Linden to Macungie, Utica, Rochester, Buffalo and the three New York airports.
- `northeast-b`, Paulsboro-Malvern-New York, Buckeye Pipe Line Transportation. Its tariff index lists Paulsboro and Malvern to Allentown, Binghamton and Vestal, Syracuse and Van Buren, Rochester and Buffalo.

The split follows those tariffs:

- Only row a: the New Jersey and New York City lines, the two lines from Linden to Macungie, the Fullerton branch, Macungie to Sinking Spring, Syracuse to Utica, and the short Pittsburgh lines.
- Only row b: the Paulsboro lines, Paulsboro to Malvern, and Malvern to Macungie.
- Between Macungie and Buffalo both companies run. Where the map draws two lines, each row takes one. Where it draws one line, both rows take it. This includes the Rochester branches and the Brewerton branch, which neither tariff settles.
- North of Macungie two different lines leave for Dupont. Row a takes the one through the Fullerton junction, because the Fullerton branch is row a's. Row b takes the direct one.

Which of two side by side lines belongs to which company is not known. The choice does not change where the route runs, because the paired lines sit on top of each other at this map's detail. Kilometers by rule are in `source_geometry/northeast_split.json`.

The map does not draw row b's segment from Malvern toward Harrisburg.

## Checks

| Row | Map line | Staged length | Ratio | Check |
|---|---|---|---|---|
| New Haven-Springfield | 150 km | 110 mi (177 km) | 0.85 | passed |
| Iowa and Missouri | 932 km | 650 mi (1,046 km) | 0.89 | passed |
| Portland-Bangor | 196 km | 125 mi (201 km) | 0.97 | passed |
| Illinois-Indiana-Michigan-Ohio | 2,323 km | 1,800 mi (2,897 km) | 0.80 | passed |
| Linden-New York-Pittsburgh | 1,189 km | 825 mi (1,328 km) | 0.90 | passed |
| Paulsboro-Malvern-New York | 693 km | 420 mi (676 km) | 1.03 | passed |
| West Shore | 638 km | 500 mi (805 km) | 0.79 | passed |
| Wood River | 1,197 km | 1,000 mi (1,609 km) | 0.74 | did not pass |

Wood River's map line measures about 744 miles against the staged 1,000 miles, just under the allowed range of 0.75 to 1.33. Either the map leaves out part of the system or the 1,000 mile figure counts more than the map draws. The candidate is staged with the failed check shown, for a person to judge.

All eight lines stay inside the United States.

## Not looked at

Buckeye's map also has Laurel Pipe Line (already in GEM as P2739 and P3825), Buckeye Texas Partners, and the Buckeye Development & Logistics lines that Buckeye only operates. None of those are in this batch.
