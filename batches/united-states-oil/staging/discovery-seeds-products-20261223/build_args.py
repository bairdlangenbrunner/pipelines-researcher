"""Build the US refined products discovery run (repo root): seeds JSON, args.json and a runnable workflow script with the args baked in.

Seed names are leads from PHMSA 2024 Part J operator miles, the Texas Railroad Commission refined products layer (fetch_rrc.py)
and general knowledge of legacy trunk lines. None is a finding: each was checked only for a missing roster name.
"""
import json, os, subprocess, sys
D = 'batches/united-states-oil/staging/discovery-seeds-products-20261223'
STG = 'batches/united-states-oil/staging/discovery-products-20261223'
# (id, name, length label, operator, hint)
S = [
 # Southeast, East Coast
 ('se01','Colonial Pipeline','PHMSA: 5,605 mi, TX to NJ','Colonial Pipeline Company','HIGHEST PRIORITY. Houston to Greensboro to Linden NJ. Give Line 1, Line 2, Line 3, Line 4 and the named stub lines as separate candidates where a source gives each its own length, diameter and capacity; not in the tracker at all; the proposed or approved expansions too'),
 ('se02','Plantation Pipeline laterals and stub lines','PHMSA: 3,171 mi in the system','Products (SE) Pipe Line (Kinder Morgan)','P0115 is the main row; report only separately named parts'),
 ('se03','Central Florida Pipeline','PHMSA: 206 mi FL','Central Florida Pipeline (Kinder Morgan)','Tampa to Orlando, two lines'),
 ('se04','Collins Pipeline','PHMSA: 125 mi LA/MS','Collins Pipeline Company (PBF Logistics)','Chalmette/Meraux LA to Collins MS'),
 ('se05','Parkway Pipeline','length unknown','Parkway Pipeline (Kinder Morgan, Valero)','Norco LA to Collins MS'),
 ('se06','Bengal Pipeline','PHMSA: Shell 168 mi LA','Bengal Pipeline Company','Convent and Norco to Baton Rouge'),
 ('se07','Memphis and Collierville refined products and jet lines','PHMSA: 87 mi LA, 56 mi MS, 19 mi TN','Valero Partners','Meraux to Collins; Memphis airport line; check each is over 25 km'),
 ('se08','BP and TVA area product lines in Tennessee, Kentucky and Alabama','PHMSA: 129 mi TN, 97 mi KY','BP Pipelines (North America)','identify the named line'),
 ('ea01','Harbor Pipeline','PHMSA: 80 mi NJ','Harbor Pipeline Company','Woodbury to Linden NJ'),
 ('ea02','Sunoco Pipeline eastern refined products lines','PHMSA: 1,349 mi PA, 251 mi NY, 366 mi OH','Sunoco Pipeline (Energy Transfer)','Philadelphia area to Pittsburgh, Buffalo, Rochester, Syracuse, Ohio; each named line; some reused for Mariner East (NGL, out of scope)'),
 ('ea03','Allegheny Access Pipeline','length unknown','Sunoco Pipeline (Energy Transfer)','Midwest refineries to eastern Ohio and western Pennsylvania'),
 ('ea04','MIPC and Delaware City product lines','PHMSA: 51 + 23 mi','Monroe Energy (MIPC); Delaware Pipeline Company (PBF)','Trainer refinery lines'),
 ('ea05','Northville and other Long Island product lines','PHMSA: 37 mi NY','Northville Industries','Riverhead to Holtsville and Plainview'),
 ('ea06','Portland to Bangor and other New England product lines','PHMSA: operator totals only','several operators','check against the Buckeye rows P8382 to P8393 (Jet Lines and so on)'),
 # Great Lakes, Ohio Valley
 ('gl01','Wolverine Pipeline','PHMSA: 944 mi IL, IN, MI','Wolverine Pipe Line Company','Chicago area to Detroit, Grand Haven and Bay City; legs separately where sourced'),
 ('gl02','Badger Pipeline','PHMSA: about 330 mi IL/WI','Badger Pipe Line Company','Chicago area to Milwaukee, Green Bay, Madison, Rockford'),
 ('gl03','Inland Pipeline','PHMSA: 613 mi OH','Inland Corporation','Lima, Toledo to Dayton, Columbus, Akron, Cleveland'),
 ('gl04','BP (Amoco) Whiting product lines','PHMSA: 1,153 mi IL, IN, MO, MI, MN, IA','BP Pipelines (Amoco Oil)','Whiting to River Rouge; Whiting to the Twin Cities / Dubuque; Sugar Creek; each separately'),
 ('gl05','Marathon product lines in Illinois, Indiana, Ohio, Michigan and Kentucky','PHMSA: 939 IL, 751 OH, 726 IN, 164 KY, 121 MI','Marathon Pipe Line (MPLX)','Robinson, Wood River, Louisville, Lexington, Bellevue, Columbus, Champaign, Indianapolis, Muncie, Lima: each named trunk; Cornerstone and the Utica build-out too'),
 ('gl06','Centennial Pipeline','length unknown','Centennial Pipeline LLC (Marathon)','Beaumont TX to Creal Springs IL; idle since about 2011; check for a later conversion'),
 ('gl07','CountryMark products pipeline','PHMSA: 247 mi IN','CountryMark','Mount Vernon to Jolietville and Peru IN'),
 ('gl08','Ohio River and Cincinnati area product lines','PHMSA: 104 mi OH','BP Oil Pipeline Company','Dayton to Cincinnati and similar'),
 ('gl09','Flint Hills Wisconsin Pipeline','PHMSA: 363 mi WI, 127 mi MN, 217 mi IA','Flint Hills Resources','Pine Bend to Junction City, Madison and Milwaukee; also the Pine Bend to Iowa line'),
 # Plains and Midcontinent
 ('mc01','NuStar East Pipeline','PHMSA: 2,205 mi in East and North','NuStar Pipeline Operating Partnership (Sunoco LP)','Kansas to Nebraska, Iowa, the Dakotas; check P6472 North System first'),
 ('mc02','NuStar North Pipeline','PHMSA: 276 mi ND, 236 mi MN','NuStar Pipeline Operating Partnership (Sunoco LP)','Mandan ND to Minneapolis; check P6472 first'),
 ('mc03','Heartland Pipeline','PHMSA: operator totals only','Heartland Pipeline Company (Phillips 66, ONEOK)','Kansas to Des Moines and Omaha'),
 ('mc04','Phillips 66 Gold Line','PHMSA: 669 OK, 568 KS, 295 MO','Phillips 66 Pipeline','Borger to Cahokia / East St. Louis, 681 mi per company filings as I recall'),
 ('mc05','Phillips 66 ATA, Borger to Amarillo, SAAL, Skelly-Belvieu and Standish lines','RRC: Borger to Amarillo 8 and 10 in, 47 mi each','Phillips 66 Pipeline','products lines only; skip NGL'),
 ('mc06','Cherokee products lines and Ponca City products lines','PHMSA: operator totals only','Phillips 66 Pipeline','Ponca City to Oklahoma City, Wichita, Mount Vernon MO'),
 ('mc07','Borger to Denver products line','RRC: 80 mi 8 in inside TX','Phillips 66 Pipeline','also called Powder River or Borger Denver; some of these carry NGL'),
 ('mc08','McKee refinery products lines','RRC: 5 lines; PHMSA 542 NM, 273 CO','NuStar Logistics (Sunoco LP)','McKee to Colorado Springs, Denver, El Paso, Southlake, Amarillo, Albuquerque, Abernathy: each separately'),
 ('mc09','ONEOK (Magellan) named legs','PHMSA: 9,723 mi','Magellan Pipeline Company (ONEOK)','P7367 is one 9,800 mi network row; list named legs with their own length and capacity such as Little Rock, Orion, Galena Park to Dallas, and expansions such as Texas and Greater Denver'),
 ('mc10','Sinclair Carrollton lines','PHMSA: 206 mi MO','Sinclair Transportation (HF Sinclair)','Olathe to Carrollton and Carrollton to Montrose IA, per the HF Sinclair 10-K'),
 ('mc11','Delek Arkansas products line and Enterprise Arkansas products lines','PHMSA: 170 + 38 mi AR','Delek Logistics; Enterprise','El Dorado to Little Rock and Memphis'),
 # Rockies
 ('rk01','Cenex Pipeline','PHMSA: 803 mi MT/ND','Cenex Pipeline (CHS)','Laurel MT to Glendive, Minot and Fargo'),
 ('rk02','Yellowstone Pipeline','PHMSA: P66 578 mi MT','Yellowstone Pipe Line Company','Billings MT to Spokane and Moses Lake WA'),
 ('rk03','Pioneer Pipeline','length unknown','Phillips 66; HF Sinclair','Sinclair WY to Salt Lake City'),
 ('rk04','Medicine Bow Pipeline and Sinclair Wyoming to Denver line','PHMSA: 233 mi WY, 125 mi CO','Sinclair Transportation (HF Sinclair)','Sinclair WY to Denver'),
 ('rk05','Northwest Products System (Salt Lake City to Spokane)','PHMSA: 554 ID, 250 OR, 230 UT, 177 WA','Marathon Pipe Line (MPLX, formerly Tesoro/Chevron)','Salt Lake City to Boise, Pasco and Spokane'),
 ('rk06','Plains Rocky Mountain products lines and Wyoming Refining line','PHMSA: 40 mi WY','Plains; Wyoming Refining','Casper and Newcastle to Rapid City; Cheyenne'),
 # West Coast, Hawaii, Alaska
 ('wc01','CALNEV Pipeline','PHMSA: 566 mi CA/NV','Calnev Pipe Line (Kinder Morgan)','Colton CA to Las Vegas; the proposed CALNEV expansion too'),
 ('wc02','California refinery to terminal product lines','PHMSA: P66 269, Chevron 266, MPL 83, Torrance 86, Equilon 81 mi','Phillips 66; Chevron; Marathon; PBF; Shell','Richmond to San Jose (Bay Area Products Line) and similar; only named lines over 25 km'),
 ('wc03','Alaska and Hawaii product lines','PHMSA: 73 mi AK; 24 + 46 mi HI','Marathon (Nikiski to Anchorage); Par; Island Energy','Tesoro Alaska line'),
 # Texas and New Mexico
 ('tx01','HF Sinclair southern products lines','RRC: about 690 mi TX; PHMSA 298 mi NM','HF Sinclair (Holly Energy Partners)','from the 10-K table: Artesia to Orla to El Paso; Artesia to El Paso; Artesia to Moriarty; Moriarty to Bloomfield; Artesia to Roswell; Midland to Orla; Big Spring to Abilene; Big Spring to Wichita Falls; Wichita Falls to Duncan. EACH a separate candidate. https://www.sec.gov/Archives/edgar/data/1915657/000191565726000016/dino-20251231.htm'),
 ('tx02','Flint Hills Texas products lines I, II and III','RRC: 340 + 390 + 127 mi, 8 to 18 in','Flint Hills Resources','Corpus Christi to San Antonio, Austin, Waco, Dallas'),
 ('tx03','CITGO CASA products line','RRC: 237 mi, 8 and 6 in','CITGO Products Pipeline','Corpus Christi to Victoria, Luling, San Antonio'),
 ('tx04','ExxonMobil Baytown to San Antonio and Baytown to Irving products lines','RRC: about 590 mi','ExxonMobil Pipeline','parts idle; part may now be another owner'),
 ('tx05','Sunoco Texas products lines (Hebert to Center to Waskom; Hebert to Hull to Aldine; Hearne to Austin)','RRC: 132 + 48 + 48 + 79 mi','Sunoco Pipeline (Energy Transfer)','check also J.C. Nolan and MagTex'),
 ('tx06','J.C. Nolan Pipeline','length unknown','Energy Transfer / Sunoco LP','Hebert TX to Midland, diesel'),
 ('tx07','NuStar South Texas products lines','RRC: Three Rivers to Laredo 98 mi; Three Rivers to San Antonio 69 mi; Tule to Three Rivers 67 mi','NuStar Logistics (Sunoco LP)','P6492, P6484 and P6486 exist; includes the Nuevo Laredo connection and the Valley expansion'),
 ('tx08','Austin Products line and Valero San Antonio lines','RRC: 69 mi, 12 in','Valero Terminaling and Distribution',''),
 ('tx09','Delek products lines (San Angelo, Greenville to Mount Pleasant, FinTex)','RRC: 74 + 75 + 44 mi','Delek Logistics','Tyler and Big Spring refinery outlets'),
 ('tx10','Holly to Artesia to El Paso line now with Marathon','RRC: 42 mi, 6 in','Marathon Pipe Line','El Paso refinery outlets, also El Paso to Albuquerque'),
 ('tx11','MagTex and other Port Arthur, Beaumont and Houston products lines','length unknown','Motiva; Enterprise TEPPCO; Sunoco','P6489 and P7351 exist'),
 ('tx12','US to Mexico refined products lines','length unknown','several','Brownsville to Matamoros; Laredo; El Paso to Ciudad Juarez; Burgos (NuStar and PMI); proposed lines too'),
]
SCOPE = ("REFINED PRODUCTS (gasoline, diesel, jet fuel, heating oil) TRUNK lines of 25 km (15.5 mi) or more: interstate and intrastate trunks, refinery to market lines, "
  "terminal-to-terminal lines, jet fuel lines to airports, and conversions or expansions with new pipe. A line that carries products together with NGL counts when products are a regular service. "
  "Crude oil, NGL-only, petrochemical (ethylene, propylene, naphtha-only, brine), diluent and natural gas lines are OUT OF SCOPE for this run: drop them. Skip refinery and terminal yard piping and lines under 25 km. "
  "If you cannot establish a length, still emit it and say 'length unknown'.")
INTRO = ("Each seed below is an operator, system or line name with NO matching name in GEM's oil tab. The lengths come from PHMSA 2024 operator-by-state totals or the Texas Railroad Commission "
  "layer: they size an operator, are NOT the length of one pipeline, and PHMSA is never a [ref]. The names and hints are unverified leads, some from memory: a seed can be wrong, renamed, idle, "
  "or an existing row under another name. A seed can also hold SEVERAL separate pipelines: write one candidate per named pipeline, all carrying the seed_id. Match to existing first.")
SEARCH = ("operator system pages and maps, 10-K property tables, FERC liquids tariffs, state commission and PHMSA enforcement or incident documents that name the line, "
  "Texas Railroad Commission pages, refinery supply descriptions, trade press")
VET = ("(d) New rows need a SOURCED length of 25 km (15.5 mi) or more. Names end in \"Pipeline\" or \"Refined Products Pipeline\". Fuel is copied from a refined products roster row, never the gas list.")
def strat():
    return [
     {'key':'projects','brief':'US REFINED PRODUCTS projects, all regions: proposed, under construction, shelved and cancelled gasoline, diesel and jet fuel pipelines and new-pipe expansions or conversions, about 2005 to today (open seasons, FIDs, FERC declaratory orders, state siting, trade press: Oil & Gas Journal, Argus, Hart, RBN, Pipeline & Gas Journal). Cover the last 5 years closely, then older ones, including projects that never went ahead (for example Palmetto, the CALNEV expansion, Pinyon type proposals: verify each).'},
     {'key':'systems','brief':'The MISSING-system stance, all US regions: OPERATING, idle or retired refined products trunk lines absent from the roster and NOT already in the seed list (batches/united-states-oil/staging/discovery-seeds-products-20261223/seeds.json, read it first). Work from 10-K property tables and system maps of Kinder Morgan, MPLX, Phillips 66, Energy Transfer, Sunoco LP, ONEOK, Enterprise, Buckeye, HF Sinclair, Delek Logistics, PBF, Valero, CITGO, Flint Hills, CHS, Shell, Chevron, ExxonMobil, BP and the product outlet lines of each US refinery. EIA product pipeline maps are leads.'},
    ]
def main():
    seeds = [dict(seed_id=a, name=b, length=c, operator=o, name_hint=h) for a, b, c, o, h in S]
    assert len({s['seed_id'] for s in seeds}) == len(seeds)
    json.dump(seeds, open(f'{D}/seeds.json', 'w'), indent=1, ensure_ascii=False)
    os.makedirs(f'{STG}/discovery/vetted', exist_ok=True); os.makedirs(f'{STG}/work', exist_ok=True)
    subprocess.run([sys.executable, 'scripts/build_discovery_context.py', '--tracker', 'oil', '--country', 'United States',
                    '--staging', STG, '--out', f'{STG}/args.json'], check=True)
    a = json.load(open(f'{STG}/args.json'))
    a.update(staging=STG, scopeRule=SCOPE, vetRule=VET, strategies=strat(), seeds=seeds, seedIntro=INTRO, seedSearch=SEARCH,
             seedBudget='Budget: about 3 web searches per seed; use fetch.py on known operator pages before searching. Every web search in this run draws on one shared cap of about 600.',
             seedChunk=11, minKm=25, model='sonnet', stopBeforeVet=True,
             priorStaging=['batches/united-states-oil/staging/discovery-buckeye-20261218', 'batches/united-states-oil/staging/discovery-crude-20261222'])
    a['extra'] = '\n'.join([
      '## This run: United States refined products discovery, all regions',
      'Window: all history. Operating, idle and retired lines GEM never captured, plus proposed, under-construction, shelved and cancelled projects.',
      'This is the OIL tab. Where this brief says a line that is "not a gas pipeline" is dropped, read "not a refined products pipeline".',
      'This stage only finds, sources and matches lines. Give each candidate its two end points with states, length, diameter, capacity and status when a page you already have open states them, and put them in the evidence note.',
      'Do NOT open gem.wiki by any route: its zone is closed to our scripts. For what GEM already has, use the roster in this brief and the tracker snapshot.',
      'Read scripts/fetch.py output in full, not only its head, when a page is long. Never set LNGCT_NO_BROWSER. If web search returns a limit error, stop searching, finish from fetches and say so in the ledger reason ("search limit reached").',
      'End your summary with "Searches run: <n>".'])
    json.dump(a, open(f'{STG}/args.json', 'w'), ensure_ascii=False)
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    open(f'{STG}/work/run_discovery.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
    print(len(seeds), 'seeds', len(a['roster']), 'roster rows', os.path.getsize(f'{STG}/work/run_discovery.js'), 'bytes', 'addendum' in a)
main()
