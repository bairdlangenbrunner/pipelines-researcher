"""Build the US petrochemical pipeline discovery run (repo root): seeds JSON, args.json and a runnable workflow script with the args baked in.

Seed names and mileages are leads from the Texas Railroad Commission public liquids layer (read 2026-12-24) and general knowledge. None is a finding.
"""
import json, os, subprocess, sys
D = 'batches/united-states-oil/staging/discovery-seeds-petrochemicals-20261224'
STG = 'batches/united-states-oil/staging/discovery-petrochemicals-20261224'
S = [
 # Long Texas ethylene and propylene lines
 ('tx01', 'Westlake Mont Belvieu to Longview Ethylene Pipeline', 'RRC: 194 mi 10 in', 'Buckeye Development & Logistics (operator); Westlake', 'Chambers to Gregg County'),
 ('tx02', 'Ingleside to Markham Ethylene Pipeline', 'RRC: 115 mi 8 in', 'Buckeye Development & Logistics', 'San Patricio to Matagorda County; owner may be Occidental or the Ingleside cracker joint venture. Baymark (P3831, Markham to Harris County, 12 in) is a different line'),
 ('tx03', 'Equistar cross-country ethylene line, Corpus Christi to La Porte', 'RRC: about 230 mi 8 in in segments: Corpus to Woodsboro, Tivoli, Placido, Markham, Ramsey, La Porte', 'Equistar Chemicals (LyondellBasell)', 'line 31; one row for the through line'),
 ('tx04', 'Equistar cross-country propylene line, Corpus Christi to Deer Park', 'RRC: about 220 mi 6 in in segments: Corpus to Vidauri, Garcitas, Markham, Ramsey, Deer Park', 'Equistar Chemicals (LyondellBasell)', 'line 32; separate row from ethylene'),
 ('tx05', 'Equistar Chocolate Bayou, Bay City and Ingleside ethylene and propylene lines', 'RRC: 43 to 49 mi each', 'Equistar Chemicals (LyondellBasell)', 'lines 50 (10 in, Stratton Ridge to Highway 60), 51 (4 in, Bay City, idle), 70 (6 in propylene), 71 (8 in ethylene, Chocolate Bayou to La Porte), 30 (Ingleside 29 mi)'),
 ('tx06', 'Equistar Mont Belvieu to Bayport propylene and other Houston Ship Channel lines', 'RRC: 25 to 28 mi each', 'Equistar Chemicals (LyondellBasell)', 'lines 65 and 170B; keep only named lines of 25 km or more'),
 ('tx07', 'ExxonMobil Mont Belvieu to Victoria and Green Lake chemical grade propylene line', 'RRC: 167 mi 8 in', 'ExxonMobil Pipeline', 'Harris, Galveston, Bay City, Victoria'),
 ('tx08', 'ExxonMobil Baytown butadiene, propylene, butylene and ethylene lines', 'RRC: butadiene 119 mi (Baytown to Cheek and Beaumont), butylene 42 mi, ethylene 38 mi, propylene 119 mi', 'ExxonMobil Pipeline; ExxonMobil Oil', 'each named line separately; Daisetta to Beaumont refinery grade propylene 27 mi too'),
 ('tx09', 'Flint Hills Crockett propylene line, Port Arthur area to Longview', 'RRC: 200 mi 4 to 5 in', 'Flint Hills Resources', 'Jefferson to Gregg County; formerly Huntsman'),
 ('tx10', 'Flint Hills Houston to Port Arthur propylene line (HCP)', 'RRC: 78 mi 6 in plus 30 mi 10 in', 'Flint Hills Resources', 'formerly Huntsman'),
 ('tx11', 'Chevron Phillips ethylene lines', 'RRC: 114 mi (permit 00188), 48 mi 12 to 18 in (01032), 26 mi', 'Chevron Pipe Line; Chevron Phillips Chemical', 'Port Arthur, Cedar Bayou, Pasadena, Sweeny, Orange; each named line separately'),
 ('tx12', 'Chevron Phillips Port Arthur to Mont Belvieu propylene and Texas City to Freeport propylene', 'RRC: 60 mi 10 in, 40 mi 6 in, 57 mi 8 in refinery grade', 'Chevron Pipe Line', ''),
 ('tx13', 'Phillips 66 and Chevron Phillips crude butadiene line, Sweeny to Houston', 'RRC: 51 mi 6 and 4 in', 'Phillips 66 Pipeline', ''),
 ('tx14', 'Dow and Seadrift US Gulf Coast ethylene system', 'RRC: Seadrift 231 mi (Lavaca 2000 14 in 93 mi, E-3 West 12 in 55 mi, MPC 8 in 37 mi), Dow 102 mi (MB-8 59 mi), UCAR 98 mi (Texas City or Mont Belvieu to Groves 75 mi)', 'Gulf Coast Pipeline companies of Dow: Dow Pipeline, Seadrift Pipeline, UCAR Pipeline', 'each main line separately'),
 ('tx15', 'Dow Mont Belvieu propylene lines', 'RRC: 58 mi 6 in', 'Dow Pipeline', 'Brazoria and Galveston'),
 ('tx16', 'INEOS ethylene and propylene lines', 'RRC: ethylene 115 mi 8 to 12 in, chemical grade propylene 65 mi, mixed propylene 41 mi, butenes 37 mi, polymer grade 21 mi', 'INEOS USA', 'Chocolate Bayou, Texas City, Mont Belvieu, Battleground'),
 ('tx17', 'Shell Texas ethylene and propylene lines', 'RRC: propylene 80 mi, ethylene 38 mi', 'Shell Pipeline', 'the Texas to Louisiana ethylene line is seed la01'),
 ('tx18', 'Eastman Longview pipelines', 'RRC: Gulf Coast Pipeline 150 mi 12 in and 150 mi 6 in, Montgomery to Smith County; Tyler to Longview ethylene and propylene 34 mi', 'Texas Eastman (Eastman Chemical)', 'find which product each line carries; the NGL run staged a Mont Belvieu to Tyler propane line, and Mustang GulfLink (44 mi, two lines) feeds the same corridor'),
 ('tx19', 'Celanese and OQ (Oxea) propylene line to Bay City', 'RRC: 52 mi 6 in', 'Oxea Corporation', 'Brazoria to Matagorda'),
 ('tx20', 'Enterprise propylene lines in Texas', 'RRC: South Texas refinery grade system 392 mi 6 to 10 in, polymer grade distribution 45 mi, Lake Charles and Bayport 45 mi 4 in', 'Enterprise Products', 'the 10-K property table lists propylene pipelines by name with miles'),
 ('tx21', 'Enterprise ethylene lines', 'not mapped by name', 'Enterprise Products', 'Mont Belvieu to Bayport and Morgan\'s Point, Markham and Matagorda extension; Baymark is P3831. Also any ethylene expansion announced since 2020'),
 ('tx22', 'BASF and TPC lines, Port Arthur and Houston', 'RRC: BASF-8 55 mi 8 in, TPC 4-2 21 mi', 'Buckeye Development & Logistics; TPC Group', 'products unknown'),
 ('tx23', 'Boardwalk Gulf Coast petrochemical and feedstock system, Texas', 'RRC: 88 mi', 'Boardwalk Louisiana Midstream; Boardwalk Ethane Pipeline', 'keep only ethylene or propylene lines; ethane belongs to the NGL run'),
 # Louisiana and across the border
 ('la01', 'Shell Texas-Louisiana ethylene pipeline, Mont Belvieu to Napoleonville', 'RRC: 77 mi 12 in inside Texas', 'Shell Pipeline', 'line 811; full length in Louisiana unknown'),
 ('la02', 'Lou-Tex Propylene Pipeline', 'RRC: 76 mi 10 in inside Texas; about 260 mi in all from memory', 'Enterprise Products', 'Sorrento to Mont Belvieu. A Lou-Tex NGL line is staged separately; check later conversion of this line to another product'),
 ('la03', 'Evangeline Ethylene Pipeline', 'about 176 mi from memory', 'Boardwalk Louisiana Midstream', 'Port Neches TX to Baton Rouge LA'),
 ('la04', 'Boardwalk Louisiana ethylene lines and storage links', 'unknown', 'Boardwalk Louisiana Midstream', 'Choctaw, Napoleonville and Sulphur hubs, Lake Charles ethylene lines'),
 ('la05', 'Enterprise Louisiana propylene lines', 'unknown', 'Enterprise Products', 'Lake Charles, Sabine Pass, Breaux Bridge and Baton Rouge propylene lines in the 10-K'),
 ('la06', 'Sasol North America line, Lake Charles to Mont Belvieu', 'RRC: 78 mi 6 in inside Texas', 'Enterprise Products (operator); Sasol', 'product unknown'),
 ('la07', 'ExxonMobil and Dow Louisiana ethylene and propylene lines', 'unknown', 'ExxonMobil Pipeline; Dow; Shell', 'Baton Rouge, Plaquemine, Geismar, Norco and Sorrento'),
 ('la08', 'CITGO, Westlake and Lake Charles ethylene lines', 'unknown', 'Westlake; Lotte; CITGO', 'Lake Charles Westlake LACC ethane and ethylene lines'),
 # Elsewhere
 ('ot01', 'Shell Polymers Monaca and Appalachian ethylene line proposals', 'unknown', 'Shell; others', 'the Falcon line carries ethane and is out of scope'),
 ('ot02', 'Midwest ethylene and propylene lines', 'unknown', 'Equistar; Flint Hills; Williams; Enterprise', 'Morris, Joliet, Channahon, Clinton IA, Tuscola, Calvert City; Illini II (P6508) once carried ethylene'),
 ('ot03', 'Canada to United States ethylene lines', 'unknown', 'NOVA Chemicals; Dow', 'Sarnia to Michigan (Marysville, Midland), Cochin once carried ethylene'),
 ('ot04', 'Alabama, Mississippi and Kentucky petrochemical lines', 'unknown', '', 'Mobile, Calvert City'),
]
SCOPE = ('PETROCHEMICAL trunk lines of 25 km (15.5 mi) or more that carry ethylene, propylene (polymer, chemical or refinery grade), butadiene, butylenes, benzene, styrene, xylene or similar chemical-industry liquids and gases. OUT OF SCOPE, drop them: '
         'hydrogen, carbon monoxide, syngas, oxygen, nitrogen, anhydrous ammonia, carbon dioxide, chlorine and brine, natural gas, crude, refined products, and natural gas liquids lines (ethane, propane, normal butane, isobutane, Y-grade), which had their own run. '
         'One row per through line between two named places: join mapped segments of the same line, and keep parallel lines that carry different products as separate rows. Drop plant and storage yard piping and lines under 25 km. If you cannot establish a length, still emit it and say "length unknown".')
VET = ('(d) New rows need a SOURCED length of 25 km (15.5 mi) or more. Names end in the product plus Pipeline, such as "Ethylene Pipeline" or "Propylene Pipeline". Fuel is exactly `petrochemicals` for every row, which is a value on the live sheet; the addendum\'s advice to copy a roster Fuel does not apply. State the actual product in the notes. '
       'Research every column of the row that is not a formula, not only the priority ones; routes are handled later.')
INTRO = ('Each seed below is an operator, system or line name with no clear matching name in GEM\'s oil and NGL tab. "RRC" mileages come from the Texas Railroad Commission public layer: they add up mapped segments inside Texas, so they size a line but are not a [ref]. Names and hints are unverified leads, some from memory: a seed can be wrong, renamed, sold, idle, '
         'or an existing row under another name. A seed can hold SEVERAL separate pipelines: write one candidate per named pipeline, all carrying the seed_id. Match to existing first, including the rows staged by the earlier runs.')
SEARCH = ('operator pages and maps, 10-K property tables (Enterprise, Boardwalk, LyondellBasell, Westlake, Shell Midstream, Buckeye), FERC and Texas Railroad Commission tariffs and T-4 permits, Louisiana agency and Coastal Use permits, PHMSA enforcement and incident documents that name the line, US Chemical Safety Board reports, trade press (ICIS, Oil & Gas Journal, Hydrocarbon Processing, Chemical Week)')
STRAT = [
 {'key': 'projects', 'brief': 'US petrochemical pipeline PROJECTS, all regions: proposed, under construction, shelved and cancelled ethylene, propylene and butadiene pipelines, new-pipe expansions and conversions, about 2005 to today. Cover the last 5 years closely, including 2026 announcements, then older ones that never went ahead.'},
 {'key': 'systems', 'brief': 'The MISSING-system stance, all US regions: OPERATING, idle or retired ethylene, propylene, butadiene and other petrochemical trunk lines absent from the roster and NOT already in the seed list (' + D + '/seeds.json). Give Louisiana, the Midwest and the Great Lakes most of the effort, because the Texas layer already covers Texas.'},
]
EXTRA = '\n'.join([
 '## This run: United States petrochemical pipeline discovery, all regions',
 'Window: all history. Operating, idle and retired lines GEM never captured, plus proposed, under-construction, shelved and cancelled projects.',
 'This is the OIL tab. Where this brief says a line that is "not a gas pipeline" is dropped, read "not a petrochemical pipeline". Ethylene often moves as a dense gas, and it still counts.',
 'This stage only finds, sources and matches lines. Give each candidate its two end points with states, length, diameter, capacity and status when a page you already have open states them, and put them in the evidence note.',
 'Do not open gem.wiki at this stage. For what GEM already has, use the roster in this brief and the tracker snapshot.',
 'Read scripts/fetch.py output in full, not only its head, when a page is long. Never set LNGCT_NO_BROWSER. If web search returns a limit error, stop searching, finish from fetches and say so in the ledger reason ("search limit reached").',
 'End your summary with "Searches run: <n>".'])
def main():
    seeds = [dict(seed_id=a, name=b, length=c, operator=o, name_hint=h) for a, b, c, o, h in S]
    assert len({s['seed_id'] for s in seeds}) == len(seeds)
    json.dump(seeds, open(f'{D}/seeds.json', 'w'), indent=1, ensure_ascii=False)
    os.makedirs(f'{STG}/discovery/vetted', exist_ok=True); os.makedirs(f'{STG}/work', exist_ok=True)
    subprocess.run([sys.executable, 'scripts/build_discovery_context.py', '--tracker', 'oil', '--country', 'United States', '--staging', STG, '--out', f'{STG}/args.json'], check=True)
    a = json.load(open(f'{STG}/args.json'))
    B = 'batches/united-states-oil/staging/discovery-'
    a.update(staging=STG, scopeRule=SCOPE, vetRule=VET, strategies=STRAT, seeds=seeds, seedIntro=INTRO, seedSearch=SEARCH, extra=EXTRA, seedChunk=9, minKm=25, model='sonnet', stopBeforeVet=True,
             seedBudget='Budget: about 3 web searches per seed; use fetch.py on known operator pages before searching. Every web search in this run draws on one shared cap of about 600.',
             priorStaging=[B + x for x in ('buckeye-20261218', 'crude-20261222', 'products-20261223', 'ngl-20261224')])
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    open(f'{STG}/work/run_discovery.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
    a['repo'] = '<repo>'  # the committed copy carries no local path
    json.dump(a, open(f'{STG}/args.json', 'w'), ensure_ascii=False)
    print(len(seeds), 'seeds', len(a['roster']), 'roster rows', 'addendum' in a)
main()
