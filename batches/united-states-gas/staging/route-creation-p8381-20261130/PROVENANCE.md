# Route genealogy — P8381 Silver Spur Project

The candidate route `candidate_routes/P8381.geojson` traces back to one source: Figure 1-1, the Project Overview Map that Northwest Pipeline LLC filed with the Federal Energy Regulatory Commission in the Silver Spur pre-filing (docket PF26-15-000), as reproduced in an Oil and Gas Watch article from October 8, 2026 at https://news.oilandgaswatch.org/post/in-idaho-company-makes-first-move-in-massive-pacific-northwest-gas-pipeline-expansion (image fetched 2026-11-30). The same lineage is in `candidates.json`.

| Step | File | What it is |
|---|---|---|
| Source map | `maps/silver_spur_ferc_map_ogw.png` | the map at 634 by 807 pixels, about 0.27 km per pixel; the red Silver Spur centerline over Esri imagery, with the Northwest Pipeline in orange and the Ruby Pipeline in purple |
| Trace | `traces/trace.json`, `traces/trace_red.py` | the center of the red line in each map row, one point every 4 rows, 118 points in pixels only, from the Delivery Regulator Station on the Northwest Pipeline to the Receipt Meter Station on the Ruby Pipeline |
| Control points | `traces/gcps.json` | 5 points: the Buhl and Mountain Home compressor stations (HIFLD compressor station layer), Twin Falls city (Census TIGERweb internal point), the Idaho-Nevada-Utah corner (Natural Earth 10m states), and the Ruby Pipeline crossing of the Nevada-Utah line (routes repo P0248, very high accuracy, against Natural Earth); none read off the map as coordinates |
| Georeference | `traces/georef_report.json`, `traces/P8381_georef_out.geojson` | `scripts/georef.py`, first-order fit, RMSE 0.2 km, leave-one-out 0.8 km, worst point 0.3 km |
| Check | `overlays/traced_route_check.png` | the georeferenced line beside the Northwest Pipeline (P0230) and Ruby Pipeline (P0248) routes and the state lines |
| Candidate | `candidate_routes/P8381.geojson` | 139.5 km against 88 miles (about 141.6 km) stated; RouteAccuracy medium. Both ends snapped to the nearest point on the P0230 and P0248 routes, a move of about 0.75 km each |
