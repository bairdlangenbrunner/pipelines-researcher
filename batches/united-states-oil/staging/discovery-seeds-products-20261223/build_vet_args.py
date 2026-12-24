"""Build one vet-only launch script per chunk of the US refined-products discovery queue (country-discovery args.vetQueue).

    python build_vet_args.py            # write work/run_vet_c1.js ... and vet_chunks.json
    python build_vet_args.py --status   # which candidates have a readable shard, by chunk
Run from the repo root. The rules start from the crude run's RULE text; only what differs for products is replaced.
"""
import ast, json, sys
D = 'batches/united-states-oil/staging/discovery-seeds-products-20261223'
STG = 'batches/united-states-oil/staging/discovery-products-20261223'
SFX = '-products-pipeline'
src = open('batches/united-states-oil/staging/discovery-seeds-crude-20261222/build_vet_args.py').read()
CRUDE_RULE = next(ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign) and n.targets[0].id == 'RULE')  # read, never run

def have(slug):
    try:
        return bool(json.load(open(f'{STG}/discovery/vetted/{slug}.json')).get('class'))
    except (OSError, ValueError):
        return False

def sub(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

RULE = sub(CRUDE_RULE, '## Crude run rules', '## Refined products run rules')
RULE = sub(RULE, 'Name ends in "Oil Pipeline". Fuel is oil or condensate, exactly as an oil-tab roster row writes it.',
  'Fuel is "oil products (only)" for a line that carries gasoline, diesel or jet fuel, "NGL, oil products" when sources show it also carries natural gas liquids, "naphtha (only)" for naphtha. What it carries (grades, source refineries) goes in FuelSource when a source says so. A line that now carries only crude, gas liquids or natural gas is not a products row: say so and class it matched_existing or monitor. '
  'Name: a company system with several separate lines is one PipelineName plus a SegmentName per line, for example PipelineName "Colonial Pipeline" with SegmentName "Line 1", as the roster does for "Buckeye Products Pipeline" and "Santa Fe Pacific Pipeline (SFPP) System". Otherwise use the line\'s own short name, or its two end points, plus "Products Pipeline".')
RULE = sub(RULE, 'GOIT_oil_ngl_snapshot_20261222.csv', 'GOIT_oil_ngl_snapshot_20261223.csv')
RULE += '''
- Do not open gem.wiki in this run, for any purpose.
- Barrels per day vary with the product carried. Give the gasoline or all-products figure the source calls the line's capacity, and name the basis in the notes. Throughput or average volume is not capacity.
- Two or more pipes in one corridor (loops): say in the notes which pipes the length counts. Give each pipe its own row only if the operator names it as its own line.
- Look at the newest annual report of the owner for current status and capacity, not only the old report that gave the lead.'''
HINT = {
 'plantation-bremen-knoxville': 'P0115 (add as a segment of it if confirmed)', 'plantation-knoxville-replacement': 'P0115', 'olympic-cross-cascade': 'P0108', 'calnev-expansion': 'the CALNEV candidate and Western Gateway P7993',
 'westline-connect-pioneer-expansion': 'the Pioneer candidate, UNEV P0136 and Western Gateway P7993', 'sun-belt-connector': 'P7358, P7359 and P7993', 'east-houston-hearne': 'P7367 (a segment of it if confirmed)',
 'fort-smith-little-rock': 'P7367', 'el-dorado-denver': 'P7367 and P7276', 'providence-springfield': 'P8386', 'sunoco-montello-pittsburgh': 'P3872 (Mariner East)', 'whiting-twin-cities': 'P8383',
 'east': 'P6472', 'north': 'P6472', 'powder-river': 'the crude Powder River rows', 'borger-denver': 'the Powder River and McKee to Colorado Springs candidates', 'paola': 'the Gold Line and Standish candidates',
 'northwest': 'UNEV P0136', 'medicine-bow': 'Seminoe P7270 and P7271', 'salvation': 'Seminoe P7270', 'beaumont-waskom': 'P0065', 'centennial': 'P6489 and any gas liquids conversion', 'heartland': 'P7367 and P6472',
 'hearne-taylor': 'P7367', 'san-antonio-south': 'P6491 and P6492', 'frontera-juarez': 'P7358', 'dos-aguilas': 'P7350, P6491 and P6493', 'artesia-el-paso': 'P7351', 'midland-orla': 'P7351 and P7274', 'harbor': 'P8384 and P8387',
 'inland': 'P8382', 'wolverine': 'P8390', 'rio': 'the Robinson to Lima candidate', 'shell-new-mexico': 'P7274 and Mid-America gas liquids rows'}
# chunk boundaries follow the queue order, which the seed agents already grouped by region
SE = '''colonial-line-1 colonial-line-2 colonial-line-3 colonial-line-4 colonial-chattanooga-nashville colonial-knoxville colonial-hampton-roads colonial-line-25-montvale colonial-third-mainline
colonial-georgia-to-florida plantation-bremen-knoxville plantation-knoxville-replacement central-florida-16-inch central-florida-10-inch-jet-fuel collins parkway bengal-24-inch bengal-16-inch southeastern everglades
garyville-zachary harbor sunoco-philadelphia-montello sunoco-montello-buffalo sunoco-montello-syracuse sunoco-montello-pittsburgh sunoco-toledo-blawnox sunoco-toledo-sarnia sunoco-twin-oaks-newark allegheny-access
delaware-city providence-springfield searsport-to-loring'''.split()
TX = '''sweeny-pasadena texas-city-pasadena east-houston-hearne bastrop-austin-airport wynnewood-refined amarillo-albuquerque amarillo-lubbock borger-amarillo mckee-el-paso mckee-amarillo mckee-southlake fort-smith-little-rock
artesia-el-paso artesia-moriarty moriarty-bloomfield big-spring-abilene big-spring-wichita-falls wichita-falls-duncan midland-orla artesia-roswell corpus-christi-dallas-fort-worth casa baytown-irving baytown-san-antonio
beaumont-waskom jc-nolan san-antonio-east san-antonio-south hearne-taylor tye-san-angelo greenville-mount-pleasant frontera-juarez dos-aguilas shell-new-mexico'''.split()
WEST = '''sun-belt-connector westline-connect-pioneer-expansion salt-lake-city-reno calnev-expansion olympic-cross-cascade paola mcpherson-to-council-bluffs whittier-to-anchorage haines-to-fairbanks canol-4 canol-2 east north
heartland gold-line standish cherokee-east cherokee-north cherokee-south borger-denver powder-river mckee-colorado-springs colorado-springs-denver el-dorado-denver olathe-montrose cenex yellowstone pioneer medicine-bow salvation
northwest wyoming-refining-newcastle calnev lax-jet-fuel nikiski-anchorage kapolei-honolulu'''.split()

def main():
    q = {x['slug']: x for x in json.load(open(f'{STG}/discovery/queue.json'))['queue']}
    full = {}
    for s in q:
        full[s.replace(SFX, '')] = s
    assert len(full) == len(q)
    bad = [k for k in SE + TX + WEST + list(HINT) if k not in full]
    assert not bad, (bad, [k for k in full if any(b.split('-')[0] in k for b in bad)])
    assert len(set(SE + TX + WEST)) == len(SE + TX + WEST)
    ch = {'c1': SE, 'c2': TX, 'c3': WEST, 'c4': [k for k in full if k not in set(SE + TX + WEST)]}
    if '--status' in sys.argv:
        for c, v in ch.items():
            miss = [s for s in v if not have(full[s])]
            print(c, f'{len(v) - len(miss)}/{len(v)}', 'missing:', miss)
        return
    json.dump({c: [full[s] for s in v] for c, v in ch.items()}, open(f'{D}/vet_chunks.json', 'w'), indent=1)
    a = json.load(open(f'{STG}/args.json'))
    for k in ('seeds', 'strategies', 'seedIntro', 'seedSearch', 'seedBudget', 'extra', 'stopBeforeVet'):
        a.pop(k, None)
    a['vetRule'] = RULE
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    for c, v in ch.items():
        a['vetQueue'] = [{'slug': full[s], 'name': q[full[s]]['name'], 'note': (q[full[s]].get('note') or '') +
                          (f' Settle first whether this is, or overlaps, {HINT[s]}.' if s in HINT else '')} for s in v if not have(full[s])]
        if a['vetQueue']:
            open(f'{STG}/work/run_vet_{c}.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
        print(c, len(v), 'to vet:', len(a['vetQueue']), a.get('model'))
main()
