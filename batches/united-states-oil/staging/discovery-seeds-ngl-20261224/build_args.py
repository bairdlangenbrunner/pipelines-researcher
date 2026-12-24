"""Build the US natural gas liquids (NGL) discovery run (repo root): seeds JSON, args.json and a runnable workflow script with the args baked in.

Seed names are leads from PHMSA 2024 Part J highly volatile liquid miles by operator and state, the Texas Railroad Commission
highly volatile liquid layer (fetch_rrc.py) and general knowledge. None is a finding: each was checked only for a missing roster name.
"""
import json, os, subprocess, sys
D = 'batches/united-states-oil/staging/discovery-seeds-ngl-20261224'
STG = 'batches/united-states-oil/staging/discovery-ngl-20261224'
# (id, name, length label, operator, hint)
S = [
 # Midcontinent and Rockies
 ('mc01','Southern Hills Pipeline','RRC: 413 mi 20 and 18 in inside TX; PHMSA 520 mi OK, 232 KS','DCP Midstream (Phillips 66)','HIGHEST PRIORITY. Kansas and Oklahoma to Mont Belvieu; laterals and expansions too'),
 ('mc02','Phillips 66 Blue Line and Conway to Wichita, Medford and Ponca City NGL lines','RRC: Rocky to Paola 88 mi 12 in; PHMSA 437 mi KS','Phillips 66 Pipeline','Borger to East St. Louis propane and butane; each named line separately'),
 ('mc03','Phillips 66 Powder River and Borger area NGL lines','RRC: 81 mi 6 in, 44 + 42 mi','Phillips 66 Pipeline','Sage Creek WY to Borger; also Skelly to Borger, Sherhan; check P6480 EZ Line. The products run looked at Powder River as a products line: match to that staged row if it is the same pipe'),
 ('mc04','DCP Colorado and Kansas NGL lines (Wattenberg, Wattenberg extension, Conway)','PHMSA: 274 mi CO','DCP Midstream (Phillips 66)','Wattenberg NGL line from the DJ Basin to Bushton or Conway'),
 ('mc05','Williams Rocky Mountain and Conway NGL lines','PHMSA: 430 mi CO, 386 WY, 261 KS','Williams','Opal and Echo Springs area lines, Bargath, Willow Creek, Conway area lines; Overland Pass is already P7322'),
 ('mc06','White Cliffs NGL line','PHMSA: 539 mi CO, KS, OK','White Cliffs Pipeline (Energy Transfer)','one of the twin crude lines converted to NGL about 2019: Platteville CO to Cushing; check the crude White Cliffs row and record the NGL line separately'),
 ('mc07','ONEOK Midcontinent NGL gathering and distribution lines','PHMSA: 3,666 mi OK, 2,057 KS','ONEOK','named lines only: Mid-Continent lines, Conway to Medford, Medford to Mont Belvieu, Kansas and Oklahoma pipelines; Arbuckle, Sterling, North System, Chisholm, Conway Line and Bluestem exist'),
 ('mc08','ONEOK Rockies NGL laterals and expansions','PHMSA: WY, MT, ND totals only','ONEOK','Niobrara, Riverbend, Bear Creek, Garden Creek, Demicks Lake and similar named laterals over 25 km; Elk Creek and Bakken exist; proposed further expansions'),
 ('mc09','Rocky Mountain segment and other unlisted Mid-America legs','PHMSA: Enterprise totals by state','Enterprise Products (Mid-America Pipeline)','Rocky Mountain Pipeline loop, Kern to Hobbs, San Juan laterals, Western Expansion; P6506 to P6517 exist'),
 ('mc10','Texas Express gathering and Anadarko Basin NGL lines','RRC: 139 mi','Palo Duro TEG; Enterprise; Targa; Enlink',''),
 ('mc11','Western Midstream NGL lines','PHMSA: 288 mi WY, CO, TX, UT','Western Midstream','Chipeta, Granger, Wattenberg residue NGL lines'),
 ('mc12','Hess, Kinder Morgan and other Bakken NGL lines','PHMSA: 89 mi Hess ND; MPLX 104 mi ND','Hess Midstream; MPLX; Kinder Morgan; Targa','Tioga outlet lines; named lines over 25 km; check P2688 and the Hiland conversion P7992'),
 ('mc13','Ladder Creek and other small Midcontinent and Rockies NGL lines','PHMSA: 41 mi CO','Tallgrass; Meritage; Sinclair; several',''),
 # Permian and West Texas
 ('pb01','Enterprise Hobbs and Permian NGL laterals','RRC: Hobbs to Lawson 68 mi, Orla 20 mi, San Andres 38 mi','Enterprise Products','named lines not in the roster; P6504 and P6505 exist'),
 ('pb02','Mesquite, Permian West and Arbuckle Express lines','RRC: Mesquite 369 mi 10 and 12 in; Arbuckle Express 440 mi 16 in','ONEOK','West Texas LPG is P3840; decide whether each is a separate named pipeline'),
 ('pb03','Energy Transfer Permian NGL lines (Lone Star West Texas system, West Texas Gateway, Red Bluff, Orla to Mi Vida, Baden)','RRC: West Texas Gateway about 570 mi 16 in; S100 line 87 mi 12 in and more','Energy Transfer','HIGHEST PRIORITY for West Texas Gateway: P2694 is Lone Star Express; Gateway is an older separate 16-inch line'),
 ('pb04','Kinetik Dewpoint and Brandywine NGL lines','RRC: 31 mi + 28 mi 20 in; 24 mi 8 in','Kinetik',''),
 ('pb05','MPLX Permian NGL feeders and the new Gulf Coast line parts','RRC: Preakness to Orla 23 mi; Midland 31 mi; Sweeny to Texas City 64 mi 20 in','MPLX','the BANGL trunk is P2679; the extension to Texas City fractionators and laterals'),
 ('pb06','Permian NGL lines of XTO, Targa San Andres, SCM Alpine, DCP and others','PHMSA: XTO 108 mi NM; RRC: Waha II 27 mi 24 in; Campo Viejo 36 mi','several','is the SCM line really NGL?'),
 ('pb07','Phillips 66 (former EPIC) NGL and Coastal Bend names','RRC: 24 in lines; Robstown to Sweeny','Phillips 66','EPIC NGL P2675 and Purity P2684 exist, with later renaming to Coastal Bend; find new laterals, the Corpus Christi connections and expansions'),
 # South Texas and the Gulf Coast
 ('gc01','Enterprise Eagle Ford NGL pipeline (Yoakum, Cotulla, Alvin, Mont Belvieu)','RRC: 116 + 88 + 81 + 50 mi, 16 to 24 in','Enterprise Products','P6332 South Texas NGL Pipeline System may hold it: match first'),
 ('gc02','Enterprise Shoup to Mont Belvieu and other South Texas NGL lines','RRC: 245 mi 16 and 18 in; about 900 mi of smaller lines','Enterprise Products','match to P6332 and P6484 first; only lines a source names'),
 ('gc03','DCP Seabreeze and Wilbreeze pipelines','RRC: 41 + 40 mi','DCP Midstream (Phillips 66)','to Markham and Mont Belvieu; length in older DCP 10-Ks'),
 ('gc04','Liberty, Copano, Sheridan, Brenham and Markham NGL lines','RRC: 105 + 47 + 51 + 49 mi, 6 in; Liberty 87 mi 12 in','Kinder Morgan (Copano); Energy Transfer','P6530 Liberty exists; Kinder Morgan may have sold'),
 ('gc05','Energy Transfer Justice, Freedom, Spirit and Karnes NGL lines','RRC: Justice 127 mi 20 in; Freedom 45 mi 8 in; Spirit 20 mi','Energy Transfer','Jackson County to Mont Belvieu'),
 ('gc06','Mariner South and Mariner South 2 pipelines','RRC: 69 mi 20 in','Energy Transfer','Mont Belvieu to Nederland; also the ethane line to Orbit (Nederland)'),
 ('gc07','Energy Transfer Formosa Point Comfort ethane line','RRC: 104 + 36 mi 16 in','Energy Transfer','Mont Belvieu to Point Comfort ethane'),
 ('gc08','Phillips 66 Sweeny, Clemens to Gregory ethane line, and Chevron Phillips Chemical NGL lines','RRC: 154 mi 16 in ethane; 67 mi 18 in; 85 mi 8 in','Phillips 66','C2G ethane pipeline, Sweeny hub lines; Benedum to Sweeny is the EZ Line P6480'),
 ('gc09','Buckeye South Texas and Texas Gulf Coast NGL lines','PHMSA: 455 mi TX (much of it ethylene)','Buckeye Partners','propane, butane and natural gasoline lines only'),
 ('gc10','Westlake or Buckeye Mont Belvieu to Longview line and the Eastman Longview lines','RRC: 195 mi 10 in; 161 + 151 mi 6 and 12 in; Tyler to Longview 34 mi','Buckeye; Texas Eastman','keep only those that carry ethane, propane or butane or mixed feedstock; say what each carries'),
 ('gc11','Seadrift, Dow and Union Carbide ethane and propane lines','RRC: 109 + 85 + 83 + 83 mi','Seadrift Pipeline (Dow)','P6500 exists; Cayuse ethane line 249 mi too'),
 ('gc12','INEOS Seminole ethane line and other ethane supply lines to crackers','RRC: 51 mi 14 in, 24 mi 16 in','INEOS','Alvin to Mont Belvieu'),
 ('gc13','Chevron EP mix, feedstock and butane lines','RRC: 57 mi 12 in; 66 mi; ethane Cedar Bayou to Port Arthur 40 mi 24 in','Chevron Pipe Line; Chevron Phillips Chemical; Golden Triangle Polymers','ethane line for the Orange cracker'),
 ('gc14','ExxonMobil and Mobil Hull to Beaumont and Hull to Mont Belvieu LPG and NGL lines','RRC: six lines, 28 to 39 mi','ExxonMobil Pipeline','most idle?'),
 ('gc15','Keyera (Phoenix Park) Hull to Beaumont and Hull to Mont Belvieu lines','RRC: 25 + 30 mi, 6 in','Phoenix Park Energy Marketing',''),
 ('gc16','Motiva HVL lines and Port Arthur butane lines','RRC: 257 mi; 34 mi','Motiva; Enterprise',''),
 ('gc17','Targa Mont Belvieu to Galena Park LPG lines and Lake Charles system','RRC: 27 mi 30 in, 28 mi 20 in; Lake Charles 82 mi 12 in','Targa Resources','export lines; Lake Charles line has a Louisiana end'),
 ('gc18','Enterprise Houston Ship Channel LPG and ethane lines and Neches River ethane line','RRC: 26 mi 30 in; Beaumont to Mont Belvieu 66 mi 20 in and 30 in','Enterprise Products','Neches River terminal, Morgans Point; named lines over 25 km'),
 ('gc19','Magellan Texas Belle, Blackjack and J-Line West lines','RRC: 27, 42, 70 mi','ONEOK (Magellan)','butane or other gas liquids?'),
 ('gc20','Marathon Mont Belvieu to Galveston Bay butane lines','RRC: 49 + 32 + 22 mi 8 in','Marathon Pipe Line',''),
 ('gc21','Enbridge Ingleside LPG line, Targa SouthTex Robstown lines and Tivoli Midstream lines','RRC: 18 mi 12 in; 37 + 27 mi; 23 + 23 mi','several',''),
 ('gc22','Midcoast East Texas NGL lines and other East Texas and North Texas NGL lines','RRC: 59 + 56 + 29 mi; Barnett 34 mi','Midcoast; Energy Transfer; EnLink','P6495, P6496 and P2681 exist'),
 # Louisiana, Mississippi, Southeast
 ('la01','Lou-Tex NGL Pipeline','RRC: 76 mi 12 in inside TX','Enterprise Products','Breaux Bridge LA to Mont Belvieu; not Lou-Tex Propylene'),
 ('la02','Louisiana Pipeline System, Promix, Wilprise and Norco to Napoleonville NGL lines','PHMSA: 2,164 mi Enterprise LA','Enterprise Products; K/D/S Promix','named systems in Enterprise 10-K tables'),
 ('la03','EnLink, Phillips 66, Shell and Boardwalk Louisiana NGL and ethane lines','PHMSA: EnLink 666, P66 522, Shell 409, Boardwalk 373 + 205 + 178 mi','EnLink (ONEOK); Phillips 66; Shell; Boardwalk Louisiana Midstream','ethane, propane and raw mix only, not ethylene; Cajun-Sibon exists'),
 ('la04','Bayou Ethane Pipeline','length unknown','ExxonMobil or Boardwalk','Mont Belvieu to Baton Rouge ethane; also Kinder Morgan Cypress 104 mi (Mont Belvieu to Westlake)'),
 ('la05','Targa Louisiana NGL lines','PHMSA: 484 mi LA','Targa Resources','Gillis, Venice, Cameron; VESCO gas liquids line'),
 ('la06','Lake Charles ethane and Sasol, CITGO and Westlake feed lines','RRC: Sasol line 78 mi 6 in; CITGO Lakemont 102 mi, 10 and 12 in','Enterprise; CITGO; Sasol','CITGO Lakemont: gas liquids or refined products?'),
 ('la07','Enterprise Mississippi, Alabama and Mobile NGL lines and Dixie laterals','PHMSA: operator totals only','Enterprise; Hattiesburg storage; Williams Mobile Bay','P6476 and P6479 exist; a line to South Carolina held by Sunoco Pipeline'),
 # Appalachia, Great Lakes, Northeast
 ('ap01','MarkWest Appalachian ethane and Y-grade lines (Houston, Majorsville, Sherwood, Mobley to Hopedale)','PHMSA: 333 mi WV, 138 PA, 119 OH, 78 KY','MPLX (MarkWest)','HIGHEST PRIORITY. Each named line: Sherwood to Majorsville, Seneca to Hopedale, Siloam KY line'),
 ('ap02','Blue Racer, Utica East Ohio and Williams Ohio Valley NGL and ethane lines','PHMSA: 101 + 63 mi','Blue Racer; UEO (Williams); Ohio Valley Midstream','Natrium, Leesville, Scio, Moundsville, Harrison Hub'),
 ('ap03','Eastern Gas Transmission and Appalachian Natural Gas Liquids lines','PHMSA: 78 mi','Eastern Gas Transmission (BHE)','Hastings WV line'),
 ('ap04','Marcus Hook, Sunoco eastern and Mariner East 2X lines','PHMSA: 1,322 mi','Sunoco Pipeline (Energy Transfer)','P2452, P3872 and P6494 exist: Mariner East 2X as its own line, laterals, capacity'),
 ('ap05','TEPPCO northeast propane line and Todhunter to Selkirk legs','part of P6489','Enterprise Products (TE Products)','P6489 exists as one row; a named leg only if the operator gives it its own figures'),
 ('ap06','Shell Falcon connections, Centerra and West Virginia ethane storage lines','PHMSA: 90 mi PA/OH Falcon','Shell; several','P2680 exists; proposed Appalachian storage hub lines'),
 ('gl01','Enbridge Minnesota and Superior NGL line and Lines 1 and 5 context','PHMSA: 326 mi MN','Enbridge','is it Line 1 in NGL service? check the crude rows first'),
 ('gl02','Michigan LPG and NGL lines','PHMSA: Plains 72, NGL Supply 225, Marathon mi MI','Plains; NGL Supply Terminal; DTE; Marathon','Kalkaska to Superior or Rapid River; Marysville to Sarnia; Ambassador exists as P3828'),
 ('gl03','Flint Hills and other Wisconsin and Minnesota NGL lines','PHMSA: 154 mi WI','Flint Hills Resources','check it is gas liquids and not products'),
 ('gl04','Alliance Aux Sable, Illinois and Indiana NGL lines','PHMSA: Marathon and Phillips 66 totals only','Pembina (Aux Sable); Marathon; Phillips 66; Kinder Morgan Cochin','Cochin: its US part carried propane and is now light condensate; check the roster'),
 ('gl05','KM Utopia, Kinder Morgan Y-grade and Utica Marcellus Texas Pipeline','PHMSA: 266 mi','Kinder Morgan','P2639 exists; the shelved UMTP conversion project'),
 # West
 ('we01','California NGL lines','PHMSA: 43 mi Plains, 47 mi Midstream Energy Partners CA','Plains; Midstream Energy Partners; Aera','San Joaquin Valley'),
 ('we02','New Mexico, Utah and Four Corners NGL lines','PHMSA: MPLX 115 mi NM; operator totals','Enterprise; Harvest; MPLX; Western Refining','San Juan to Gallup or Hobbs; Wingate; Uinta'),
 ('we03','US to Mexico and US to Canada LPG and ethane lines','length unknown','several','El Paso to Ciudad Juarez; Rio Grande P6504, Vantage P6555 and Compañero P2686 exist; Edwards to Matamoros LPG; Nueva Era types; proposed too'),
 ('we04','Alaska NGL lines','length unknown','several','Prudhoe Bay to Kuparuk Oliktok NGL line'),
]
SCOPE = ("NATURAL GAS LIQUIDS trunk lines of 25 km (15.5 mi) or more: raw mix (Y-grade), ethane, ethane-propane mix, propane, butanes, LPG and natural gasoline. Interstate and intrastate trunks, plant outlet lines to hubs, "
  "hub to cracker, refinery or export terminal lines, and conversions or expansions with new pipe. "
  "OUT OF SCOPE for this run, drop them: ethylene, propylene, butadiene and other petrochemical lines, anhydrous ammonia, carbon dioxide, diluent or condensate, crude, refined products and natural gas. "
  "Drop plant and storage yard piping, small gathering lines without a name, and lines under 25 km. "
  "If you cannot establish a length, still emit it and say 'length unknown'.")
INTRO = ("Each seed below is an operator, system or line name with NO clear matching name in GEM's oil and NGL tab. The lengths come from PHMSA 2024 operator-by-state totals for all highly volatile liquids "
  "(which include ethylene, propylene and ammonia) or the Texas Railroad Commission layer: they size an operator, are NOT the length of one pipeline, and neither is a [ref]. The names and hints are unverified leads, some from memory: "
  "a seed can be wrong, renamed, sold, idle, or an existing row under another name. A seed can also hold SEVERAL separate pipelines: write one candidate per named pipeline, all carrying the seed_id. Match to existing first.")
SEARCH = ("operator system pages and maps, 10-K property tables (Enterprise, Energy Transfer, ONEOK, Targa, MPLX, Phillips 66, DCP and Western Midstream list NGL pipelines with miles and capacity), FERC liquids tariffs, "
  "state commission and PHMSA enforcement or incident documents that name the line, trade press")
VET = ("(d) New rows need a SOURCED length of 25 km (15.5 mi) or more. Names end in \"NGL Pipeline\", or \"Ethane Pipeline\" or \"Propane Pipeline\" for a single-product line. Fuel is copied from an NGL roster row, never the gas list.")
def strat():
    return [
     {'key':'projects','brief':'US NGL projects, all regions: proposed, under construction, shelved and cancelled Y-grade, ethane, propane, butane and LPG pipelines and new-pipe expansions or conversions, about 2005 to today (open seasons, FIDs, FERC declaratory orders, state siting, trade press: Oil & Gas Journal, RBN, Hart, Argus, Pipeline & Gas Journal). Cover the last 5 years closely, including 2026 announcements, then older ones that never went ahead: verify each.'},
     {'key':'systems','brief':'The MISSING-system stance, all US regions: OPERATING, idle or retired NGL trunk lines absent from the roster and NOT already in the seed list (batches/united-states-oil/staging/discovery-seeds-ngl-20261224/seeds.json, read it first). Work from 10-K property tables and system maps of Enterprise, Energy Transfer, ONEOK, Targa, MPLX, Phillips 66 and DCP, Williams, Kinder Morgan, Western Midstream, Kinetik, Boardwalk, Enbridge, Plains, Pembina, Keyera, Hess Midstream and Antero. EIA hydrocarbon gas liquids pipeline maps are leads.'},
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
             priorStaging=['batches/united-states-oil/staging/discovery-buckeye-20261218', 'batches/united-states-oil/staging/discovery-crude-20261222', 'batches/united-states-oil/staging/discovery-products-20261223'])
    a['extra'] = '\n'.join([
      '## This run: United States natural gas liquids (NGL) discovery, all regions',
      'Window: all history. Operating, idle and retired lines GEM never captured, plus proposed, under-construction, shelved and cancelled projects.',
      'This is the OIL tab. Where this brief says a line that is "not a gas pipeline" is dropped, read "not a natural gas liquids pipeline".',
      'This stage only finds, sources and matches lines. Give each candidate its two end points with states, length, diameter, capacity and status when a page you already have open states them, and put them in the evidence note.',
      'Do not open gem.wiki at this stage. For what GEM already has, use the roster in this brief and the tracker snapshot.',
      'Read scripts/fetch.py output in full, not only its head, when a page is long. Never set LNGCT_NO_BROWSER. If web search returns a limit error, stop searching, finish from fetches and say so in the ledger reason ("search limit reached").',
      'End your summary with "Searches run: <n>".'])
    json.dump(a, open(f'{STG}/args.json', 'w'), ensure_ascii=False)
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    open(f'{STG}/work/run_discovery.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
    print(len(seeds), 'seeds', len(a['roster']), 'roster rows', os.path.getsize(f'{STG}/work/run_discovery.js'), 'bytes', 'addendum' in a)
main()
