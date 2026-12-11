# Liquids (oil and NGL) research guide

Gas rules and sources in the rest of this repo do not carry over to crude, NGL and refined-products pipelines. Read this alongside the SOPs for any GOIT batch. Source entries below are leads until the US liquids pilot confirms each one loads, names pipelines and states values; then they move to `docs/reference/source_roster.md`.

## Why the US oil and NGL update exists (2026-12-11)

A meeting with an energy-systems modeling group (open-source model, in the family of the power-sector REEDS model) asked for capacitated state-to-state pipeline values for crude and refined liquids. That sets the priorities: capacity, start and end states, diameter, pressure, status of in-development lines and capacity expansions, then routes. Barge and rail routes and refinery capacity are outside the tracker. EIA's refinery capacity tables are public.

## Terminology that differs from gas

- Capacity is quoted in bpd or Mb/d (NGL also as Y-grade or by purity product), and depends on pump stations, drag reducer, product and batch mix. Record "nameplate", "current" and "after expansion" as stated, never as one number.
- Expansions come as open seasons, reversals, conversions, pump station additions and looping. Gas says loops, uprates and compressors.
- FERC regulates oil and NGL lines through tariffs and annual Form 6 reports, not certificate dockets. Texas Railroad Commission T-4 permits and other state commissions matter.
- Pressure means maximum operating pressure. Keep the source's own units (psig, psi, MPa, bar).
- Refined products lines (gasoline, diesel, jet) are `oil products` in `Fuel`. CO2 and naphtha-only lines are out of the US update.

## Source leads to verify in the pilot

- PHMSA hazardous-liquid annual data (mileage by commodity and install decade; local operator list in `data/`)
- FERC liquids tariffs and Form 6 filings (eLibrary); public documents only
- Texas Railroad Commission pipeline layer and other state commission records
- EIA petroleum tables (refinery capacity, crude movements by pipeline)
- Oil and Gas Watch (`oilandgaswatch.org`, read through its data API)
- Operator system pages and investor decks (Plains, Enterprise, MPLX, Energy Transfer, Targa and others)
- Trade press: Oil & Gas Journal and similar, for open seasons and expansion announcements

The EIA gas pipeline projects workbook rule in `CLAUDE.md` is gas-only. Do not apply it to oil.

## Open items

- Narrow the default owed fills for oil: `build_ref_worklist.py` owes `Pressure` on every live row by default.
- Add a commodity switch to the sweep and discovery agent briefs.
- Estimated capacity from diameter, pressure and length is staged as `inferred` with the arithmetic in the notes, never as a sourced value. Awaiting Baird's call.
