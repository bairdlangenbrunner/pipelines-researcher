# Draft: Data dictionary - Oil/NGL pipelines, pressure rows (not written to the sheet)

Copied from the Gas dictionary rows 53 to 55, with the same wording. Columns are OilOrderInSheet, VariableName, ShapefileFieldName, Definition, IncludeWithDataRelease, DataReleaseColumnOrder.

| OilOrderInSheet | VariableName | ShapefileFieldName | Definition | IncludeWithDataRelease | DataReleaseColumnOrder |
| --- | --- | --- | --- | --- | --- |
| 57 | Pressure | | Pressure the pipeline operates at, reported in the units given in "PressureUnits" | | |
| 58 | PressureUnits | | Units that "Pressure" is reported in (MPa, bar, kgf/cm², psig, etc.) | | |
| 59 | Pressure [ref] | | Separate multiple URLs by a comma and a space ("URL1, URL2, URL3, ..."). If it's a government report or other document that you've downloaded as a PDF, please upload it into the Web Archive and copy/paste its uploaded URL here. | | |

Also needed: every existing OilOrderInSheet value of 57 or higher goes up by 3 (CapacityBOEd 57 to 60, and so on), since the tab's columns moved three places. Place the three new rows beside the Capacity rows or with the other `[ref]` rows near row 84, whichever the dictionary's order follows.

The Gas rows leave the release columns blank for pressure. Whether Oil pressure goes into the data release is a data team call.
