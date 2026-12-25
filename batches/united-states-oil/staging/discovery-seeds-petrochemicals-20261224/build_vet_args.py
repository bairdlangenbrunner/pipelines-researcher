"""Build one vet-only launch script per chunk of the US petrochemical discovery queue (country-discovery args.vetQueue).

    python build_vet_args.py            # write work/run_vet_c1.js ... and vet_chunks.json
    python build_vet_args.py --status   # which candidates have a readable shard, by chunk
Run from the repo root. The rules start from the crude run's RULE text; only what differs for petrochemicals is replaced.
"""
import ast, json, os, sys
D = 'batches/united-states-oil/staging/discovery-seeds-petrochemicals-20261224'
STG = 'batches/united-states-oil/staging/discovery-petrochemicals-20261224'
CHUNK = 28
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

RULE = sub(CRUDE_RULE, '## Crude run rules', '## Petrochemical run rules')
RULE = sub(RULE, 'Name ends in "Oil Pipeline". Fuel is oil or condensate, exactly as an oil-tab roster row writes it.',
  'Name ends in the product, such as "Ethylene Pipeline", "Propylene Pipeline" or "Butadiene Pipeline". Use the line\'s own short name, or its two end points. Fuel is exactly `petrochemicals` on every row. '
  'Name the actual product and grade, and the plants it comes from, in researcher_notes, and in FuelSource when a source says so. A line that now carries only ethane, propane, butane, crude or refined products is not a row here: say so and class it matched_existing or monitor.')
RULE = sub(RULE, 'GOIT_oil_ngl_snapshot_20261222.csv', 'GOIT_oil_ngl_snapshot_20261224.csv')
RULE += '''
- Capacity in this industry is stated in pounds per day or per year. Stage it in the unit the source states and never convert it. CapacityUnits is `lb/day`, `lb/y`, `bpd` or `mtpa`, and Capacity is the full number (3.5 million pounds per day is 3500000 with `lb/day`). If no source states one, leave it blank and say so. Storage volume and plant output are not pipeline capacity.
- Percentages such as "70% interest" are ownership shares: name the other owner when a source does, and leave the share off a holder nobody names.
- Texas tariffs (rrc.texas.gov/media) name the line, its owner, its operator and its end points: read them in full. The annual reports of Enterprise, Boardwalk, LyondellBasell and Westlake carry lengths: use the newest one for current status and length.
- A 1970s to 1990s planning article proves a plan, not a built line. Find a later source that the line exists before you call it operating.
- Many of these lines were sold or renamed (Huntsman to Flint Hills to INVISTA, PetroLogistics and Chevron to Boardwalk, BP to LyondellBasell, EPIC to Howard Energy, PPG and Axiall to Westlake, Millennium and Lyondell to Equistar). Check old and new names against the roster before you call a line new.'''
HINT = {  # slug -> what to settle first
    'ingleside-markham-ethylene-pipeline': 'gregory-markham-ethylene-pipeline, which has its own agent',
    'gregory-markham-ethylene-pipeline': 'ingleside-markham-ethylene-pipeline, which has its own agent, or P3831 Baymark',
    'corpus-christi-la-porte-ethylene-pipeline': 'corpus-christi-la-porte-propylene-pipeline (the state map shows two parallel pipes, 8 inch and 6 inch)',
    'corpus-christi-la-porte-propylene-pipeline': 'corpus-christi-la-porte-ethylene-pipeline (the state map shows two parallel pipes, 8 inch and 6 inch)',
    'mont-belvieu-green-lake-propylene-pipeline': 'exxonmobil-south-texas-dilute-propylene-pipeline, which has its own agent',
    'exxonmobil-south-texas-dilute-propylene-pipeline': 'mont-belvieu-green-lake-propylene-pipeline, which has its own agent',
    'mont-belvieu-longview-propylene-pipeline': 'mont-belvieu-tyler-propylene-pipeline; the state map shows a 200-mile 4 to 5 inch Flint Hills line from the Port Arthur area to Longview, so the origin may not be Mont Belvieu',
    'mont-belvieu-tyler-propylene-pipeline': 'mont-belvieu-longview-propylene-pipeline or the staged Eastman propane line in the gas liquids run',
    'mont-belvieu-port-arthur-propylene-pipeline': 'sabine-propylene-pipeline',
    'texas-city-freeport-propylene-pipeline': 'taurus-propylene-pipeline or north-dean-propylene-pipeline',
    'shell-deer-park-norco-ethylene-pipeline': 'one Shell Texas-Louisiana ethylene line; the state map shows a 12-inch line in service from Mont Belvieu toward Napoleonville, 77 miles of it inside Texas',
    'north-dean-propylene-pipeline': 'taurus-propylene-pipeline, which has its own agent',
    'taurus-propylene-pipeline': 'north-dean-propylene-pipeline, which has its own agent',
    'lake-charles-pgp-propylene-pipeline': 'sabine-propylene-pipeline',
    'sabine-propylene-pipeline': 'lake-charles-pgp-propylene-pipeline',
    'magnolia-ethylene-pipeline': 'P3831 Baymark or mont-belvieu-bayport-ethylene-pipeline',
    'mont-belvieu-bayport-ethylene-pipeline': 'P3831 Baymark, whose row may already include this leg',
    'evangeline-ethylene-pipeline': 'choctaw-ethylene-pipeline',
    'choctaw-ethylene-pipeline': 'evangeline-ethylene-pipeline',
    'sorrento-breaux-bridge-propylene-pipeline': 'lou-tex-propylene-pipeline',
    'westlake-lake-charles-orange-ethylene-pipeline': 'equistar-lake-charles-orange-ethylene-pipeline',
    'equistar-lake-charles-orange-ethylene-pipeline': 'westlake-lake-charles-orange-ethylene-pipeline',
}

def main():
    q = json.load(open(f'{STG}/discovery/queue.json'))['queue']
    slugs = [x['slug'] for x in q]
    assert len(set(slugs)) == len(slugs) and not set(HINT) - set(slugs), set(HINT) - set(slugs)
    ch = {f'c{i // CHUNK + 1}': q[i:i + CHUNK] for i in range(0, len(q), CHUNK)}
    if '--status' in sys.argv:
        for c, v in ch.items():
            miss = [x['slug'] for x in v if not have(x['slug'])]
            print(c, f'{len(v) - len(miss)}/{len(v)}', 'missing:', miss)
        return
    json.dump({c: [x['slug'] for x in v] for c, v in ch.items()}, open(f'{D}/vet_chunks.json', 'w'), indent=1)
    a = json.load(open(f'{STG}/args.json'))
    for k in ('seeds', 'strategies', 'seedIntro', 'seedSearch', 'seedBudget', 'extra', 'stopBeforeVet'):
        a.pop(k, None)
    a['vetRule'] = RULE
    a['repo'] = os.getcwd()  # the committed args.json carries no local path
    js = open('.claude/workflows/country-discovery.js').read()
    old = "const A = (typeof args === 'string') ? JSON.parse(args) : (args || {})"
    assert js.count(old) == 1
    for c, v in ch.items():
        a['vetQueue'] = [{'slug': x['slug'], 'name': x['name'], 'note': (x.get('note') or '') +
                          (f" Settle first whether this is, or overlaps, {HINT[x['slug']]}." if x['slug'] in HINT else '')} for x in v if not have(x['slug'])]
        if a['vetQueue']:
            open(f'{STG}/work/run_vet_{c}.js', 'w').write(js.replace(old, 'const A = ' + json.dumps(a, ensure_ascii=False)))
        print(c, len(v), 'to vet:', len(a['vetQueue']), a.get('model'))

if __name__ == '__main__':
    main()
