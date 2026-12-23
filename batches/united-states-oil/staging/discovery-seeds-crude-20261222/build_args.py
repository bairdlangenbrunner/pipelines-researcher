"""Build the US crude discovery run (repo root): seeds JSON, args.json and a runnable workflow script with the args baked in.

Seed names are leads from PHMSA 2024 Part J operator miles, the Texas Railroad Commission crude layer (fetch_rrc.py)
and general knowledge of legacy trunk lines. None is a finding: each was checked only for a missing roster name.
"""
import json, os, subprocess, sys
D = 'batches/united-states-oil/staging/discovery-seeds-crude-20261222'
STG = 'batches/united-states-oil/staging/discovery-crude-20261222'
# (id, name, length label, operator, hint)
S = [
 # Texas and Permian
 ('tx01','Paline Pipeline','RRC: 197 mi, 10 in','Paline Pipeline Company (Delek Logistics)','Longview/Kilgore to Nederland/Beaumont TX'),
 ('tx02','West Texas Gulf Pipeline','PHMSA: 584 mi in TX','West Texas Gulf Pipe Line (Energy Transfer)','Colorado City to Longview and Nederland; check against P0113, P2581, P0104 (Permian Express uses parts of it)'),
 ('tx03','Slaughter to Drumright (Basin Drumright) 16 in lines 1 and 2','RRC: 166 mi each inside TX','Energy Transfer, formerly Centurion','check against P0052 Centurion first'),
 ('tx04','WT10 / WT80 / LO01 crude lines to Borger refinery','RRC: 290 + 237 + 86 mi in TX','Phillips 66 Pipeline','West Texas (Gaines, Slaughter, Odessa) to Borger; Oklahoma to Borger'),
 ('tx05','Flint Hills North Crude System','RRC: 294 mi, 8 to 20 in','Flint Hills Resources','Eagle Ford to Ingleside and Corpus Christi; check P2548 and other Ingleside rows'),
 ('tx06','Wichita Falls to McKee crude line','RRC: 272 mi, 14 in','NuStar Logistics (Sunoco LP)','feeds the McKee refinery'),
 ('tx07','South Texas crude system: Gardendale, Oakville, Pettus, Choke Canyon, Three Rivers lines','RRC: about 330 mi in several systems','NuStar Logistics (Sunoco LP)','Eagle Ford to Three Rivers and Corpus Christi; check P3 rows naming Three Rivers, P6501'),
 ('tx08','Pearsall and Gardendale crude mainlines','RRC: 167 + 159 mi','Harvest Midstream (formerly Arrowhead)','South Texas to Corpus Christi and Ingleside; check P2548, P0350'),
 ('tx09','Mesa Pipeline','RRC: 80 mi, 24 in','Plains Pipeline','Midland to Colorado City; check Basin and Sunrise rows'),
 ('tx10','Iraan to Midland, Wink to McCamey and Driver to McCamey lines','RRC: 94 + 76 + 46 mi','Plains Pipeline','check Cactus rows and P0104 to P0110 for the same pipe'),
 ('tx11','Hobbs to Midland and Loving to Midland crude lines','RRC: 782 mi in the wider system','Enterprise Crude Pipeline','check P2557 Loving County and Midland rows'),
 ('tx12','Mont Belvieu to Beaumont crude line and Webster to Baytown crude line','RRC: 57 mi 36 in + 21 mi 16 in','Mobil Pipe Line / Sentinel Midstream','check P0344 Wink to Webster'),
 ('tx13','CITGO crude line Sour Lake to Lake Charles','RRC: 41 mi, 20 in to the state line','CITGO Pipeline','feeds the Lake Charles refinery'),
 ('tx14','East Houston to Erath crude line','RRC: 115 mi, 22 in','Shell Pipeline','probably P0089 Zydeco; confirm'),
 ('tx15','McMurrey crude system and Nettleton line','RRC: 96 mi','Delek Crude Logistics','East Texas to the Tyler refinery'),
 ('tx16','Genesis Texas pipeline (West Columbia to Webster and Texas City)','RRC: 94 mi, 8 in','Genesis Pipeline Texas',''),
 ('tx17','Victoria Express Pipeline (VEX)','RRC: 57 mi, 12 in','Victoria Express Pipeline','DeWitt County to Port of Victoria; check P6527 and the other Seahawk rows'),
 ('tx18','Midway to Harbor Island crude pipelines','RRC: 55 mi, 36 and 42 in','Axis Midstream','status unknown, may never have been built'),
 ('tx19','Hawley, Comyn and Sour Lake legacy lines','RRC: 214 + 160 + 237 mi','Energy Transfer (Sunoco Pipeline, Amdel, Millennium)','Texas legacy crude trunks; say which are real named pipelines'),
 ('tx20','Roadrunner Pipeline and Beeson Pipeline','PHMSA: 69 mi TX/NM','HF Sinclair (Holly Energy Partners)','Slaughter TX to Lovington NM; Beeson to Lovington; feeds the Artesia refinery'),
 ('tx21','Holly New Mexico crude trunks (Artesia and Lovington)','PHMSA: 257 mi in NM','HF Sinclair (Holly Energy Partners)','trunks only, not the gathering'),
 # Midcontinent
 ('mc01','Osage Pipeline','PHMSA: 136 mi OK/KS','Osage Pipe Line Company','Cushing to El Dorado KS'),
 ('mc02','Coffeyville Resources crude trunks to Coffeyville and Wynnewood','PHMSA: 962 mi OK/KS','Coffeyville Resources Crude Transportation (CVR Energy)','trunks such as Broome Station to Caney to Coffeyville; Cushing to Wynnewood; not the gathering'),
 ('mc03','Cushing to Broome (Midway) crude line','length unknown','Plains / CVR joint venture','Midway Pipeline LLC'),
 ('mc04','Plains Oklahoma crude trunks (Mississippian Lime, Western Oklahoma, Cherokee)','PHMSA: 726 mi OK, 92 mi KS','Plains Pipeline','named trunks only'),
 ('mc05','Canyon Crossing','PHMSA: 299 mi OK, 143 mi TX','Navigator Borger Express','probably P6545 Borger Express under another name; confirm'),
 ('mc06','Navigator SMS crude line','PHMSA: 163 mi OK','Navigator SMS Pipeline','check P0083 Glass Mountain and P1995'),
 ('mc07','Cushing to Ponca City, Borger to Ponca City and Oklahoma mainline crude lines','PHMSA: operator total only','Phillips 66 Pipeline','trunks feeding the Ponca City refinery'),
 ('mc08','BP No. 1 crude system Cushing to Whiting','PHMSA: 1,020 mi IL, MO, KS, OK','BP Pipelines (North America)','also Whiting to Chicago area links'),
 ('mc09','Mustang Pipe Line','PHMSA: 210 mi IL','Mustang Pipe Line LLC (ExxonMobil, Enbridge)','Lockport to Patoka'),
 ('mc10','Chicap Pipeline','length unknown','Chicap Pipe Line (Enbridge / Unocal history)','Patoka to Mokena; may be idle or converted'),
 ('mc11','Countrymark crude line','PHMSA: 154 mi IL/IN','CountryMark Refining','to the Mount Vernon refinery; separate trunk from gathering'),
 ('mc12','Lima, Canton, Robinson, Samaria and Detroit refinery crude lines','PHMSA: operator total only','Marathon Pipe Line (MPLX)','Patoka to Robinson, Lima to Canton, Samaria to Detroit; check P2668, P2520'),
 # Rockies
 ('rk01','Butte Pipeline','length unknown','Butte Pipe Line (True companies)','Baker MT to Guernsey WY; check P2653 South Bend and P7997'),
 ('rk02','Belle Fourche Pipeline','length unknown','Belle Fourche Pipeline (True companies)','ND, MT, WY; trunk segments only; the 2026-12-22 sweep covered four Bridger systems, so match first'),
 ('rk03','Red Butte Pipeline','PHMSA: 255 mi WY','Red Butte Pipe Line','Big Horn Basin to Casper'),
 ('rk04','SCM PR / Powder River Basin crude lines','PHMSA: 182 mi WY','SCM PR (Salt Creek Midstream)','trunk to Guernsey or Casper'),
 ('rk05','Sinclair Wyoming crude lines','PHMSA: 553 mi WY','Sinclair Transportation (HF Sinclair)','Casper to Sinclair, Guernsey to Sinclair; check P7270 Seminoe'),
 ('rk06','Rocky Mountain Pipeline System (Cheyenne to Denver crude)','PHMSA: Suncor 237 mi WY, 181 mi CO','Suncor Energy (USA) Pipeline','Guernsey and Cheyenne to Commerce City; Centennial line'),
 ('rk07','Front Range crude pipeline (Montana)','PHMSA: 430 mi MT','Front Range Pipeline (CHS / Cenex)','Santa Rita and Cut Bank to Laurel; NOT the Front Range NGL line'),
 ('rk08','Wasatch Front and Uinta crude trunks','PHMSA: 343 mi UT','Chevron Pipe Line','Rangely to Salt Lake City'),
 ('rk09','Marathon Wyoming and Montana crude lines','PHMSA: 420 mi WY','Marathon Pipe Line (MPLX)','check P0020, P0116, P2659'),
 ('rk10','Holly Energy Wyoming and Utah crude lines','PHMSA: 291 mi WY, 232 mi UT','HF Sinclair (Holly Energy Partners)','check P0078 SLC and P0079 Frontier'),
 ('rk11','Powder Flats crude line','PHMSA: 136 mi WY','Saddle Butte Powder Flats','may be gathering'),
 ('rk12','Running Horse Pipeline','PHMSA: 88 mi NM/UT/CO','Navajo Nation Oil and Gas Company','Aneth UT to Bisti NM'),
 # East, Southeast, West, Alaska
 ('ew01','Kiantone Pipeline','PHMSA: 112 mi NY/PA','Kiantone Pipeline (United Refining)','West Seneca NY to Warren PA'),
 ('ew02','Hunt crude lines to Tuscaloosa','PHMSA: 233 mi AL/MS','Hunt Crude Oil Supply','trunk to the Tuscaloosa refinery'),
 ('ew03','Genesis Mississippi and Jay systems','PHMSA: 352 mi MS, AL, FL, LA','Genesis Crude Oil / Genesis Pipeline USA','Liberty MS to Jackson area; Jay FL to Mobile AL'),
 ('ew04','Plains Mississippi and Alabama crude trunks','PHMSA: 548 mi MS','Plains Pipeline','such as Ten Mile to Pascagoula and Mississippi-Alabama system'),
 ('ew05','El Dorado refinery crude lines and SALA system','PHMSA: 389 mi TX, AR, LA; Plains 283 mi AR','Delek Logistics; Plains','Lion Oil Trading and Transportation lines'),
 ('ew06','Crimson California crude systems','PHMSA: 1,485 mi CA','Crimson Pipeline (CorEnergy)','Southern California, KLM and San Pablo Bay lines, each separately'),
 ('ew07','Phillips 66 California crude lines','PHMSA: 419 mi CA','Phillips 66 Pipeline','Santa Maria to Rodeo; Line 400; Line 200'),
 ('ew08','M-70 and other Torrance crude lines','PHMSA: 181 mi CA','Torrance Valley Pipeline (PBF Logistics)','San Joaquin Valley to Torrance'),
 ('ew09','Line 63 and Line 2000','length unknown','Plains (Pacific Pipeline System)','Kern County to Los Angeles; check P0110 and the Pacific Pipeline row'),
 ('ew10','Puget Sound Pipeline','PHMSA: 64 mi WA','Trans Mountain Pipeline (Puget Sound)','Sumas to Anacortes and Ferndale; the US part only; check the Trans Mountain rows'),
 ('ew11','Hilcorp and Harvest Alaska crude lines','PHMSA: 35 + 120 mi AK','Hilcorp Alaska; Harvest Alaska','Milne Point, Swanson River, Cook Inlet; check P0346, P7429, P7983, P7982'),
 # Gulf of Mexico and Louisiana
 ('gm01','Crescent Midstream crude system (Bonito, Main Pass, Empire, Grand Isle)','PHMSA: 972 mi','Crescent Midstream','offshore and Louisiana trunks, each separately'),
 ('gm02','High Island Pipeline System and other Panther / Rosefield lines','PHMSA: 194 + 125 mi','Panther Operating; Rosefield','offshore Texas and Louisiana'),
 ('gm03','Harvest Louisiana crude lines','PHMSA: 1,014 mi TX, LA, ND','Harvest Midstream','Louisiana trunks such as Empire and South Louisiana'),
 ('gm04','Mountaineer, Blind Faith and Perdido Norte crude lines','PHMSA: 395 mi','Williams Oil Gathering','deepwater export laterals over 25 km'),
 ('gm05','Allegheny, Marco Polo, Constitution and Tarantula oil lines','PHMSA: operator totals only','Genesis Offshore','deepwater export laterals over 25 km'),
 ('gm06','Big Foot, Jack St. Malo, Heidelberg, Stampede, Tahoe-type export laterals','PHMSA: Enbridge Offshore 165 mi','Enbridge Offshore; Chevron; Shell','lines over 25 km that have their own name; check P0036 Amberjack and P0096 Mars'),
 ('gm07','MOEM Pipeline and Whitecap Pipeline','PHMSA: 56 + 43 mi LA','MOEM; Whitecap (Arena / Crescent)',''),
]
SCOPE = ("CRUDE OIL and condensate TRUNK (transmission) lines of 25 km (15.5 mi) or more: interstate and intrastate trunks, refinery supply lines, "
  "terminal-to-terminal lines, named offshore export lines, and conversions or expansions with new pipe. Skip field gathering networks (report a gathering operator "
  "only for a separately named trunk inside it), refinery and terminal yard piping, and lines under 25 km. NGL, refined products and natural gas are OUT OF SCOPE for this run: drop them. "
  "If you cannot establish a length, still emit it and say 'length unknown'.")
INTRO = ("Each seed below is an operator, system or line name with NO matching name in GEM's oil tab. The lengths come from PHMSA 2024 operator-by-state totals or the Texas Railroad Commission "
  "layer: they size an operator, are NOT the length of one pipeline, and PHMSA is never a [ref]. The names and hints are unverified leads, some from memory: a seed can be wrong, renamed, idle, "
  "or an existing row under another name. A seed can also hold SEVERAL separate pipelines: write one candidate per named pipeline, all carrying the seed_id. Match to existing first.")
SEARCH = ("operator system pages and maps, 10-K property tables, FERC liquids tariffs, state commission and PHMSA enforcement or incident documents that name the line, "
  "Texas Railroad Commission pages, refinery supply descriptions, trade press")
VET = ("(d) New rows need a SOURCED length of 25 km (15.5 mi) or more. Names end in \"Oil Pipeline\". Fuel is copied from a crude roster row, never the gas list.")
def strat():
    return [
     {'key':'projects','brief':'US CRUDE projects, all regions: proposed, under construction, shelved and cancelled crude oil pipelines and new-pipe expansions or conversions, about 2005 to today (open seasons, FIDs, FERC declaratory orders, state siting, trade press: Oil & Gas Journal, Argus, Hart, RBN, Pipeline & Gas Journal). Cover the last 5 years closely, then the 2010 to 2015 shale wave, including projects that never went ahead.'},
     {'key':'systems','brief':'The MISSING-system stance, all US regions: OPERATING, idle or retired crude trunk lines absent from the roster and NOT already in the seed list (batches/united-states-oil/staging/discovery-seeds-crude-20261222/seeds.json, read it first). Work from 10-K property tables and system maps of Plains, Enterprise, Energy Transfer, MPLX, Phillips 66, Shell, Chevron, ExxonMobil, Kinder Morgan, Genesis, Delek Logistics, Enbridge, ONEOK/Magellan, HF Sinclair, CVR, CHS, Tallgrass, Harvest and the refinery supply lines of each US refinery.'},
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
             priorStaging=['batches/united-states-oil/staging/discovery-buckeye-20261218'])
    a['extra'] = '\n'.join([
      '## This run: United States crude oil discovery, all regions',
      'Window: all history. Operating, idle and retired lines GEM never captured, plus proposed, under-construction, shelved and cancelled projects.',
      'This is the OIL tab. Where this brief says a line that is "not a gas pipeline" is dropped, read "not a crude oil pipeline".',
      'This stage only finds, sources and matches lines. Give each candidate its two end points with states, length, diameter, capacity and status when a page you already have open states them, and put them in the evidence note.',
      'Read scripts/fetch.py output in full, not only its head, when a page is long. Never set LNGCT_NO_BROWSER. If web search returns a limit error, stop searching, finish from fetches and say so in the ledger reason ("search limit reached").',
      'End your summary with "Searches run: <n>".'])
    json.dump(a, open(f'{STG}/args.json', 'w'), ensure_ascii=False)
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    open(f'{STG}/work/run_discovery.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
    print(len(seeds), 'seeds', len(a['roster']), 'roster rows', os.path.getsize(f'{STG}/work/run_discovery.js'), 'bytes', 'addendum' in a)
main()
