# US crude routes from Sunoco's map files, 2026-12-24

Two crude rows that had no route: P8463 (Ringgold to Wasson) and P8493 (Wasson to Ardmore). Both are rated low. Baird approved them on 2026-12-24. They were merged into the routes repository (commit `19e03a1c`) and written to the sheet the same day.

## Sources

- Sunoco LP pipeline page map files, saved 2026-12-24: https://www.sunocolp.com/js/kml/ringgold-wasson-crude-pipeline.kml and https://www.sunocolp.com/js/kml/wasson-ardmore-crude-pipeline.kml
- Texas Railroad Commission public map, for the first 2 miles of P8463 at Ringgold: https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13

## Fit

- P8463 measures 43.3 miles against 44.2 on the row. Past the Texas part the file has few points, so the line can be off by several miles.
- P8493 measures 24.8 miles against 38.5 on the row, so the automatic length check did not pass. The row counts two pipes that run side by side for part of the way.

`python build_routes.py` rebuilds both from `source_geometry/`. A rebuild drops the applied markers in the staged files.
