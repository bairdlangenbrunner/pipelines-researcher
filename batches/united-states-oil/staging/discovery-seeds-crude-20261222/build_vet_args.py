"""Build one vet-only launch script per chunk of the US crude discovery queue (country-discovery args.vetQueue).

    python build_vet_args.py            # write work/run_vet_c1.js ... and vet_chunks.json
    python build_vet_args.py --status   # which candidates have a readable shard, by chunk
Run from the repo root. A slug that already has a shard is left out of its chunk's script, so a re-run re-queues only what is missing.
"""
import collections, csv, json, os, sys
D = 'batches/united-states-oil/staging/discovery-seeds-crude-20261222'
STG = 'batches/united-states-oil/staging/discovery-crude-20261222'
SFX = '-oil-pipeline'
C1X = ['liberty-bridge', 'southern-illinois-connector']
C2 = '''amdel barnsdall-beeson-to-artesia beeson cushing-to-ellis-wynnewood dixon-to-mckee enercoast-texas four-corners-east four-corners-west genesis-texas
line-80 mcmurrey mesa millennium nettleton paline pearsall pettus-south sweeny texnew-mex three-rivers-to-origin-station tule-to-three-rivers victoria-express wa-line
wasson-to-ardmore west-texas-gulf whites-city wichita-falls-to-mckee wichita-falls-to-ringgold wink-to-crane texstar-eagle-ford texstar-east-texas mcmullen-county-to-corpus-christi'''.split()
C3 = '''bairoil belle-fourche-guernsey casper-sinclair cheyenne-guernsey chicap countrymark-enfield-to-mount-vernon countrymark-johnsonville-to-enfield fort-laramie-cheyenne
guernsey-casper klm line-100 line-200 line-300 line-400 m-70 m1 m55 marathon-lima-to-canton marathon-samaria-romulus-to-detroit mustang pathfinder red-butte roxanna-patoka
saddle-butte san-pablo-bay sand-draw southern-california swanson-river phillips-66-cushing-to-ponca-city velocity-pipeline-partners-lowrance-to-wynnewood western-oklahoma
trans-foreland uinta-express rockies-south'''.split()
HINT = {  # overlaps to settle first, found while grouping the queue
 'west-texas-gulf': 'P0113, P2581 and P0104', 'navigator-panhandle-canyon-crossing': 'P6545, P0083 and P1995', 'liberty-bridge': 'P1310 (cancelled) and P7997',
 'rockies-south': 'Saddlehorn', 'texstar-eagle-ford': 'P2656, P2657 and P0064', 'tule-to-three-rivers': 'P6501, P2656 and P2657', 'pearsall': 'P2548',
 'belle-fourche-baker-alexander': 'P5199 and P6544', 'belle-fourche-guernsey': 'P5199 and P6544', 'bonito': 'P0074', 'roxanna-patoka': 'P1996', 'raceland-anchorage': 'P2572',
 'collierville': 'P2525', 'victoria-express': 'P6527 (the Edna lateral only)', 'trans-foreland': 'P0346', 'southern-illinois-connector': 'P1996 (same corridor, other sponsor)',
 'whale': 'P0120, P0106 and P0096', 'mattox': 'P0120', 'na-kika': 'P0106', 'ursa': 'P0096'}
RULE = '''(d) A new row needs a SOURCED length of 25 km (15.5 mi) or more. No sourced length after a real look: class it monitor and say so.
(e) An operating, idled, mothballed or retired line that a source shows was built passes leg (c) by existing. Proposed projects still need a concrete step; a cancelled or shelved project that once had one passes.
(f) A proposed line with no news for 2 or more years is checked as shelved, 4 or more as cancelled: ShelvedCancelledType = inferred, and ShelvedYear = year of the newest source + 2, or CancelledYear = that year + 4.
(g) If the sources do not settle Status, class the candidate monitor, start monitor_reason with "STATUS QUESTION:" and give what each source says.

## Crude run rules (these replace gas wording anywhere in this brief)
- Name ends in "Oil Pipeline". Fuel is oil or condensate, exactly as an oil-tab roster row writes it. There is no DataCenter column. The cost columns are Cost + CostUnits + Cost [ref] (full dollars, USD).
- The oil tab is data/GOIT_oil_ngl_snapshot_20261222.csv, header on row 3. Research EVERY column that is not a formula: PipelineType, Capacity, Pressure, LengthKnown, Diameter (all sizes, separated as the roster does), FuelSource, StartLocation, StartState/Province, StartCountryOrArea, EndLocation, EndState/Province, EndCountryOrArea, ProposalYear, ConstructionYear, StartYear1, StopYear, Cost, Owner, Operator, FIDStatus, Opposition, OtherEnglishNames. Ref keys: Status [ref], Capacity [ref], Pressure [ref], Length [ref], Diameter [ref], StartLocation [ref], EndLocation [ref], Proposal [ref], Construction [ref], Start [ref], Stop [ref], Cost [ref], Owner [ref], Operator [ref], FuelSource [ref], PipelineType [ref]. Never use Parent or a computed column.
- State-to-state capacity is what the user needs most: capacity, both end states, then diameter and pressure. Say in the notes whether a capacity is design, current or after expansion. A system total is not this line's capacity or length; when only a system total exists, leave the value blank and say so.
- Pressure is only a stated maximum operating pressure (MOP or MAOP), never the pressure at the moment of a leak or a normal running pressure. A capacity that covers one leg only is staged only when no whole-line figure exists, and the notes name the leg.
- If length is the only thing missing on a line that is plainly long, spend up to 3 more searches on it (old annual reports, FERC Form 6 descriptions, accident reports, Oil & Gas Journal) before settling for monitor.
- Owner: "Company A [60.%]; Company B [40.%]", or "Company A [100.%]" when a source shows one owner. Style each name with `python -c "import sys; sys.path.insert(0,'scripts'); from entity_style import style; print(style('<name>').styled)"` after entity_lookup.py. Give today's holder, not a seller.
- Always stage RouteType and RouteAccuracy. No route drawn in this run: RouteType "Not mapped (but could be — route or endpoints are known)" and RouteAccuracy "no route". Do not draw a route; put any public map you met in researcher_notes.
- A line whose sources describe two or more separate pipes: vet the one the candidate names, and list the others in researcher_notes as leads. Siblings in queue.json have their own agent.
- Searching: open the evidence URLs already in queue.json first, then known operator pages, tariffs and 10-K property tables with `python scripts/fetch.py <url>`. Read long pages in full, searching the text for the line's name, not only the head. Then about 3 or 4 web searches. All agents share one search cap: on a limit error stop searching, finish from fetches, and put "search limit reached" in researcher_notes. Never set LNGCT_NO_BROWSER.
- PHMSA totals and the Texas Railroad Commission layer are leads, never a [ref].
- researcher_notes are read by people: short plain sentences, sources named by what they are, no jargon, no em-dashes.
- End your returned summary with "Searches run: <n>".'''

def have(slug):
    try:
        return bool(json.load(open(f'{STG}/discovery/vetted/{slug}.json')).get('class'))
    except (OSError, ValueError):
        return False

def main():
    q = {x['slug']: x for x in json.load(open(f'{STG}/discovery/queue.json'))['queue']}
    g = {r['slug']: r['group'][0] for r in csv.DictReader(open(f'{STG}/discovery/queue_groups.csv'))}
    ch = {'c1': [s for s in q if g[s] == '1'] + [s + SFX for s in C1X], 'c2': [s + SFX for s in C2], 'c3': [s + SFX for s in C3]}
    used = {s for v in ch.values() for s in v}
    ch['c4'] = [s for s in q if s not in used]
    n = collections.Counter(s for v in ch.values() for s in v)
    assert set(n) == set(q) and max(n.values()) == 1, (set(n) ^ set(q), [s for s in n if n[s] > 1])
    assert all(k + SFX in q for k in HINT), [k for k in HINT if k + SFX not in q]
    if '--status' in sys.argv:
        for c, v in ch.items():
            miss = [s for s in v if not have(s)]
            print(c, f'{len(v) - len(miss)}/{len(v)}', 'missing:', miss)
        return
    json.dump(ch, open(f'{D}/vet_chunks.json', 'w'), indent=1)
    a = json.load(open(f'{STG}/args.json'))
    for k in ('seeds', 'strategies', 'seedIntro', 'seedSearch', 'seedBudget', 'extra', 'stopBeforeVet'):
        a.pop(k, None)
    a['vetRule'] = RULE
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    for c, v in ch.items():
        a['vetQueue'] = [{'slug': s, 'name': q[s]['name'], 'note': (q[s].get('note') or '') +
                          (f" Settle first whether this is, or overlaps, {HINT[s[:-len(SFX)]]}." if s[:-len(SFX)] in HINT else '')}
                         for s in v if not have(s)]
        if a['vetQueue']:
            open(f'{STG}/work/run_vet_{c}.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
        print(c, len(v), 'to vet:', len(a['vetQueue']))
main()
