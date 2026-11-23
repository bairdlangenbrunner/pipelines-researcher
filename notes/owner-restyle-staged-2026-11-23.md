# Owner and operator spellings in pending staged work, restyled 2026-11-23

Mode: APPLIED. Sheet snapshot: `GEM_operators_owners_snapshot_20261123.csv`.

Every pending staging dir was read. A proposed Owner or Operator value that differs from the sheet's current cell was run through the styler; the ones the policy allows (an exact gazetteer hit, a confirmed alias, a ruling, or a rules result with only mechanical flags) were rewritten, with the source's spelling kept in the researcher notes. The rest were left as they were and are listed below for a person.

- cells rewritten: 103 (63 in staged_resolutions.json files, the rest in shard rows)
- distinct re-spellings: 27
- cells left as they were (a judgment, not a spelling): 6 — multi_owner 6
- proposed values equal to the sheet (carried, not touched): 4518

## Rewritten, by staging dir

- `batches/india-gas/staging/qc`: 10
- `batches/russia-gas/staging/deepsweep-wiki-recovery-20261017`: 10
- `batches/united-states-gas/staging/deepsweep-remainder`: 10
- `batches/united-states-gas/staging/deepsweep-west-operating`: 9
- `batches/kazakhstan-gas/staging/ref-sweep-operating`: 7
- `batches/united-states-gas/staging/deepsweep-s2-tx-indev`: 7
- `batches/united-states-gas/staging/deepsweep-appalachian-operating`: 6
- `batches/united-states-gas/staging/deepsweep-s2-tx-midcon-operating`: 5
- `batches/egypt-oil/staging/ref-sweep-all`: 4
- `batches/iran-gas/staging/ref-sweep-operating`: 4
- `batches/united-states-gas/staging/deepsweep-s2-appalachian-indev`: 4
- `batches/united-states-gas/staging/deepsweep-s2-gulf-indev`: 4
- `batches/united-states-gas/staging/deepsweep-s2-west`: 4
- `batches/uzbekistan-gas/staging/ref-sweep-operating`: 4
- `batches/india-gas/staging/annual`: 3
- `batches/china-jiangxi-gas/staging/deepsweep-20260903`: 2
- `batches/india-gas/staging/ref-sweep-operating`: 2
- `batches/kazakhstan-gas/staging/cancelled-review`: 2
- `batches/iran-gas/staging/annual`: 1
- `batches/pakistan-gas/staging/annual`: 1
- `batches/saudi-arabia-gas/staging/ref-sweep`: 1
- `batches/saudi-arabia-gas/staging/ref-sweep-critical`: 1
- `batches/united-states-gas/staging/deepsweep-s2-gulf-se-operating`: 1
- `batches/united-states-gas/staging/qc`: 1

## Re-spellings (cells)

- 'Turkmengaz' -> 'Turkmengas State Concern' (29)
- 'Gujarat State Petronet' -> 'Gujarat State Petronet Ltd' (10)
- 'Sempra Energy' -> 'Sempra' (8)
- 'Traverse' -> 'Traverse Midstream Partners LLC' (6)
- 'PIMCO' -> 'Pacific Investment Management Co LLC' (5)
- 'TC PipeLines LP' -> 'TC Pipelines LP' (4)
- 'Tennessee Gas Pipeline Co LLC' -> 'Tennessee Gas Pipeline Company LLC' (3)
- 'Producers Midstream' -> 'Producers Midstream II LLC' (3)
- 'Alliance USA' -> 'Alliance Pipeline LP' (3)
- 'Alliance Canada' -> 'Alliance Pipeline Limited Partnership' (3)
- 'West to East Gas Transmission Branch of National Petroleum Pipeline Network Group Co Ltd' -> 'National Oil and Gas Pipeline Network Group Co Ltd West-East Gas Transmission Branch' (2)
- 'ENAP Sipetrol' -> 'Enap Sipetrol SA' (2)
- 'Kuwait Energy' -> 'Kuwait Energy PLC' (2)
- 'India Infrastructure Trust' -> 'Energy Infrastructure Trust' (2)
- 'Gazprom Transgaz Nizhny Novgorod' -> 'Gazprom Transgaz Nizhny Novgorod LLC' (2)
- 'Saudi Aramco' -> 'Saudi Arabian Oil Co' (2)
- 'Global Infrastructure Partners' -> 'Global Infrastructure Partners LP' (2)
- 'Nicor-Horizon Inc' -> 'Nicor Horizon Inc' (2)
- 'Spectra Energy Corp' -> 'Spectra Energy LLC' (2)
- 'Vermont Gas Systems' -> 'Vermont Gas Systems Inc' (2)
- 'NYSEG' -> 'New York State Electric and Gas Corp' (2)
- 'NextEra Energy Resources LLC' -> 'Nextera Energy Resources LLC' (2)
- 'Torrent Energy' -> 'Torrent Energy Ltd' (1)
- 'Nicor Gas' -> 'Nicor Gas Co' (1)
- 'Midship Pipeline Co LLC' -> 'Midship Pipeline Company LLC' (1)
- 'Southern Trails Pipeline Co' -> 'MountainWest Southern Trails Pipeline Co' (1)
- 'Rio Bravo Pipeline Co LLC' -> 'Rio Bravo Pipeline Company LLC' (1)

## Left as they were (a person decides)

- 'Gazprom (Russia); QazaqGaz (Kazakhstan)' -> 'Gazprom (Russia); QazaqGaz (Kazakhstan)'? multi_owner (2)
- 'Tarbagatay Munay LLP (Kazakhstan); Xinjiang Guanhei Zimunai LNG Development LLC (China)' -> 'Tarbagatay Munay LLP (Kazakhstan); Xinjiang Guanhei Zimunai LNG Development LLC (China)'? multi_owner (2)
- 'Alliance Pipeline Limited Partnership (Canadian segment); Alliance Pipeline L.P. (U.S. segment)' -> 'Alliance Pipeline Limited Partnership (Canadian segment); Alliance Pipeline L.P. (U.S. segment)'? multi_owner (2)

Next: the review app and the workbooks read these files on their next build; a decided line keeps its decision (the spelling moved, the entity did not).
