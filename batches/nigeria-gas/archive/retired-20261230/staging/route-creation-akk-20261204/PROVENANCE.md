# P1313 and P4185 routes, 2026-12-04

## P1313, AKK (Ajaokuta to Kaduna to Kano)

Source: the environmental impact assessment report for the Ajaokuta-Abuja-Kaduna-Kano Gas Pipeline (Phase I), September 2014, posted by Nigeria's Federal Ministry of Environment: https://ead.gov.ng/wp-content/uploads/2025/03/AKK-EIA-Report.pdf

Table 3.3 (pages 52 to 54) lists the line's major crossings (roads, railways, the existing products and crude oil pipeline, rivers, power lines) with GPS readings in UTM zone 32 north. The text is in `sources/eia_table_3_3_crossings.txt` and the converted points in `sources/eia_points.json` (`sources/pts.py`, EPSG:32632 to EPSG:4326).

- Three typos in the table were read as: `N112845` as N1128450 (it sits between N1107326 and N1130000), `E4371151N1295973` as E437115 N1295973, and `E3628041233346` as E362804 N1233346.
- One reading was left out: power line crossing E320460 N1108803 falls 20 km east of the readings on either side of it and is probably a typo.
- One duplicate was left out: the railway reading E362838 N1233343 is the same spot as road reading E362804 N1233346.
- The points are joined in order of northing. The route text (section 3.1) agrees: north-northwest from Ajaokuta, along the existing pipeline corridor between the Agbaja Plateau and the Niger, west of Abuja, west of Kaduna across the Kaduna River, through Zaria, then northeast toward Kano past the Tiga River.
- 46 points, 555 km against 614 km recorded. The spur lines to the Abuja and Kaduna terminal gas stations are not drawn (no coordinates given).
- OpenStreetMap was checked first. The only gas-tagged line in the corridor (way 38916673, mapped from 2009) runs Kaduna to Abuja and predates the AKK, so it was not used.

RouteAccuracy medium, the highest allowed for a line under construction.

## P4185, Phase 2 and Phase 3

The old route ran from the Qua Iboe terminal to Oyigbo, through Umuahia and Enugu to Ajaokuta, and on to Abuja. The Ajaokuta to Abuja leg is the AKK line and now sits on P1313, so the route was trimmed at Ajaokuta. No other vertex was moved. No map of these sections was found, so RouteAccuracy is very low (straight line/schematic).

Sources for the corridor: Offshore Technology's AKK project page (third section from the Obigo gas compressor station to the Ajaokuta node; second section from the Qua Iboe terminal to Cawthorne Channel), and a 2025 archive copy of the Infrastructure Concession Regulatory Commission project page (the Obigbo to Umuahia to Ajaokuta pipeline).

The routes repo gate warns on length (445 km against 686 km recorded) and this repo's gate fails on it. That is expected for a schematic straight-line route, and the 686 km has no source. The sheet's start and end were also corrected the same day, from Cawthorne Channel and Oyigbo to the Qua Iboe terminal and Ajaokuta.
