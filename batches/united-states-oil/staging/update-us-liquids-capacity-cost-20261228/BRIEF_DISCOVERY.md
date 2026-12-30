# Brief: find US liquids pipelines the tracker does not have

First read batches/united-states-oil/staging/update-us-liquids-capacity-cost-20261228/BRIEF.md. Its tools, rules, source ideas and note style all apply. This page adds what is special to finding new pipelines.

## Goal
Federal pipeline safety mileage (PHMSA 2024) shows some operators with far more pipe than the tracker. For each operator in your task, find the named transmission or trunk lines that are missing, and research each one well enough to add.

## Steps
1. Run `python3 -I /private/tmp/claude-501/s/772682523506/scratchpad/roster.py 'operator|former operator|system name'` and read what is already there. Compare end points and sizes, not only names. Lines often sit under a former owner's name.
2. Find the operator's system descriptions and maps: annual reports, tariff lists (origins and destinations show the lines), operator system pages, state maps, county emergency plans, accident reports, spill response plans.
3. The mileage gap may be only naming, gathering, idle pipe, or a different fuel. If so, say it in `explained` and stop. An explained gap is a good result. Do not pad the list.
4. A line qualifies when it is at least about 10 miles long, has two named end points, and has at least one source that names it or its route and operator. Skip field gathering, plant and dock lines, and anything carrying natural gas, carbon dioxide or ammonia. Do not split a system into pieces by state. One row per real line.
5. Before adding, look it up again by each end point and by each alias. If it probably is an existing row, use class `matched_existing` with that ProjectID and the alternate name.

## Output
JSON object to the path in your task: {"candidates":[...],"explained":[{"operator":"","note":"","sources":[]}]}
Each candidate:
{"slug":"","class":"new_row|matched_existing|monitor","name":"","matched_project_id":"","values":{...},"refs":{"Status [ref]":["url"],...},"evidence":[{"url":"","column":"Capacity","quote":"","where":""}],"tier":"high|medium|low","researcher_notes":"","leads":""}
`values` keys, research every one, leave out what no source states: PipelineName, OtherEnglishNames, Status (operating, construction, proposed, mothballed, idle, retired, shelved, cancelled), Fuel (oil | oil products (only) | NGL | NGL, oil products | LPG), PipelineType (transmission or gathering), CountriesOrAreas ("United States"), StartLocation, StartState/Province, StartCountryOrArea, EndLocation, EndState/Province, EndCountryOrArea, Capacity, CapacityUnits, Pressure, PressureUnits, LengthKnown, LengthKnownUnits (as the source states, usually mi), Diameter, DiameterUnits, FuelSource, Owner, Operator, ProposalYear, ProposalMonth, ConstructionYear, ConstructionMonth, StartYear1, StartMonth1, FIDStatus, FIDYear, Cost, CostUnits, RouteType, RouteAccuracy.
- `refs` keys: Status, Fuel, PipelineType, Capacity, Pressure, Length, Diameter, FuelSource, StartLocation, EndLocation, Proposal, Construction, Start, FID, Cost, Owner, Operator, each followed by " [ref]". Every value except the country and route columns needs its URL.
- Status is required with a source. If no source settles it, use class `monitor` and say what is unclear.
- Months are numbers 1 to 12. Owner is the company that directly holds the line, never its parent, written like `Sunoco Pipeline LP [100.00%]`; no trailing commas or periods in "LLC" or "LP".
- RouteType is `Not mapped (but could be — route or endpoints are known)` and RouteAccuracy is `no route`. Do not draw routes.
- PipelineName is short: end points or the known name, plus Oil Pipeline, Products Pipeline or NGL Pipeline.
- `researcher_notes`: a first sentence saying what the line is and where it runs, then short sections with lines beginning "- ", each source with its full URL.
Final message: eight lines at most. New rows, matches, and explained gaps by operator.
